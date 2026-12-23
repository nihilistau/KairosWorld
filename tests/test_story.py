"""M7: arcs and beats in story worlds."""

import json
import shutil

import pytest
from fastapi.testclient import TestClient

from tests.conftest import PROFILES
from kworld.chat import engine, prompt, scenes
from kworld.config import ROOT, Settings, UserProfile
from kworld.memory import extract
from kworld.server import create_app
from kworld.story import arcs
from kworld.world import packs
from kworld.world.loader import load_world
from kworld.world.schema import Arc

from test_chat import PROFILE, fake

PLAYER = UserProfile(name="player-lighthouse", display_name="Alex", world="lighthouse", character="stranger")


@pytest.fixture
def lighthouse(tmp_path):
    dst = tmp_path / "worlds" / "lighthouse"
    shutil.copytree(ROOT / "worlds" / "lighthouse", dst, ignore=shutil.ignore_patterns("index.sqlite*", "log", "state.json", "story"))
    return dst


def test_the_seven_templates():
    ts = arcs.templates()
    assert [t["name"] for t in ts] == ["Rags to Riches", "Riches to Rags", "Man in a Hole", "Double Man in a Hole",
                                      "Icarus", "Cinderella", "Oedipus"]
    a = arcs.new_arc("x", "icarus", "A chef opens a restaurant.", "sam", "Sam")
    assert len(a["beats"]) == 5 and "Sam" in a["beats"][0]["goal"]
    with pytest.raises(arcs.ArcError):
        arcs.new_arc("x", "hero-with-a-thousand-faces")


def test_steering_follows_the_current_beat():
    a = Arc.model_validate(arcs.new_arc("a", "man-in-a-hole", "The keeper died.", "mara", "Mara", "The light", ["mara", "tom"]))
    text = arcs.steering({"a": a}, "tom")
    assert "# Where the story is heading" in text and "Show Mara's ordinary life" in text and "never mention stories" in text
    assert arcs.steering({"a": a}, "pike") == ""                     # not in its cast
    data = a.model_dump(mode="json", exclude_none=True)
    for i in range(len(a.beats)):
        data = arcs.mark(data, i, True, "2026-11-14T20:00:00")
    done = Arc.model_validate(data)
    assert done.status == "done" and arcs.steering({"a": done}, "mara") == ""
    back = Arc.model_validate(arcs.mark(data, 2, False, "x"))         # undoing a beat undoes the later ones
    assert back.status == "running" and arcs.current(back) == 2 and not back.beats[4].done


def test_the_story_world_plays(lighthouse):
    b = load_world(lighthouse)
    assert b.ok, b.problems
    assert b.world.kind == "story"
    s = engine.situation(lighthouse, PLAYER)
    assert s.location == "anchor-bar" and {"pike", "tom"} <= set(s.present)   # 6:30 pm: Pike and Tom at the bar
    seen: list = []
    events = list(engine.run_turn(lighthouse, PLAYER, PROFILE, "Tom, did you know the keeper well?",
                                  client=fake(["[mood: down] Fifty years, lad. Fifty years.", "x"], seen)))
    assert [e["id"] for e in events if e["event"] == "speaker"] == ["tom"]
    system = seen[0]["messages"][0]["content"]
    assert "# Where the story is heading" in system and "Mara" in system


def test_beats_move_only_when_the_engine_agrees(lighthouse):
    # A scene with enough in it; the reader says the first beat happened.
    sc = scenes.open_scene(lighthouse, "lamp-room", __import__("datetime").datetime.fromisoformat("2026-11-14T19:30:00+11:00"),
                           ["mara", "stranger"])
    for i in range(6):
        scenes.append(lighthouse, sc, {"at": "2026-11-14T19:31:00+11:00", "speaker": "stranger" if i % 2 else "mara",
                                       "text": f"line {i}"})
    reply = {"recap": "Mara shows the stranger the lamp.", "facts": [], "memories": {}, "relationships": [],
             "beats_done": ["the-light", "no-such-arc"]}
    seen: list = []
    counts = extract.extract_scene(lighthouse, fake([json.dumps(reply)], seen), sc)
    assert "STORY BEATS waiting" in seen[0]["messages"][1]["content"]
    assert counts["beats"] == 1
    a = load_world(lighthouse).entities["arc"]["the-light"]
    assert a.beats[0].done and a.beats[0].scene == sc["id"] and arcs.current(a) == 1
    # The same scene can't move it again, and a short scene can't move it at all.
    assert extract.advance_beats(lighthouse, sc, ["the-light"], 10, "t") == 0
    assert extract.advance_beats(lighthouse, {"id": "other"}, ["the-light"], 3, "t") == 0
    assert extract.advance_beats(lighthouse, {"id": "other"}, ["the-light"], 8, "t") == 1


def test_arcs_over_http_and_in_packs(lighthouse):
    s = Settings(worlds_dir=lighthouse.parent, profiles_dir=PROFILES, default_user="player-lighthouse",
                 memory_worker=False)
    c = TestClient(create_app(s))
    r = c.get("/v1/worlds/lighthouse/story/arcs").json()
    assert r["arcs"][0]["id"] == "the-light" and r["arcs"][0]["current"] == 0 and len(r["templates"]) == 7
    made = c.post("/v1/worlds/lighthouse/story/arcs", json={"template": "cinderella", "protagonist": "tom",
                                                           "premise": "Tom's boat wins the regatta."}).json()
    assert made["id"] == "cinderella" and made["protagonist"] == "tom" and "Tom" in made["beats"][0]["goal"]
    r = c.post("/v1/worlds/lighthouse/story/arcs/cinderella/beat", json={"index": 0, "done": True})
    assert r.status_code == 200 and r.json()["beats"][0]["done"].startswith("2026-11-14T18:30")
    other = packs.new_world(lighthouse.parent, "other", "Other")
    rep = packs.import_entities(other, packs.export_entities(lighthouse, [("arc", "the-light")]))
    assert load_world(other).entities["arc"]["the-light"].protagonist is None and rep.dropped
