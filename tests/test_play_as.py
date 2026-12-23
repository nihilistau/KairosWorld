"""Switching which character you play keeps the story going."""

import json

from kworld.chat import engine, scenes
from kworld.config import UserProfile
from kworld.memory import notes
from kworld.memory import store as m
from kworld.world.loader import load_world
from tests.test_memory import ALEX, PROFILE, replying


def test_switching_hands_the_old_character_to_the_model_with_their_memories(world):
    list(engine.run_turn(world, ALEX, PROFILE, "I hid your birthday present in the garage.",
                         client=replying("[mood: smirk] Did you now.")))
    noted = {"points": {"player": [{"text": "I hid Shannon's birthday present in the garage.", "importance": 3}],
                        "shannon": [{"text": "Alex hid my present in the garage.", "importance": 3}]}, "facts": []}
    notes.run_once(world, replying(json.dumps(noted)))
    out = engine.play_as(world, ALEX, "shannon")
    assert out == {"character": "shannon", "previous": "player"}
    b = load_world(world)
    assert b.characters["shannon"].controlled_by == "player" and not b.characters["player"].controlled_by
    me = UserProfile(name="player", display_name="Alex", world="shannon", character="shannon")
    scene = scenes.current(world)
    seen = []
    list(engine.run_turn(world, me, PROFILE, "So... what did you get me?", client=replying("[mood: calm] Wait and see.", seen=seen)))
    assert scenes.current(world)["id"] == scene["id"]            # same scene, carried on
    rows = scenes.rows(world, scene)
    assert rows[-1]["speaker"] == "player" and rows[-2]["speaker"] == "shannon"
    sys = seen[0]["messages"][0]["content"]
    assert "garage" in sys                                         # Alex remembers what you did as him
    assert any(x["role"] == "assistant" and "birthday present" in x["content"] for x in seen[0]["messages"])
    # and back again
    engine.play_as(world, me, "player")
    b = load_world(world)
    assert b.characters["player"].controlled_by == "player" and b.characters["player"].role == "user"
    assert not b.characters["shannon"].controlled_by and b.characters["shannon"].role == "companion"
