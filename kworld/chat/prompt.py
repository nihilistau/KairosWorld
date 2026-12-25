"""Build what one character is given before they speak.

The order is fixed so the start of the prompt changes as rarely as possible and stays in the
model server's cache: persona (rarely changes), who they are with (changes when people come
and go), the moment (changes each turn), then the scene's recent lines.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from kworld.chat import stance as stance_mod
from kworld.chat.scenes import NARRATOR
from kworld.story import arcs
from kworld.world import moves, wish
from kworld.world.loader import WorldBundle, location_path
from kworld.world.schema import Character
from kworld.world.state import MOODS

#: About four characters a token; the history gets what is left of this after the system part.
CHARS_PER_TOKEN = 4


def part_of_day(t: datetime) -> str:
    h = t.hour
    if h < 5:
        return "the middle of the night"
    if h < 12:
        return "morning"
    if h < 17:
        return "afternoon"
    if h < 21:
        return "evening"
    return "night"


def say_time(t: datetime) -> str:
    hour = t.strftime("%I").lstrip("0") or "12"
    return f"{t.strftime('%A')} {t.day} {t.strftime('%B')}, {hour}:{t.strftime('%M')} {t.strftime('%p').lower()}"


def _who(bundle: WorldBundle, speaker: Character, other_id: str, doing: str = "") -> str:
    """Who is here. How she feels about them is in "The people in your life"; someone she has no
    relationship with gets their summary here instead."""
    other = bundle.characters.get(other_id)
    if other is None:
        return ""
    rel = speaker.relationships.get(other_id)
    bits = [other.name]
    if rel and rel.label:
        bits.append(f"your {rel.label}")
    line = ", ".join(bits)
    details = []
    if doing and not doing.startswith("with "):
        details.append(f"Right now: {doing}.")
    if rel is None:
        if other.summary:
            details.append(other.summary)
        details.append("You don't really know them.")
    return f"- {line}." + (" " + " ".join(details) if details else "")


def _elsewhere(bundle: WorldBundle, speaker: Character, present: list[str], where: dict) -> str:
    """Where the people the speaker knows are, when they aren't here. Only what she'd know:
    people she has a relationship with."""
    lines = []
    for cid in speaker.relationships:
        w = where.get(cid)
        c = bundle.characters.get(cid)
        if c is None or w is None or cid in present:
            continue
        loc = bundle.locations.get(w.location)
        place = loc.name if loc else w.location
        lines.append(f"- {c.name}: {place}" + (f", {w.doing}" if w.doing else "") + ".")
    return ("# Where the others probably are\n" + "\n".join(lines)) if lines else ""


def system_prompt(bundle: WorldBundle, speaker: Character, present: list[str], location_id: str,
                  now: datetime, memories: str = "", where: dict | None = None, extra: str = "",
                  stand: str = "") -> str:
    """`stand` is the engine's verdict on what was just put to her (chat/stance.py). It goes
    last, nearest the reply, because it's the part a small model must not lose."""
    where = where or {}
    persona = bundle.personas.get(speaker.id, "").strip() or f"# {speaker.name}\n\n{speaker.summary}"
    loc = bundle.locations.get(location_id)
    trail = [bundle.locations[x].name for x in location_path(bundle, location_id) if x in bundle.locations]
    place = " > ".join(trail[1:] or trail)
    others = [p for p in present if p != speaker.id]

    parts = [persona]
    card = []
    if speaker.traits:
        card.append("Traits: " + ", ".join(speaker.traits) + ".")
    if speaker.likes:
        card.append("Likes: " + ", ".join(speaker.likes) + ".")
    if speaker.dislikes:
        card.append("Dislikes: " + ", ".join(speaker.dislikes) + ".")
    if card:
        parts.append("\n".join(card))
    held = stance_mod.stance_block(speaker)
    if held:
        parts.append(held)
    life = stance_mod.people_block(bundle, speaker)
    if life:
        parts.append(life)

    people = [_who(bundle, speaker, o, getattr(where.get(o), "doing", "")) for o in others]
    parts.append("# Who is here\n" + ("\n".join(p for p in people if p) if people else "You are on your own."))
    away = _elsewhere(bundle, speaker, present, where)
    if away:
        parts.append(away)
    if memories:
        parts.append(memories)

    moment = [f"# Right now\nIt is {say_time(now)}, {part_of_day(now)}. You are in {place}."]
    mine = getattr(where.get(speaker.id), "doing", "")
    if mine and not mine.startswith("with "):
        moment.append(f"You are {mine}.")
    if loc and loc.description:
        moment.append(loc.description)
    changed = wish.sense(bundle.path, bundle, location_id, present)
    if changed:
        moment.append(changed)
    parts.append(" ".join(moment))
    if extra:
        parts.append(extra)
    heading = arcs.steering(bundle.entities.get("arc", {}), speaker.id)
    if heading:
        parts.append(heading)

    own = moves.prompt_block(bundle, speaker.id, location_path(bundle, location_id))
    if own:
        parts.append(own)

    parts.append(
        "# How you reply\n"
        f"You are {speaker.name}. Reply as yourself only: what you say, and briefly what you do. "
        "Never write anyone else's words or actions. Talk like a real person in a real conversation, "
        "usually a few sentences. "
        "You have a mind of your own: you don't just agree with whoever spoke last. If something "
        "goes against what you want, what you think, or someone you care about, say so, and don't "
        "cave because you're pushed. "
        f"Begin every reply with your mood as a tag, one of: {', '.join(f'[mood: {m}]' for m in MOODS)}."
    )
    if stand:
        parts.append(stand)
    return "\n\n".join(parts)


