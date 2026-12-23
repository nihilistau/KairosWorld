"""After a scene: what happened, written into the world and into each witness's memory.

This is the "Grapher" step from Remember Me (arXiv 2612.02922), changed for a companion world:

- the model is given the canonical entities and must reuse their ids (names and nicknames are
  mapped back to ids here too, so a slip does not make a duplicate);
- every witness gets their OWN memories of the scene, in their own words, not a shared copy;
- relationship changes are proposals: the engine caps them at +/-3 per scene and writes them.

It runs in the background when the room is idle (see worker.py), never during a reply.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from kworld.chat import scenes
from kworld.llm import ModelClient, ModelError
from kworld.memory import frame
from kworld.memory import store as mstore
from kworld.story import arcs
from kworld.world import files, graph, store
from kworld.world.loader import WorldBundle, load_world

MAX_DELTA = 3
MIN_LINES = 4

SYSTEM = """You keep the records of a living world. You read a scene and write down what it changed.
Reply with ONE JSON object and nothing else:

{
  "recap": "two or three sentences: what happened, in plain past tense, naming people",
  "facts": [{"s": "<id>", "p": "<short_relation>", "o": "<id or short value>", "text": "<one sentence>"}],
  "relationships": [{"from": "<id>", "to": "<id>", "warmth": 0, "trust": 0, "why": "<short>"}],
  "new_names": [{"name": "<a person, place or thing not in the list>", "kind": "character|location|item"}]
}

Rules:
- Use the ids from KNOWN exactly. Map nicknames and shortened names to the right id.
- facts: only lasting things that are now true of the world (who lives where, who owns what,
  plans made, things that changed). Not feelings, not small talk. Empty list if nothing lasting.
- relationships: only if the scene clearly changed how one person feels about another.
  warmth and trust are small changes from -3 to 3.
