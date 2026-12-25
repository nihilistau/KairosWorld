"""Changing the world by asking ("make it night, and it's raining"): world/wish.py and world/look.py."""

import json
import re
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.conftest import PROFILES
from kworld.chat import engine, prompt, scenes
from kworld.config import Settings, UserProfile
from kworld.server import create_app
from kworld.world import look, moves, store, things, wardrobe, wish
from kworld.world.loader import load_world
from kworld.world.schema import Character

ALEX = UserProfile(name="player", display_name="Alex", world="shannon", character="player")
WHO = wish.Company(Character(id="player", name="Alex"), [
    Character(id="shannon", name="Shannon", pronouns="she/her"), Character(id="john", name="John", pronouns="he/him")])
AROUND = {
    "things": [{"id": "lamp-1", "use": "lamp", "name": "Turn on the lamp", "off": "Turn off the lamp", "on": False},
               {"id": "tv", "use": "tv", "name": "Turn on the television", "off": "Turn it off", "on": True},
               {"id": "cur", "use": "open", "name": "Draw the curtain", "off": "Open the curtain", "on": False}],
    "dyes": ["walls", "sofa", "curtains"], "floor": {"x": 1, "z": 2, "yaw": 0}, "top": {"x": 0, "y": 0.7, "z": 1, "yaw": 0}}


def read(text, dyes=("walls", "sofa", "curtains", "table")):
    ops, unread = wish.read(text, WHO, wish.Around.of({**AROUND, "dyes": list(dyes)}))
    return ops, unread


def short(text):
    ops, unread = read(text)
    assert unread == [], unread
    return [tuple(str(o.get(k)) for k in ("do", "to", "who", "part", "object", "what", "name", "pattern", "level", "on") if o.get(k) not in (None, "")) for o in ops]


@pytest.mark.parametrize("text,want", [
    ("make it night, and it's raining", [("time", "21:30", "night"), ("weather", "rain")]),
    ("a stormy evening please", [("time", "20:00", "evening"), ("weather", "storm")]),
    ("stop the rain", [("weather", "clear")]),
    ("let it snow", [("weather", "snow")]),
    ("make it 7:30 in the evening", [("time", "19:30")]),
    ("make it 6am", [("time", "06:00")]),
    ("put Shannon in a red top", [("wear", "shannon", "top", "red", "plain")]),
    ("give him blue jeans and black shoes", [("wear", "john", "bottoms", "blue", "plain"), ("wear", "john", "shoes", "black", "plain")]),
    ("make my hair blonde", [("wear", "player", "hair", "blonde", "plain")]),
    ("paint the walls dark green", [("dye", "walls", "dark green", "plain")]),
    ("make the couch red", [("dye", "sofa", "red", "plain")]),
    ("add a christmas tree", [("add", "christmas-tree")]),
    ("put a vase of red flowers on the table", [("add", "flowers", "red")]),
    ("add a snowman and two presents", [("add", "snowman"), ("add", "present")]),
    ("take away the snowman", [("remove", "snowman")]),
    ("dim the lights", [("lights", "0.35")]),
    ("make the lights purple", [("lights", "purple")]),
    ("undo that", [("undo",)]),
])
def test_reads_plain_words(text, want):
    assert short(text) == want


def test_reads_two_people_at_once():
    ops, unread = read("put Shannon and John in black and white stripes")
    assert not unread and {(o["who"], o["part"], o["pattern"]) for o in ops} == {
        (w, p, "stripes") for w in ("shannon", "john") for p in ("top", "bottoms", "shoes")}


def test_what_it_cannot_place_is_left_over():
    assert read("make it night and do a backflip")[1] == ["do a backflip"]
    assert "Christmas tree" in wish.unclear(["summon a dragon"])


def test_only_the_worlds_own_words_are_taken_from_talk():
    assert wish.is_wish("make it night, and it's raining") and wish.is_wish("Make it snow!")
    for talk in ("make it quick", "Make it up to me tonight", "it's raining", "make it a red dress", "good night"):
        assert not wish.is_wish(talk), talk


