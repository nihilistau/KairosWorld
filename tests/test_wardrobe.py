"""The outfits that ship with a world fit the people they were cut for (world/wardrobe.py)."""

import json
import struct
from pathlib import Path

import pytest

from kworld.world import scene3d, wardrobe

WORLD = Path(__file__).resolve().parents[1] / "worlds/shannon"
HAVE = wardrobe.files(WORLD)


def glb(path):
    b = path.read_bytes()
    assert b[:4] == b"glTF"
    return json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]])


def bones(j):
    return {j["nodes"][n]["name"] for s in j["skins"] for n in s["joints"]}


def test_everyone_has_something_to_change_into():
    people = scene3d.read(WORLD).people
    assert set(HAVE) == set(people)
    assert {"sundress", "black-dress", "nightie", "maxi-dress"} <= set(HAVE["shannon"]) & set(HAVE["lucia"])
    for who, outfits in HAVE.items():
        assert {"pyjamas", "robe", "swimwear", "tee-and-shorts", "gym-wear"} <= set(outfits), who


@pytest.mark.parametrize("who,outfit", [(w, o) for w, os_ in HAVE.items() for o in os_])
def test_an_outfit_fits_and_can_be_recoloured(who, outfit):
    path = WORLD / scene3d.FOLDER / HAVE[who][outfit]
    j, wearer = glb(path), glb(WORLD / scene3d.FOLDER / scene3d.read(WORLD).people[who])
    assert bones(j) <= bones(wearer)
    names = {m["name"] for m in j["materials"]}
    assert names <= {"dress", "dress-trim", "belt", "top", "legs", "shoes", "skin"} and {"skin", "shoes"} <= names
    called = {"dress": "dress", "top": "top", "bottoms": "legs", "shoes": "shoes"}        # as in ui/src/play/parts.js
    assert {called[p] for p in wardrobe.OUTFITS[outfit].parts} <= names
    assert path.with_suffix(".webp").is_file() and path.stat().st_size < 2_000_000
