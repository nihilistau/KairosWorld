"""How people move: the movements the app comes with, and the ones made in the Movements editor.

A saved movement is a `move` entity (moves/<id>.yaml): poses at moments in time, who does it, and
what brings it up. The 3D side (ui/src/play/library.js) plays them; this module says what the
numbers in a pose may be, which movements a character has, and tells the character about them.

A `move` without poses but with `builtin` set holds settings for a movement the app comes with:
who does it, which words bring it up, or that nobody does.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from kworld.world.loader import WorldBundle

# The body's own numbers (ui/src/play/body.js, REST): where the hips, hands and feet are, how the back
# and head turn, the face, and the whole body's own travel.
_BODY = """hipX hipY hipZ hipYaw hipPitch hipRoll spP spY spR hdP hdY hdR shL shR hLx hLy hLz hRx hRy hRz eL eR
tL tR bL bR cL cR fLx fLy fLz fRx fRy fRz pL pR yL yR kL kR roll pitch lift smile brow mouth round blink
up spin goX goZ""".split()
_FINGERS = [f"{f}{n}" for f in ("thumb", "index", "middle", "ring", "little") for n in (1, 2, 3)]
#: Every joint that can be turned by itself, on top of what the numbers above do with it.
JOINTS = ["waist", "back", "chest", "neck", "head"] + [
    f"{j}{s}" for s in "LR" for j in ("collar", "shoulder", "elbow", "wrist", "hip", "knee", "ankle", "toes", *_FINGERS)]
CHANNELS = frozenset(_BODY) | {f"{j}.{a}" for j in JOINTS for a in "xyz"}

# id, name, loop, words an ask might use
_BUILTIN: list[tuple[str, str, bool, str]] = [
    ("wave", "Wave", False, "wave, say hello, say goodbye"),
    ("nod", "Nod", False, "nod, agree"),
    ("shake", "Shake head", False, "shake head, shake her head, shake his head, shake their head"),
    ("shrug", "Shrug", False, "shrug"),
    ("point", "Point", False, "point"),
    ("think", "Think", False, "think, look thoughtful"),
    ("laugh", "Laugh", False, "laugh, giggle"),
    ("sigh", "Sigh", False, "sigh"),
    ("stretch", "Stretch", False, "stretch, yawn"),
    ("hair", "Touch hair", False, "touch hair, play with hair, fix hair"),
    ("lean", "Lean in", False, "lean in, lean closer"),
    ("armsCrossed", "Cross arms", False, "cross arms, fold arms"),
    ("handsHips", "Hands on hips", False, "hands on hips"),
    ("clap", "Clap", False, "clap, applaud"),
    ("hug", "Hug", False, "hug"),
    ("kiss", "Kiss", False, "kiss"),
    ("use", "Reach out", False, "reach out"),
    ("talkOpen", "Talk with both hands", False, ""),
    ("talkSmall", "Talk with one hand", False, ""),
    ("talkCount", "Count it off", False, ""),
    ("talkOut", "Talk with an open arm", False, ""),
    ("talkHeart", "Hand on heart", False, "hand on heart"),
    ("dance", "Dance", True, "dance"),
    ("cook", "Cook", True, "cook, stir"),
    ("chop", "Chop", True, "chop"),
    ("wash", "Wash up", True, "wash up"),
    ("coffee", "Make coffee", True, "make coffee, make tea"),
    ("drink", "Drink", True, "drink"),
    ("eat", "Eat", True, "eat"),
    ("read", "Read", True, "read"),
    ("phone", "Look at phone", True, "look at your phone, check your phone"),
    ("fold", "Fold laundry", True, "fold laundry"),
    ("clean", "Wipe down", True, "clean, wipe"),
    ("serve", "Serve", True, "serve"),
    ("browse", "Browse", True, "browse"),
    ("garden", "Garden", True, "garden"),
    ("tv", "Watch TV", True, "watch tv"),
]


def _words(text: str) -> list[str]:
    return [w.strip() for w in text.split(",") if w.strip()]


#: The movements the app comes with. Their motion is in ui/src/play/moves.js under the same ids.
BUILTINS: dict[str, dict[str, Any]] = {
    i: {"id": i, "name": name, "loop": loop, "keywords": _words(words)} for i, name, loop, words in _BUILTIN}


#: Built-in movements whose words don't turn into "she ..." by adding an s.
_DOES = {"shake": "shakes their head", "think": "stops to think", "hair": "touches their hair", "lean": "leans in", "armsCrossed": "crosses their arms",
         "handsHips": "puts their hands on their hips", "use": "reaches out", "talkHeart": "puts a hand on their heart", "wash": "washes up",
         "coffee": "makes coffee", "phone": "looks at their phone", "fold": "folds laundry", "tv": "watches tv", "stretch": "stretches", "kiss": "blows a kiss"}


def _does(m: dict[str, Any]) -> str:
    """The movement as something somebody does: "waves", "takes a bow"."""
    words = m["keywords"]
    if m["id"] in _DOES:
        return _DOES[m["id"]]
    if m["kind"] == "builtin":
        return words[0] + "s" if words else f"does this: {m['name'].lower()}"
    return next((w for w in words if w.split()[0].endswith("s")), f"does this: {m['name'].lower()}")


def all_moves(bundle: "WorldBundle") -> list[Any]:
    return list(bundle.entities.get("move", {}).values())


def allowed(m: Any, character_id: str) -> bool:
    return not m.off and (not m.who or character_id in m.who)


def for_character(bundle: "WorldBundle", character_id: str) -> list[dict[str, Any]]:
    """What this character can be asked to do: [{id, name, keywords, kind, loop, does}], own ones first."""
    saved = all_moves(bundle)
    out = [{"id": m.id, "name": m.name, "loop": m.loop, "kind": "own",
            "keywords": list(dict.fromkeys([m.name.lower(), *m.keywords, *m.heard]))}
           for m in saved if m.keys and allowed(m, character_id)]
    settings = {m.builtin: m for m in saved if m.builtin}
    for b in BUILTINS.values():
        s = settings.get(b["id"])
        if s is not None and not allowed(s, character_id):
            continue
        extra = [*s.keywords, *s.heard] if s is not None else []
        out.append({**b, "kind": "builtin", "keywords": list(dict.fromkeys([*b["keywords"], *extra]))})
    for m in out:
        m["does"] = _does(m)
    return out


def prompt_block(bundle: "WorldBundle", character_id: str, places: Optional[list[str]] = None, limit: int = 10) -> str:
    """Tells a character which movements of their own they have, in the words that bring them up."""
    here = set(places or [])
    words = []
    for m in all_moves(bundle):
        if not (m.keys and m.tell and m.keywords and allowed(m, character_id)):
            continue
        if m.places and places is not None and not here & set(m.places):
            continue
        words.append(f"*{re.sub(r'[*]', '', m.keywords[0])}*")
    if not words:
        return ""
    return ("# Things you do\nThese are movements of yours. When one suits the moment, and only then, do it by writing "
            "it between asterisks in exactly these words: " + ", ".join(words[:limit]) + ".")
