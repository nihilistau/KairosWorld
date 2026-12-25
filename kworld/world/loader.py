"""Load a world folder and check it.

`load_world` never raises on bad content: it returns what it could read plus a list of
problems, each naming the file and what is wrong. A world with errors still loads (so the
editor can open it and fix it); `WorldBundle.ok` says whether it is safe to play.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from pydantic import ValidationError

from kworld.world import files
from kworld.world.schema import KINDS, Character, Entity, Event, Group, Item, Location, World


@dataclass
class Problem:
    level: str        # "error" | "warning"
    where: str        # a path relative to the world folder, or an entity id
    message: str

    def __str__(self) -> str:
        return f"{self.level}: {self.where}: {self.message}"


@dataclass
class WorldBundle:
    path: Path
    world: Optional[World]
    entities: dict[str, dict[str, Entity]] = field(default_factory=dict)   # kind -> id -> entity
    personas: dict[str, str] = field(default_factory=dict)                 # character id -> text
    facts: list[dict[str, Any]] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.world is not None and not any(p.level == "error" for p in self.problems)

    def get(self, entity_id: str) -> Optional[Entity]:
        for by_id in self.entities.values():
            if entity_id in by_id:
                return by_id[entity_id]
        return None

    def kind_of(self, entity_id: str) -> Optional[str]:
        for kind, by_id in self.entities.items():
            if entity_id in by_id:
                return kind
        return None

    @property
    def characters(self) -> dict[str, Character]:
        return self.entities.get("character", {})  # type: ignore[return-value]

    @property
    def locations(self) -> dict[str, Location]:
        return self.entities.get("location", {})  # type: ignore[return-value]

    def counts(self) -> dict[str, int]:
        return {kind: len(by_id) for kind, by_id in self.entities.items()}


def _rel(bundle: WorldBundle, path: Path) -> str:
    try:
        return path.relative_to(bundle.path).as_posix()
    except ValueError:
        return str(path)


def _fmt_validation(err: ValidationError) -> str:
    parts = []
    for e in err.errors():
        loc = ".".join(str(x) for x in e["loc"]) or "(file)"
        parts.append(f"{loc}: {e['msg']}")
    return "; ".join(parts)


def load_world(world_dir: Path | str) -> WorldBundle:
    world_dir = Path(world_dir)
    bundle = WorldBundle(path=world_dir, world=None, entities={k: {} for k in KINDS})

    world_file = world_dir / "world.yaml"
    if not world_file.is_file():
        bundle.problems.append(Problem("error", "world.yaml", "missing: this is not a world folder"))
        return bundle
    try:
        bundle.world = World.model_validate(files.read_yaml(world_file) or {})
    except ValidationError as err:
        bundle.problems.append(Problem("error", "world.yaml", _fmt_validation(err)))
    except Exception as err:  # malformed YAML
        bundle.problems.append(Problem("error", "world.yaml", f"cannot read: {err}"))

    seen: dict[str, str] = {}  # id -> file, for world-wide uniqueness
    for kind, (model, _folder) in KINDS.items():
        for path in files.entity_files(world_dir, kind):
            where = _rel(bundle, path)
            try:
                raw = files.read_yaml(path) or {}
                entity = model.model_validate(raw)
            except ValidationError as err:
                bundle.problems.append(Problem("error", where, _fmt_validation(err)))
                continue
            except Exception as err:
                bundle.problems.append(Problem("error", where, f"cannot read: {err}"))
                continue
            expected = files.entity_path(world_dir, kind, entity.id)
            if expected.resolve() != path.resolve():
                bundle.problems.append(Problem(
                    "error", where, f"id {entity.id!r} does not match its file; expected {_rel(bundle, expected)}"))
                continue
            if entity.id in seen:
                bundle.problems.append(Problem(
                    "error", where, f"id {entity.id!r} is already used by {seen[entity.id]}"))
                continue
            seen[entity.id] = where
            bundle.entities[kind][entity.id] = entity
            if kind == "character":
                ppath = files.active_persona_path(world_dir, entity.id)
                if ppath.is_file():
                    bundle.personas[entity.id] = ppath.read_text(encoding="utf-8")

    facts_file = world_dir / "graph" / "facts.jsonl"
    if facts_file.is_file():
        for n, line in enumerate(facts_file.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                bundle.facts.append(json.loads(line))
            except json.JSONDecodeError as err:
                bundle.problems.append(Problem("error", f"graph/facts.jsonl:{n}", f"bad JSON: {err.msg}"))

    check_references(bundle)
    return bundle


def check_references(bundle: WorldBundle) -> None:
    """Every id a file names must exist and be the right kind."""
    P = bundle.problems

    def need(where: str, ref: Optional[str], kind: str, what: str) -> None:
        if ref is None:
            return
        got = bundle.kind_of(ref)
        if got is None:
            P.append(Problem("error", where, f"{what} {ref!r} does not exist"))
        elif got != kind:
            P.append(Problem("error", where, f"{what} {ref!r} is a {got}, not a {kind}"))

    w = bundle.world
    if w is not None:
        need("world.yaml", w.start_location, "location", "start_location")
        need("world.yaml", w.main_companion, "character", "main_companion")

    for c in bundle.characters.values():
        where = f"character {c.id}"
        need(where, c.home, "location", "home")
        need(where, c.location, "location", "location")
        for block in c.schedule:
            need(where, block.at, "location", "schedule place")
        for other in c.relationships:
            if other == c.id:
                P.append(Problem("error", where, "has a relationship with themselves"))
            else:
                need(where, other, "character", "relationship with")
        if c.role == "user" and not c.controlled_by:
            P.append(Problem("warning", where, "role is user but no profile controls them"))

    for loc in bundle.locations.values():
        where = f"location {loc.id}"
        need(where, loc.parent, "location", "parent")
        for other in loc.connections:
            need(where, other, "location", "connection")
            o = bundle.locations.get(other)
            if o is not None and loc.id not in o.connections:
                P.append(Problem("warning", where, f"connects to {other!r} but not back; travel is one-way"))
        for other in loc.travel_minutes:
            need(where, other, "location", "travel_minutes to")
    _check_cycles(bundle)

    for it in bundle.entities["item"].values():
        where = f"item {it.id}"
        need(where, it.at, "location", "at")
        need(where, it.held_by, "character", "held_by")
        if it.at and it.held_by:
            P.append(Problem("error", where, "is both at a place and held by someone"))

    for ev in bundle.entities["event"].values():
        where = f"event {ev.id}"
        need(where, ev.where, "location", "where")
        for who in ev.who:
            need(where, who, "character", "who")

    for a in bundle.entities.get("arc", {}).values():
        where = f"arcs/{a.id}.yaml"
        need(where, a.protagonist, "character", "protagonist")
        for who in a.cast:
            need(where, who, "character", "cast member")
    for md in bundle.entities.get("media", {}).values():
        for ref in md.links:
            if not any(ref in by_id for by_id in bundle.entities.values()):
                P.append(Problem("warning", f"media {md.id}", f"links to {ref!r}, which isn't in this world"))
    settings: dict[str, str] = {}
    for mv in bundle.entities.get("move", {}).values():
        where = f"moves/{mv.id}.yaml"
        for who in mv.who:
            need(where, who, "character", "who")
        for at in mv.places:
            need(where, at, "location", "place")
        if mv.builtin and settings.setdefault(mv.builtin, mv.id) != mv.id:
            P.append(Problem("warning", where, f"{settings[mv.builtin]!r} already has the settings for {mv.builtin!r}"))
    for g in bundle.entities["group"].values():
        where = f"group {g.id}"
        need(where, g.home, "location", "home")
        for m in g.members:
            need(where, m, "character", "member")

    for n, f in enumerate(bundle.facts, 1):
        for key in ("s", "p", "o"):
            if key not in f:
                P.append(Problem("error", f"graph/facts.jsonl:{n}", f"fact has no {key!r}"))


def _check_cycles(bundle: WorldBundle) -> None:
    for start in bundle.locations.values():
        seen = {start.id}
        cur = start.parent
        while cur is not None:
            if cur in seen:
                bundle.problems.append(Problem("error", f"location {start.id}", "its parents loop back on themselves"))
                break
            seen.add(cur)
            nxt = bundle.locations.get(cur)
            cur = nxt.parent if nxt else None


def location_path(bundle: WorldBundle, location_id: str) -> list[str]:
    """['shannon-world', 'home', 'master-bedroom'] for the master bedroom."""
    out: list[str] = []
    cur: Optional[str] = location_id
    while cur is not None and cur not in out:
        out.append(cur)
        loc = bundle.locations.get(cur)
        cur = loc.parent if loc else None
    return list(reversed(out))