def test_night_and_rain(world):
    out = engine.ask(world, ALEX, "make it the morning, and it's raining", AROUND)
    s = engine.situation(world, ALEX)
    assert out["changed"] and s.now.strftime("%H:%M") == "08:30" and s.now.day == 11      # it was 9 pm: on, never back
    assert look.read(world).weather == "rain"
    assert "raining" not in out["said"] and "starts to rain" in out["said"]
    assert out["row"]["speaker"] == scenes.NARRATOR and set(s.present) == {"player", "shannon"}    # she stays with you
    again = engine.ask(world, ALEX, "make it rain", AROUND)
    assert not again["changed"] and again["row"] is None and "already raining" in again["said"]


def test_people_know_what_changed(world):
    engine.ask(world, ALEX, "make it snow, paint the walls green, put a cake on the table and give Shannon a blue top", AROUND)
    s = engine.situation(world, ALEX)
    said = prompt.system_prompt(s.bundle, s.bundle.characters["shannon"], s.present, s.location, s.now, "neutral")
    for bit in ("It is snowing outside", "walls are green", "a cake", "Shannon has a blue top"):
        assert bit in said, bit


def test_things_stand_where_you_look(world):
    engine.ask(world, ALEX, "add two chairs", AROUND)
    engine.ask(world, ALEX, "put a small cake on the table", AROUND)
    items = {k: i.look for k, i in load_world(world).entities["item"].items() if i.look}
    assert {i.model for i in items.values()} == {"chair", "cake"} and len(items) == 3
    assert items["cake"].y == 0.7 and items["cake"].size == 0.65
    assert sorted(i.x for i in items.values() if i.model == "chair") == [0.55, 1.45]
    assert engine.ask(world, ALEX, "remove the chairs", AROUND)["changed"]
    assert len([i for i in load_world(world).entities["item"].values() if i.look]) == 1
    assert "part of the place" in engine.ask(world, ALEX, "remove the sofa", AROUND)["said"]


def test_a_place_only_holds_so_much(world):
    for _ in range(9):
        out = engine.ask(world, ALEX, "add five balls", AROUND)
    assert "no more room" in out["said"]
    assert len([i for i in load_world(world).entities["item"].values() if i.look]) == wish.MAX_THINGS


def test_undo_takes_back_one_request_at_a_time(world):
    engine.ask(world, ALEX, "paint the walls red", AROUND)
    engine.ask(world, ALEX, "make it rain, paint the walls blue and add a ball", AROUND)
    assert engine.ask(world, ALEX, "undo", AROUND)["changed"]
    now = look.read(world)
    assert now.weather is None and next(iter(now.places.values())).dyes["walls"].name == "red"
    assert not [i for i in load_world(world).entities["item"].values() if i.look]
    engine.ask(world, ALEX, "undo", AROUND)
    assert look.read(world) == look.Look() and not (world / look.FILE).exists()
    assert "nothing to take back" in engine.ask(world, ALEX, "undo", AROUND)["said"]


def test_put_everything_back(world):
    engine.ask(world, ALEX, "make it snow, add a snowman, make the walls pink, Shannon in a green top", AROUND)
    engine.ask(world, ALEX, "put everything back", AROUND)
    assert look.read(world) == look.Look() and not [i for i in load_world(world).entities["item"].values() if i.look]


def test_switches_are_for_the_app(world):
    assert engine.ask(world, ALEX, "turn on the lights", AROUND)["switch"] == [{"id": "lamp-1", "on": True}]
    assert engine.ask(world, ALEX, "turn off the tv and close the curtains", AROUND)["switch"] == [{"id": "tv", "on": False}, {"id": "cur", "on": True}]
    assert "no shower here" in engine.ask(world, ALEX, "turn on the shower", AROUND)["said"]