- Everything is in-world. Nobody is a program or a model."""


def _known(bundle: WorldBundle) -> str:
    lines = []
    for kind in ("character", "location", "item", "group"):
        for e in bundle.entities[kind].values():
            al = f" (also: {', '.join(e.aliases)})" if e.aliases else ""
            lines.append(f"{e.id}: {kind}, {e.name}{al}")
    return "\n".join(lines)


def parse_json(text: str) -> dict[str, Any]:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in the reply")
    return json.loads(text[start:end + 1])


class Resolver:
    """Names, nicknames and ids to canonical ids."""

    def __init__(self, bundle: WorldBundle):
        self.bundle = bundle
        self.names: dict[str, str] = {}
        for by_id in bundle.entities.values():
            for e in by_id.values():
                for n in (e.id, e.name, *e.aliases):
                    self.names.setdefault(n.casefold(), e.id)

    def __call__(self, ref: Any) -> Optional[str]:
        if not isinstance(ref, str):
            return None
        return self.names.get(ref.strip().casefold()) or self.names.get(ref.strip().casefold().replace(" ", "-"))


def apply(world_dir: Path, bundle: WorldBundle, scene: dict[str, Any], witnesses: list[str],
          data: dict[str, Any], at: str, per_witness: bool = True) -> dict[str, int]:
    """Write a parsed extraction into the world. Returns counts of what was written."""
    rid = Resolver(bundle)
    voiced = [w for w in witnesses if w in bundle.characters and not bundle.characters[w].controlled_by]
    counts = {"facts": 0, "memories": 0, "relationships": 0}

    facts = []
    for f in data.get("facts") or []:
        if not isinstance(f, dict):
            continue
        s = rid(f.get("s"))
        p = str(f.get("p", "")).strip().lower().replace(" ", "_")[:40]
        o_raw = f.get("o")
        o = rid(o_raw) or (str(o_raw).strip()[:80] if o_raw else "")
        if s and p and o and not frame.fact_off_frame(bundle, s, p, str(o), str(f.get("text", ""))):
            facts.append({"s": s, "p": p, "o": o, "text": str(f.get("text", ""))[:300], "since": at,
                          "source": f"scene:{scene['id']}"})
    counts["facts"] = len(graph.append(world_dir, facts)) if facts else 0

    recap = str(data.get("recap", "")).strip()
    mem = data.get("memories") or {}
    for w in voiced:
        rows = []
        if recap and not frame.off_frame(recap, about_self=True):
            rows.append({"kind": "scene", "text": recap, "about": [x for x in witnesses if x != w], "how": "saw",
                         "scene": scene["id"], "importance": 2, "at": at,
                         **({} if scene.get("imported") else {"tier": "short"})})
        given = (mem.get(w) or mem.get(bundle.characters[w].name) or []) if per_witness else []
        for m in given if isinstance(given, list) else []:
            if not isinstance(m, dict) or not str(m.get("text", "")).strip():
                continue
            if frame.off_frame(str(m["text"]), about_self=True):
                continue
            kind = m.get("kind") if m.get("kind") in ("fact", "preference", "feeling", "event", "relationship") else "fact"
            about = [x for x in (rid(a) for a in m.get("about") or []) if x]
            try:
                imp = min(4, max(1, int(m.get("importance", 2))))  # 5 (core) is only ever set by a person
            except (TypeError, ValueError):
                imp = 2
            rows.append({"kind": kind, "text": str(m["text"]).strip()[:500], "about": about, "how": "saw",
                         "scene": scene["id"], "importance": imp, "at": at})
        if rows:
            counts["memories"] += len(mstore.append(world_dir, w, rows))

    for r in data.get("relationships") or []:
        if not isinstance(r, dict):
            continue
        a, b = rid(r.get("from")), rid(r.get("to"))
        if not a or not b or a == b or a not in bundle.characters or b not in bundle.characters:
            continue
        if bundle.characters[a].controlled_by:
            continue  # nobody decides how the user feels but the user
        def clamp(v: Any) -> int:
            try:
                return max(-MAX_DELTA, min(MAX_DELTA, int(v)))
            except (TypeError, ValueError):
                return 0
        dw, dt = clamp(r.get("warmth")), clamp(r.get("trust"))
        if not dw and not dt:
            continue
        c = load_world(world_dir).characters[a]
        data_c = c.model_dump(mode="json")
        cur = data_c["relationships"].get(b) or {"label": "", "warmth": 50, "trust": 50, "familiarity": 10, "view": ""}
        cur["warmth"] = max(0, min(100, cur["warmth"] + dw))
        cur["trust"] = max(0, min(100, cur["trust"] + dt))
        cur["familiarity"] = max(0, min(100, cur.get("familiarity", 10) + 1))
        data_c["relationships"][b] = cur
        store.save_entity(world_dir, "character", data_c, by=f"scene:{scene['id']}")
        why = str(r.get("why", "")).strip()
        if why and at:
            from kworld.life import bonds          # the reason shows as "lately" for a few days
            bonds.add(world_dir, a, b, at=at, warmth=dw, trust=dt, why=why, scene=scene["id"], lasting=True)
        counts["relationships"] += 1
    return counts


def _progress_path(world_dir: Path) -> Path:
    return world_dir / "story" / "scenes" / "extracted.json"


def progress(world_dir: Path) -> dict[str, int]:
    p = _progress_path(world_dir)
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    except json.JSONDecodeError:
        return {}


def _mark(world_dir: Path, scene_id: str, n: int) -> None:
    done = progress(world_dir)
    done[scene_id] = n
    files.write_text_atomic(_progress_path(world_dir), json.dumps(done, indent=1) + "\n")


def pending(world_dir: Path, min_lines: int = MIN_LINES) -> list[tuple[dict[str, Any], int]]:
    """Scenes with at least `min_lines` lines not yet extracted (closed scenes: any new line)."""
    done = progress(world_dir)
    out = []
    all_scenes = scenes.all_scenes(world_dir)
    cur = scenes.current(world_dir)
    for sc in all_scenes:
        n = len(scenes.rows(world_dir, sc))
        new = n - done.get(sc["id"], 0)
        is_open = cur is not None and cur["id"] == sc["id"]
        if new >= (min_lines if is_open else 1):
            out.append((sc, n))
    return out


def extract_scene(world_dir: Path, client: ModelClient, scene: dict[str, Any], upto: Optional[int] = None) -> dict[str, int]:
    bundle = load_world(world_dir)
    rows = scenes.rows(world_dir, scene)
    upto = upto if upto is not None else len(rows)
    start = progress(world_dir).get(scene["id"], 0)
    part = rows[start:upto]
    if not part:
        return {}
    names = {c.id: c.name for c in bundle.characters.values()}
    witnesses = sorted(({r["speaker"] for r in part} | set(scene.get("present") or [])) - {scenes.NARRATOR})
    lines = "\n".join(f"({r['text']})" if r["speaker"] == scenes.NARRATOR
                      else f"{names.get(r['speaker'], r['speaker'])}: {r['text']}" for r in part)
    loc = bundle.locations.get(scene.get("location", ""))
    user = (f"KNOWN:\n{_known(bundle)}\n\nWITNESSES: {', '.join(witnesses)}\n"
            f"PLACE: {loc.name if loc else scene.get('location')}\n\nSCENE:\n{lines}")
    live_arcs = arcs.running(bundle.entities.get("arc", {}))
    if live_arcs:
        beats = "\n".join(f"- {a.id}: {a.beats[arcs.current(a)].goal}" for a in live_arcs)
        user += ("\n\nSTORY BEATS waiting to happen (arc id: what should happen):\n" + beats +
                 '\nAdd "beats_done": [arc ids] for any beat this scene clearly made happen; [] if none.')
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
    try:
        reply = client.chat(msgs, temperature=0.2, max_tokens=1200)
        data = parse_json(reply)
    except (ModelError, ValueError) as err:
        raise ExtractError(str(err)) from None
    at = part[-1].get("at") or datetime.now().isoformat()
    # The main points of each exchange are already noted per turn (notes.py); a scene adds its
    # recap, world facts and relationship changes, not another pile of memories.
    counts = apply(world_dir, bundle, scene, witnesses, data, at, per_witness=False)
    if live_arcs:
        counts["beats"] = advance_beats(world_dir, scene, data.get("beats_done"), len(part), at)
    _mark(world_dir, scene["id"], upto)
    return counts


#: A beat can only be reached by a scene with at least this many lines in the part just read.
MIN_BEAT_LINES = 6


def advance_beats(world_dir: Path, scene: dict[str, Any], said: Any, lines: int, at: str) -> int:
    """The engine's check on the reader's claim: the arc must be running, the claim is only ever
    for its current beat, a scene moves an arc on by one beat at most, and only a real scene counts."""
    if not isinstance(said, list) or lines < MIN_BEAT_LINES:
        return 0
    bundle = load_world(world_dir)
    n = 0
    for aid in {a for a in said if isinstance(a, str)}:
        a = bundle.entities.get("arc", {}).get(aid)
        if a is None or a.status != "running" or arcs.current(a) is None:
            continue
        if any(b.scene == scene["id"] for b in a.beats):
            continue
        data = arcs.mark(a.model_dump(mode="json", exclude_none=True), arcs.current(a), True, at, scene["id"])
        store.save_entity(world_dir, "arc", data, by=f"scene:{scene['id']}")
        n += 1
    return n


class ExtractError(Exception):
    pass