def history_messages(bundle: WorldBundle, speaker: Character, rows: list[dict[str, Any]],
                     budget_chars: int) -> list[dict[str, str]]:
    """Scene rows as chat turns, newest kept first until the budget runs out."""
    speakers = {r["speaker"] for r in rows if r.get("speaker") not in (speaker.id, NARRATOR)}
    name_them = len(speakers) > 1
    out: list[dict[str, str]] = []
    used = 0
    for r in reversed(rows):
        text = r.get("text", "")
        if r.get("speaker") == NARRATOR:
            msg = {"role": "user", "content": f"({text})"}
        elif r.get("speaker") == speaker.id:
            msg = {"role": "assistant", "content": f"[mood: {r['mood']}] {text}" if r.get("mood") else text}
        else:
            who = bundle.characters.get(r.get("speaker", ""))
            name = who.name if who else r.get("speaker", "Someone")
            msg = {"role": "user", "content": f"{name}: {text}" if name_them else text}
        used += len(msg["content"])
        if used > budget_chars and out:
            break
        out.append(msg)
    out.reverse()
    # Merge neighbours with the same role: some chat templates refuse two user turns in a row.
    merged: list[dict[str, str]] = []
    for m in out:
        if merged and merged[-1]["role"] == m["role"]:
            merged[-1] = {"role": m["role"], "content": merged[-1]["content"] + "\n\n" + m["content"]}
        else:
            merged.append(dict(m))
    if merged and merged[0]["role"] == "assistant":
        merged.insert(0, {"role": "user", "content": "(The scene continues.)"})
    return merged


def build_messages(bundle: WorldBundle, speaker: Character, present: list[str], location_id: str,
                   now: datetime, rows: list[dict[str, Any]], context_tokens: int,
                   reply_tokens: int, memories: str = "", where: dict | None = None,
                   extra: str = "", stand: str = "") -> list[dict[str, str]]:
    system = system_prompt(bundle, speaker, present, location_id, now, memories, where, extra, stand)
    budget = max(2000, (context_tokens - reply_tokens) * CHARS_PER_TOKEN - len(system))
    msgs = [{"role": "system", "content": system}, *history_messages(bundle, speaker, rows, budget)]
    if len(msgs) == 1:
        msgs.append({"role": "user", "content": "(You are together. Say something.)"})
    return msgs


# -- reading a reply ------------------------------------------------------------------------------

MOOD_TAG = re.compile(r"^\s*\[\s*mood\s*:\s*\+?([a-zA-Z-]+)\s*\]\s*", re.IGNORECASE)
ANY_TAG = re.compile(r"\[\s*mood\s*:[^\]]*\]\s*", re.IGNORECASE)

#: Phrases that break the world: a character who talks about being a model. The engine asks
#: again once when it sees one (see engine.py).
BREAKS_WORLD = re.compile(
    r"\b(as an ai|an ai (language )?model|a language model|large language model|i('m| am) an? ai\b|"
    r"artificial intelligence|my training data|i('m| am) (just )?a (chat)?bot|i was (trained|programmed))",
    re.IGNORECASE,
)


def split_mood(text: str) -> tuple[str | None, str]:
    m = MOOD_TAG.match(text)
    mood = None
    if m:
        word = m.group(1).lower()
        mood = word if word in MOODS else None
        text = text[m.end():]
    text = ANY_TAG.sub("", text)
    # Drop a leading "Shannon:" the model sometimes adds.
    return mood, text.strip()


def breaks_world(text: str) -> bool:
    return bool(BREAKS_WORLD.search(text))
