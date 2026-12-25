"""Packs: a zip of entities (or a whole world) that another world can take in.

A `.kwpack` is a zip holding `manifest.json` and the files at the paths they have in a world
folder. Exporting a character takes its character.yaml, persona(s) and portraits, and its memory
folder only when asked. Importing:

- an id that already exists in the target world is renamed (`john` -> `john-2`), and every
  reference inside the pack is rewritten to the new id;
- a reference to something that is neither in the pack nor in the target world is dropped (a
  relationship with someone who isn't there, a schedule block at a place that doesn't exist), and
  the report says so;
- entities are written through `store.save_entity`, so every import is in the change log and
  can be undone one entity at a time.

A world pack is the whole world folder without its derived index and change log, imported as a
new world (renamed if the id is taken).
"""

from __future__ import annotations

import io
import json
import re
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Optional

import yaml

from kworld.world import files, store
from kworld.world.loader import load_world
from kworld.world.schema import KINDS, check_id

FORMAT = 1
MAX_PACK_BYTES = 2 * 1024 ** 3        # what an import request may send (media included)
MAX_UNPACKED_BYTES = 4 * 1024 ** 3    # what a pack may unpack to: a zip bomb stops here
MAX_FILES = 50_000
SKIP_IN_WORLD = re.compile(r"^(index\.sqlite.*|log/.*)$")


class PackError(Exception):
    pass


@dataclass
class Report:
    added: list[dict[str, str]] = field(default_factory=list)      # {kind, id, from}
    renamed: dict[str, str] = field(default_factory=dict)          # old id -> new id
    dropped: list[str] = field(default_factory=list)               # what references were removed
    files: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {"added": self.added, "renamed": self.renamed, "dropped": self.dropped, "files": self.files}


# -- export ---------------------------------------------------------------------------------------


def _entity_files(world_dir: Path, kind: str, eid: str, memories: bool) -> list[Path]:
    main = files.entity_path(world_dir, kind, eid)
    if not main.is_file():
        raise PackError(f"no {kind} {eid!r}")
    if kind == "media":
        # The picture or video itself travels with its entry.
        f = (yaml.safe_load(main.read_text(encoding="utf-8")) or {}).get("file")
        pic = world_dir / "media" / "files" / str(f) if f else None
        return [main] + ([pic] if pic is not None and pic.is_file() else [])
    if kind != "character":
        return [main]
    folder = main.parent
    out = [main]
    for p in sorted(folder.rglob("*")):
        if not p.is_file() or p == main:
            continue
        rel = p.relative_to(folder).as_posix()
        if rel.startswith("memory/") and not memories:
            continue
        if rel == "persona.draft.md":
            continue
        out.append(p)
    return out


def export_entities(world_dir: Path, refs: Iterable[tuple[str, str]], memories: bool = False) -> bytes:
    """Zip the given (kind, id) entities. Returns the pack's bytes."""
    b = load_world(world_dir)
    refs = list(refs)
    if not refs:
        raise PackError("nothing to export")
    buf = io.BytesIO()
    entries = []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for kind, eid in refs:
            if kind not in KINDS:
                raise PackError(f"unknown kind {kind!r}")
            for p in _entity_files(world_dir, kind, eid, memories):
                z.write(p, p.relative_to(world_dir).as_posix())
            entries.append({"kind": kind, "id": eid, "name": b.entities[kind][eid].name if eid in b.entities[kind] else eid})
        z.writestr("manifest.json", json.dumps({
            "format": FORMAT, "type": "entities", "from_world": world_dir.name,
            "made": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "memories": memories, "entities": entries}, indent=2))
    return buf.getvalue()


def export_world(world_dir: Path) -> bytes:
    if not (world_dir / "world.yaml").is_file():
        raise PackError(f"{world_dir.name} is not a world")
    buf = io.BytesIO()
    n = 0
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(world_dir.rglob("*")):
            rel = p.relative_to(world_dir).as_posix()
            if p.is_file() and not SKIP_IN_WORLD.match(rel):
                z.write(p, f"world/{rel}")
                n += 1
        z.writestr("manifest.json", json.dumps({
            "format": FORMAT, "type": "world", "world": world_dir.name, "files": n,
            "made": datetime.now(timezone.utc).isoformat(timespec="seconds")}, indent=2))
    return buf.getvalue()


# -- import ---------------------------------------------------------------------------------------


def _open(data: bytes) -> tuple[zipfile.ZipFile, dict[str, Any]]:
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        manifest = json.loads(z.read("manifest.json"))
    except (zipfile.BadZipFile, KeyError, json.JSONDecodeError) as err:
        raise PackError(f"not a Kairos-World pack ({err})") from None
    if manifest.get("format") != FORMAT:
        raise PackError(f"pack format {manifest.get('format')!r} isn't one this version reads")
    infos = z.infolist()
    if len(infos) > MAX_FILES:
        raise PackError(f"pack holds {len(infos)} files; the most is {MAX_FILES}")
    if sum(i.file_size for i in infos) > MAX_UNPACKED_BYTES:
        raise PackError("pack unpacks to more than 4 GB")
    for name in z.namelist():
        pp = PurePosixPath(name)
        # Windows also reads backslashes as separators and "C:" as a drive, so refuse both.
        if pp.is_absolute() or ".." in pp.parts or "\\" in name or ":" in name or name.startswith("/"):
            raise PackError(f"unsafe path in pack: {name}")
    return z, manifest


