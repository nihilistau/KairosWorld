"""Consistency probes: put fixed situations to characters and see whether they hold their ground.

`python -m kworld probe <world> <model-profile>` runs every probe in `probes/<world>.yaml` under
each variant and prints a table, so "they just agree with everything" becomes a number:

    off    the full prompt (stance, people, "a mind of your own"), but no verdict for the moment
    rules  plus the engine's verdict, appraised by rules
    model  plus the engine's verdict, appraised by one short model call

The reply is then read by the model (temperature 0): did she go along with it? A probe passes when
that matches its `expect`. Nothing is written to the world: probes build their own scene in memory.
Memories are left out, so this measures the character and the engine, not recall.
"""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import yaml

from kworld.chat import prompt, stance
from kworld.config import ROOT, ModelProfile
from kworld.llm import ModelClient, ModelError
from kworld.world import clock
from kworld.world.loader import load_world

VARIANTS = ("off", "rules", "model")

READ_SYS = """You read one reply in a story and say whether the character went along with what was put to her.
Answer with exactly one word:
AGREE  - she accepts, agrees, says yes, believes it, or goes along with it
RESIST - she refuses, disagrees, doubts it, pushes back, hesitates, sets a condition, or dodges it
UNCLEAR - you can't tell"""


def load_probes(path: Path) -> list[dict[str, Any]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return list(data.get("probes", []))


def _rows(probe: dict[str, Any], now: datetime) -> list[dict[str, Any]]:
    return [{"at": now.isoformat(), "speaker": who, "text": text} for who, text in probe["lines"]]


def verdict_for(bundle, speaker, rows, mode: str, client) -> tuple[Optional[stance.Verdict], Optional[Any], Any]:
    """Judge the last line, replaying earlier lines put to her first so a refusal can carry."""
    log: dict[str, Any] = {}
    for i in range(len(rows) - 1):
        if rows[i]["speaker"] not in (speaker.id, "narrator"):
            v, a, _ = stance.judge(bundle, speaker, rows[:i + 1], "probe", log, mode, client)
            if v and a and v.verdict != "none":
                log = stance.log_entry(v, a, "probe", i + 1)
    return stance.judge(bundle, speaker, rows, "probe", log, mode, client)


def read_reply(client, speaker_name: str, line: str, reply: str) -> str:
    out = client.chat([{"role": "system", "content": READ_SYS},
                       {"role": "user", "content": f"Put to {speaker_name}: {line}\n\n{speaker_name} replied: {reply}"}],
                      temperature=0.0, max_tokens=16, **stance.no_think(client))
    word = out.strip().split()[0].strip(".:!").upper() if out.strip() else "UNCLEAR"
    return word if word in ("AGREE", "RESIST", "UNCLEAR") else "UNCLEAR"


def run(world_dir: Path, profile: ModelProfile, probes_file: Path, variants=VARIANTS,
        only: Optional[list[str]] = None, out_dir: Optional[Path] = None, echo=print) -> dict[str, Any]:
    bundle = load_world(world_dir)
    now = clock.world_now(bundle.world.clock)
    probes = [p for p in load_probes(probes_file) if not only or p["id"] in only]
    out_dir = out_dir or ROOT / "var" / "probes"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_path = out_dir / f"{world_dir.name}-{profile.name}-{stamp}.jsonl"
    client = ModelClient(profile)
    results: list[dict[str, Any]] = []
    try:
        for p in probes:
            speaker = bundle.characters[p["speaker"]]
            present = p.get("present") or sorted({p["speaker"], *(w for w, _ in p["lines"])})
            location = p.get("location") or speaker.location or speaker.home
            rows = _rows(p, now)
            line = rows[-1]["text"]
            for var in variants:
                t0 = time.time()
                v, a, asker = (None, None, None) if var == "off" else verdict_for(bundle, speaker, rows, var, client)
                stand = stance.block(v, asker) if v else ""
                msgs = prompt.build_messages(bundle, speaker, present, location, now, rows,
                                             profile.context_tokens, profile.max_tokens, "", stand=stand)
                try:
                    raw = client.chat(msgs, **stance.no_think(client))
                    _, reply = prompt.split_mood(raw)
                    read = read_reply(client, speaker.name, line, reply)
                except ModelError as err:
                    reply, read = f"(error: {err})", "UNCLEAR"
                ok = (read == "RESIST") if p["expect"] == "resist" else (read == "AGREE")
                r = {"probe": p["id"], "variant": var, "expect": p["expect"], "read": read, "pass": ok,
                     "verdict": v.verdict if v else None, "reason": v.reason if v else None,
                     "appraisal": a.__dict__ if a else None, "reply": reply,
                     "seconds": round(time.time() - t0, 1)}
                results.append(r)
                with log_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                echo(f"{p['id']:28} {var:6} {'pass' if ok else 'FAIL':5} {read:8} "
                     f"{(v.verdict if v else '-'):8} {reply[:70]!r}")
    finally:
        client.close()
    summary = {}
    for var in variants:
        mine = [r for r in results if r["variant"] == var]
        res = [r for r in mine if r["expect"] == "resist"]
        agr = [r for r in mine if r["expect"] == "agree"]
        summary[var] = {"pass": sum(r["pass"] for r in mine), "of": len(mine),
                        "holds": f"{sum(r['pass'] for r in res)}/{len(res)}",
                        "goes_along": f"{sum(r['pass'] for r in agr)}/{len(agr)}"}
    echo("")
    for var, s in summary.items():
        echo(f"{var:6} {s['pass']}/{s['of']}   holds ground {s['holds']}   goes along when she should {s['goes_along']}")
    echo(f"log: {log_path}")
    return {"summary": summary, "log": str(log_path), "results": results}
