"""Movements made in the editor: saving, who has which, telling the character, packs."""

import re
import shutil
import subprocess

import pytest
import yaml
from fastapi.testclient import TestClient
from pydantic import ValidationError

from conftest import ROOT
from kworld.config import Settings
from kworld.server import create_app
from kworld.world import moves, packs, store
from kworld.world.loader import load_world
from kworld.world.schema import Move

TWIRL = {"id": "move-twirl", "name": "Twirl", "length": 2, "keywords": ["twirls"], "heard": ["give me a twirl"], "who": ["shannon"],
         "keys": [{"t": 0, "pose": {"spin": 0, "elbowL.x": 0}}, {"t": 2, "pose": {"spin": 6.28, "elbowL.x": 0.5}}]}


@pytest.fixture
def client(world):
    s = Settings()
    s.worlds_dir = world.parent
    s.memory_worker = False
    return TestClient(create_app(s))


def test_saved_changed_and_undone(world, client):
    r = client.put("/v1/worlds/shannon/move/move-twirl", json=TWIRL)
    assert r.status_code == 200, r.text
    got = client.get("/v1/worlds/shannon/moves").json()
    assert [m["id"] for m in got["saved"]] == ["move-twirl"] and got["saved"][0]["keys"][1]["pose"]["spin"] == 6.28
    assert {"wave", "dance"} <= {b["id"] for b in got["builtin"]}
    assert client.delete("/v1/worlds/shannon/move/move-twirl").status_code == 200
    store.undo_last(world)
    assert load_world(world).entities["move"]["move-twirl"].who == ["shannon"]


@pytest.mark.parametrize("bad", [
    {"keys": [{"t": 0, "pose": {"tail": 1}}]}, {"keys": [{"t": 0, "pose": {"spP": float("nan")}}]}, {"keys": [{"t": 0, "pose": {"spP": 99}}]},
    {"keys": [{"t": 1, "pose": {}}, {"t": 1, "pose": {}}]}, {"length": 1, "keys": [{"t": 1.5, "pose": {}}]},
    {"builtin": "wave"}, {"replaces": "moonwalk"}, {"id": "Bad Id"}])
def test_what_no_body_can_do_is_refused(bad):
    with pytest.raises(ValidationError):
        Move.model_validate({**TWIRL, **bad})


def test_who_has_which(world):
    store.save_entity(world, "move", TWIRL)
    store.save_entity(world, "move", {"id": "move-set-wave", "name": "Wave", "builtin": "wave", "who": ["john"], "keywords": ["howdy"]})
    store.save_entity(world, "move", {"id": "move-set-kiss", "name": "Kiss", "builtin": "kiss", "off": True})
    b = load_world(world)
    assert b.ok
    hers, his = ({m["id"]: m for m in moves.for_character(b, c)} for c in ("shannon", "john"))
    assert hers["move-twirl"]["keywords"] == ["twirl", "twirls", "give me a twirl"] and "move-twirl" not in his
    assert "wave" not in hers and "howdy" in his["wave"]["keywords"] and "kiss" not in hers and "kiss" not in his and "nod" in hers


def test_the_character_is_told(world):
    b = load_world(world)
    assert moves.prompt_block(b, "shannon") == ""
    store.save_entity(world, "move", {**TWIRL, "places": ["pool"]})
    b = load_world(world)
    assert "*twirls*" in moves.prompt_block(b, "shannon", ["home", "pool"])
    assert moves.prompt_block(b, "shannon", ["home", "kitchen"]) == "" and moves.prompt_block(b, "john", ["home", "pool"]) == ""
    store.save_entity(world, "move", {**TWIRL, "tell": False})
    assert moves.prompt_block(load_world(world), "shannon") == ""


def test_travels_in_a_pack(world, tmp_path):
    store.save_entity(world, "move", {**TWIRL, "who": ["shannon", "john"]})
    data = packs.export_entities(world, [("move", "move-twirl")])
    r = packs.import_entities(world, data)
    twin = r.added[0]["id"]
    assert twin != "move-twirl" and load_world(world).entities["move"][twin].who == ["shannon", "john"]
    # Somewhere its people don't live it is kept, switched off, rather than given to everybody.
    other = packs.new_world(tmp_path, "elsewhere", "Elsewhere")
    packs.import_entities(other, data)
    m = load_world(other).entities["move"]["move-twirl"]
    assert m.off and not m.who and len(m.keys) == 2


def test_the_app_and_the_engine_know_the_same_movements():
    js = (ROOT / "ui" / "src" / "play" / "moves.js").read_text(encoding="utf-8")
    body = js[js.index("export const GESTURES"):js.index("for (const k in DOINGS)")]
    names = set(re.findall(r"^  (\w+): \{(?! alias)", body, re.M)) - {"laundry", "fix"}
    assert names == set(moves.BUILTINS)
    loops = set(re.findall(r"^  (\w+): \{", body[body.index("export const DOINGS"):], re.M))
    assert {b for b, m in moves.BUILTINS.items() if m["loop"]} == loops - {"laundry", "fix"} | ({"clean"} & loops)


@pytest.mark.skipif(shutil.which("node") is None or not (ROOT / "ui" / "node_modules").is_dir(), reason="node or the room's packages aren't installed")
def test_the_app_and_the_engine_know_the_same_body():
    code = ("import('./src/play/body.js').then((b) => console.log(JSON.stringify([...Object.keys(b.REST), ...b.JOINTS.flatMap((j) => ['x','y','z'].map((a) => j + '.' + a))])))")
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", cwd=ROOT / "ui", timeout=60)
    assert r.returncode == 0, r.stderr
    assert set(yaml.safe_load(r.stdout)) == set(moves.CHANNELS)
