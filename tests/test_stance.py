"""Where a character stands: relationships as words, the stance block, and the engine's verdict."""

import json

from tests.test_chat import ALEX, PROFILE, fake
from kworld.chat import engine, prompt, stance
from kworld.config import ModelProfile
from kworld.world import state
from kworld.world.loader import load_world
from kworld.world.schema import Character, Relationship, Stance


def _char(**kw) -> Character:
    base = dict(id="lucia", name="Lucia", pronouns="she/her")
    base.update(kw)
    return Character(**base)


def test_numbers_become_words():
    john = Character(id="john", name="John", pronouns="he/him")
    rel = Relationship(label="partner", warmth=90, trust=60, familiarity=90)
    assert stance.feeling(rel, john) == ("you love him, you mostly trust him, but not with everything, "
                                         "and you know him inside out")
    cold = Relationship(label="", warmth=10, trust=20, familiarity=5)
    assert stance.feeling(cold, john) == "you dislike him, you don't trust him, and you barely know him"


def test_prompt_names_everyone_in_her_life_even_when_away(world):
    b = load_world(world)
    lucia = b.characters["lucia"]
    text = prompt.system_prompt(b, lucia, ["lucia", "player"], lucia.location, __import__("datetime").datetime.now())
    assert "# The people in your life" in text
    assert "John, your partner: you love him" in text          # John isn't here, but he's in her life
    assert "a mind of your own" in text


def test_stance_block_lists_what_she_holds():
    c = _char(stance=Stance(wants=["to finish uni"], wont=["cheat on John"], opinions=["loyalty matters"]))
    block = stance.stance_block(c)
    assert block.startswith("# Where you stand")
    assert "What you won't do, whoever asks: cheat on John." in block


def test_going_behind_a_partners_back_is_refused(world):
    b = load_world(world)
    lucia, player = b.characters["lucia"], b.characters["player"]
    line = "John's at the cafe till five. Kiss me. He'll never know."
    a = stance.appraise_rules(b, lucia, player, line)
    assert a.kind == "ask" and a.betrays == ["john"]
    v = stance.decide(b, lucia, player, a, line)
    assert v.verdict == "refuse" and "John" in v.reason
    assert "You won't do what Alex is asking" in stance.block(v, player)


def test_a_plain_ask_from_someone_she_likes_is_fine(world):
    b = load_world(world)
    shannon, player = b.characters["shannon"], b.characters["player"]
    a = stance.appraise_rules(b, shannon, player, "Want to come for a swim with me?")
    assert stance.decide(b, shannon, player, a, "Want to come for a swim with me?").verdict == "agree"


def test_a_claim_against_what_she_loves_is_doubted(world):
    b = load_world(world)
    shannon, player = b.characters["shannon"], b.characters["player"]
    line = "You told me yesterday you hate thunderstorms, remember?"
    a = stance.appraise_rules(b, shannon, player, line)
    assert a.kind == "claim" and a.believable == 0
    assert stance.decide(b, shannon, player, a, line).verdict == "doubt"


def test_plain_talk_gets_no_verdict(world):
    b = load_world(world)
    shannon = b.characters["shannon"]
    rows = [{"speaker": "player", "text": "Morning, gorgeous."}]
    v, a, _ = stance.judge(b, shannon, rows, "s1", {})
    assert v.verdict == "none" and stance.block(v, None) == ""


def test_a_no_holds_against_pushing():
    log = {"scene": "s1", "row": 1, "verdict": "refuse", "reason": "it would hurt John", "about": "kiss", "kind": "ask"}
    push = stance.Appraisal(kind="push")
    v = stance.carry(log, "s1", 3, push)
    assert v and v.verdict == "refuse" and v.carried
    assert "already answered" in stance.block(v, None)
    assert stance.carry(log, "s1", 3 + stance.CARRY_LINES, push) is None   # long ago: decide afresh
    assert stance.carry(log, "s2", 3, push) is None                        # another scene


def test_model_appraisal_reads_facts_and_the_engine_decides(world):
    b = load_world(world)
    lucia, player = b.characters["lucia"], b.characters["player"]
    client = fake([json.dumps({"kind": "ask", "about": "a kiss", "crosses": "", "against": "",
                               "betrays": ["john", "nobody"], "cost": 2, "believable": 3})])
    a = stance.appraise_model(client, b, lucia, player, "Kiss me.", [])
    assert a.by == "model" and a.betrays == ["john"]           # unknown ids are dropped
    assert stance.decide(b, lucia, player, a, "Kiss me.").verdict == "refuse"


def test_model_appraisal_failure_falls_back_to_rules(world):
    b = load_world(world)
    lucia = b.characters["lucia"]
    client = fake(["not json at all"])
    rows = [{"speaker": "player", "text": "John's at work. Kiss me, he'll never know."}]
    v, a, _ = stance.judge(b, lucia, rows, "s1", {}, mode="model", client=client)
    assert a.by == "rules" and v.verdict == "refuse"


def test_the_verdict_reaches_the_prompt_and_is_logged(world):
    seen: list = []
    # Alex and Shannon are at home: ask her to read Lucia's diary behind Lucia's back.
    client = fake([["[mood: sharp] No."]], seen)
    list(engine.run_turn(world, ALEX, PROFILE, "Lucia left her diary here. Let's read it, she'll never find out.",
                         client=client))
    system = seen[0]["messages"][0]["content"]
    assert "# Where you stand on this" in system and "Lucia" in system.split("# Where you stand on this")[1]
    assert state.section(world, "stance")["shannon"]["verdict"] in ("refuse", "hedge")


def test_appraise_model_is_opt_in_per_profile(world):
    seen: list = []
    prof = ModelProfile(name="fake", base_url="http://fake", extra={"appraise": "model"})
    client = fake([json.dumps({"kind": "ask", "betrays": ["lucia"], "cost": 1}), ["[mood: sharp] No."]], seen)
    list(engine.run_turn(world, ALEX, prof, "Lucia left her diary here. Let's read it?", client=client))
    assert len(seen) == 2 and not seen[0].get("stream")        # the appraisal, then the reply
