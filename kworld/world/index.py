"""The SQLite index: derived from the world's files, never the truth.

Rebuilt whole by `rebuild_index` (a few hundred entities takes milliseconds), so it can be
deleted any time. It gives the app fast search by name and alias, the location tree, and the
world facts as a queryable table.
"""

from __future__ import annotations

import json
import os
import threading
import sqlite3
from typing import Iterator
from contextlib import contextmanager
from pathlib import Path

from kworld.world.loader import WorldBundle

SCHEMA = """
CREATE TABLE entities (id TEXT PRIMARY KEY, kind TEXT NOT NULL, name TEXT NOT NULL, parent TEXT, data TEXT NOT NULL);
CREATE TABLE aliases (alias TEXT NOT NULL, id TEXT NOT NULL);
CREATE INDEX aliases_alias ON aliases(alias);
CREATE TABLE facts (n INTEGER PRIMARY KEY, s TEXT NOT NULL, p TEXT NOT NULL, o TEXT NOT NULL,
                    since TEXT, retired TEXT, source TEXT, data TEXT NOT NULL);
CREATE INDEX facts_s ON facts(s);
CREATE INDEX facts_o ON facts(o);
CREATE TABLE relationships (src TEXT NOT NULL, dst TEXT NOT NULL, label TEXT, warmth INTEGER, trust INTEGER,
                            familiarity INTEGER, view TEXT, PRIMARY KEY (src, dst));
CREATE VIRTUAL TABLE search USING fts5(id UNINDEXED, kind UNINDEXED, text);
"""


def index_path(world_dir: Path) -> Path:
    return world_dir / "index.sqlite"


_LOCK = threading.Lock()


def rebuild_index(bundle: WorldBundle) -> Path:
    """Rebuild into a private temp file, then swap it in. Requests run in threads, so two
    rebuilds can overlap: the lock keeps them from sharing a temp file or swapping at once."""
    with _LOCK:
        return _rebuild(bundle)


def _rebuild(bundle: WorldBundle) -> Path:
    path = index_path(bundle.path)
    tmp = path.with_suffix(f".sqlite.{os.getpid()}-{threading.get_ident()}.tmp")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    try:
        con.executescript(SCHEMA)
        for kind, by_id in bundle.entities.items():
            for e in by_id.values():
                data = e.model_dump(mode="json")
                parent = getattr(e, "parent", None)
                con.execute("INSERT INTO entities VALUES (?,?,?,?,?)", (e.id, kind, e.name, parent, json.dumps(data)))
                for a in {e.name, *e.aliases}:
                    con.execute("INSERT INTO aliases VALUES (?,?)", (a.casefold(), e.id))
                text = " ".join(str(v) for k, v in data.items()
                                if k in ("name", "aliases", "summary", "description", "traits", "likes", "tags", "notes"))
                if kind == "character":
                    text += " " + bundle.personas.get(e.id, "")
                con.execute("INSERT INTO search VALUES (?,?,?)", (e.id, kind, text))
                if kind == "character":
                    for dst, r in e.relationships.items():  # type: ignore[attr-defined]
                        con.execute("INSERT INTO relationships VALUES (?,?,?,?,?,?,?)",
                                    (e.id, dst, r.label, r.warmth, r.trust, r.familiarity, r.view))
        for n, f in enumerate(bundle.facts, 1):
            con.execute("INSERT INTO facts VALUES (?,?,?,?,?,?,?,?)",
                        (n, str(f.get("s", "")), str(f.get("p", "")), str(f.get("o", "")),
                         f.get("since"), f.get("retired"), f.get("source"), json.dumps(f)))
        con.commit()
    finally:
        con.close()
    tmp.replace(path)
    return path


@contextmanager
def open_index(world_dir: Path) -> Iterator[sqlite3.Connection]:
    """A read connection that is closed afterwards. (`with sqlite3.connect()` only commits;
    an open handle on Windows can make the next rebuild's swap fail.)"""
    con = sqlite3.connect(index_path(world_dir))
    con.row_factory = sqlite3.Row
    try:
        yield con
    finally:
        con.close()


def stale(world_dir: Path) -> bool:
    """Missing, or older than the last logged write (every write goes through the store's log)."""
    idx = index_path(world_dir)
    if not idx.is_file():
        return True
    log = world_dir / "log" / "changes.jsonl"
    return log.is_file() and log.stat().st_mtime > idx.stat().st_mtime


def resolve_name(world_dir: Path, name: str) -> list[str]:
    """Ids whose name or alias is exactly `name` (case-insensitive)."""
    with open_index(world_dir) as con:
        return [r["id"] for r in con.execute("SELECT DISTINCT id FROM aliases WHERE alias = ?", (name.casefold(),))]


def search(world_dir: Path, query: str, limit: int = 20) -> list[dict[str, str]]:
    terms = " ".join(f'"{t}"' for t in query.replace('"', " ").split() if t)
    if not terms:
        return []
    with open_index(world_dir) as con:
        rows = con.execute("SELECT id, kind FROM search WHERE search MATCH ? ORDER BY rank LIMIT ?", (terms, limit))
        return [{"id": r["id"], "kind": r["kind"]} for r in rows]
