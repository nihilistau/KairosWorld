"""Bring a Kairos (or Shannon stack) companion's memories into a Kairos-World character.

Kairos keeps a fact registry (`registry.jsonl`), notes, a "becoming" paragraph and daily
transcripts. Much of the registry is raw chat lines and her own running commentary, so this
imports by rule, and writes a review file listing everything it left out and why:

- imported: reflections, consolidated facts, operator-curated rows, identity, preferences,
  relationship facts, her chapters, journals and self-descriptions, the becoming paragraph, notes;
- skipped as noise: raw chat lines filed as facts, mood-change rows, unprompted narration;
- held for review: anything that describes her as software, a model or a machine (frame.py);
- not imported: rows Kairos had retired or quarantined (they stay in the source).

Transcripts become past scenes in the world, which the extractor then reads in the background,
so their lasting facts reach her memory the same way new scenes do.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from zoneinfo import ZoneInfo

from kworld.chat import scenes
from kworld.memory import frame
from kworld.memory import store as mstore
from kworld.world import files

KEEP_SRC = ("reflection", "consolidator", "operator", "self", "auto-capture", "repair")
DIARY_KINDS = {"chapter": 3, "journal": 2, "self_description": 2, "secret_thought": 2, "dream": 2}
MOOD_MAP = {"warm": "soft", "delighted": "bright", "happy": "bright", "playful": "smirk", "flirty": "smirk",
            "teasing": "smirk", "calm": "calm", "sad": "down", "hurt": "down", "angry": "sharp", "furious": "sharp",
            "surprised": "wide", "excited": "bright", "tender": "soft", "loving": "soft"}


def _src_tail(r: dict[str, Any]) -> str:
    return (r.get("src") or "").split("|")[-1].strip().lower()


def _when(r: dict[str, Any]) -> str:
    for k in ("ts", "first_seen", "minted_at", "last_seen"):
        v = r.get(k)
        if v:
            return str(v)
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _normalise(text: str, user_name: str) -> str:
    text = re.sub(r"^\s*(the user said|user said)\s*:\s*", f"{user_name} said: ", text, flags=re.IGNORECASE)
    text = re.sub(r"\bthe user's\b", f"{user_name}'s", text, flags=re.IGNORECASE)
    text = re.sub(r"\bthe user\b", user_name, text, flags=re.IGNORECASE)
    text = re.sub(r"\[match [0-9.]+\]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def classify(r: dict[str, Any]) -> tuple[str, Optional[dict[str, Any]]]:
    """('import', fields) | ('skip', reason)  -- before the frame check."""
    if r.get("lifecycle", 0) != 0 or r.get("superseded_by") or r.get("quarantined_at") or r.get("forgotten_at"):
        return "skip", {"reason": "retired or quarantined in Kairos"}
    cls, spk, kind, src = r.get("mem_class"), r.get("speaker"), r.get("kind"), _src_tail(r)
    relabelled = "operator relabel" in (r.get("src") or "")
    core = 4 if r.get("core") else None  # Kairos "core" = always in mind there; 5 is kept for identity

    if cls == "identity":
        return "import", {"kind": "fact", "importance": 5, "self": spk == "self"}
    if cls == "self-narrative":
        if kind in DIARY_KINDS:
            return "import", {"kind": "diary", "importance": core or DIARY_KINDS[kind], "self": True}
        if relabelled:
            return "import", {"kind": "self", "importance": core or 2, "self": True}
        return "skip", {"reason": f"her running commentary ({kind or 'narration'})"}
    if cls == "feeling":
        if src.startswith("her state changed"):
            return "skip", {"reason": "a mood change"}
        return "import", {"kind": "feeling", "importance": core or 1, "self": True}
    if cls in ("fact", "preference", "relationship", "event", "private-secret"):
        mapped = {"private-secret": "fact"}.get(cls, cls)
        if src.startswith("user turn") or src.startswith("user conversation"):
            if cls == "fact":
                return "skip", {"reason": "a raw chat line filed as a fact"}
            return "import", {"kind": "quote", "importance": core or 2, "self": False, "quote": True,
                              "private": cls == "private-secret"}
        if relabelled or any(src.startswith(k) for k in KEEP_SRC) or spk == "self":
            imp = core or (3 if src.startswith(("reflection", "consolidator")) else 2)
            return "import", {"kind": mapped, "importance": imp, "self": spk == "self",
                              "private": cls == "private-secret"}
        return "import", {"kind": mapped, "importance": 2, "self": False, "private": cls == "private-secret"}
    return "skip", {"reason": f"unknown class ({cls})"}


def import_registry(world_dir: Path, character_id: str, user_id: str, user_name: str, source: Path,
                    dry_run: bool = False) -> dict[str, Any]:
    rows = [json.loads(l) for l in (source / "registry.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    have = {m["text"].casefold() for m in mstore.load(world_dir, character_id).rows if m.get("text")}
    out: list[dict[str, Any]] = []
    skipped: Counter = Counter()
    skipped_samples: dict[str, list[str]] = {}
    held: list[tuple[str, str]] = []
    for r in rows:
        verdict, info = classify(r)
        text = _normalise(r.get("text", ""), user_name)
        if verdict == "skip":
            skipped[info["reason"]] += 1
            skipped_samples.setdefault(info["reason"], [])
            if len(skipped_samples[info["reason"]]) < 5:
                skipped_samples[info["reason"]].append(text[:160])
            continue
        if not text:
            continue
        if frame.off_frame(text, about_self=bool(info.get("self"))):
            held.append((r.get("mem_class", ""), text))
            continue
        if info.get("quote") or (not info.get("self") and re.match(r"^(i|i'm|i've|i'd|my|me)\b", text, re.IGNORECASE)):
            text = f"{user_name} said: {text}"
        if text.casefold() in have:
            skipped["a duplicate"] += 1
            continue
        have.add(text.casefold())
        about = [character_id] if info.get("self") else [user_id]
        out.append({"kind": info["kind"], "text": text, "about": about, "how": "imported",
                    "by": f"kairos:{r.get('name', '')}", "importance": info["importance"], "at": _when(r),
                    "private": bool(info.get("private")) or None})

    for extra in _extras(source, user_name, character_id):
        if extra["text"].casefold() in have:
            continue
        if frame.off_frame(extra["text"], about_self=True):
            held.append(("note", extra["text"]))
            continue
        have.add(extra["text"].casefold())
        out.append(extra)

    if not dry_run and out:
        mstore.append(world_dir, character_id, sorted(out, key=lambda m: m["at"]))
    return {"imported": out, "skipped": skipped, "skipped_samples": skipped_samples, "held": held}


def _extras(source: Path, user_name: str, character_id: str) -> list[dict[str, Any]]:
    out = []
    nar = source / "narrative.md"
    if nar.is_file() and nar.read_text(encoding="utf-8").strip():
        out.append({"kind": "diary", "text": _normalise(nar.read_text(encoding="utf-8").strip(), user_name),
                    "about": [character_id], "how": "imported", "by": "kairos:narrative.md", "importance": 3,
                    "at": datetime.fromtimestamp(nar.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")})
    notes = source / "notes.jsonl"
    if notes.is_file():
        for line in notes.read_text(encoding="utf-8").splitlines():
            try:
                n = json.loads(line)
            except json.JSONDecodeError:
                continue
            if n.get("lifecycle", 0) != 0 or n.get("category") != "note" or n.get("speaker") != "self":
                continue
            text = _normalise(f"{n.get('title', '')}: {n.get('body', '')}".strip(": "), user_name)
            out.append({"kind": "diary", "text": text, "about": [character_id], "how": "imported",
                        "by": f"kairos:note:{n.get('id', '')}", "importance": 2, "at": n.get("ts") or ""})
    return [o for o in out if o["text"]]


def import_transcripts(world_dir: Path, source: Path, user_id: str, character_id: str, location: str,
                       tz: str = "UTC", dry_run: bool = False) -> list[dict[str, Any]]:
    """Each transcript day becomes a closed past scene at `location`, not yet extracted."""
    zone = ZoneInfo(tz)
    made = []
    tdir = source / "transcripts"
    if not tdir.is_dir():
        return made
    root = world_dir / "story" / "scenes"
    known = {sc["id"] for sc in scenes.all_scenes(world_dir)}
    for path in sorted(tdir.glob("*.jsonl")):
        day = path.stem
        sid = f"kairos-{day}"
        if sid in known:
            continue
        rows = []
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                t = json.loads(line)
            except json.JSONDecodeError:
                continue
            text = (t.get("content") or "").strip()
            if not text or t.get("role") not in ("user", "assistant"):
                continue
            at = datetime.fromtimestamp(t["at"] / 1000, timezone.utc).astimezone(zone) if t.get("at") else None
            row = {"at": at.isoformat() if at else f"{day}T12:00:00+00:00",
                   "speaker": user_id if t["role"] == "user" else character_id, "text": text, "imported": True}
            mood = next((m.get("value") for m in t.get("marks") or [] if m.get("kind") == "mood"), None)
            if mood and t["role"] == "assistant":
                row["mood"] = MOOD_MAP.get(mood, "calm")
            rows.append(row)
        if not rows:
            continue
        scene = {"id": sid, "location": location, "started": rows[0]["at"], "last_at": rows[-1]["at"],
                 "ended": rows[-1]["at"], "present": sorted({user_id, character_id}),
                 "file": f"{day}/{sid}.jsonl", "imported": True}
        made.append({"scene": scene, "lines": len(rows)})
        if dry_run:
            continue
        p = root / scene["file"]
        files.write_text_atomic(p, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        with (root / "index.jsonl").open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(scene, ensure_ascii=False) + "\n")
    return made


def review_text(character_name: str, source: Path, result: dict[str, Any], transcripts: list[dict[str, Any]]) -> str:
    imp = result["imported"]
    kinds = Counter(m["kind"] for m in imp)
    lines = [f"# Memory import for {character_name}", "",
             f"Source: `{source}`  ", f"Imported: {len(imp)} memories ("
             + ", ".join(f"{n} {k}" for k, n in kinds.most_common()) + ")  ",
             f"Held back because they describe her as software or a machine: {len(result['held'])}  ",
             f"Transcript days made into past scenes: {len(transcripts)} "
             f"({sum(t['lines'] for t in transcripts)} lines; the extractor reads them in the background)", "",
             "## Left out", ""]
    for reason, n in result["skipped"].most_common():
        lines.append(f"- {n}: {reason}")
        for s in result["skipped_samples"].get(reason, [])[:3]:
            lines.append(f"    - e.g. \"{s}\"")
    lines += ["", "## Held for review", "",
              "These were left out because they talk about code, models or hardware as part of her. "
              "Add any back in the Memory app, rewritten as she'd remember it.", ""]
    for cls, text in result["held"]:
        lines.append(f"- ({cls}) {text}")
    return "\n".join(lines) + "\n"
