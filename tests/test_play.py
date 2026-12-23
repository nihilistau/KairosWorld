"""Playing an arc from its start in the chat."""

from kworld.chat import scenes
from kworld.story import play
from kworld.world import clock, presence
from kworld.world.loader import load_world
from tests.test_memory import ALEX, PROFILE, replying


def events(gen):
    return list(gen)


def test_play_jumps_to_the_start_and_moves_through_beats(world):
    out = play.start(world, ALEX, "storm-night")
    b = load_world(world)
    now = clock.world_now(b.world.clock)
    assert now.strftime("%a %H:%M") == "Fri 19:30"                 # 9 pm Thursday -> on to 7:30 pm Friday
    assert out["location"] == "lounge-room"
    for cid in ("shannon", "john", "lucia", "player"):
        assert presence.where(b, world, b.characters[cid], now).location == "lounge-room"
    scene = scenes.current(world)
    assert scene["arc"] == "storm-night" and "lights flicker" in scenes.rows(world, scene)[0]["text"]
    arc = b.entities["arc"]["storm-night"]
    assert arc.status == "running" and not any(x.done for x in arc.beats)

    # six lines, then the engine asks whether the beat happened: yes
    replies = [f"[mood: bright] Line {i}." for i in range(6)] + ["yes"]
    client = replying(*replies)
    got = []
    for _ in range(6):
        got += events(play.step(world, ALEX, PROFILE, client))
    speakers = [e["id"] for e in got if e["event"] == "speaker"]
    assert set(speakers) <= {"shannon", "john", "lucia"} and all(a != b for a, b in zip(speakers, speakers[1:]))
    assert any(e["event"] == "beat" and e["index"] == 0 for e in got)
    arc = load_world(world).entities["arc"]["storm-night"]
    assert arc.beats[0].done and not arc.beats[1].done
    assert scenes.rows(world, scenes.current(world))[-1]["text"] == "A little later."
    assert play.playing(world)["beat"] == 1


def test_a_beat_with_a_place_moves_everyone(world, monkeypatch):
    play.start(world, ALEX, "storm-night")
    monkeypatch.setattr(play, "MAX_LINES", 1)
    client = replying(*["[mood: calm] Mm." for _ in range(3)])
    for _ in range(3):
        events(play.step(world, ALEX, PROFILE, client))
    b = load_world(world)
    now = clock.world_now(b.world.clock)
    assert presence.where(b, world, b.characters["lucia"], now).location == "patio"
    assert scenes.current(world)["location"] == "patio" and play.playing(world)["beat"] == 3


def test_steps_without_a_story_say_so(world):
    [e] = events(play.step(world, ALEX, PROFILE, replying()))
    assert e["event"] == "error"


def test_marking_the_beat_done_moves_the_story_on(world):
    play.start(world, ALEX, "storm-night")
    out = play.mark_done(world, ALEX)
    assert out["ended"] is False
    arc = load_world(world).entities["arc"]["storm-night"]
    assert arc.beats[0].done and not arc.beats[1].done
    assert play.playing(world)["beat"] == 1 and play.playing(world)["lines"] == 0


def test_turns_while_paused_are_steered_at_the_beat_and_count(world):
    play.start(world, ALEX, "storm-night")
    goal = load_world(world).entities["arc"]["storm-night"].beats[0].goal
    assert goal in play.turn_steer(world, ALEX)
    events(play.after_turn(world, ALEX, 2, None))                  # your line and one reply
    assert play.playing(world)["lines"] == 2
    got = events(play.after_turn(world, ALEX, 4, replying("yes")))  # past MIN_LINES: asks, and yes
    assert any(e["event"] == "beat" and e["index"] == 0 for e in got)
    assert play.playing(world)["beat"] == 1


def test_no_steer_without_a_story(world):
    assert play.turn_steer(world, ALEX) == ""
    assert events(play.after_turn(world, ALEX, 3, None)) == []