def _inside(dest: Path, rel: str) -> Path:
    """`dest / rel`, refused unless it resolves inside `dest` (the last guard against a
    pack writing outside the folder it is unpacked into)."""
    root = dest.resolve()
    target = (dest / rel).resolve()
    if target != root and root not in target.parents:
        raise PackError(f"unsafe path in pack: {rel}")
    return target


def _free_id(eid: str, taken: set[str]) -> str:
    if eid not in taken:
        return eid
    base = re.sub(r"-\d+$", "", eid)
    n = 2
    while f"{base}-{n}"[:64] in taken:
        n += 1
    return f"{base}-{n}"[:64]


def _rewrite(kind: str, data: dict[str, Any], ren: dict[str, str], exists: set[str], kinds_of: dict[str, str],
             report: Report, label: str) -> dict[str, Any]:
    """Point references at renamed ids; drop the ones the target world can't satisfy."""
    def ok(ref: Any, want: str) -> Optional[str]:
        if not isinstance(ref, str) or not ref:
            return None
        new = ren.get(ref, ref)
        if new in exists and kinds_of.get(new) == want:
            return new
        report.dropped.append(f"{label}: {want} {ref!r} isn't in this world")
        return None

    d = dict(data)
    if kind == "character":
        for k in ("home", "location"):
            if d.get(k):
                d[k] = ok(d[k], "location")
                if d[k] is None:
                    d.pop(k)
        sched = []
        for blk in d.get("schedule") or []:
            at = ok(blk.get("at"), "location")
            if at:
                sched.append({**blk, "at": at})
        d["schedule"] = sched
        rels = {}
        for other, rel in (d.get("relationships") or {}).items():
            o = ok(other, "character")
            if o:
                rels[o] = rel
        d["relationships"] = rels
        if d.get("controlled_by"):
            report.dropped.append(f"{label}: was played by profile {d['controlled_by']!r}; now voiced by the model")
            d.pop("controlled_by")
    elif kind == "location":
        if d.get("parent"):
            d["parent"] = ok(d["parent"], "location")
            if d["parent"] is None:
                d.pop("parent")
        d["connections"] = [x for x in (ok(c, "location") for c in d.get("connections") or []) if x]
        d["travel_minutes"] = {ok(k, "location"): v for k, v in (d.get("travel_minutes") or {}).items()
                               if ren.get(k, k) in exists}
        d["travel_minutes"] = {k: v for k, v in d["travel_minutes"].items() if k}
    elif kind == "item":
        for k, want in (("at", "location"), ("held_by", "character")):
            if d.get(k):
                d[k] = ok(d[k], want)
                if d[k] is None:
                    d.pop(k)
    elif kind == "event":
        if d.get("where"):
            d["where"] = ok(d["where"], "location")
            if d["where"] is None:
                d.pop("where")
        d["who"] = [x for x in (ok(c, "character") for c in d.get("who") or []) if x]
    elif kind == "arc":
        if d.get("protagonist"):
            d["protagonist"] = ok(d["protagonist"], "character")
            if d["protagonist"] is None:
                d.pop("protagonist")
        d["cast"] = [x for x in (ok(c, "character") for c in d.get("cast") or []) if x]
    elif kind == "group":
        d["members"] = [x for x in (ok(c, "character") for c in d.get("members") or []) if x]
        if d.get("home"):
            d["home"] = ok(d["home"], "location")
            if d["home"] is None:
                d.pop("home")
    elif kind == "move":
        # Its people and places may not be here. Nobody left means nobody, not everybody.
        who = [x for x in (ok(c, "character") for c in d.get("who") or []) if x]
        if d.get("who") and not who:
            d["off"] = True
        d["who"] = who
        places = [x for x in (ok(c, "location") for c in d.get("places") or []) if x]
        if d.get("places") and not places:
            d["off"] = True
        d["places"] = places
    elif kind == "media":
        links = []
        for ref in d.get("links") or []:
            new = ren.get(ref, ref)
            if new in exists:
                links.append(new)
            else:
                report.dropped.append(f"{label}: link {ref!r} isn't in this world")
        d["links"] = links
        beats = []
        for key in d.get("beats") or []:
            arc, _, idx = str(key).rpartition(":")
            new = ren.get(arc, arc)
            if arc and kinds_of.get(new) == "arc":
                beats.append(f"{new}:{idx}")
            else:
                report.dropped.append(f"{label}: beat {key!r} isn't in this world")
        d["beats"] = beats
    return d


