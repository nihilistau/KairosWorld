"""The director: who answers, in what order. Rules only, no model call, so it costs nothing.

1. Anyone you name answers, in the order you named them ("Lucia, John, ..."), up to MAX_SPEAKERS.
2. Talking to the room ("you two", "everyone", "guys") gets everyone present, the main companion
   first.
3. Otherwise whoever you were last talking to answers; failing that the main companion; failing
   that whoever is warmest towards you.
4. Sending nothing hands the floor on: the person who has been quiet longest speaks.

After each reply, someone the speaker asked a question by name gets to answer (`follow_up`).
"""

from __future__ import annotations

import re
from typing import Any, Optional

from kworld.world.schema import Character

MAX_SPEAKERS = 3
ROOM_WORDS = re.compile(r"\b(you two|you both|both of you|you guys|guys|everyone|everybody|all of you|y'all|you lot)\b",
                        re.IGNORECASE)


def _names(c: Character) -> list[str]:
    return [n for n in (c.name, *c.aliases) if n]


def mentions(text: str, people: list[Character]) -> list[Character]:
    """People named in `text`, in the order they first appear."""
    found = []
    for c in people:
        pos = [m.start() for n in _names(c) for m in re.finditer(rf"\b{re.escape(n)}\b", text, re.IGNORECASE)]
        if pos:
            found.append((min(pos), c))
    return [c for _, c in sorted(found, key=lambda x: x[0])]


def voiced_here(present: list[str], characters: dict[str, Character], user_id: str) -> list[Character]:
    return [characters[c] for c in present if c != user_id and c in characters and not characters[c].controlled_by]


def pick(voiced: list[Character], text: str, rows: list[dict[str, Any]], main: Optional[str],
         user_id: str, user: Optional[Character] = None) -> list[Character]:
    if not voiced:
        return []
    if len(voiced) == 1:
        return voiced
    text = text or ""
    named = mentions(text, voiced)
    if named:
        return named[:MAX_SPEAKERS]
    first_main = sorted(voiced, key=lambda c: c.id != main)
    if ROOM_WORDS.search(text):
        return first_main[:MAX_SPEAKERS]
    ids = {c.id for c in voiced}
    spoke = [r.get("speaker") for r in rows if r.get("speaker") in ids]
    if not text.strip():
        # Hand the floor to whoever has been quiet longest (never spoken counts as longest).
        last_at = {cid: i for i, cid in enumerate(spoke)}
        return [min(voiced, key=lambda c: (last_at.get(c.id, -1), c.id != main))]
    if spoke:
        last = spoke[-1]
        return [next(c for c in voiced if c.id == last)]
    if main in ids:
        return [next(c for c in voiced if c.id == main)]
    def warmth(c: Character) -> int:
        r = c.relationships.get(user_id)
        return r.warmth if r else 0
    return [max(voiced, key=warmth)]


def follow_up(reply: str, voiced: list[Character], already: list[str]) -> Optional[Character]:
    """Someone the reply asked a question of by name, who hasn't spoken yet this turn."""
    for sentence in re.findall(r"[^.!?]*\?", reply):
        for c in mentions(sentence, voiced):
            if c.id not in already:
                return c
    return None
