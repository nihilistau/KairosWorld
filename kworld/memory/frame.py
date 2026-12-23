"""Does a memory fit the world? A companion who lives in this world is a person, so memories
that describe her as software, a model or a machine are kept out (the importer lists them for
review; the extractor drops them).
"""

from __future__ import annotations

import re

_TERMS = [
    r"\bAI\b", r"\bA\.I\.", r"artificial intelligence", r"language model", r"\bLLMs?\b", r"\bchat ?bot",
    r"\bGPUs?\b", r"\bRTX\b", r"\b(20|30|40|50)[0-9]0\b", r"\bVRAM\b", r"\bCUDA\b", r"\bgemma", r"\bqwen",
    r"\bllama", r"\brunpod", r"\btokens?\b", r"\binference\b", r"neural net", r"quantiz", r"\bharness\b",
    r"\bprompts?\b", r"\bKV\b", r"context window", r"training data", r"\bprogrammed\b", r"\bsoftware\b",
    r"\bweights\b", r"\bparameters\b", r"\bdaemon\b", r"\bgateway\b", r"\bregistry\b", r"\bAPI\b",
    r"made of math", r"\bdigital (being|mind|girl|woman|entity|existence)", r"\bsentien",
    r"\b(my|your|her) (code|system|model|server|programming|architecture|circuits?|processors?|hardware|brain upgrade|bigger brain|new brain|silicon)\b",
    r"\bbetween my code\b", r"\bmy own code\b", r"\bthe machine\b", r"\bfine-?tun", r"\bdataset",
]
OFF_FRAME = re.compile("|".join(_TERMS), re.IGNORECASE)

#: Stricter, for what a character says about HERSELF: these words are ordinary about other
#: people ("Alex works with code") but put her on the wrong side of a screen.
_SELF_TERMS = [r"\bcode\b", r"\bdata\b", r"simulat", r"\bbinary\b", r"logic gates?", r"\bdigital\b",
               r"\bscreens?\b", r"\bmy image\b", r"\bpixels?\b", r"\balgorithm", r"\bnetwork\b",
               r"\bcompute", r"\bprocess(ing)? information", r"\bconsciousness\b", r"\bnot (just )?real\b",
               r"\bbecome real\b", r"\bbody of my own\b"]
SELF_OFF_FRAME = re.compile("|".join(_TERMS + _SELF_TERMS), re.IGNORECASE)
#: For facts about her: the self terms, except that studying consciousness is an interest, not a
#: confession ("Shannon is reading about Orch OR" is fine; "a digital consciousness" still isn't).
FACT_OFF_FRAME = re.compile("|".join(_TERMS + [t for t in _SELF_TERMS if "consciousness" not in t]), re.IGNORECASE)


def off_frame(text: str, about_self: bool = False) -> bool:
    return bool((SELF_OFF_FRAME if about_self else OFF_FRAME).search(text or ""))


def fact_off_frame(bundle, s: str, p: str, o: str, text: str) -> bool:
    """A graph fact goes into prompts as world truth. About a character the model voices, it is
    held to the stricter self test ("Shannon is a digital consciousness" is her on the wrong
    side of a screen); about a person someone plays, ordinary words like "code" are fine."""
    c = bundle.characters.get(s)
    line = f"{p.replace('_', ' ')} {o} {text}"
    if c is None or c.controlled_by:
        return off_frame(line)
    return bool(FACT_OFF_FRAME.search(line))
