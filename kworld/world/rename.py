"""Give people new names, everywhere they are written.

Names are plain text in a world's files: in a persona, a description, a fact, a story's
premise. Ids never change, so links, pictures and 3D models keep working. All the new names go
in at once, so two people can swap names.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable

from kworld.world import files, graph, store
from kworld.world.loader import load_world

#: Fields that hold ids, file names or fixed words, never prose.
NOT_PROSE = {"id", "home", "location", "at", "held_by", "where", "who", "members", "parent", "connections",
             "travel_minutes", "links", "controlled_by", "protagonist", "cast", "start", "file", "kind", "role",
             "status", "template", "own_time", "mood", "outfit", "show", "type", "pronouns", "start_location",
             "main_companion", "clock", "when", "until", "scene", "done", "days", "end", "start_time", "map", "affords",
             "builtin", "replaces", "pose", "posture", "prop", "places", "moods", "ease"}


class RenameError(ValueError):
    pass


def replacer(names: dict[str, str]) -> Callable[[str], str]:
    """Whole words only and exactly as written: Will becomes Sam, "will" and "Willow" stay."""
    names = {a: b for a, b in names.items() if a and a != b}
    if not names:
        return lambda text: text
    rx = re.compile(r"(?<!\w)(" + "|".join(re.escape(a) for a in sorted(names, key=len, reverse=True)) + r")(?!\w)")
    return lambda text: rx.sub(lambda m: names[m.group(1)], text)


def _walk(value: Any, sub: Callable[[str], str], kind: str) -> Any:
    if isinstance(value, str):
        return sub(value)
    if isinstance(value, list):
        return [_walk(v, sub, kind) for v in value]
    if isinstance(value, dict):
        # A picture's `beats` are ids; a story's are prose.
        return {k: v if k in NOT_PROSE or (k == "beats" and kind == "media") else _walk(v, sub, kind) for k, v in value.items()}
    return value


def check_name(name: str) -> str:
    name = " ".join(str(name).split())
    if not name or len(name) > 60:
        raise RenameError("A name needs between 1 and 60 letters.")
    if re.search(r"[<>{}\[\]\"\\\x00-\x1f:#]", name) or not re.search(r"\w", name):
        raise RenameError(f"{name!r} has characters a name can't use.")
    return name


def rename_people(world_dir: Path, new: dict[str, str], *, by: str = "rename", fresh: bool = False) -> dict[str, str]:
    """`new` is character id -> new name. Returns old name -> new name for those that changed.
    `fresh` is for a world nobody has played: facts are rewritten in place, not retired."""
    b = load_world(world_dir)
    for cid in new:
        if cid not in b.characters:
            raise RenameError(f"There is no character {cid!r}.")
    after = {cid: check_name(new.get(cid) or c.name) for cid, c in b.characters.items()}
    changed = {cid for cid in after if after[cid] != b.characters[cid].name}
    folded = [n.casefold() for n in after.values()]
    for cid in changed:
        if folded.count(after[cid].casefold()) > 1:
            raise RenameError(f"Two people can't both be called {after[cid]}.")
    names = {b.characters[cid].name: after[cid] for cid in changed}
    if not names:
        return {}
    sub = replacer(names)
    for kind in b.entities:
        for path in files.entity_files(world_dir, kind):
            raw = files.read_yaml(path) or {}
            done = _walk(raw, sub, kind)
            if raw.get("id") in changed and kind == "character" and not fresh:
                # Old memories still say the old name; the alias keeps them findable.
                done["aliases"] = list(dict.fromkeys([*(raw.get("aliases") or []), raw["name"]]))
            if done != raw:
                store.save_entity(world_dir, kind, done, by=by)
    for cid, text in b.personas.items():
        store.save_persona(world_dir, cid, sub(text), by=by)
    if b.world is not None:
        raw = files.read_yaml(world_dir / "world.yaml")
        store.save_world(world_dir, _walk(raw, sub, "world"), by=by)
    if fresh:
        if b.facts:
            rows = [{**f, "text": sub(f["text"])} if isinstance(f.get("text"), str) else f for f in b.facts]
            files.write_text_atomic(graph.facts_path(world_dir), "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    else:
        # World truth is append-only: a changed fact retires the old one.
        rows = [{**{k: v for k, v in f.items() if k != "id"}, "text": sub(f["text"]), "retires": f["id"], "source": by}
                for f in graph.live(b.facts) if f.get("id") and isinstance(f.get("text"), str) and sub(f["text"]) != f["text"]]
        if rows:
            graph.append(world_dir, rows)
    return names
