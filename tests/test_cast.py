"""M4: several people in a scene, the director, the cast check, and gossip."""

import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from kworld.chat import director, engine, scenes
from kworld.memory import extract, gossip, notes, recall
from kworld.memory import store as mstore
from kworld.world import presence
from kworld.world.loader import load_world

from test_chat import ALEX, PROFILE, fake

SYD = ZoneInfo("Australia/Sydney")


def chars(world):
    return load_world(world).characters


def test_director_rules(world):
    c = chars(world)
    sh, jo, lu = c["shannon"], c["john"], c["lucia"]
    room = [sh, jo, lu]
    pick = lambda text, rows=(): [x.id for x in director.pick(room, text, list(rows), "shannon", "player")]
    assert pick("Luce, John, come look at this") == ["lucia", "john"]      # named, in order, nicknames too
    assert pick("Morning everyone") == ["shannon", "john", "lucia"]       # the room: main companion first
    assert pick("Anyway.", [{"speaker": "john"}]) == ["john"]              # who you were talking to
    assert pick("Anyway.") == ["shannon"]                                   # else the main companion
    assert pick("", [{"speaker": "shannon"}, {"speaker": "john"}]) == ["lucia"]  # nothing said: the quiet one
    assert director.follow_up("Lucia, did you hear about that? Anyway.", room, ["shannon"]).id == "lucia"
    assert director.follow_up("Lucia was there.", room, ["shannon"]) is None


def test_cast_check_cuts_other_peoples_lines(world):
    b = load_world(world)
    cut = engine._cast_cut(b, b.characters["shannon"], "Sure, go on.\nJohn: Hey, wait up!\nLucia: Ha.")
    assert cut == "Sure, go on."
    assert engine._cast_cut(b, b.characters["shannon"], "I told John about it.") == "I told John about it."


def visit_john_and_lucia(world, bring=("shannon",)):
    engine.go(world, ALEX, "john-lucia-lounge", list(bring))
    s = engine.situation(world, ALEX)
    assert set(s.present) == {"player", "john", "lucia", *bring}


def test_talking_to_the_room_gets_everyone_in_turn(world):
    visit_john_and_lucia(world)
    seen: list = []
    client = fake(["[mood: bright] Hi you two!", "[mood: calm] Hey.", "[mood: bright] Hiya."], seen)
    events = list(engine.run_turn(world, ALEX, PROFILE, "Hey guys", client=client))
    assert [e["id"] for e in events if e["event"] == "speaker"] == ["shannon", "john", "lucia"]
    rows = scenes.rows(world, scenes.current(world))
    assert [r["speaker"] for r in rows if r["speaker"] != scenes.NARRATOR] == ["player", "shannon", "john", "lucia"]
    # John's prompt saw Shannon's line, named, because several people are talking.
    assert any("Shannon: Hi you two!" in m["content"] for m in seen[1]["messages"] if m["role"] == "user")


def test_a_question_by_name_gets_an_answer(world):
    visit_john_and_lucia(world, bring=())
    client = fake(["[mood: bright] Good! John, did you finish the essay?", "[mood: down] Don't ask."])
    events = list(engine.run_turn(world, ALEX, PROFILE, "Lucia, how was class?", client=client))
    assert [e["id"] for e in events if e["event"] == "speaker"] == ["lucia", "john"]


def test_news_told_to_lucia_reaches_shannon_with_attribution(world):
    # 1. Alex tells Lucia (and John) his news at their place. Shannon is at home.
    visit_john_and_lucia(world, bring=())
    client = fake(["[mood: wide] No way! Congratulations!"] * 2)
    list(engine.run_turn(world, ALEX, PROFILE, "Guess what, I got the job at the observatory.", client=client))
    list(engine.run_turn(world, ALEX, PROFILE, "I start in January.", client=client))
    # The per-turn notes take the main points of each exchange.
    noted = {"points": {"lucia": [{"text": "Alex told me he got the job at the observatory, starting in January.",
                                   "about": ["player"], "importance": 3}], "john": []}, "facts": []}
    assert notes.pending(world) == 1          # two turns not yet read: one exchange
    notes.run_once(world, fake([json.dumps(noted)]))
    assert notes.pending(world) == 0
    lucia_knows = [m for m in mstore.load(world, "lucia").live() if "observatory" in m["text"] and m["kind"] == "event"]
    assert lucia_knows and not any("observatory" in m["text"] for m in mstore.load(world, "shannon").live())

    # 2. Saturday late morning Shannon and Lucia are both at the mall. The pair is due.
    b = load_world(world)
    sat = datetime(2026, 12, 12, 11, 0, tzinfo=SYD)
    where = presence.everyone(b, world, sat)
    assert where["shannon"].location == where["lucia"].location == "shopping-mall"
    assert ("lucia", "shannon") in gossip.pairs(b, world, sat)

    # 3. They talk. Lucia passes it on; Shannon remembers who told her.
    seen: list = []
    told = gossip.share(world, fake([json.dumps({"told": [{"n": 1, "text": "Lucia told me Alex got the observatory job!"}]})], seen),
                        "lucia", "shannon", sat, b)
    assert "Alex told me he got the job at the observatory" in seen[0]["messages"][1]["content"]
    [m] = told
    assert m["how"] == "told" and m["by"] == "lucia" and m["origin"] == lucia_knows[0]["id"]
    assert m["importance"] <= 3 and set(m["about"]) == {"player", "lucia"}
    shannon = mstore.load(world, "shannon").live()
    assert any(r["id"] == m["id"] for r in shannon)

    # 4. It's in her mind when it comes up, and nobody tells her twice.
    picked = recall.select(shannon, ["shannon", "player"], "So, the observatory job", 4000, "shannon")
    assert "Lucia told me Alex got the observatory job!" in recall.render(picked)
    assert ("lucia", "shannon") not in gossip.pairs(b, world, sat)
    assert gossip.candidates(b, world, b.characters["lucia"], b.characters["shannon"]) == []


def test_what_does_not_spread(world):
    b = load_world(world)
    lucia, shannon = b.characters["lucia"], b.characters["shannon"]
    mstore.append(world, "lucia", [
        {"kind": "fact", "text": "I'm thinking of leaving uni.", "about": ["lucia"], "private": True, "how": "saw"},
        {"kind": "event", "text": "Alex is planning a surprise party for Shannon.", "about": ["player", "shannon"], "how": "told", "by": "player"},
        {"kind": "feeling", "text": "I was a bit jealous today.", "about": [], "how": "saw"},
        {"kind": "fact", "text": "Shannon said she hates olives.", "about": ["shannon"], "how": "told", "by": "shannon"},
        {"kind": "fact", "text": "John's sister is visiting next week.", "about": ["john"], "how": "saw"},
    ])
    texts = [r["text"] for r in gossip.candidates(b, world, lucia, shannon)]
    assert texts == ["John's sister is visiting next week."]
    with pytest.raises(gossip.GossipError):
        gossip.share(world, fake([]), "lucia", "player")   # Alex is played by a person


def test_gossip_without_a_trusting_relationship_does_not_happen(world):
    b = load_world(world)
    data = b.characters["lucia"].model_dump(mode="json")
    data["relationships"]["shannon"]["trust"] = 20
    from kworld.world import store
    store.save_entity(world, "character", data)
    b = load_world(world)
    sat = datetime(2026, 12, 12, 11, 0, tzinfo=SYD)
    assert ("lucia", "shannon") not in gossip.pairs(b, world, sat)
    assert ("shannon", "lucia") in gossip.pairs(b, world, sat)
