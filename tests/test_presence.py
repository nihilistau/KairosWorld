from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from tests.conftest import FIXTURES, PROFILES
from kworld.chat import engine, prompt, scenes
from kworld.config import ROOT, Settings, UserProfile
from kworld.server import create_app
from kworld.world import clock, presence
from kworld.world.loader import load_world
from kworld.world.schema import ScheduleBlock

ALEX = UserProfile(name="player", display_name="Alex", world="shannon", character="player")
SYD = ZoneInfo("Australia/Sydney")


def at(day: int, hh: int, mm: int = 0) -> datetime:
    """December 2026: the 7th is a Monday."""
    return datetime(2026, 12, day, hh, mm, tzinfo=SYD)


def test_schedule_blocks_and_overnight():
    b = ScheduleBlock(days=["mon"], start="09:00", end="15:00", at="university")
    assert presence.block_covers(b, at(7, 9)) and presence.block_covers(b, at(7, 14, 59))
    assert not presence.block_covers(b, at(7, 15)) and not presence.block_covers(b, at(8, 10))
    night = ScheduleBlock(days=["fri"], start="22:00", end="02:00", at="home")
    assert presence.block_covers(night, at(11, 23))       # Friday night
    assert presence.block_covers(night, at(12, 1))        # still Friday's block, on Saturday
    assert not presence.block_covers(night, at(13, 1))    # Sunday 1 am: Saturday has no block


def test_whereabouts_follow_the_schedule(world):
    b = load_world(world)
    w = presence.everyone(b, world, at(7, 10))            # Monday morning
    assert w["lucia"].location == "university" and w["lucia"].doing == "in lectures"
    assert w["shannon"].location == "master-bedroom" and w["shannon"].why == "default"
    assert presence.everyone(b, world, at(10, 7, 10))["shannon"].location == "kitchen"
    sat = presence.everyone(b, world, at(12, 11))
    assert sat["shannon"].location == sat["lucia"].location == "shopping-mall"


def test_routes_use_travel_minutes():
    b = load_world(FIXTURES / "worlds" / "shannon")
    minutes, path = presence.route(b, "master-bedroom", "kitchen")
    assert path == ["master-bedroom", "hallway", "kitchen"] and minutes == 2
    minutes, path = presence.route(b, "master-bedroom", "food-court")
    assert path[-2:] == ["shopping-mall", "food-court"] and minutes == 1 + 1 + 15 + 1
    assert presence.site(b, "kitchen") == "home" and presence.site(b, "food-court") == "shopping-mall"


def test_going_somewhere_with_shannon(world):
    out = engine.go(world, ALEX, "kitchen", ["shannon"])
    assert out["moved"] == ["player", "shannon"] and out["minutes"] == 2
    s = engine.situation(world, ALEX)
    assert s.location == "kitchen" and set(s.present) == {"player", "shannon"}
    assert out["said"]["speaker"] == scenes.NARRATOR and "Alex and Shannon come into the kitchen" in out["said"]["text"]
    assert scenes.current(world)["location"] == "kitchen"
    # Shannon stays a while, then her own day takes over again.
    b = load_world(world)
    later = clock.world_now(b.world.clock) + timedelta(hours=presence.STAY_HOURS, minutes=1)
    assert presence.where(b, world, b.characters["shannon"], later).location == "master-bedroom"
    assert presence.where(b, world, b.characters["player"], later).location == "kitchen"  # you stay put


def test_a_long_trip_moves_the_clock_and_finds_people(world):
    b = load_world(world)
    before = clock.world_now(b.world.clock)
    out = engine.go(world, ALEX, "john-lucia-lounge")
    assert out["minutes"] >= presence.SKIP_FROM_MINUTES
    after = clock.world_now(load_world(world).world.clock)
    assert after - before == timedelta(minutes=out["minutes"])
    assert "minutes later" in out["said"]["text"] and "John" in out["said"]["text"]


def test_cannot_bring_someone_who_is_not_here(world):
    with pytest.raises(engine.TurnError):
        engine.go(world, ALEX, "kitchen", ["lucia"])
    with pytest.raises(engine.TurnError):
        engine.go(world, ALEX, "narnia")


def test_calling_someone_only_works_in_the_same_building(world):
    engine.go(world, ALEX, "kitchen")
    assert engine.situation(world, ALEX).present == ["player"]
    out = engine.call(world, ALEX, "shannon")
    assert out["to"] == "kitchen" and "shannon" in engine.situation(world, ALEX).present
    with pytest.raises(engine.TurnError):
        engine.call(world, ALEX, "lucia")


def test_prompt_knows_what_people_are_doing(world):
    b = load_world(world)
    now = at(7, 10)
    where = presence.everyone(b, world, now)
    text = prompt.system_prompt(b, b.characters["shannon"], ["shannon", "player"], "master-bedroom", now, where=where)
    assert "# Where the others probably are" in text and "Lucia: University, in lectures." in text
    rows = [{"speaker": scenes.NARRATOR, "text": "Lucia arrives."}, {"speaker": "player", "text": "Hi"}]
    msgs = prompt.history_messages(b, b.characters["shannon"], rows, 5000)
    assert msgs == [{"role": "user", "content": "(Lucia arrives.)\n\nHi"}]


def test_map_move_call_and_skip_over_http(world):
    s = Settings(worlds_dir=world.parent, profiles_dir=PROFILES, default_user="player", memory_worker=False)
    c = TestClient(create_app(s))
    m = c.get("/v1/worlds/shannon/map").json()
    assert m["here"] == "master-bedroom" and m["with_you"] == ["shannon"]
    places = {p["id"]: p for p in m["places"]}
    assert places["kitchen"]["minutes"] == 2 and places["home"]["map"] == {"x": 22, "y": 52}
    assert {p["id"] for p in places["john-lucia-lounge"]["people"]} == {"john", "lucia"}
    r = c.post("/v1/worlds/shannon/move", json={"to": "lounge-room", "bring": ["shannon"]})
    assert r.status_code == 200 and r.json()["to"] == "lounge-room"
    room = c.get("/v1/worlds/shannon/room").json()
    assert room["location"]["id"] == "lounge-room" and room["rows"][-1]["speaker"] == "_world"
    assert {a["id"] for a in room["away"]} == {"john", "lucia"}
    assert [(e["id"], e["out"]) for e in room["location"]["exits"]] == [("hallway", False), ("kitchen", False), ("patio", False)]
    assert c.post("/v1/worlds/shannon/move", json={"to": "kitchen", "bring": ["lucia"]}).status_code == 409
    r = c.post("/v1/worlds/shannon/clock", json={"do": "skip_to", "time": "08:00"}).json()
    assert r["now"].startswith("2026-12-11T08:00")


def test_exits_go_both_ways_nearest_first(world):
    b = load_world(world)
    ways = {e["id"]: e for e in presence.exits(b, "hallway")}
    assert ways["home"]["out"] and not ways["kitchen"]["out"]
    home = presence.exits(b, "home")
    assert home[0] == {"id": "hallway", "name": "Hallway", "minutes": 1, "out": False}
    assert [e["minutes"] for e in home] == sorted(e["minutes"] for e in home)
    assert presence.exits(b, "nowhere") == []
