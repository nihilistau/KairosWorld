from datetime import datetime, timezone

import pytest
import yaml
from pydantic import ValidationError

from kworld.world import clock, files, index, store
from kworld.world.loader import load_world, location_path
from kworld.world.schema import Clock


def test_shannon_world_loads_clean(world):
    b = load_world(world)
    assert b.ok, [str(p) for p in b.problems]
    assert b.world.main_companion == "shannon"
    assert {"shannon", "player", "john", "lucia"} <= set(b.characters)
    assert location_path(b, "master-bedroom") == ["shannon-world", "home", "master-bedroom"]
    assert b.characters["player"].controlled_by == "player"


def test_every_connection_runs_both_ways(world):
    b = load_world(world)
    assert not [p for p in b.problems if p.level == "warning"], [str(p) for p in b.problems]


def test_relationships_are_kept_per_direction(world):
    b = load_world(world)
    assert b.characters["john"].relationships["lucia"].label == "partner"
    assert b.characters["lucia"].relationships["john"].label == "partner"
    store.save_entity(world, "character", {**b.characters["lucia"].model_dump(mode="json"),
                                           "relationships": {"john": {"label": "partner", "warmth": 40}}})
    b2 = load_world(world)
    assert b2.characters["lucia"].relationships["john"].warmth == 40
    assert b2.characters["john"].relationships["lucia"].warmth == 90


def test_broken_references_are_reported_not_raised(world):
    path = files.entity_path(world, "character", "john")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["location"] = "the-moon"
    data["relationships"]["nobody"] = {"label": "friend"}
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    b = load_world(world)
    assert not b.ok
    msgs = " ".join(str(p) for p in b.problems)
    assert "'the-moon' does not exist" in msgs and "'nobody' does not exist" in msgs


def test_unknown_keys_and_bad_ids_are_refused(world):
    with pytest.raises(ValidationError):
        store.save_entity(world, "item", {"id": "Bad Id", "name": "x"})
    with pytest.raises(ValidationError):
        store.save_entity(world, "item", {"id": "lamp", "name": "Lamp", "colour": "red"})


def test_duplicate_ids_across_kinds_are_an_error(world):
    files.write_yaml(files.entity_path(world, "item", "kitchen"), {"id": "kitchen", "name": "A thing"})
    b = load_world(world)
    assert any("already used" in p.message for p in b.problems)


def test_file_must_match_its_id(world):
    files.write_yaml(world / "items" / "wrong.yaml", {"id": "lamp", "name": "Lamp"})
    b = load_world(world)
    assert any("does not match its file" in p.message for p in b.problems)


def test_parent_loops_are_caught(world):
    p = files.entity_path(world, "location", "shannon-world")
    d = yaml.safe_load(p.read_text(encoding="utf-8"))
    d["parent"] = "master-bedroom"
    files.write_yaml(p, d)
    assert any("loop" in p.message for p in load_world(world).problems)


def test_save_logs_and_undo_restores(world):
    store.save_entity(world, "item", {"id": "lamp", "name": "Lamp", "at": "master-bedroom"})
    before = files.entity_path(world, "location", "kitchen").read_text(encoding="utf-8")
    store.save_entity(world, "location", {"id": "kitchen", "name": "Kitchen", "kind": "room", "parent": "home",
                                          "connections": ["hallway", "lounge-room", "patio"], "description": "Big."})
    assert store.history(world)[0]["id"] == "kitchen"
    store.undo_last(world)
    assert files.entity_path(world, "location", "kitchen").read_text(encoding="utf-8") == before
    store.undo_last(world)  # undoes the undo
    assert "Big." in files.entity_path(world, "location", "kitchen").read_text(encoding="utf-8")


def test_undo_of_a_create_removes_the_file(world):
    store.save_entity(world, "item", {"id": "lamp", "name": "Lamp", "at": "master-bedroom"})
    store.undo_last(world)
    assert not files.entity_path(world, "item", "lamp").exists()


def test_delete_then_undo_brings_it_back(world):
    store.delete_entity(world, "item", "barbecue")
    assert "barbecue" not in load_world(world).entities["item"]
    store.undo_last(world)
    assert "barbecue" in load_world(world).entities["item"]


def test_saving_the_same_thing_twice_logs_once(world):
    d = {"id": "lamp", "name": "Lamp", "at": "master-bedroom"}
    store.save_entity(world, "item", d)
    store.save_entity(world, "item", d)
    assert len(store.history(world)) == 1


def test_index_rebuilds_and_finds_by_alias(world):
    b = load_world(world)
    index.rebuild_index(b)
    assert index.resolve_name(world, "luce") == ["lucia"]
    assert index.resolve_name(world, "Our Room") == ["master-bedroom"]
    assert any(r["id"] == "university" for r in index.search(world, "university"))
    index.index_path(world).unlink()
    index.rebuild_index(load_world(world))
    assert index.resolve_name(world, "uni") == ["university"]


def test_clock_real_skip_pause_resume():
    real = datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc)
    c = Clock(timezone="Australia/Sydney")
    assert clock.world_now(c, real).hour == 11  # Sydney, UTC+11 in summer
    c = clock.skip(c, 3600)
    assert clock.world_now(c, real).hour == 12
    p = clock.pause(c, real)
    later = datetime(2026, 12, 10, 5, 0, tzinfo=timezone.utc)
    assert clock.world_now(p, later).hour == 12      # paused: time stood still
    r = clock.resume(p, later)
    assert clock.world_now(r, later).hour == 12      # carries on from where it paused
    with pytest.raises(ValueError):
        clock.skip(c, -5)


def test_persona_local_wins_and_edits_go_to_it(world):
    (world / "characters" / "shannon" / "persona.local.md").write_text("# Shannon\n\nThe real one.", encoding="utf-8")
    assert "The real one" in load_world(world).personas["shannon"]
    store.save_persona(world, "shannon", "# Shannon\n\nEdited.")
    assert (world / "characters" / "shannon" / "persona.local.md").read_text(encoding="utf-8").endswith("Edited.")
    assert "placeholder" in (world / "characters" / "shannon" / "persona.md").read_text(encoding="utf-8")


def test_the_real_worlds_load_clean():
    """The tests use a frozen copy; this keeps the worlds actually played honest too."""
    from kworld.config import ROOT as REPO
    for w in sorted((REPO / "worlds").glob("*/world.yaml")):
        b = load_world(w.parent)
        assert b.ok, (w.parent.name, [str(p) for p in b.problems])