def test_clothes_nobody_has(world):
    out = engine.ask(world, ALEX, "put Shannon in a skirt", AROUND)
    assert not out["changed"] and "nobody has a skirt in 3D" in out["said"][:1].lower() + out["said"][1:]
    assert "fewer clothes" in engine.ask(world, ALEX, "undress Shannon", AROUND)["said"]
    # Without their files, outfits are not on offer either.
    assert "nobody has made a sundress for Shannon" in engine.ask(world, ALEX, "put Shannon in a sundress", AROUND)["said"].replace("Nobody", "nobody")


@pytest.fixture
def dressed(world):
    """The world with (empty) model files for what Shannon and Alex can change into."""
    (world / "scene3d/people").mkdir(parents=True, exist_ok=True)
    (world / "scene3d/scene.yaml").write_text("people:\n  shannon: people/shannon.glb\n  player: people/figure.glb\n", encoding="utf-8")
    for f in ("shannon/sundress", "shannon/black-dress", "shannon/pyjamas", "figure/robe"):
        fp = world / "scene3d/wardrobe" / f"{f}.glb"
        fp.parent.mkdir(parents=True, exist_ok=True); fp.write_bytes(b"glTF")
    return world


def test_changing_clothes(dressed):
    def ask(text):
        return engine.ask(dressed, ALEX, text, AROUND)["said"]
    assert ask("make Shannon's hair red and put her in a red satin dress") == "Shannon's hair turns red and Shannon changes into a red satin sundress."
    on = look.read(dressed)
    assert on.outfits["shannon"] == look.Worn(outfit="sundress", fabric="satin") and set(on.clothes["shannon"]) == {"dress", "hair"}
    assert ask("make her dress navy") == "Shannon's sundress is now a navy satin sundress."
    assert "no top to colour" in ask("give her a green top") and "changes into pyjamas" in ask("put Shannon in pyjamas")
    assert set(look.read(dressed).clothes["shannon"]) == {"hair"}                                 # colours belong to what they were on
    assert "pyjama top turns blue" in ask("put her in blue") and "isn't wearing a dress" in ask("make her dress red")
    s = engine.situation(dressed, ALEX)
    assert "Shannon is wearing blue pyjamas." in prompt.system_prompt(s.bundle, s.bundle.characters["shannon"], s.present, s.location, s.now, "neutral")
    assert ask("undo") and look.read(dressed).clothes["shannon"].keys() == {"hair"}
    assert "came in" in ask("put her back in her own clothes") and not look.read(dressed).outfits
    assert ask("put me in a robe") == "Alex changes into a bathrobe." and "There is: bathrobe" in ask("put me in a sundress")
    assert "already wearing" in ask("put me in a robe")
    ask("put everything back")
    assert look.read(dressed) == look.Look()


@pytest.mark.parametrize("text,want", [
    ("put her in a little black dress and red shoes", [("dress", "black-dress", "", ""), ("wear", "shoes", "red")]),
    ("give Shannon a long red dress", [("dress", "maxi-dress", "red", "")]),
    ("change Shannon into silk pyjamas", [("dress", "pyjamas", "", "satin")]),
    ("put John in a t-shirt and shorts", [("dress", "tee-and-shorts", "", "")]),
    ("take off her robe", [("dress", "", "", "")]),
    ("dress John in blue", [("wear", "top", "blue"), ("wear", "bottoms", "blue"), ("wear", "shoes", "blue")]),
])
def test_reads_clothes(text, want):
    ops, unread = read(text)
    assert not unread
    assert [(o["do"], o["outfit"], o.get("name") or "", o.get("fabric") or "") if o["do"] == "dress" else (o["do"], o["part"], o["name"]) for o in ops] == want


