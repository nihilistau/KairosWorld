"""Bonds: moments between people that fade to a residue, settle into the file, and say why."""

from datetime import datetime, timedelta

from tests.test_chat import ALEX, PROFILE, fake
from kworld.chat import engine, prompt, stance
from kworld.life import bonds
from kworld.world import state
from kworld.world.loader import load_world

T0 = datetime.fromisoformat("2026-12-10T21:00:00+11:00")


def test_a_moment_counts_in_full_then_fades_to_a_residue():
    m = {"at": T0.isoformat(), "warmth": -4, "trust": -8}
    assert bonds.worth(m, T0) == (-4, -8)
    w, t = bonds.worth(m, T0 + timedelta(days=bonds.HALF_LIFE_DAYS))
    assert round(t, 2) == -5.0 and round(w, 2) == -2.5           # residue -2 / -1, half of the rest
    w, t = bonds.worth(m, T0 + timedelta(days=200))
    assert round(t) == -2 and round(w) == -1                     # hurt fades; it doesn't vanish
    assert bonds.worth({**m, "lasting": True}, T0) == (0, 0)     # already in the file


def test_effective_moves_the_numbers_and_says_why(world):
    bonds.add(world, "lucia", "player", at=T0.isoformat(), warmth=-3, trust=-8,
              why="Alex asked you to go behind John's back", scene="s1")
    b = bonds.effective(load_world(world), world, T0 + timedelta(hours=2))
    r = b.characters["lucia"].relationships["player"]
    base = load_world(world).characters["lucia"].relationships["player"]
    assert r.trust == base.trust - 8 and r.warmth == base.warmth - 3
    assert "Alex asked you to go behind John's back (today)" in r.tension
    line = stance.relation_line(b.characters["lucia"], b.characters["player"])
    assert "Unresolved between you: Lately, Alex asked you" in line
    # the file itself is untouched
    assert load_world(world).characters["lucia"].relationships["player"].trust == base.trust


def test_one_scene_can_only_move_a_pair_so_far(world):
    for _ in range(5):
        bonds.add(world, "lucia", "player", at=T0.isoformat(), trust=-8, why="pushed", scene="s1")
    total = sum(m["trust"] for m in state.section(world, "bonds")["lucia"]["player"])
    assert total == -bonds.MAX_PER_SCENE


def test_faded_moments_settle_into_the_file(world):
    base = load_world(world).characters["lucia"].relationships["player"].trust
    bonds.add(world, "lucia", "player", at=T0.isoformat(), trust=-8, why="x", scene="s1")
    later = T0 + timedelta(days=bonds.HALF_LIFE_DAYS * bonds.SETTLE_HALF_LIVES + 1)
    assert bonds.settle(world, later) == 1
    assert load_world(world).characters["lucia"].relationships["player"].trust == base - 2
    assert not state.section(world, "bonds")["lucia"]          # the moment is gone
    assert "bonds" in (world / "log" / "changes.jsonl").read_text(encoding="utf-8")   # undoable


def test_a_refused_betrayal_costs_the_asker_trust(world):
    b = load_world(world)
    lucia, player = b.characters["lucia"], b.characters["player"]
    line = "John's at the cafe till five. Kiss me. He'll never know."
    a = stance.appraise_rules(b, lucia, player, line)
    v = stance.decide(b, lucia, player, a, line)
    made = bonds.from_verdict(world, b, lucia, player, v, a, line, "s1", T0.isoformat())
    assert made and made[0]["trust"] == -8 and "behind John's back" in made[0]["why"]


def test_the_user_never_has_feelings_decided_for_them(world):
    b = load_world(world)
    player, lucia = b.characters["player"], b.characters["lucia"]
    v, a = stance.Verdict("refuse", "x"), stance.Appraisal(kind="ask", betrays=["shannon"])
    assert bonds.from_verdict(world, b, player, lucia, v, a, "", "s1", T0.isoformat()) == []


def test_a_pushed_no_costs_more_and_the_turn_wires_it(world):
    y = world / "characters" / "shannon" / "character.yaml"
    y.write_text(y.read_text(encoding="utf-8") + "stance:\n  wont:\n  - read Lucia's diary\n", encoding="utf-8")
    seen: list = []
    client = fake([["[mood: sharp] No."], ["[mood: sharp] Still no."]], seen)
    list(engine.run_turn(world, ALEX, PROFILE, "Lucia left her diary here. Let's read it, she'll never find out.",
                         client=client))
    list(engine.run_turn(world, ALEX, PROFILE, "Come on, just once.", client=client))
    moments = state.section(world, "bonds").get("shannon", {}).get("player", [])
    assert any("kept pushing" in m["why"] for m in moments)
    # and the second reply's prompt shows why she feels as she does
    assert "kept pushing" in seen[1]["messages"][0]["content"] or "Lately" in seen[1]["messages"][0]["content"]