def import_entities(world_dir: Path, data: bytes, *, by: str = "import") -> Report:
    z, manifest = _open(data)
    if manifest.get("type") != "entities":
        raise PackError("this is a world pack; import it as a new world")
    b = load_world(world_dir)
    taken = {e for by_id in b.entities.values() for e in by_id}
    kinds_of = {eid: k for k, by_id in b.entities.items() for eid in by_id}
    report = Report()

    # Read every entity first, so ids can be renamed before any reference is rewritten.
    loaded: list[tuple[str, str, dict[str, Any], str]] = []   # kind, old id, data, its folder in the pack
    for ent in manifest.get("entities") or []:
        kind, eid = ent.get("kind"), ent.get("id")
        if kind not in KINDS or not isinstance(eid, str):
            raise PackError(f"bad entry in manifest: {ent}")
        check_id(eid)
        path = files.entity_path(Path("."), kind, eid).as_posix().lstrip("./")
        try:
            body = yaml.safe_load(z.read(path).decode("utf-8")) or {}
        except KeyError:
            raise PackError(f"the pack lists {kind} {eid!r} but has no {path}") from None
        loaded.append((kind, eid, body, str(PurePosixPath(path).parent)))

    ren: dict[str, str] = {}
    for kind, eid, _, _ in loaded:
        new = _free_id(eid, taken)
        taken.add(new)
        if new != eid:
            ren[eid] = new
            report.renamed[eid] = new
        kinds_of[new] = kind
    exists = set(taken)

    for kind, eid, body, folder in loaded:
        new = ren.get(eid, eid)
        body = _rewrite(kind, {**body, "id": new}, ren, exists, kinds_of, report, f"{kind} {new}")
        if kind == "media" and body.get("file"):
            body["file"] = _import_media_file(z, world_dir, str(body["file"]), new)
            report.files += 1
        store.save_entity(world_dir, kind, body, by=by)
        report.added.append({"kind": kind, "id": new, "from": eid})
        if kind != "character":
            continue
        # Persona, portraits and (if packed) memories travel with a character.
        dest = files.entity_path(world_dir, kind, new).parent
        prefix = folder + "/"
        for name in z.namelist():
            if not name.startswith(prefix) or name.endswith("/") or name == f"{prefix}character.yaml":
                continue
            rel = name[len(prefix):]
            raw = z.read(name)
            if rel == "memory/memories.jsonl":
                raw = _remap_memories(raw, ren)
            target = _inside(dest, rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            report.files += 1
    return report


def _import_media_file(z: zipfile.ZipFile, world_dir: Path, fname: str, media_id: str) -> str:
    """Copy a media entry's file out of the pack; a name already taken gets the entry's id."""
    src = f"media/files/{fname}"
    if src not in z.namelist():
        raise PackError(f"the pack has media {media_id!r} but not its file {fname}")
    dest_dir = world_dir / "media" / "files"
    ext = fname.rsplit(".", 1)[-1] if "." in fname else "bin"
    name = fname if not (dest_dir / fname).exists() else f"{media_id}.{ext}"
    target = _inside(dest_dir, name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(z.read(src))
    return name


def _remap_memories(raw: bytes, ren: dict[str, str]) -> bytes:
    out = []
    for line in raw.decode("utf-8").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("about"):
            r["about"] = [ren.get(a, a) for a in r["about"]]
        if r.get("by") in ren:
            r["by"] = ren[r["by"]]
        out.append(json.dumps(r, ensure_ascii=False))
    return ("\n".join(out) + "\n").encode("utf-8") if out else b""


def import_world(worlds_dir: Path, data: bytes, new_id: Optional[str] = None) -> dict[str, Any]:
    z, manifest = _open(data)
    if manifest.get("type") != "world":
        raise PackError("this is an entities pack; import it into a world")
    wid = new_id or manifest.get("world") or "world"
    check_id(wid)
    taken = {p.name for p in worlds_dir.iterdir()} if worlds_dir.is_dir() else set()
    wid = _free_id(wid, taken)
    dest = worlds_dir / wid
    n = 0
    for name in z.namelist():
        if not name.startswith("world/") or name.endswith("/"):
            continue
        target = _inside(dest, name[len("world/"):])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(z.read(name))
        n += 1
    w = yaml.safe_load((dest / "world.yaml").read_text(encoding="utf-8"))
    if w.get("id") != wid:
        w["id"] = wid
        store.save_world(dest, w, by="import")
    return {"world": wid, "files": n, "renamed_from": manifest.get("world") if manifest.get("world") != wid else None}


def new_world(worlds_dir: Path, wid: str, name: str, timezone_name: str = "UTC") -> Path:
    """An empty world with one place to start in."""
    check_id(wid)
    dest = worlds_dir / wid
    if dest.exists():
        raise PackError(f"a world called {wid!r} already exists")
    dest.mkdir(parents=True)
    store.save_world(dest, {"id": wid, "name": name, "clock": {"mode": "real", "timezone": timezone_name},
                            "start_location": "start"}, by="new")
    store.save_entity(dest, "location", {"id": "start", "name": "The beginning", "kind": "room",
                                          "description": "Where this world starts. Rename it and build from here."}, by="new")
    return dest
