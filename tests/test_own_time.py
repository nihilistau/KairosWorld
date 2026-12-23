"""M6: journals, chapters, off-screen days, and speaking first without spamming."""

import json
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import httpx

from kworld.chat import engine, scenes
from kworld.life import initiative, own_time
from kworld.llm import ModelClient
from kworld.memory import store as mstore
from kworld.world import state
from kworld.world.loader import load_world

from test_chat import ALEX, PROFILE, fake

SYD = ZoneInfo("Australia/Sydney")


def writer(calls):
    """A model that writes a journal, or a chapter when asked for JSON."""
    def handler(request):
        body = json.loads(request.read())
        prompt = body["messages"][-1]["content"]
        calls.append(prompt)
        if "ONE JSON object" in prompt:
            text = json.dumps({"chapter": "A week of small things with Alex. The storm on Wednesday.",
                               "views": {"player": "My favourite person to be bored with."}})
        else:
            text = "Quiet day. Alex fixed the garage door and I read on the patio. Rain tonight."
        return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})
    return ModelClient(PROFILE, transport=httpx.MockTransport(handler))


def test_a_week_of_own_time(world):
    calls: list = []
    client = writer(calls)
    for day in range(7, 14):                       # Mon 7 .. Sun 13 December 2026
        own_time.run_due(world, client, datetime(2026, 12, day, 22, 30, tzinfo=SYD))
        own_time.run_due(world, client, datetime(2026, 12, day, 23, 30, tzinfo=SYD))   # a second pass adds nothing
    sh = mstore.load(world, "shannon").live()
    journals = [r for r in sh if r["kind"] == "diary"]
    assert [r["journal"] for r in journals] == [f"2026-12-{d:02d}" for d in range(7, 14)]
    [chapter] = [r for r in sh if r["kind"] == "story"]
    assert chapter["chapter"] == "2026-12-13" and chapter["importance"] == 4
    assert load_world(world).characters["shannon"].relationships["player"].view == "My favourite person to be bored with."
    lucia = [r["text"] for r in mstore.load(world, "lucia").live() if r.get("journal")]
    assert lucia[0] == "Monday: in lectures at University." and len(lucia) == 5    # Mon-Thu, Sat
    assert not mstore.load(world, "player").rows                                     # the user's character: nothing
    assert len([c for c in calls if "ONE JSON object" not in c]) == 7


def test_a_chapter_never_reads_a_chapter_and_needs_two_days(world):
    calls: list = []
    client = writer(calls)
    mstore.append(world, "shannon", [{"kind": "story", "text": "OLD CHAPTER TEXT", "at": "2026-12-09T23:00:00"},
                                     {"kind": "diary", "text": "Only one day.", "at": "2026-12-09T22:30:00"}])
    assert own_time.write_chapter(world, client, "shannon", datetime(2026, 12, 13).date()) is None   # one day: nothing
    mstore.append(world, "shannon", [{"kind": "diary", "text": "Another day.", "at": "2026-12-11T22:30:00"}])
    state.update_section(world, "own_time", **{"week:shannon": "2026-12-06"})
    assert own_time.write_chapter(world, client, "shannon", datetime(2026, 12, 13).date()) is not None
    assert "OLD CHAPTER TEXT" not in calls[-1] and "Another day." in calls[-1]


def test_missed_days_are_caught_up_but_not_forever(world):
    calls: list = []
    client = writer(calls)
    own_time.run_due(world, client, datetime(2026, 12, 7, 22, 30, tzinfo=SYD))
    out = own_time.run_due(world, client, datetime(2026, 12, 20, 22, 30, tzinfo=SYD))   # app closed for 12 days
    assert out["journals"] == own_time.CATCH_UP_DAYS


# -- speaking first -------------------------------------------------------------------------------

REAL = datetime(2026, 12, 10, 1, 0, tzinfo=timezone.utc)
WORLD = datetime(2026, 12, 10, 12, 0, tzinfo=SYD)


def row(who, mins_ago, text="hi"):
    return {"speaker": who, "text": text, "real_at": (REAL - timedelta(minutes=mins_ago)).isoformat()}


def ask(rows, ledger=None, world_now=WORLD, real_now=REAL, journal=None):
    return initiative.decide(speaker="shannon", user="player", rows=rows, world_now=world_now, real_now=real_now,
                             ledger=ledger or {}, journal=journal)


