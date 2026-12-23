"""Needs, desires, moving on her own, and the world's own scenes."""

import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from kworld.chat import scenes
from kworld.life import autoplay, needs
from kworld.memory import notes
from kworld.world import presence, state
from kworld.world.loader import load_world
from tests.test_memory import replying

SYD = ZoneInfo("Australia/Sydney")
THU_9PM = datetime(2026, 12, 10, 21, 0, tzinfo=SYD)


def set_needs(world, cid, at, **vals):
    row = {**needs.fresh(), **vals, "at": at.isoformat(), "activity": "", "with_people": False}
    state.update_section(world, "needs", **{cid: row})


def test_needs_drift_and_become_desires(world):
    set_needs(world, "shannon", THU_9PM - timedelta(hours=5))
    vals = needs.current(world, "shannon", THU_9PM)
    assert vals["hunger"] == 50.0 and vals["energy"] == 60.0
    sh = load_world(world).characters["shannon"]
    assert "You're a bit hungry." in needs.desires(sh, vals, 21)
    # eating fills hunger instead
    assert needs.current(world, "shannon", THU_9PM, activity="eat")["hunger"] == 100.0


def test_places_say_what_they_afford(world):
    b = load_world(world)
    assert {"cook", "eat"} <= needs.affordances(b.locations["kitchen"])
    assert "swim" in needs.affordances(b.locations["pool"])
    assert "sleep" in needs.affordances(b.locations["master-bedroom"])


def test_hungry_shannon_goes_to_the_kitchen_when_you_are_quiet(world):
    set_needs(world, "shannon", THU_9PM, hunger=10)
    b = load_world(world)
    assert presence.where(b, world, b.characters["shannon"], THU_9PM).location == "master-bedroom"
    scene = scenes.open_scene(world, "master-bedroom", THU_9PM, ["player", "shannon"])
    assert autoplay.move_people(world, b, THU_9PM, quiet=False) == []     # not mid-conversation
    [mv] = [m for m in autoplay.move_people(world, b, THU_9PM, quiet=True) if m["who"] == "shannon"]
    assert mv["to"] == "kitchen" and mv["activity"] in ("eat", "cook") and mv["narrated"]
    assert "heads to the kitchen" in scenes.rows(world, scene)[-1]["text"]
    w = presence.where(load_world(world), world, b.characters["shannon"], THU_9PM)
    assert w.location == "kitchen" and w.why == "placed"
    # while she's at it, she stays
    assert not [m for m in autoplay.move_people(world, load_world(world), THU_9PM + timedelta(minutes=5), True)
                if m["who"] == "shannon"]


def test_people_together_play_out_a_scene_off_screen(world):
    b = load_world(world)
    loc = presence.where(b, world, b.characters["john"], THU_9PM).location
    assert presence.where(b, world, b.characters["lucia"], THU_9PM).location == loc
    lines = ["[mood: calm] Long day.", "[mood: soft] Tell me about it.", "[mood: bright] Pizza?",
             "[mood: bright] Yes. Always.", "[mood: calm] Ordering.", "[mood: calm] Good."]
    out = autoplay.tick(world, replying(*lines), now=THU_9PM, quiet=False, seed=1)
    sc = out["scene"]
    assert sc["location"] == loc and not sc["in_room"] and sc["lines"] >= 4
    [side] = [s for s in scenes.all_scenes(world) if s["id"] == sc["scene"]]
    assert side["kind"] == "offscreen"
    speakers = [r["speaker"] for r in scenes.rows(world, side)]
    assert set(speakers) == {"john", "lucia"} and all(a != b for a, b in zip(speakers, speakers[1:]))
    assert (scenes.current(world) or {}).get("id") != sc["scene"]      # your room is untouched
    assert notes.pending(world) == 1
    # the same pair doesn't go again straight away
    assert "scene" not in autoplay.tick(world, replying(*lines), now=THU_9PM + timedelta(minutes=10), quiet=False)


def test_in_your_room_only_after_you_have_been_quiet(world):
    b = load_world(world)
    for cid in ("john", "lucia"):
        presence.place(world, cid, "master-bedroom", THU_9PM, THU_9PM + timedelta(hours=2), "visiting")
    state.update_section(world, "autoplay", **{"group:john+lucia": THU_9PM.isoformat()})  # their own pair cools down
    b = load_world(world)
    due = autoplay.scenes_due(world, b, THU_9PM + timedelta(hours=1), quiet=False, real_now=0)
    assert all(not in_room for _, _, in_room in due) and not any("shannon" in c for _, c, _ in due)
    due = autoplay.scenes_due(world, b, THU_9PM + timedelta(hours=1), quiet=True, real_now=0)
    assert any(in_room and "shannon" in c for _, c, in_room in due)
