"""M5: packs, profiles and the knowledge graph."""

import io
import json
import zipfile

import pytest
from fastapi.testclient import TestClient

from tests.conftest import PROFILES
from kworld.config import ROOT, Settings
from kworld.memory import knowledge
from kworld.memory import store as mstore
from kworld.server import create_app
from kworld.world import graph, packs, store
from kworld.world.loader import load_world


@pytest.fixture
def other(world):
    return packs.new_world(world.parent, "other", "Another world")


def test_a_character_moves_to_another_world_cleanly(world, other):
    mstore.append(world, "john", [{"kind": "fact", "text": "Lucia hates mornings.", "about": ["lucia"], "how": "saw"}])
    data = packs.export_entities(world, [("character", "john")], memories=True)
    rep = packs.import_entities(other, data)
    b = load_world(other)
    assert b.ok, b.problems
    john = b.characters["john"]
    assert john.name == "John" and john.relationships == {} and john.home is None and john.schedule == []
    assert any("relationship" not in d and "lucia" in d for d in rep.dropped)
    assert [m["text"] for m in mstore.load(other, "john").live()] == ["Lucia hates mornings."]
    assert rep.added == [{"kind": "character", "id": "john", "from": "john"}]
    # The import is in the change log, so it can be undone.
    assert store.history(other, 1)[0]["id"] == "john"


def test_ids_that_clash_are_renamed_and_references_follow(world):
    data = packs.export_entities(world, [("character", "john"), ("character", "lucia")])
    rep = packs.import_entities(world, data)
    assert rep.renamed == {"john": "john-2", "lucia": "lucia-2"}
    b = load_world(world)
    assert b.ok, b.problems
    j2 = b.characters["john-2"]
    assert "lucia-2" in j2.relationships and "shannon" in j2.relationships   # pack member renamed, world member kept
    assert j2.home == "john-lucia-home" and j2.schedule                      # places exist here, so they stay


def test_a_house_travels_with_its_rooms(world, other):
    rooms = [("location", lid) for lid, l in load_world(world).locations.items() if l.parent == "home"]
    data = packs.export_entities(world, [("location", "home"), *rooms])
    rep = packs.import_entities(other, data)
    b = load_world(other)
    assert b.ok, b.problems
    assert "kitchen" in b.locations["hallway"].connections
    assert b.locations["home"].parent is None and b.locations["home"].connections == ["hallway"]
    assert any("shopping-mall" in d for d in rep.dropped)


def test_whole_world_round_trip(world):
    data = packs.export_world(world)
    names = zipfile.ZipFile(io.BytesIO(data)).namelist()
    assert "world/world.yaml" in names and not any(n.startswith("world/log/") for n in names)
    out = packs.import_world(world.parent, data)
    assert out["world"] == "shannon-2"
    a, b = load_world(world), load_world(world.parent / "shannon-2")
    assert b.ok and b.world.id == "shannon-2" and a.counts() == b.counts()


def test_bad_packs_are_refused(world):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("manifest.json", json.dumps({"format": 1, "type": "entities", "entities": []}))
        z.writestr("../evil.txt", "x")
    with pytest.raises(packs.PackError):
        packs.import_entities(world, buf.getvalue())
    with pytest.raises(packs.PackError):
        packs.import_entities(world, b"not a zip")


def test_knowledge_is_per_character(world):
    graph.append(world, [{"s": "john", "p": "works_at", "o": "campus-cafe", "text": "John works at the campus cafe.",
                          "source": "scene:s1"}])
    (world / "story" / "scenes").mkdir(parents=True, exist_ok=True)
    (world / "story" / "scenes" / "index.jsonl").write_text(json.dumps({"id": "s1", "present": ["john", "lucia"]}) + "\n")
    facts = knowledge.all_facts(world)
    lucia = {f.get("text", f["p"]): f["known"] for f in knowledge.known_by(world, "lucia", facts)}
    shannon = {f.get("text", f["p"]): f["known"] for f in knowledge.known_by(world, "shannon", facts)}
    assert lucia["John works at the campus cafe."] == "saw"
    assert "John works at the campus cafe." not in shannon
    assert any(k == "common" for k in shannon.values())   # the seed facts everyone knows


def test_packs_profiles_and_graph_over_http(world):
    s = Settings(worlds_dir=world.parent, profiles_dir=world.parent.parent / "profiles", default_user="player",
                 memory_worker=False)
    (s.profiles_dir / "users").mkdir(parents=True)
    (s.profiles_dir / "models").mkdir()
    (s.profiles_dir / "models" / "local.toml").write_text((PROFILES / "models" / "local.toml").read_text())
    c = TestClient(create_app(s))
    r = c.post("/v1/worlds/shannon/export", json={"refs": [{"kind": "character", "id": "lucia"}]})
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    assert c.post("/v1/worlds-new", json={"id": "beach", "name": "Beach house"}).json() == {"world": "beach"}
    rep = c.post("/v1/worlds/beach/import", content=r.content).json()
    assert rep["added"][0]["id"] == "lucia"
    w = c.get("/v1/worlds/shannon/export-world")
    assert c.post("/v1/worlds-import", content=w.content).json()["world"] == "shannon-2"
    assert len(c.get("/v1/worlds").json()) == 3
    p = c.put("/v1/profiles/users/sam", json={"display_name": "Sam", "world": "beach", "character": "lucia"})
    assert p.status_code == 200, p.text
    assert load_world(world.parent / "beach").characters["lucia"].controlled_by == "sam"
    assert [u["name"] for u in c.get("/v1/profiles").json()["users"]] == ["sam"]
    g = c.get("/v1/worlds/shannon/graph?who=shannon").json()
    assert g["facts"] and all(f["known"] == "common" for f in g["facts"])
