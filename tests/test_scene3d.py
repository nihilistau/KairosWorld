"""The world in 3D: the list of models, serving them, publishing them, and packs carrying them."""

import importlib.util
import json
import os

import pytest
from fastapi.testclient import TestClient

from tests.conftest import PROFILES
from kworld.config import ROOT, Settings
from kworld.server import create_app
from kworld.world import packs, scene3d, store
from kworld.world.loader import load_world

GLB = b"glTF\x02\x00\x00\x00" + b"0" * 64
URL = "/v1/worlds/shannon/scene3d"


@pytest.fixture
def client(world):
    s = Settings(worlds_dir=world.parent, profiles_dir=PROFILES, default_user="player", memory_worker=False)
    return TestClient(create_app(s))


@pytest.fixture
def publish():
    spec = importlib.util.spec_from_file_location("kw3d_publish", ROOT / "tools" / "world3d" / "publish.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.publish


@pytest.fixture
def out(tmp_path):
    """A workshop with one finished place, one half-made place, and two people."""
    d = tmp_path / "out"
    for pid in ("kitchen", "garage"):
        (d / pid).mkdir(parents=True)
        (d / pid / "place.json").write_text(json.dumps({
            "id": pid, "hero": {"at": [0.123456, 1, 2], "look": [0, 1, 0], "fov": 40},
            "spots": [{"id": "stove", "at": [1, 0, 0], "yaw": 90, "pose": "cook", "for": ["cook"]}]}))
    (d / "kitchen" / "packed.glb").write_bytes(GLB)
    (d / "kitchen" / "lite.glb").write_bytes(GLB[:40])
    (d / "people").mkdir()
    (d / "people" / "shannon.glb").write_bytes(GLB)
    (d / "people" / "stranger.glb").write_bytes(GLB)
    return d


def test_a_world_without_models_says_so(client):
    assert client.get(URL).json() == {"yaw": 0, "places": {}, "people": {}, "wardrobe": {}}
    assert client.get("/v1/worlds/nowhere/scene3d").status_code == 404


def test_published_models_are_listed_and_served(client, world, out, publish):
    assert publish(out, world, say=lambda _: None) == {"places": ["kitchen"], "people": ["shannon"]}
    m = client.get(URL).json()
    assert list(m["places"]) == ["kitchen"]             # the garage was never packed
    assert list(m["people"]) == ["shannon"]             # and nobody here is called stranger
    k = m["places"]["kitchen"]
    assert k["size"] == [5.8, 5.8] and k["plan"]["rot"] == -90 and k["hero"]["at"] == [0.1235, 1, 2]
    assert k["spots"][0]["pose"] == "cook"
    assert k["plan"]["open"] is False                   # it has walls
    r = client.get(k["glb"])
    assert r.content == GLB and r.headers["content-type"] == "model/gltf-binary" and "immutable" in r.headers["cache-control"]
    assert client.get(k["lite"]).content == GLB[:40]
    assert client.get(m["people"]["shannon"]).content == GLB
    assert "immutable" not in client.get(k["glb"].split("?")[0]).headers["cache-control"]
    assert load_world(world).ok


def test_a_garden_is_marked_open_for_the_miniature(client, world, out, publish):
    (out / "garage").rename(out / "pool")
    (out / "pool" / "packed.glb").write_bytes(GLB)
    publish(out, world, say=lambda _: None)
    assert client.get(URL).json()["places"]["pool"]["plan"]["open"] is True


def test_a_changed_model_gets_a_new_url_and_an_unchanged_one_keeps_it(client, world, out, publish):
    publish(out, world, say=lambda _: None)
    first = client.get(URL).json()
    assert publish(out, world, say=lambda _: None) == {"places": [], "people": []}
    assert client.get(URL).json() == first
    assert len([r for r in store.history(world) if r["kind"] == "scene3d"]) == 1
    (out / "kitchen" / "packed.glb").write_bytes(GLB + b"1")
    publish(out, world, say=lambda _: None)
    now = client.get(URL).json()
    assert now["places"]["kitchen"]["glb"] != first["places"]["kitchen"]["glb"]
    assert now["people"] == first["people"]


def test_a_bake_that_was_not_packed_again_is_held_back(world, out, publish):
    (out / "kitchen" / "place.glb").write_bytes(GLB)
    os.utime(out / "kitchen" / "packed.glb", (1, 1))
    said = []
    assert publish(out, world, say=said.append)["places"] == []
    assert "kitchen" in said[0]


def test_only_model_files_inside_the_folder_are_served(client, world, out, publish):
    publish(out, world, say=lambda _: None)
    for bad in ("../world.yaml", "..%2Fworld.yaml", "%2e%2e/world.yaml", "scene.yaml", "..%5C..%5Ckworld.toml",
                "people/..%2F..%2Fworld.yaml", "%2Fetc%2Fpasswd", "C:%5Cx.glb", ".hidden.glb"):
        r = client.get(f"{URL}/file/{bad}")
        assert r.status_code in (400, 404) and b"start_location" not in r.content, bad
    assert client.get(f"{URL}/file/nothing.glb").status_code == 404
    with pytest.raises(ValueError):
        store.save_scene3d(world, {"places": {"x": {"glb": "../x.glb", "size": [1, 1]}}})


def test_a_link_out_of_the_folder_is_refused(world, out, publish, tmp_path):
    publish(out, world, say=lambda _: None)
    (tmp_path / "secret.json").write_text("{}")
    try:
        (world / "scene3d" / "link.json").symlink_to(tmp_path / "secret.json")
    except OSError:
        pytest.skip("this system can't make links")
    with pytest.raises(scene3d.Scene3DError):
        scene3d.file_path(world, "link.json")


def test_a_missing_file_drops_only_its_own_entry(client, world, out, publish):
    publish(out, world, say=lambda _: None)
    (world / "scene3d" / "people" / "shannon.glb").unlink()
    m = client.get(URL).json()
    assert m["people"] == {} and "kitchen" in m["places"]
    (world / "scene3d" / "scene.yaml").write_text("places: [", encoding="utf-8")
    assert client.get(URL).status_code == 422


def test_a_world_pack_carries_the_models(world, out, publish):
    publish(out, world, say=lambda _: None)
    r = packs.import_world(world.parent, packs.export_world(world))
    copy = scene3d.manifest(world.parent / r["world"], r["world"])
    assert r["world"] != "shannon" and list(copy["places"]) == ["kitchen"] and list(copy["people"]) == ["shannon"]
    assert (world.parent / r["world"] / "scene3d" / "kitchen.glb").read_bytes() == GLB
