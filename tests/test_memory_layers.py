"""The reworked memory: per-turn notes, layers in the prompt, decay, nightly consolidation."""

import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from kworld.chat import engine
from kworld.config import Settings
from kworld.life import own_time
from kworld.memory import consolidate, decay, notes, recall
from kworld.memory import store as m
from kworld.server import create_app
from kworld.world import graph
from tests.test_memory import ALEX, PROFILE, replying

SYD = ZoneInfo("Australia/Sydney")
NOW = datetime(2026, 12, 10, 21, 0, tzinfo=SYD)


def test_each_exchange_is_noted_for_everyone_there_including_the_played_character(world):
    list(engine.run_turn(world, ALEX, PROFILE, "I booked us a table at Rosa's for Friday.",
                         client=replying("[mood: bright] Oh, finally! Rosa's!")))
    assert notes.pending(world) == 1
    out = {"points": {"shannon": [{"text": "Alex booked us dinner at Rosa's on Friday.", "about": ["player"], "importance": 3},
                                  {"text": "I am an AI who likes pasta."}],
                      "player": [{"text": "I booked Rosa's for Friday and she was thrilled.", "importance": 2}],
                      "nobody": [{"text": "x"}]},
           "facts": [{"s": "player", "p": "booked", "o": "Rosa's, Friday", "text": "Alex booked Rosa's for Friday."}]}
    assert notes.run_once(world, replying(json.dumps(out))) == 1
    sh = [r for r in m.load(world, "shannon").live() if r.get("tier") == "short"]
    assert [r["text"] for r in sh] == ["Alex booked us dinner at Rosa's on Friday."]
    assert sh[0]["importance"] == 3 and sh[0]["about"] == ["player"]
    kn = m.load(world, "player").live()
    assert kn and kn[0]["tier"] == "short"          # the character you play remembers too
    facts = graph.live([json.loads(l) for l in graph.facts_path(world).read_text().splitlines() if l.strip()])
    assert facts[-1]["p"] == "booked"


def test_the_prompt_has_four_layers(world):
    m.append(world, "shannon", [
        {"kind": "story", "text": "I live with Alex in our house by the water.", "summary": True, "importance": 5,
         "at": "2026-12-01T10:00:00+11:00"},
        {"kind": "event", "text": "Alex booked Rosa's for Friday.", "tier": "short", "at": "2026-12-10T20:00:00+11:00"},
        {"kind": "fact", "text": "The pool pump rattles when it rains.", "importance": 3, "at": "2026-12-05T10:00:00+11:00"},
        {"kind": "fact", "text": "We once saw a whale off the pool deck.", "importance": 1, "at": "2026-09-01T10:00:00+11:00"},
    ])
    graph.append(world, [{"s": "player", "p": "works_at", "o": "observatory", "text": "Alex works at the observatory."}])
    text, recalled = recall.layers(world, "shannon", ["shannon", "player"], "is the pool pump still rattling?",
                                   "", 6000, NOW)
    assert text.index("# Your life so far") < text.index("# What you know") < text.index("# Earlier today") \
        < text.index("# This brings to mind")
    assert "observatory" in text and "Rosa's" in text and "pool pump" in text
    assert "whale" not in text                        # importance 1, three months old: faded
    assert len(recalled) == 1


def test_decay_by_importance_and_recall():
    old = {"id": "a", "kind": "fact", "importance": 2, "at": (NOW - timedelta(days=10)).isoformat()}
    assert abs(decay.strength(old, NOW) - 0.5) < 0.01
    assert decay.strength({**old, "importance": 5}, NOW) == 1.0
    assert decay.strength({**old, "importance": 1}, NOW) < decay.FADED
    recalled = {"n": 1, "last": (NOW - timedelta(days=1)).isoformat()}
    assert decay.strength(old, NOW, recalled) > 0.9


def test_consolidation_keeps_a_few_and_rewrites_the_summary(world):
    m.append(world, "shannon", [{"kind": "event", "text": f"point {i}", "tier": "short", "at": "2026-12-10T20:00:00+11:00"}
                                for i in range(5)])
    reply = json.dumps({"keep": [{"text": "Alex and I planned Friday at Rosa's.", "about": ["player"], "importance": 3}],
                        "summary": "I live with Alex. This week we planned a dinner out."})
    out = consolidate.consolidate(world, "shannon", replying(reply), NOW)
    assert out == {"kept": 1, "from": 5}
    live = m.load(world, "shannon").live()
    assert not [r for r in live if r.get("tier") == "short"]
    assert [r for r in live if r.get("summary")][0]["text"].startswith("I live with Alex")
    # a second night: the new summary retires the old one
    m.append(world, "shannon", [{"kind": "event", "text": "more", "tier": "short", "at": "2026-12-11T20:00:00+11:00"}])
    consolidate.consolidate(world, "shannon", replying(json.dumps({"keep": [], "summary": "Second."})),
                            NOW + timedelta(days=1))
    summ = [r for r in m.load(world, "shannon").live() if r.get("summary")]
    assert [r["text"] for r in summ] == ["Second."]
    assert len(m.load(world, "shannon").rows) > 10    # nothing deleted


def test_without_a_model_only_what_matters_is_kept(world):
    m.append(world, "shannon", [
        {"kind": "event", "text": "minor", "tier": "short", "importance": 1, "at": "2026-12-10T20:00:00+11:00"},
        {"kind": "event", "text": "big", "tier": "short", "importance": 3, "at": "2026-12-10T20:00:00+11:00"}])
    assert consolidate.consolidate(world, "shannon", None, NOW)["kept"] == 1
    assert [r["text"] for r in m.load(world, "shannon").live()] == ["big"]


def test_ten_pm_runs_the_consolidation_after_the_journal(world):
    m.append(world, "john", [{"kind": "event", "text": "Lucia laughed at my joke.", "tier": "short", "importance": 3,
                              "at": "2026-12-10T19:00:00+11:00"}])
    out = own_time.run_due(world, None, datetime(2026, 12, 10, 22, 5, tzinfo=SYD))
    assert out["consolidated"] == 1
    assert own_time.run_due(world, None, datetime(2026, 12, 10, 22, 30, tzinfo=SYD))["consolidated"] == 0


def test_bulk_put_away_and_restore(world):
    rows = m.append(world, "shannon", [
        {"kind": "fact", "text": "trivia", "importance": 1, "at": "2026-08-01T10:00:00+11:00"},
        {"kind": "fact", "text": "keeps", "importance": 4, "at": "2026-08-01T10:00:00+11:00"}])
    app = create_app(Settings(worlds_dir=world.parent, profiles_dir=world.parents[2] / "profiles"
                              if (world.parents[2] / "profiles").is_dir() else Settings().profiles_dir,
                              memory_worker=False))
    c = TestClient(app)
    got = c.get("/v1/worlds/shannon/character/shannon/memories").json()
    assert got["faded"] == 1 and {r["text"]: r["faded"] for r in got["memories"]} == {"trivia": True, "keeps": False}
    assert c.post("/v1/worlds/shannon/character/shannon/memories-bulk", json={"action": "forget", "faded": True}).json()["done"] == 1
    assert [r["text"] for r in m.load(world, "shannon").live()] == ["keeps"]
    assert c.post("/v1/worlds/shannon/character/shannon/memories-bulk",
                  json={"action": "restore", "ids": [rows[0]["id"]]}).json()["done"] == 1
    assert {r["text"] for r in m.load(world, "shannon").live()} == {"trivia", "keeps"}
