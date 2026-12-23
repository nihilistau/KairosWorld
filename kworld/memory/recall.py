"""Which memories a character has in mind when they speak.

Four shelves, filled in order until the budget runs out:

1. core: importance 5, always (who they are, who their people are)
2. about who is here: memories that name someone present, most important and newest first
3. on topic: memories sharing rare words with the last few lines of the scene
4. lately: the latest scene recaps and diary entries

Lexical overlap is deliberately plain (Kairos measured that a rare-word floor beats loose
semantic matches for a companion's recall). Embeddings can be added to the index later.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

STOP = set("""a about above after again against all am an and any are as at be because been before being
below between both but by can could did do does doing down during each few for from further had has have
having he her here hers herself him himself his how i if in into is it its itself just me more most my
myself no nor not now of off on once only or other our ours ourselves out over own same she should so some
such than that the their theirs them themselves then there these they this those through to too under
until up very was we were what when where which while who whom why will with would you your yours yourself
yourselves im youre dont its thats ive id ill also really like get got go going know think want yeah okay
oh well one still bit lot much even back""".split())


def words(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9']+", text.lower()):
        w = w.strip("'")
        if len(w) < 3 or w in STOP:
            continue
        if w.endswith("s") and len(w) > 4 and not w.endswith("ss"):
            w = w[:-1]
        out.append(w)
    return out


def select(live: list[dict[str, Any]], present: list[str], recent_text: str, budget_chars: int = 3000,
           self_id: str | None = None) -> list[dict[str, Any]]:
    chosen: list[dict[str, Any]] = []
    seen: set[str] = set()
    used = 0

    def take(rows: list[dict[str, Any]]) -> None:
        nonlocal used
        for r in rows:
            if r["id"] in seen:
                continue
            cost = len(r.get("text", "")) + 8
            if used + cost > budget_chars:
                continue
            chosen.append(r)
            seen.add(r["id"])
            used += cost

    usable = [r for r in live if r.get("kind") not in ("retire",)]
    newest = sorted(usable, key=lambda r: r.get("at", ""), reverse=True)

    take([r for r in newest if int(r.get("importance", 2)) >= 5])

    here = set(present) - ({self_id} if self_id else set())
    about_here = [r for r in newest if here & set(r.get("about", [])) and r.get("kind") not in ("scene", "diary")]
    take(sorted(about_here, key=lambda r: -int(r.get("importance", 2)))[:30])

    q = Counter(words(recent_text))
    if q:
        df = Counter(w for r in usable for w in set(words(r.get("text", ""))))
        n = max(1, len(usable))
        scored = []
        for r in usable:
            ws = set(words(r.get("text", "")))
            s = sum(math.log(1 + n / df[w]) for w in ws if w in q and df[w] <= max(2, n * 0.2))
            if s > 0:
                scored.append((s + 0.3 * int(r.get("importance", 2)), r))
        scored.sort(key=lambda x: -x[0])
        take([r for _, r in scored[:12]])

    take([r for r in newest if r.get("kind") in ("scene", "diary", "story")][:4])
    return chosen


def render(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return ""
    lines = []
    for r in sorted(rows, key=lambda r: r.get("at", "")):
        day = r.get("at", "")[:10]
        tag = {"scene": "Earlier", "diary": "Diary", "story": "Us so far"}.get(r.get("kind", ""), "")
        prefix = f"({day}{', ' + tag if tag else ''}) " if day else ""
        lines.append(f"- {prefix}{r['text']}")
    return "# What you remember\n" + "\n".join(lines)


# -- the layered memory block (what a character has in mind for one reply) ---------------------

#: shares of the memory budget for each layer, in the order they are written
SHARES = {"summary": 0.30, "known": 0.15, "today": 0.25, "related": 0.30}
MAX_FACTS = 14
MAX_TODAY = 12
MAX_RELATED = 8


def _fit(lines: list[str], budget: int) -> list[str]:
    out, used = [], 0
    for line in lines:
        if used + len(line) + 1 > budget:
            continue
        out.append(line)
        used += len(line) + 1
    return out


def _fact_line(f: dict[str, Any], names: dict[str, str]) -> str:
    text = str(f.get("text") or "").strip()
    if text:
        return f"- {text}"
    return f"- {names.get(f['s'], f['s'])} {str(f['p']).replace('_', ' ')} {names.get(f['o'], f['o'])}."


def layers(world_dir, speaker_id: str, present: list[str], prompt_text: str, recent_text: str,
           budget_chars: int, now, names: dict[str, str] | None = None) -> tuple[str, list[str]]:
    """The memory part of a prompt, in four layers:

    1. "Your life so far": the long-term summary (consolidate.py), or the latest chapter.
    2. "What you know": world-graph facts this character knows, about themselves or who is here.
    3. "Earlier today": short-term memories, the main points of today's exchanges.
    4. "This brings to mind": long-term memories that relate to what was just said (rare words
       in common, weighted by how strongly each is still held) plus core memories.

    Returns the text and the ids of the long-term memories recalled (their decay clock resets).
    """
    from kworld.memory import decay, knowledge
    from kworld.memory import store as mstore

    names = names or {}
    live = mstore.load(world_dir, speaker_id).live()
    led = decay.ledger(world_dir, speaker_id)
    parts: list[str] = []
    recalled: list[str] = []

    summ = [r for r in live if r.get("summary")] or [r for r in live if r.get("kind") == "story"]
    if summ:
        top = max(summ, key=lambda r: r.get("at", ""))
        parts.append("# Your life so far\n" + top["text"][: int(budget_chars * SHARES["summary"])])

    here = set(present) | {speaker_id}
    facts = [f for f in knowledge.known_by(world_dir, speaker_id) if f.get("s") in here or f.get("o") in here]
    facts.sort(key=lambda f: str(f.get("since", "")), reverse=True)
    fl = _fit([_fact_line(f, names) for f in facts[:MAX_FACTS]], int(budget_chars * SHARES["known"]))
    if fl:
        parts.append("# What you know\n" + "\n".join(fl))

    short = sorted((r for r in live if r.get("tier") == "short"), key=lambda r: r.get("at", ""))
    tl = _fit([f"- {r['text']}" for r in short[-MAX_TODAY:]], int(budget_chars * SHARES["today"]))
    if tl:
        parts.append("# Earlier today\n" + "\n".join(tl))

    longs = [r for r in live if r.get("tier") != "short" and not r.get("summary") and r.get("kind") != "retire"]
    held = {r["id"]: decay.strength(r, now, led.get(r["id"])) for r in longs}
    q = Counter(words(prompt_text) * 2 + words(recent_text))
    scored: list[tuple[float, dict[str, Any]]] = []
    if q:
        df = Counter(w for r in longs for w in set(words(r.get("text", ""))))
        n = max(1, len(longs))
        for r in longs:
            ws = set(words(r.get("text", "")))
            rel = sum(q[w] * math.log(1 + n / df[w]) for w in ws if w in q and df[w] <= max(2, n * 0.25))
            if rel > 0 and held[r["id"]] >= decay.FADED:
                scored.append((rel * (0.4 + held[r["id"]]) + 0.2 * int(r.get("importance", 2)), r))
    scored.sort(key=lambda x: -x[0])
    pick = [r for _, r in scored[:MAX_RELATED]]
    core = [r for r in longs if int(r.get("importance", 2)) >= 5 and r not in pick]
    about = [r for r in longs if (set(present) - {speaker_id}) & set(r.get("about", []))
             and held[r["id"]] >= 0.5 and r not in pick and r not in core]
    about.sort(key=lambda r: -held[r["id"]])
    chosen = core + pick + about[:3]          # priority order: what must stay comes first
    budget = int(budget_chars * SHARES["related"])
    used = 0
    kept: list[tuple[dict[str, Any], str]] = []
    for r in chosen:                          # fit by priority...
        day = str(r.get("at", ""))[:10]
        line = f"- ({day}) {r['text']}" if day else f"- {r['text']}"
        if used + len(line) > budget:
            continue
        kept.append((r, line))
        used += len(line)
    rl = []
    for r, line in sorted(kept, key=lambda x: x[0].get("at", "")):   # ...then read in time order
        rl.append(line)
        recalled.append(r["id"])
    if rl:
        parts.append("# This brings to mind\n" + "\n".join(rl))
    return "\n\n".join(parts), recalled