def test_everything_on_the_browse_list_can_be_asked_for():
    for shelf in things.catalogue():
        assert shelf["things"], shelf
        for t in shelf["things"]:
            for text in (t["ask"], f"add a dark green {t['name']}", f"add two {things.many(t['name'])}"):
                ops, unread = read(text)
                assert not unread and [o.get("object") for o in ops] == [t["id"]], text
    for k in wardrobe.OUTFITS:
        for made in (wardrobe.a(k), wardrobe.wearing(k, "red"), wardrobe.wearing(k, "teal", "velvet")):
            ops, unread = read(f"put Shannon in {made}")
            assert not unread and [o.get("outfit") for o in ops] == [k], made


def test_a_thing_is_not_taken_for_clothes():
    for text, k in (("add a red hairbrush", "hairbrush"), ("add a clothes rack", "clothes-rack"), ("put a bottle of red wine on the table", "wine"), ("add a coat stand", "coat-stand"), ("give Shannon some sunglasses", "sunglasses")):
        assert [o.get("object") for o in read(text)[0]] == [k], text
    assert read("put a bottle of wine on the table")[0][0]["color"] is None
    assert read("put sunglasses on John")[0][0]["do"] == "cannot"
    assert read("make it cooler")[1] == ["make it cooler"]


class Model:
    def __init__(self, answer):
        self.answer, self.asked = answer, []

    def chat(self, messages, **_):
        self.asked.append(messages[-1]["content"])
        return self.answer

    def close(self):
        pass


def test_the_model_only_gets_the_left_overs_and_is_checked(world):
    m = Model('Sure: ' + json.dumps([{"do": "weather", "to": "fog"}, {"do": "weather", "to": "lava"}, {"do": "delete", "what": "shannon"},
                                     {"do": "wear", "who": "nobody", "part": "top", "color": "red"}, {"do": "add", "object": "dragon"}]))
    out = engine.ask(world, ALEX, "make it night and give it a spooky feel", AROUND, lambda: m)
    assert m.asked == ["give it a spooky feel"] and out["changed"] and look.read(world).weather == "fog"
    assert not [i for i in load_world(world).entities["item"].values() if i.look] and not look.read(world).clothes
    silly = engine.ask(world, ALEX, "do a backflip", AROUND, lambda: Model("I can't"))
    assert not silly["changed"] and "didn't understand" in silly["said"]


def test_a_broken_look_file_is_an_unchanged_world(world):
    (world / look.FILE).write_text("weather: lava\n", encoding="utf-8")
    assert look.read(world) == look.Look()


def test_over_the_wire(world):
    c = TestClient(create_app(Settings(worlds_dir=world.parent, profiles_dir=PROFILES)))
    r = c.post("/v1/worlds/shannon/wish", json={"user": "player", "text": "make it storm and add a red ball", "around": AROUND})
    assert r.status_code == 200 and r.json()["changed"]
    m = c.get("/v1/worlds/shannon/map", params={"user": "player"}).json()
    assert m["look"]["weather"] == "storm" and m["items"][0]["look"]["color"] == "#b3201f" and m["items"][0]["at"] == m["here"]
    assert c.post("/v1/worlds/shannon/wish", json={"user": "player", "text": " "}).status_code == 422
    # Nonsense from the browser is no trouble.
    assert c.post("/v1/worlds/shannon/wish", json={"user": "player", "text": "add a ball", "around": {"floor": "x", "things": [1], "dyes": None}}).status_code == 200
    assert [r["op"] for r in store.history(world, limit=3)]


def test_a_pattern_can_have_its_own_colour():
    ops, unread = read("give Shannon a white top with red stripes and blue jeans")
    assert not unread
    top, legs = ops
    assert (top["name"], top["mark_name"], top["pattern"]) == ("white", "red", "stripes")
    assert (legs["name"], legs["pattern"], legs.get("mark")) == ("blue", "plain", None)


PLAY = Path(__file__).resolve().parents[1] / "ui/src/play"