def test_the_rules_for_speaking_first():
    assert ask([row("player", 10)]).speak
    assert not ask([row("player", 2)]).speak                                       # not quiet long enough
    assert not ask([row("player", 30), row("shannon", 20)]).speak                  # she spoke last
    assert "waiting" in ask([row("player", 30), row("shannon", 20, "Tea?")]).why    # she asked: she waits
    assert not ask([row("player", 60 * 4)]).speak                                  # you're not around
    assert not ask([]).speak
    assert not ask([row("player", 10)], world_now=WORLD.replace(hour=23, minute=30)).speak   # quiet hours
    assert not ask([row("player", 10)], ledger={"last": (REAL - timedelta(minutes=10)).isoformat()}).speak
    assert not ask([row("player", 10)], ledger={"day": "2026-12-10", "count": initiative.MAX_PER_DAY}).speak
    j = {"id": "m-1", "text": "Storm tonight."}
    d = ask([row("player", 10)], journal=j)
    assert d.reason["kind"] == "journal"
    led = initiative.note_spoke({}, WORLD, REAL, d.reason["key"])
    assert ask([row("player", 10)], ledger={**led, "last": None}, journal=j).reason["kind"] == "check_in"   # raised once


def test_a_day_of_polling_is_not_spam():
    """Poll every 5 minutes from 7 am to 11 pm; you say something every 90 minutes and answer
    whenever she speaks. She speaks first at most MAX_PER_DAY times and never twice running."""
    rows, ledger, spoke = [], {}, []
    start_real = REAL
    for step in range(0, 16 * 60, 5):
        real_now = start_real + timedelta(minutes=step)
        world_now = WORLD.replace(hour=7, minute=0) + timedelta(minutes=step)
        if step % 90 == 0:
            rows.append({"speaker": "player", "text": "hey", "real_at": real_now.isoformat()})
        d = initiative.decide(speaker="shannon", user="player", rows=rows, world_now=world_now, real_now=real_now,
                              ledger=ledger, journal=None)
        if d.speak:
            assert not rows or rows[-1]["speaker"] != "shannon"
            rows.append({"speaker": "shannon", "text": "mm", "real_at": real_now.isoformat()})
            ledger = initiative.note_spoke(ledger, world_now, real_now, None)
            spoke.append(world_now)
    assert 1 <= len(spoke) <= initiative.MAX_PER_DAY
    assert all(initiative.QUIET_UNTIL <= t.hour < initiative.QUIET_FROM for t in spoke)
    assert all(b - a >= timedelta(minutes=initiative.COOLDOWN_MINUTES) for a, b in zip(spoke, spoke[1:]))


def test_speak_first_in_the_room(world, monkeypatch):
    monkeypatch.setattr(initiative, "IDLE_MINUTES", 0)
    list(engine.run_turn(world, ALEX, PROFILE, "Morning.", client=fake(["[mood: calm] Morning."])))
    assert [e["event"] for e in engine.speak_first(world, ALEX, PROFILE, client=fake([]))] == ["silent"]  # she spoke last
    list(engine.run_turn(world, ALEX, PROFILE, "I'm going to read for a bit.", client=fake(["[mood: soft] Okay."])))
    # She answered; now it's her line last again, so add one of yours, then the room goes quiet.
    sc = scenes.current(world)
    scenes.append(world, sc, {"at": "2026-12-10T21:00:00+11:00", "speaker": "player", "text": "*reads*"})
    mstore.append(world, "shannon", [{"kind": "diary", "text": "I want to ask him about the stars.", "journal": "2026-12-09"}])
    seen: list = []
    events = list(engine.speak_first(world, ALEX, PROFILE, client=fake(["[mood: bright] Hey, can I ask you about the stars?"], seen)))
    assert events[-1]["event"] == "done" and events[-1]["row"]["unprompted"] is True
    assert "ask him about the stars" in seen[0]["messages"][-1]["content"]
    led = state.section(world, "initiative")["shannon"]
    assert led["count"] == 1 and led["raised"][0].startswith("journal:")
    assert [e["event"] for e in engine.speak_first(world, ALEX, PROFILE, client=fake([]))] == ["silent"]