def test_the_app_can_make_every_object_the_engine_offers():
    made = set()
    for name in ("objects", "things-home", "things-small", "things-outside"):
        body = re.split(r"export const (?:MADE|HOME|SMALL|OUTSIDE) = \{", (PLAY / f"{name}.js").read_text(encoding="utf-8"))[1].split("\n}\n")[0]
        made |= set(re.findall(r"^  '?([a-z-]+)'?: \(k", body, re.M))
    assert made == set(wish.OBJECTS)
    pictures = PLAY.parents[1] / "public/things"
    assert {f.stem for f in pictures.glob("*.webp")} == set(wish.OBJECTS)


def test_only_the_hour_and_weather_are_taken_from_talk():
    for yes in ("make it night", "Make it a sunny morning", "make it rain"):
        assert wish.is_wish(yes), yes
    for no in ("make it quick", "make it up to me", "it's raining", "make it night and give me a hug"):
        assert not wish.is_wish(no), no


ABLE = {c: [{"id": "own-bow", "name": "Take a bow", "keywords": ["take a bow", "takes a bow", "bows"], "kind": "own", "loop": False, "does": "takes a bow"},
            *({**b, "does": b["id"]} for b in moves.BUILTINS.values())] for c in ("shannon", "john")}


@pytest.mark.parametrize("text,want", [
    ("Shannon, take a bow", [("shannon", "own-bow")]), ("have John do a bow", [("john", "own-bow")]), ("make her dance", [("shannon", "dance")]),
    ("Shannon and John, wave and nod", [("shannon", "wave"), ("john", "wave"), ("shannon", "nod"), ("john", "nod")]),
    ("make it night and make Shannon laugh", [("shannon", "laugh")]), ("Shannon, wave at me", [("shannon", "wave")]),
    ("get everyone dancing", [("shannon", "dance"), ("john", "dance")]), ("Shannon, stop dancing", [("shannon", "")]), ("Shannon, stop", [("shannon", "")]),
])
def test_movements_can_be_asked_for(text, want):
    ops, unread = wish.read(text, wish.Company(WHO.you, WHO.others, ABLE), wish.Around.of(AROUND))
    assert not unread and [(o["who"], "" if o["stop"] else o["move"]) for o in ops if o["do"] == "perform"] == want


def test_movements_leave_the_other_wishes_alone():
    both = wish.Company(WHO.you, WHO.others, ABLE)
    for text in ("put Shannon in a red top", "add a coffee for Shannon", "give John a book", "stop the music", "turn on the tv", "put a vase of red flowers on the table", "make my hair blonde"):
        assert wish.read(text, both, wish.Around.of(AROUND)) == read(text, AROUND["dyes"]), text
    assert wish.read("dance", both, wish.Around())[0] == [{"do": "cannot", "why": "who"}]
    alone = wish.Company(WHO.you, WHO.others[:1], ABLE)
    assert [o["move"] for o in wish.read("do a dance", alone, wish.Around())[0]] == ["dance"]


def test_an_asked_for_movement_reaches_the_app(world):
    shutil.copytree(Path(__file__).resolve().parents[1] / "worlds/shannon/moves", world / "moves")
    out = engine.ask(world, ALEX, "Shannon, take a bow", AROUND)
    assert out["perform"] == [{"who": "shannon", "move": "move-take-a-bow"}] and out["changed"] and out["undo"] is False and out["said"] == "Shannon takes a bow."
    assert not [r for r in store.history(world, limit=5) if r["by"].startswith(wish.BY)]
    assert not engine.ask(world, ALEX, "Lucia, dance", AROUND)["perform"]
    assert engine.ask(world, ALEX, "make it rain and make Shannon wave", AROUND)["undo"] is True
    m = Model(json.dumps([{"do": "perform", "who": "shannon", "move": "move-twirl"}, {"do": "perform", "who": "shannon", "move": "fly"}]))
    got = engine.ask(world, ALEX, "Shannon should whirl about like a leaf", AROUND, lambda: m)
    assert got["perform"] == [{"who": "shannon", "move": "move-twirl"}] and "isn't something Shannon does" in got["said"]
