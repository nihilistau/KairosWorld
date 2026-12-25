"""Changing the world by asking: "make it night, and it's raining".

Three steps, each on its own:

1. `read` turns plain words into a few known changes ("ops"). It is rules, so it is instant, works
   with no model running, and never guesses: what it can't place comes back as `unread`.
2. `ask_model` puts only those left-over words to the chat model, which may answer with the same
   ops and nothing else.
3. `grant` checks every op, whoever it came from, and makes the change: through the clock, the
   store and `look.yaml`. It returns what changed in words, what couldn't be done and why, and which
   switches the app should flip (lamps, curtains and the television live in the 3D place itself).

The app says what is around the person (`Around`): the things with a switch, what can be
recoloured, and where something new would stand.
"""

from __future__ import annotations

import json
import re
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from math import cos, sin
from pathlib import Path
from typing import Any, Optional

from kworld.config import UserProfile
from kworld.world import clock, presence, store, things, wardrobe
from kworld.world import look as wlook
from kworld.world.loader import WorldBundle, load_world
from kworld.world.schema import Character
from kworld.world.things import OBJECTS

BY = "wish:"                 # how these changes are signed in the change log
TAG = "asked-for"            # an item that was asked into being
MAX_THINGS = 40              # in one place
MAX_TEXT = 400

# -- the words --------------------------------------------------------------------------------------

COLORS = {
    "red": "#b3201f", "crimson": "#8e1023", "scarlet": "#c4231b", "burgundy": "#5b1426", "maroon": "#571a1f", "wine": "#55142a",
    "pink": "#df7fa6", "hot pink": "#e0318c", "magenta": "#b81d83", "rose": "#c65b7c", "coral": "#e06a52", "peach": "#eaa582", "salmon": "#e08672",
    "orange": "#d9691d", "rust": "#96431f", "amber": "#e09a2b", "yellow": "#e3bf2e", "mustard": "#b98a1f", "gold": "#c79a3a", "golden": "#c79a3a",
    "green": "#2f7d3b", "emerald": "#12704a", "lime": "#8dbb2c", "mint": "#9fd3b4", "olive": "#626530", "sage": "#8f9f82", "forest green": "#1f4a2c", "teal": "#17716f", "turquoise": "#2ea9a5", "cyan": "#2bb3c9", "aqua": "#4cc0c0",
    "blue": "#2450a8", "navy": "#17223f", "royal blue": "#2440b0", "sky blue": "#79b3dd", "baby blue": "#a3c6e2", "indigo": "#38307f", "denim": "#3d5478",
    "purple": "#6a2f95", "violet": "#7440b8", "lilac": "#b79ad0", "lavender": "#ada0d6", "plum": "#5c2650",
    "brown": "#5f3f2a", "chocolate": "#40281c", "tan": "#b08c62", "beige": "#c9b593", "cream": "#e5d9bd", "ivory": "#e8e1cd", "khaki": "#8f8258",
    "white": "#e9e6e2", "black": "#17161a", "grey": "#77757a", "gray": "#77757a", "charcoal": "#333238", "silver": "#aeb0b5",
    "blonde": "#c9a062", "blond": "#c9a062", "ginger": "#a14c1f", "brunette": "#38241a",
}
SHADES = {"dark": -0.45, "deep": -0.35, "light": 0.4, "pale": 0.55, "bright": 0.0, "soft": 0.3}
_COLOR = re.compile(r"\b(?:(" + "|".join(SHADES) + r")[ -])?(" + "|".join(sorted(map(re.escape, COLORS), key=len, reverse=True)) + r")(?:ish)?\b")
_PATTERN = [("stripes", r"\b(strip(?:e|es|ed|y))\b"), ("checks", r"\b(check(?:s|ed|ered)?|tartan|plaid|gingham|flannel)\b"),
            ("dots", r"\b(dots?|dotted|spots|spotted|polka[ -]?dots?)\b"), ("plain", r"\bplain\b")]

#: hour a time of day is set to, and the hours that already count as it
TIMES = {
    "dawn": ("06:20", 5.5, 7), "sunrise": ("06:20", 5.5, 7), "morning": ("08:30", 6.5, 12), "noon": ("12:00", 11.8, 12.5), "midday": ("12:00", 11.8, 12.5),
    "afternoon": ("15:00", 12, 17), "daytime": ("10:00", 8, 17.5), "daylight": ("10:00", 8, 17.5), "day": ("10:00", 8, 17.5), "sunset": ("19:10", 18.8, 19.6), "dusk": ("19:25", 19, 20),
    "twilight": ("19:35", 19.2, 20.2), "evening": ("20:00", 18.5, 22), "midnight": ("00:00", 23.8, 24.4), "nighttime": ("21:30", 20.3, 29), "night": ("21:30", 20.3, 29),
}
COMES = {"dawn": "Dawn comes up", "sunrise": "The sun comes up", "morning": "Morning comes", "noon": "It turns noon", "midday": "It turns midday", "afternoon": "The afternoon comes round", "day": "Day comes",
         "daytime": "Day comes", "daylight": "Day comes", "sunset": "The sun goes down", "dusk": "Dusk falls", "twilight": "Twilight falls", "evening": "Evening comes", "midnight": "It turns midnight", "night": "Night falls", "nighttime": "Night falls"}

_WEATHER = [
    ("clear", r"\b(?:stop|end|no(?: more)?|without)\b[^,.]*\b(?:rain\w*|snow\w*|storm\w*|fog\w*|thunder|drizzle)\b|\b(?:rain\w*|snow\w*|storm|fog|drizzle)\b[^,.]*\b(?:stops?|stopped|clears?|goes away|over|ends?|off)\b"),
    ("storm", r"\b(?:storm\w*|thunder\w*|lightning)\b"), ("snow", r"\bsnow(?:s|y|ing|fall|storm)?\b(?! ?man)|\bblizzard\b"),
    ("drizzle", r"\bdrizzl\w*|\b(?:light|gentle|soft) rain\b|\brain(?:ing)? (?:lightly|softly|gently|a little)\b"), ("rain", r"\b(?:rain(?:s|y|ing)?|pouring|pour|wet weather)\b"),
    ("fog", r"\b(?:fog(?:gy)?|mist(?:y)?|haz[ey])\b"), ("cloudy", r"\b(?:cloud(?:s|y)|overcast|gr[ea]y (?:sky|day))\b"),
    ("clear", r"\b(?:sun(?:ny|shine)|starry\b|(?:clear|blue) (?:sky|skies|night|day|weather)|dry weather|^(?:and |then )?(?:clear|dry)$|stars|the sun out|fine weather|clear up|clear outside|(?:make it|it'?s|be) (?:clear|dry))\b"),
]
FALLS = {"clear": "the sky clears", "cloudy": "clouds roll in", "fog": "fog drifts in", "drizzle": "a light rain begins", "rain": "it starts to rain", "storm": "a storm breaks", "snow": "it starts to snow"}
IS = {"clear": "clear", "cloudy": "overcast", "fog": "foggy", "drizzle": "drizzling", "rain": "raining", "storm": "storming, with thunder and lightning", "snow": "snowing"}

#: a garment as people call it -> the part of a person it is
GARMENTS = [
    ("tee", r"\b(?:t-?shirt|tee(?: ?shirt)?|undershirt|singlet)\b"),
    ("top", r"\b(?:tops?|shirt|overshirt|jumper|sweater|knit|blouse|hoodie|cardigan|pullover|sleeves?)\b"),
    ("bottoms", r"\b(?:jeans|pants|trousers|bottoms|slacks|leggings)\b"), ("shoes", r"\b(?:shoes?|boots?|sneakers|trainers|footwear)\b"),
    ("hair", r"\bhair\b"),
]
#: clothes nobody has a 3D model of. What there is to change into is in wardrobe.py.
NO_MODEL = re.compile(r"\b(skirt|suit|tuxedo|coat|jacket|hat|cap|scarf|gloves|bikini|bodysuit|lingerie|underwear|bra|costume|uniform|apron|glasses|heels|socks|stockings|tie|naked|nude|undress\w*|topless|bare)\b")
#: things that lie about, but that nobody can be seen wearing
NOT_WORN = {"sunglasses", "headphones", "goggles", "flip-flops", "backpack", "handbag"}
PART_NAMES = {"top": "top", "tee": "t-shirt", "bottoms": "jeans", "shoes": "shoes", "hair": "hair"}      # of the clothes they came in

#: other words for what the app lists as recolourable
SAME = {"walls": r"walls?|wallpaper", "floor": r"floor(?:boards|ing|s)?|tiles", "ceiling": r"ceiling", "sofa": r"sofa|couch|settee", "rug": r"rug|carpet|mat", "curtains": r"curtains?|drapes|blinds?", "cushions": r"cushions?",
        "bed": r"bed(?:ding|spread|clothes)?|duvet|blankets?|covers|quilt|doona", "pillows": r"pillows?", "sheets": r"sheets?", "headboard": r"headboard|bed ?head", "chair": r"(?:arm)?chairs?|seats?", "stools": r"stools?",
        "cupboards": r"cupboards?|cabinets?|joinery|drawers|dresser", "bench": r"bench(?:top)?|counter(?:top)?", "towels": r"towels?", "doors": r"doors?", "table": r"table", "throw": r"throw", "car": r"car", "grass": r"grass|lawn",
        "house": r"house|bricks?|cladding", "roof": r"roof", "umbrella": r"umbrella|parasol", "fence": r"fence|paling", "deck": r"deck(?:ing)?", "path": r"path|paving|pavers|driveway|footpath", "books": r"books", "vase": r"vases?", "bath": r"bath(?:tub)?|tub", "fridge": r"fridge|refrigerator",
        "splashback": r"splash ?back", "letterbox": r"letter ?box|mail ?box", "gate": r"gate", "shelves": r"shel(?:f|ves)", "robe": r"robe", "clothes": r"clothes", "massage table": r"massage table", "leaves": r"leaves|plants?", "basket": r"basket", "pots": r"pots?", "road": r"road|street"}

ON = r"\b(?:turn(?:s|ed)? on|turn \w+(?: \w+){0,3} on|switch on|switch \w+(?: \w+){0,3} on|put on|put \w+(?: \w+){0,3} on|start|light|run|play|on)\b"
OFF = r"\b(?:turn(?:s|ed)? off|turn \w+(?: \w+){0,3} off|switch off|switch \w+(?: \w+){0,3} off|put out|blow out|stop|kill|off|out|extinguish)\b"
#: a switchable thing as people call it -> how to know it among the app's things: its use, or a word in its name
SWITCHES = [("tv", r"\b(?:tv|telly|television)\b", "tv", None), ("music", r"\b(?:music|radio|stereo|song)\b", "music", None), ("candles", r"\bcandles?\b", "candle", None), ("fire", r"\b(?:fire(?:place)?)\b", "fire", None),
            ("tap", r"\b(?:tap|faucet)\b", "tap", None), ("shower", r"\bshower\b", "shower", None), ("bath", r"\bbath\b", "bath", None), ("stove", r"\b(?:stove|hob|cooktop)\b", "stove", None), ("barbecue", r"\b(?:barbecue|bbq|barbie|grill)\b", "bbq", None),
            ("washing machine", r"\b(?:washing machine|washer|laundry)\b", "washer", None), ("curtains", r"\b(?:curtains?|drapes|blinds?)\b", "open", "curtain"), ("fridge", r"\b(?:fridge|refrigerator)\b", "open", "fridge"), ("oven", r"\boven\b", "open", "oven"),
            ("drawer", r"\bdrawers?\b", "open", "drawer"), ("garage door", r"\bgarage door|shutter\b", "open", "garage door")]


# -- step 1: reading ----------------------------------------------------------------------------------


@dataclass
class Around:
    """What the app says is there. Everything in it is data from the browser, so `of` checks it."""

    things: list[dict[str, Any]] = field(default_factory=list)     # {id, use, name, off, on}
    dyes: list[str] = field(default_factory=list)                  # what can be recoloured here
    floor: Optional[dict[str, float]] = None                       # {x, z, yaw}: free floor in front of you
    top: Optional[dict[str, float]] = None                         # {x, y, z, yaw}: a table top you are looking at
    water: Optional[dict[str, float]] = None                       # the same for open water

    @classmethod
    def of(cls, data: Any) -> "Around":
        d = data if isinstance(data, dict) else {}

        def spot(v: Any) -> Optional[dict[str, float]]:
            if not isinstance(v, dict):
                return None
            try:
                out = {k: round(float(v.get(k, 0)), 3) for k in ("x", "y", "z", "yaw")}
            except (TypeError, ValueError):
                return None
            return out if all(abs(n) < 500 for n in out.values()) else None

        things = [{"id": str(t.get("id", ""))[:80], "use": str(t.get("use", ""))[:40], "name": str(t.get("name", "")).lower()[:80],
                   "off": str(t.get("off") or "").lower()[:80], "on": bool(t.get("on"))}
                  for t in (d.get("things") or [])[:200] if isinstance(t, dict) and t.get("id")]
        return cls(things, [str(x)[:40] for x in (d.get("dyes") or [])[:80]], spot(d.get("floor")), spot(d.get("top")), spot(d.get("water")))


@dataclass
class Company:
    """The people a wish can be about: those here, and you."""

    you: Character
    others: list[Character]
    can: dict[str, list[dict[str, Any]]] = field(default_factory=dict)      # who -> their movements (moves.for_character)

    def named(self, text: str) -> list[str]:
        out = []
        for c in [self.you, *self.others]:
            for n in (c.name, c.name.split()[0], *c.aliases):
                if n and re.search(rf"\b{re.escape(n.lower())}(?:'s)?\b", text):
                    out.append(c.id)
                    break
        if re.search(r"\b(?:my|me|mine|myself|i'?m)\b", text) and self.you.id not in out:
            out.append(self.you.id)
        if re.search(r"\b(?:everyone|everybody|us all|all of us)\b", text):
            return [self.you.id, *(c.id for c in self.others)]
        for word, how in ((r"\b(?:her|she|hers)\b", "she"), (r"\b(?:his|him|he)\b", "he")):
            if re.search(word, text):
                fits = [c.id for c in self.others if c.pronouns.lower().startswith(how) or c.pronouns.lower().startswith("they")]
                if len(fits) == 1 and fits[0] not in out:
                    out.append(fits[0])
        return out


def color_of(text: str) -> Optional[tuple[str, str]]:
    """The first colour in the words: (its hex, its name). `dark` and the like shift it."""
    m = _COLOR.search(text)
    if not m:
        return None
    n = [int(COLORS[m[2]][i:i + 2], 16) for i in (1, 3, 5)]
    k = SHADES.get(m[1] or "", 0.0)
    n = [round(v * (1 + k)) if k < 0 else round(v + (255 - v) * k) for v in n]
    return "#" + "".join(f"{max(0, min(255, v)):02x}" for v in n), f"{m[1]} {m[2]}" if m[1] else m[2]


def _second(text: str) -> dict[str, str]:
    """The other colour of a pattern: "white with red stripes"."""
    found = list(_COLOR.finditer(text))
    got = color_of(text[found[1].start():]) if len(found) > 1 and _pattern(text) != "plain" else None
    return {"mark": got[0], "mark_name": got[1]} if got else {}


def _pattern(text: str) -> str:
    return next((p for p, rx in _PATTERN if re.search(rx, text)), "plain")


_POLITE = re.compile(r"^(?:(?:ok(?:ay)?|hey|please|now|then|also|and|but|so|just|can|could|would|will|you|we|i(?:'d| would)? (?:like|want|wish)(?: it| you)?(?: to)?|let'?s|maybe|world)\b[ ,]*)+")
_SPLIT = re.compile(r"\s*(?:[,;.!?]+(?:\s+and\b)?|\band then\b|\bthen\b|\band\b|\bbut\b|\bwhile\b|&|\+)\s*")


def _clauses(text: str, names: list[str]) -> list[str]:
    t = re.sub(r"\s+", " ", text.lower().replace("’", "'")).strip()
    them = "|".join(re.escape(n.lower()) for n in [*names, "me", "her", "him"])
    t = re.sub(rf"\b({them})(?:,| and|, and) (?=(?:{them})\b)", r"\1 ", t)
    # "black and white stripes" and "John and Lucia" are one thing, not two.
    t = re.sub(r"\b(on|off|lights?) and (off|on)\b", r"\1 \2", t)
    t = re.sub(r"\b(t-?shirt|tee(?: shirt)?|top|singlet|jumper|sweater|knit|pullover) and (?:a pair of |some )?((?:denim |jean )?shorts|trousers|pants|chinos|slacks)\b", r"\1 with \2", t)
    t = re.sub(r"\bshorts and an? (t-?shirt|tee|top)\b", "shorts with a \\1", t)
    t = re.sub(r"(\d)\.(\d)", r"\1:\2", re.sub(r"\b([ap])\.m\.?", r"\1m", t))
    t = re.sub(rf"\b({'|'.join(map(re.escape, COLORS))}) and (white|black|red|blue|green|yellow|gr[ea]y) (strip\w+|check\w*|dots?|spots)", r"\1 \3", t)
    return [c for c in (_POLITE.sub("", p).strip() for p in _SPLIT.split(t)) if c]


def _clock(text: str) -> Optional[str]:
    m = re.search(r"\b(\d{1,2}):(\d{2}) ?(am|pm)?\b", text) or re.search(r"\b(\d{1,2})() ?(am|pm|o'?clock)\b", text)
    if not m:
        return None
    h, mins, half = int(m[1]), int(m[2] or 0), m[3] or ""
    if half in ("am", "pm"):
        if not 1 <= h <= 12:
            return None
        h = h % 12 + (12 if half == "pm" else 0)
    elif re.search(r"\b(?:evening|night|afternoon)\b", text) and 0 < h < 12:
        h += 12
    return f"{h:02d}:{mins:02d}" if h < 24 and mins < 60 else None


_NUM = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "a couple of": 2, "a few": 3, "some": 1, "half an": 0.5}


def _later(text: str) -> Optional[int]:
    m = re.search(r"\b(\d+|half an|a couple of|a few|an?|one|two|three|four|five|six) (hours?|minutes?|mins?|days?)\b", text)
    if not m or not re.search(r"\b(?:later|skip|forward|ahead|pass(?:es)?|on|jump|wait)\b", text):
        return None
    n = float(m[1]) if m[1].isdigit() else _NUM[m[1]]
    return round(n * (60 if m[2].startswith("hour") else 1440 if m[2].startswith("day") else 1))


def _switch(text: str, around: Around) -> Optional[dict[str, Any]]:
    """A switchable thing here, and which way to put it."""
    for label, rx, use, word in SWITCHES:
        if not re.search(rx, text):
            continue
        mine = [t for t in around.things if t["use"] == use and (word is None or word in t["name"])]
        opens, shuts = re.search(r"\b(?:open|raise|draw back|lift)\b", text), re.search(r"\b(?:close|shut|draw|lower)\b", text)
        on, off = re.search(ON, text), re.search(OFF, text)
        if not (opens or shuts or on or off):
            continue
        out = []
        for t in mine:
            if word:            # "Draw the curtain" / "Open the curtain": the app's own words say which way is on
                want = "open" if opens else r"close|shut|draw" if shuts else None
                state = None if want is None else bool(re.search(rf"\b(?:{want})\b", t["name"]))
            else:
                state = not off if (on or off) else None
            if state is not None:
                out.append({"id": t["id"], "on": state})
        if word and not (opens or shuts):
            continue
        what = ("open" if opens else "close") if word else ("off" if off else "on")
        return {"do": "switch", "what": label, "how": what, "set": out}
    return None


def _dyeable(text: str, names: list[str]) -> list[str]:
    """Which of the place's recolourable parts the words name, longest name first."""
    hits = []
    for n in names:
        m = re.search(rf"\b(?:{SAME.get(n, re.escape(n))})\b", text)
        if m:
            hits.append((len(m[0]), n))
    if not hits:
        return []
    top = max(h[0] for h in hits)
    return [n for size, n in hits if size == top]


#: words that change nothing about which movement is meant
_BESIDE = {"a", "an", "the", "your", "her", "his", "their", "my", "me", "at", "for", "us", "please", "again", "now", "him", "them"}
_BIDS = {"do", "perform", "have", "make", "get", "tell", "ask", "to", "start", "let", "can", "should", "give", "show", "some", "stop"}


def _stem(w: str) -> str:
    """dance, dances and dancing are one word here; so are nod and nodding."""
    for end in ("ing", "es", "s"):
        if w.endswith(end) and len(w) - len(end) >= 2:
            w = w[:-len(end)]
            break
    return re.sub(r"(.)\1$", r"\1", w.rstrip("e"))


def _move(text: str, company: Company, who: str, named: bool) -> Optional[dict[str, Any]]:
    """The movement of `who` that the words ask for. Without their name, the words must be that and nothing else."""
    c = next(c for c in company.others if c.id == who)
    names = {n.lower() for x in [c.name, *c.aliases] for n in x.split()}
    words = [_stem(w) for w in re.findall(r"[a-z0-9]+", re.sub(r"'s\b", "", text)) if w not in _BESIDE and w not in names]
    bare = list(words)
    while bare and bare[0] in _BID_STEMS:
        bare.pop(0)
    best: tuple[int, Optional[dict[str, Any]]] = (0, None)
    for m in company.can.get(who, []):
        for k in m["keywords"]:
            key = [_stem(w) for w in re.findall(r"[a-z0-9]+", k.lower()) if w not in _BESIDE]
            if len(key) <= best[0]:
                continue
            inside = named and any(words[i:i + len(key)] == key for i in range(len(words))) and (len(key) > 1 or not _PUTS.match(text))
            if key in (words, bare) or inside:
                best = (len(key), m)
    return best[1]


_BID_STEMS = {_stem(w) for w in _BIDS} | _BIDS
_PUTS = re.compile(r"(?:add|put|place|bring|give|remove|take|paint|colou?r|turn|spawn|create)\b")

ADD = re.compile(r"^(?:add|put|place|give|spawn|create|get|bring|hang|build|set|make|have|there(?:'s| is| are)|need|show|drop|summon|conjure|draw)\b")
_TAKE = re.compile(r"\b(?:remove|take away|get rid of|delete|clear away|take .* away|lose|clear out)\b")


def read(text: str, company: Company, around: Around, mine: Optional[list[Any]] = None) -> tuple[list[dict[str, Any]], list[str]]:
    """The changes asked for, in order, and the pieces that were not understood. `mine`: the items
    asked into this place before, which can be recoloured, moved and taken away."""
    ops: list[dict[str, Any]] = []
    unread: list[str] = []
    who: list[str] = []
    verb = ""                    # "turn off the lights and the tv": the verb carries over
    garment_verb = False
    models = {i.look.model for i in mine or [] if i.look}
    called = ""                  # "Shannon, do a twirl": a name by itself is for what follows
    known = {w for p in company.others for n in (p.name, *p.aliases) for w in n.lower().split()}
    for c in _clauses(text, [n for p in [company.you, *company.others] for n in (p.name, p.name.split()[0], *p.aliases) if n]):
        # Taking things back.
        if re.search(r"\b(?:put|change|set) everything back\b|\breset\b|\bback to (?:normal|how it was)\b|\bas it was\b|\bstart over\b", c):
            ops.append({"do": "reset"}); continue
        if re.search(r"^(?:undo|never ?mind)\b|\b(?:put|change|turn) (?:it|that|them) back\b|^(?:go )?back$", c):
            ops.append({"do": "undo"}); continue
        color, pattern = color_of(c), _pattern(c)
        named = company.named(c)
        # "A hairbrush" is no hair, "a clothes rack" no clothes, and "a bottle of wine" has no colour.
        thing = things.find(c)
        k = thing[0] if thing else None
        rest = f"{c[:thing[1]]} {c[thing[2]:]}" if thing else c
        # Clothes and hair.
        part = next((p for p, rx in GARMENTS if re.search(rx, rest)), None)
        if known and set(re.findall(r"[^\s]+", c)) <= known:
            who = [w for w in named if w != company.you.id]; called = c; continue
        called = ""
        # Something for a person to do.
        if not color and pattern == "plain" and not part:
            others = [w for w in named if w != company.you.id]
            doers = others or [w for w in who if w != company.you.id] or ([] if unread else [p.id for p in company.others])      # "Lucia, dance", and she isn't here
            acts = [(w, _move(c, company, w, bool(others))) for w in doers]
            if any(m for _, m in acts):
                if not others and not who and len(doers) > 1:
                    ops.append({"do": "cannot", "why": "who"}); continue
                halt = bool(re.search(r"\b(?:stop|quit|no more)\b", c))
                ops += [{"do": "perform", "who": w, "move": m["id"] if m else "", "stop": halt} for w, m in acts]
                who = doers; continue
            if doers and (others or who) and re.fullmatch(r"(?:\w+ )*?(?:stop|quit)(?: it| that| doing that| moving)?", c):
                ops += [{"do": "perform", "who": w, "move": "", "stop": True} for w in doers]; continue
        no = NO_MODEL.search(rest)
        wearing = bool(re.search(r"\b(?:wear\w*|dress(?:ed|es)?|chang\w+ (?:back )?(?:in)?to|clothes|clothing|outfit|put on)\b", rest)) or garment_verb
        if k in NOT_WORN and named and re.search(r"\b(?:wear\w*|on|in)\b", rest):
            ops.append({"do": "cannot", "why": "clothes", "what": OBJECTS[k].name}); continue
        # Something to change into, or back into their own clothes.
        kit, own = wardrobe.find(c), wardrobe.OWN.search(c)
        its = re.search(r"\b(?:the|her|his|my|their|\w+'s|its)\b", c)
        off = kit and re.search(r"\btake (?:off|\w+(?: \w+)* off)\b|\b(?:out of|remove)\b", c)
        if (kit or own) and not no and (named or wearing or re.match(r"(?:put|dress|give|get|take off)\b", c) or (re.match(r"(?:make|turn|change)\b", c) and not _dyeable(c, around.dyes))) and not (part and color and kit and kit[0] != "dress" and re.search(r"\bjeans|shoes|hair\b", c)):
            who = named or who or ([company.others[0].id] if len(company.others) == 1 else [])
            if not who:
                ops.append({"do": "cannot", "why": "who"}); continue
            if own or off:
                ops += [{"do": "dress", "who": w, "outfit": ""} for w in who]
            else:
                said = f"{c[:kit[1]]} {c[kit[2]:]}" if kit[0] == "black-dress" and "black" in c[kit[1]:kit[2]] else c      # the black one is black already
                tint = color_of(said)
                fabric = wardrobe.fabric_of(c)
                if kit[0] == "maxi-dress" and fabric == "linen" or kit[0] == "sundress" and fabric == "cotton":
                    fabric = ""                                                                                              # and these are of that already
                ops += [{"do": "dress", "who": w, "outfit": kit[0], "fabric": fabric, "color": tint[0] if tint else None, "name": tint[1] if tint else "",
                         "pattern": pattern, "its": bool(its and not re.search(r"\b(?:a|an|some)\b", c)), **_second(c)} for w in who]
            garment_verb = True; continue
        if no and (named or wearing or re.match(r"(?:put|dress|undress|give|get)\b", c)):
            who = named or who
            ops.append({"do": "cannot", "why": "clothes", "what": no[1]}); garment_verb = True; continue
        everyone_dyed = color and named and re.search(r"\b(?:in|wear\w*|dress\w*|clothes|outfit)\b", c)
        if (part and (color or pattern != "plain")) or (everyone_dyed and not part):
            who = named or who or ([company.others[0].id] if len(company.others) == 1 else [])
            if not who:
                ops.append({"do": "cannot", "why": "who"}); continue
            parts = [part] if part else ["top", "bottoms", "shoes"]
            ops += [{"do": "wear", "who": w, "part": p, "color": color[0] if color else None, "name": color[1] if color else "", "pattern": pattern, **({} if part else {"whole": True}), **_second(c)} for w in who for p in parts]
            garment_verb = True; continue
        garment_verb = False
        # Things asked in before, taken away or moved.
        if _TAKE.search(c) or (re.match(r"(?:clear|empty)\b", c) and "sky" not in c and not re.search(r"\bup\b", c)):
            if re.search(r"\b(?:everything|all(?: of it| that)?|the lot)\b", c):
                ops.append({"do": "remove", "object": "*"}); verb = "remove"; continue
            if k or _dyeable(c, around.dyes):
                ops.append({"do": "remove", "object": k or _dyeable(c, around.dyes)[0]}); verb = "remove"; continue
        if re.search(r"\b(?:move|bring|put|slide|push) (?:the|that|my)\b", c) and k in models and re.search(r"\bhere|there|over\b", c):
            ops.append({"do": "move", "object": k}); continue
        # Switches, before the weather: "stop the music" is no storm.
        lead = re.match(r"(?:turn|switch)(?: \w+)? (?:on|off)|(?:turn|switch) (?:on|off)|open|close|shut|draw|light|blow out|put out|start|stop", c)
        whole = c if lead or re.search(rf"{ON}|{OFF}", c) else f"{verb} {c}".strip()
        s = _switch(whole, around)
        article = re.search(r"\b(?:a|an|some|another|two|three|four|five|six|more|few)\b", c)
        if s and not (ADD.match(c) and article and k and not re.search(r"\bon$|\bon the (?:tv|radio)", c) and s["what"] not in ("music", "fire")):
            ops.append(s); verb = lead[0] if lead else verb; continue
        # Lights.
        if re.search(r"\b(?:lights?|lighting|lamps?|room|place)\b", c) and not (k and (article or k != "lamp" and ADD.match(c))) and not _dyeable(re.sub(r"\broom\b", "", c), around.dyes) or (re.search(r"\b(?:brighter|darker|dimmer|cosy|cozy|romantic|dim)\b", c)) or (verb.startswith(("turn", "switch")) and re.search(r"\blights?|lamps?\b", c)):
            op: dict[str, Any] = {"do": "lights"}
            pct = re.search(r"\b(\d{1,3}) ?(?:%|percent|per cent)", c)
            if re.search(OFF, whole) and not color:
                op["on"] = False
            elif pct:
                op["level"] = int(pct[1]) / 100
            elif re.search(r"\bhalf\b", c):
                op["level"] = 0.5
            elif re.search(r"\b(?:cosy|cozy|romantic|warm(?:er)?)\b", c):
                op.update(level=0.6, color="#ff9a4a", name="warm")
            elif re.search(r"\bcool(?:er)?\b", c):
                op.update(color="#a9c6ff", name="cool")
            elif re.search(r"\bnormal\b", c):
                op.update(level=1.0, color="", name="")
            elif re.search(r"\b(?:brighter|darker|dimmer|more light|less light)\b", c):
                op["times"] = 1.5 if re.search(r"\bbrighter|more\b", c) else 0.6
            elif re.search(r"\b(?:dim|low|down)\b", c):
                op["level"] = 0.35
            elif re.search(r"\b(?:bright|full|up)\b", c):
                op["level"] = 1.5
            elif re.search(ON, whole) and not color:
                op["on"] = True
            if color:
                op.update(color=color[0], name=color[1])
            if len(op) > 1:
                ops.append(op); verb = lead[0] if lead else verb; continue
        # New things.
        if k and (article or ADD.match(c) or verb == "add") and not (color and re.match(r"(?:make|paint|turn|colou?r|change)\b", c)):
            n = re.search(r"\b(two|three|four|five|six|\d)\b", c)
            color = color_of(rest)
            size = 1.5 if re.search(r"\b(?:big|large|huge|giant|tall)\b", c) else 0.65 if re.search(r"\b(?:small|little|tiny|mini)\b", c) else 1.0
            ops.append({"do": "add", "object": k, "count": 1 if not n else _NUM.get(n[1], 0) or int(n[1]) if n[1].isdigit() or n[1] in _NUM else 1,
                        "color": color[0] if color else None, "name": color[1] if color else "", "size": size})
            verb = "add"; continue
        # New colours for what is here.
        if color or pattern != "plain":
            its = _dyeable(c, around.dyes)
            if its or k in models:
                ops += [{"do": "dye", "what": w, "color": color[0] if color else None, "name": color[1] if color else "", "pattern": pattern, **_second(c)} for w in (its or [k])]
                verb = ""; continue
        # Time and weather, which can share a piece: "a rainy night".
        found = False
        later, at = _later(c), _clock(c)
        if later:
            ops.append({"do": "later", "minutes": later}); found = True
        elif at:
            ops.append({"do": "time", "to": at, "name": ""}); found = True
        sky = next((w for w, rx in _WEATHER if re.search(rx, c)), None)
        if not found:
            t = next((w for w in ("nighttime", "daytime", "midnight", "sunrise", "sunset", "twilight", "afternoon", "midday", "daylight", "morning", "evening", "dawn", "noon", "dusk", "night", "day") if re.search(rf"\b(?:{w}|{w.replace('time', ' time')})\b", c)), None)
            if t and not (t == "day" and re.search(r"\bdays\b", c)):
                ops.append({"do": "time", "to": TIMES[t][0], "name": t}); found = True
            elif sky == "clear" and re.search(r"\bsun", c):
                ops.append({"do": "time", "to": "10:00", "name": "sun"})
        if sky:
            ops.append({"do": "weather", "to": sky}); found = True
        if not found:
            unread.append(c)
    if called:
        unread.append(called)
    return ops, unread


def unclear(unread: list[str]) -> str:
    """What to tell someone whose words nothing here can do."""
    said = ", ".join(unread)
    if len(unread) == 1 and ADD.match(unread[0]) and not re.match(r"(?:make|set|get|have)\b", unread[0]):
        some = [OBJECTS[k].name for k in ("christmas-tree", "bed", "sofa", "phone", "hairbrush", "towels", "massage-table", "sun-lounger", "candles")]
        return f"I have nothing for \u201c{said}\u201d. There are {len(OBJECTS)} things I can put here, such as " + ", ".join(things.a(n) for n in some) + ". Browse shows them all"
    return f"I didn't understand \u201c{said}\u201d"


#: "make it night", said among people, is meant for the world. Anything else in the talk line is talk.
def is_wish(text: str) -> bool:
    t = text.strip().lower()
    if not re.match(r"(?:please )?make it (?:a |an )?[a-z]", t):
        return False
    here = Company(Character(id="you", name="_"), [])
    ops, unread = read(t, here, Around())
    return bool(ops) and not unread and all(o["do"] in ("time", "later", "weather") for o in ops)


# -- step 2: the model, for what the rules couldn't read ------------------------------------------------


def ask_model(client: Any, unread: list[str], company: Company, around: Around) -> list[dict[str, Any]]:
    """Ops for the words the rules couldn't read; [] when the model gives nothing usable."""
    people = ", ".join(f"{c.id} ({c.name}{', the person asking' if c is company.you else ''})" for c in [company.you, *company.others])
    switches = "; ".join(f"{t['id']}: {t['name']}" for t in around.things if t["off"])[:1500]
    able = "; ".join(f"{c.id}: " + ", ".join(f"{m['id']} ({m['name']})" for m in company.can[c.id][:60]) for c in company.others if company.can.get(c.id))[:4000]
    perform = """  {"do":"perform","who":"a person below","move":"the id of a movement of theirs"}
Movements: """ + able if able else ""
    system = f"""You turn a request about a 3D scene into changes. Answer with a JSON list and nothing else. Allowed changes:
{{"do":"time","to":"HH:MM"}}  {{"do":"weather","to":"{'|'.join(wlook.WEATHER)}"}}
{{"do":"lights","level":0.05 to 2,"color":"a colour word"}}  {{"do":"switch","id":"a switch below","on":true}}
{{"do":"wear","who":"a person below","part":"{'|'.join(wlook.PARTS)}","color":"a colour word","pattern":"{'|'.join(wlook.PATTERNS)}"}}
{{"do":"dress","who":"a person below","outfit":"an outfit below, or empty for their own clothes","color":"a colour word","fabric":"{'|'.join(wardrobe.FABRICS)}"}}
{{"do":"dye","what":"a part below","color":"a colour word"}}  {{"do":"add","object":"an object below","color":"a colour word"}}
{{"do":"remove","object":"an object below"}}{perform}
People: {people}
Switches: {switches or 'none'}
Parts of the place: {', '.join(around.dyes) or 'none'}
Objects: {', '.join(OBJECTS)}
Outfits: {', '.join(wardrobe.OUTFITS)}
Colour words: {', '.join(COLORS)}
Leave out what isn't in the request. If nothing here can do it, answer []."""
    raw = client.chat([{"role": "system", "content": system}, {"role": "user", "content": ". ".join(unread)[:MAX_TEXT]}], temperature=0.0, max_tokens=400)
    m = re.search(r"\[.*\]", raw or "", re.S)
    try:
        got = json.loads(m[0]) if m else []
    except ValueError:
        return []
    out = []
    for o in got[:12] if isinstance(got, list) else []:
        if not isinstance(o, dict) or o.get("do") not in ("time", "weather", "lights", "switch", "wear", "dress", "dye", "add", "remove", "perform"):
            continue
        o = {k: v for k, v in o.items() if isinstance(v, (str, int, float, bool))}
        c = color_of(str(o.get("color", "")).lower()) if o.get("color") else None
        if o.get("color") and not c:
            continue
        o["color"], o["name"] = c if c else (None, "")
        if o["do"] == "switch":
            t = next((t for t in around.things if t["id"] == o.get("id")), None)
            if t is None:
                continue
            on = bool(o.get("on"))
            words = t["name"] if on else t["off"]
            o = {"do": "switch", "what": re.sub(r"^.*?\bthe ", "", words) or words, "how": "on" if on else "off", "set": [{"id": t["id"], "on": on}]}
        out.append(o)
    return out


# -- step 3: checking and doing -------------------------------------------------------------------------


@dataclass
class Granted:
    done: list[str] = field(default_factory=list)          # what changed, as short sentences without a full stop
    cannot: list[str] = field(default_factory=list)        # what didn't, and why
    already: list[str] = field(default_factory=list)       # what was so before
    switch: list[dict[str, Any]] = field(default_factory=list)   # {id, on} for the app to do
    perform: list[dict[str, Any]] = field(default_factory=list)  # {who, move} for the app to show; move None: stop


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def _num(v: Any, low: float, high: float, default: float) -> float:
    try:
        return max(low, min(high, float(v)))
    except (TypeError, ValueError):
        return default


def grant(world_dir: Path, user: UserProfile, here: str, company: Company, now: datetime, ops: list[dict[str, Any]], around: Around) -> Granted:
    """Make the changes. `here` is where the person asking is, `company` who is with them."""
    g = Granted()
    by = f"{BY}{user.name}:{secrets.token_hex(4)}"
    names = {c.id: c.name for c in [company.you, *company.others]}
    look = wlook.read(world_dir)
    place = look.places.get(here) or wlook.PlaceLook()
    closet = wardrobe.files(world_dir)

    def items() -> list[Any]:
        return [i for i in load_world(world_dir).entities["item"].values() if i.at == here and i.look]

    def keep() -> None:
        if place == wlook.PlaceLook():
            look.places.pop(here, None)
        else:
            look.places[here] = place
        look.clothes = {k: v for k, v in look.clothes.items() if v}
        store.save_look(world_dir, look, by=by)

    for op in ops:
        do = op.get("do")
        if do in ("time", "later"):
            now = _pass_time(world_dir, op, now, company, here, by, g)
        elif do == "weather":
            to = op.get("to")
            if to not in wlook.WEATHER:
                continue
            if look.weather == to:
                g.already.append(f"it is already {IS[to]}")
            else:
                look.weather = to
                g.done.append(FALLS[to])
        elif do == "wear":
            _wear(op, look, names, g)
        elif do == "dress":
            _dress(op, look, names, closet, g)
        elif do == "dye":
            what, color = str(op.get("what", "")), op.get("color")
            own = [i for i in items() if i.look.model == what]
            if own and color:
                for i in own:
                    _save_item(world_dir, i, by, color=color)
                g.done.append(f"the {OBJECTS[what].name} {'turn' if things.plural(OBJECTS[what].name) else 'turns'} {op['name']}")
            elif what in around.dyes:
                old = place.dyes.get(what)
                pattern = op.get("pattern") if op.get("pattern") in wlook.PATTERNS else "plain"
                color = color or (old.color if old else "#8d8890")
                place.dyes[what] = wlook.Dye(color=color, name=op.get("name") or (old.name if old else ""), pattern=pattern, **_marks(op, pattern))
                verb = "turn" if what.endswith("s") or what == "stairs" else "turns"
                g.done.append(f"the {what} {verb} {place.dyes[what].words()}")
        elif do == "lights":
            _lights(op, place, around, g)
        elif do == "switch":
            _flip(op, around, g)
        elif do == "perform":
            _perform(op, company, g)
        elif do == "add":
            k = op.get("object")
            if k not in OBJECTS:
                continue
            n = int(_num(op.get("count", 1), 1, 6, 1))
            room = MAX_THINGS - len(items())
            if room < n:
                g.cannot.append(f"there is no more room here: {MAX_THINGS} added things is the most in one place")
                continue
            _add(world_dir, k, n, here, around, op, by)
            name = OBJECTS[k][0]
            shade = f"{op['name']} " if op.get("name") else ""
            many = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}.get(n)
            g.done.append(f"there are now {many} {shade}{things.many(name)} here" if many else f"there {'are' if things.plural(name) else 'is'} now {things.a(shade + name)} here")
        elif do in ("remove", "move"):
            k = op.get("object")
            own = [i for i in items() if k == "*" or i.look.model == k]
            if not own:
                g.cannot.append("nothing has been added here to take away" if k == "*" else
                                f"the {OBJECTS[k][0] if k in OBJECTS else k} is part of the place, so it can be recoloured but not {'moved' if do == 'move' else 'taken away'}"
                                if k in around.dyes or any(k and k in t["name"] for t in around.things) else f"there is no {OBJECTS[k][0] if k in OBJECTS else k} here that was added")
            elif do == "move":
                _save_item(world_dir, own[-1], by, **(_stand(OBJECTS[k][2], around) or {}))
                g.done.append(f"the {OBJECTS[k].name} {'move' if things.plural(OBJECTS[k].name) else 'moves'} over here")
            else:
                for i in own:
                    store.delete_entity(world_dir, "item", i.id, by=by)
                g.done.append("everything that was added here is gone" if k == "*" else f"the {OBJECTS[k].name} {'are' if things.plural(OBJECTS[k].name) else 'is'} gone")
        elif do == "undo":
            keep()
            rows = store.undo_group(world_dir, f"{BY}{user.name}:")
            look = wlook.read(world_dir)
            place = look.places.get(here) or wlook.PlaceLook()
            if rows:
                g.done.append("the last change is taken back")
            else:
                g.cannot.append("there is nothing to take back (the clock only moves forward)")
        elif do == "reset":
            some = look.weather or place != wlook.PlaceLook() or any(c in look.clothes or c in look.outfits for c in names)
            look.weather, place = None, wlook.PlaceLook()
            for c in names:
                look.clothes.pop(c, None); look.outfits.pop(c, None)
            own = [i for i in items() if TAG in i.tags]
            for i in own:
                store.delete_entity(world_dir, "item", i.id, by=by)
            (g.done if some or own else g.already).append("everything here is as it was" if some or own else "nothing here has been changed")
        elif do == "cannot":
            g.cannot.append("I couldn't tell who you mean: name someone who is here" if op.get("why") == "who" else
                            f"nobody has {'fewer clothes' if op.get('what') in ('naked', 'nude', 'topless', 'bare') or str(op.get('what')).startswith('undress') else _garment(str(op.get('what')))} in 3D. "
                            "Browse shows what they can change into, and what they have on can take another colour or pattern")
    keep()
    return g


def _marks(op: dict[str, Any], pattern: str) -> dict[str, str]:
    mark = op.get("mark")
    return {"mark": mark, "mark_name": str(op.get("mark_name", ""))} if pattern != "plain" and mark and re.fullmatch(r"#[0-9a-f]{6}", str(mark)) else {}


def _garment(w: str) -> str:
    return w if w.endswith("s") or w in ("lingerie", "underwear") else things.a(w)


def _pass_time(world_dir: Path, op: dict[str, Any], now: datetime, company: Company, here: str, by: str, g: Granted) -> datetime:
    """The clock runs on to a time, never back. Whoever is with you stays with you through it."""
    name = str(op.get("name") or "")
    hour = now.hour + now.minute / 60
    if op["do"] == "later":
        minutes = _num(op.get("minutes"), 1, 7 * 1440, 60)
    else:
        if name == "sun":        # sunshine needs a sun: only a dark sky moves the clock
            if 6.5 <= hour < 18.5:
                return now
        elif name in TIMES and (TIMES[name][1] <= hour < TIMES[name][2] or TIMES[name][1] <= hour + 24 < TIMES[name][2]):
            g.already.append(f"it is already {'daytime' if name in ('day', 'daylight') else 'night' if name == 'nighttime' else name}")
            return now
        try:
            minutes = clock.minutes_until(now, str(op.get("to", "")))
        except ValueError:
            return now
    world = load_world(world_dir).world
    c = clock.skip(world.clock, minutes * 60)
    data = world.model_dump(mode="json", exclude_none=True)
    data["clock"] = c.model_dump(mode="json", exclude_none=True)
    then = now + timedelta(minutes=minutes)
    for p in company.others:
        if not p.controlled_by:
            old = presence.placement(world_dir, p.id, now) or {}
            presence.place(world_dir, p.id, here, then, then + timedelta(hours=presence.STAY_HOURS), old.get("doing") or f"with {company.you.name}")
    store.save_world(world_dir, data, by=by)
    at = then.strftime("%I:%M %p").lstrip("0").lower()
    g.done.append(COMES.get(name) or ("the sun comes up" if name == "sun" else f"the clock runs on to {at}"))
    return then


def _perform(op: dict[str, Any], company: Company, g: Granted) -> None:
    c = next((c for c in company.others if c.id == op.get("who")), None)
    if c is None:
        return
    if op.get("stop"):
        g.perform.append({"who": c.id, "move": None})
        g.done.append(f"{c.name} stops")
        return
    m = next((m for m in company.can.get(c.id, []) if m["id"] == op.get("move")), None)
    if m is None:
        g.cannot.append(f"that isn't something {c.name} does")
        return
    g.perform.append({"who": c.id, "move": m["id"]})
    g.done.append(f"{c.name} {m['does']}")


def _wear(op: dict[str, Any], look: wlook.Look, names: dict[str, str], g: Granted) -> None:
    who, part = str(op.get("who", "")), str(op.get("part", ""))
    if who not in names or part not in wlook.PARTS:
        return
    on = look.outfits.get(who)
    called = {**PART_NAMES, **(wardrobe.OUTFITS[on.outfit].parts if on and on.outfit in wardrobe.OUTFITS else {})}
    if on and on.outfit in wardrobe.OUTFITS:
        has = wardrobe.OUTFITS[on.outfit].parts
        if op.get("whole") and "dress" in has:      # "put her in blue": a dress is all of it
            part = {"top": "dress", "bottoms": ""}.get(part, part)
        elif part == "tee" and "top" in has:
            part = "top"
        if part not in (*has, "hair"):
            if part:
                g.cannot.append(f"{names[who]} is wearing {wardrobe.a(on.outfit)}, so there is no {part if part != 'bottoms' else 'pair of trousers'} to colour")
            return
    elif part == "dress":
        g.cannot.append(f"{names[who]} isn't wearing a dress")
        return
    old = look.clothes.get(who, {}).get(part)
    pattern = op.get("pattern") if op.get("pattern") in wlook.PATTERNS and part != "hair" else "plain"
    color = op.get("color") or (old.color if old else None)
    if color is None:
        color, op = "#8d8890", {**op, "name": "grey"}
    dye = wlook.Dye(color=color, name=op.get("name") or (old.name if old else ""), pattern=pattern, **_marks(op, pattern))
    look.clothes.setdefault(who, {})[part] = dye
    what = f"{names[who]}'s {called[part]} {'turn' if called[part].endswith('s') else 'turns'} {dye.words()}"
    g.done.append(what)


def _dress(op: dict[str, Any], look: wlook.Look, names: dict[str, str], closet: dict[str, dict[str, str]], g: Granted) -> None:
    """Change someone into one of their outfits, or (with no outfit) back into the clothes they came in."""
    who, kit = str(op.get("who", "")), str(op.get("outfit") or "")
    if who not in names:
        return
    on = look.outfits.get(who)
    hair = {p: d for p, d in look.clothes.get(who, {}).items() if p == "hair"}
    if not kit:
        if on is None and look.clothes.get(who, {}) == hair:
            g.already.append(f"{names[who]} already has the clothes on that they came in")
            return
        look.outfits.pop(who, None); look.clothes[who] = hair
        g.done.append(f"{names[who]} changes back into the clothes they came in")
        return
    has = closet.get(who, {})
    dresses = [k for k in ("sundress", "black-dress", "maxi-dress", "nightie", "robe") if k in has]
    fabric = op.get("fabric") if op.get("fabric") in wardrobe.FABRICS else ""
    color, name = op.get("color") or None, str(op.get("name") or "")
    pattern = op.get("pattern") if op.get("pattern") in wlook.PATTERNS else "plain"
    same = bool(on and (kit == on.outfit or kit == "dress" and on.outfit in dresses[:4]))
    if kit == "dress":
        if op.get("its") and not same:
            g.cannot.append(f"{names[who]} isn't wearing a dress")
            return
        kit = on.outfit if op.get("its") else dresses[0] if dresses and dresses[0] != "robe" else kit
        same = bool(on and on.outfit == kit)
    if kit not in has:
        what = wardrobe.a(kit) if kit in wardrobe.OUTFITS else things.a(kit)
        can = ", ".join(wardrobe.OUTFITS[k].name for k in has)
        g.cannot.append(f"nobody has made {what} for {names[who]}" + (f". There is: {can}" if can else ", or anything else to change into"))
        return
    if same and not (color or fabric or pattern != "plain"):
        g.already.append(f"{names[who]} is already wearing {wardrobe.wearing(kit)}")
        return
    if not (same and op.get("its")):
        look.clothes[who] = hair
    fabric = fabric or (on.fabric if on and same and op.get("its") else "")
    look.outfits[who] = wlook.Worn(outfit=kit, fabric=fabric)
    if color or pattern != "plain":
        for part in wardrobe.OUTFITS[kit].main:
            old = look.clothes.get(who, {}).get(part)
            look.clothes.setdefault(who, {})[part] = wlook.Dye(color=color or (old.color if old else "#8d8890"), name=name or (old.name if old else ""), pattern=pattern, **_marks(op, pattern))
    said = _worn(look, who)
    g.done.append(f"{names[who]}'s {wardrobe.OUTFITS[kit].name} is now {said}" if same and op.get("its") else f"{names[who]} changes into {said}")


def _worn(look: wlook.Look, who: str) -> str:
    """What they changed into, as it looks: "a red velvet sundress"."""
    on = look.outfits[who]
    kit = wardrobe.OUTFITS[on.outfit]
    d = look.clothes.get(who, {}).get(kit.main[0])
    return wardrobe.wearing(on.outfit, d.name if d else "", on.fabric, _WORDS_FOR.get(d.pattern, "") if d else "")


_WORDS_FOR = {"stripes": "striped", "checks": "checked", "dots": "dotted"}


def _lights(op: dict[str, Any], place: wlook.PlaceLook, around: Around, g: Granted) -> None:
    lamps = [t for t in around.things if t["use"] == "lamp"]
    if "on" in op:
        if not lamps:
            g.cannot.append("there is no light with a switch here")
            return
        on = bool(op["on"])
        g.switch += [{"id": t["id"], "on": on} for t in lamps]
        g.done.append(f"the lights go {'on' if on else 'off'}")
        return
    light = place.light
    level = _num(op.get("level", light.level), 0.05, 2, 1.0)
    if "times" in op:
        level = _num(light.level * op["times"], 0.05, 2, 1.0)
    color, name = light.color, light.name
    if op.get("color"):
        color, name = op["color"], op.get("name", "")
    elif op.get("color") == "":
        color, name = None, ""
    new = wlook.Light(level=round(level, 3), color=color, name=name)
    if new == light:
        g.already.append("the lights are already like that")
        return
    bits = []
    if new.color != light.color:
        bits.append(f"the lights turn {name}" if color else "the lights go back to normal")
    if new.level != light.level:
        bits.append("the lights go down" if new.level < light.level else "the lights come up")
    g.done.append(" and ".join(b if i == 0 else b.replace("the lights ", "") for i, b in enumerate(bits)))
    place.light = new
    # Turned up while they are switched off, they come on.
    if lamps and not any(t["on"] for t in lamps):
        g.switch += [{"id": t["id"], "on": True} for t in lamps]


def _flip(op: dict[str, Any], around: Around, g: Granted) -> None:
    known = {t["id"]: t for t in around.things}
    flips = [s for s in op.get("set", []) if s["id"] in known]
    what, how = op.get("what", "it"), op.get("how", "on")
    many = what in ("candles", "curtains")
    if not flips:
        g.cannot.append(f"there {'are' if many else 'is'} no {what} here")
        return
    now = [s for s in flips if known[s["id"]]["on"] != s["on"]]
    says = {"open": "opens", "close": "closes"}.get(how) or f"goes {how}"
    if many:
        says = {"open": "open", "close": "close"}.get(how) or f"go {how}"
    if not now:
        g.already.append(f"the {what} {'are' if many else 'is'} already {({'open': 'open', 'close': 'closed'}).get(how, how)}")
        return
    g.switch += now
    g.done.append(f"the {what} {says}")


def _stand(where: str, around: Around, i: int = 0, n: int = 1) -> Optional[dict[str, float]]:
    """Where a new thing goes: on the table top you look at when it is small, on the water when it floats, else on the floor before you."""
    p = {"top": around.top, "water": around.water}.get(where) or around.floor
    if not p:
        return None
    gap = (0.28 if p is around.top else 0.9) * (i - (n - 1) / 2)
    return {"x": round(p["x"] + cos(p["yaw"]) * gap, 3), "y": p["y"], "z": round(p["z"] - sin(p["yaw"]) * gap, 3), "yaw": p["yaw"]}


def _save_item(world_dir: Path, item: Any, by: str, **look: Any) -> None:
    data = item.model_dump(mode="json")
    data["look"] = {**data["look"], **look}
    store.save_entity(world_dir, "item", data, by=by)


def _add(world_dir: Path, k: str, n: int, here: str, around: Around, op: dict[str, Any], by: str) -> None:
    taken = {e for kind in load_world(world_dir).entities.values() for e in kind}
    name = OBJECTS[k][0]
    shade = str(op.get("name") or "")
    for i in range(n):
        eid = next(x for j in range(1, 999) if (x := k if j == 1 else f"{k}-{j}") not in taken)
        taken.add(eid)
        look = {"model": k, "size": _num(op.get("size", 1), 0.3, 3, 1.0), "color": op.get("color") or None, **(_stand(OBJECTS[k][2], around, i, n) or {})}
        store.save_entity(world_dir, "item", {"id": eid, "name": _cap(f"{shade} {name}".strip()), "at": here, "tags": [TAG], "look": look}, by=by)


# -- for everyone else ------------------------------------------------------------------------------------


def say(g: Granted) -> str:
    """One line for the person who asked."""
    def join(xs: list[str]) -> str:
        return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
    out = []
    if g.done:
        out.append(_cap(join(g.done)) + ".")
    if g.already:
        out.append(_cap(join(g.already)) + ".")
    out += [_cap(x) + "." for x in dict.fromkeys(g.cannot)]
    return " ".join(out)


def told(g: Granted) -> str:
    """The same as a line of the scene, for the people in it. Empty when nothing changed."""
    seen = [d for d in g.done if not d.startswith(("the last change", "everything here is as"))]
    return say(Granted(done=seen)) if seen else ""


def sense(world_dir: Path, bundle: WorldBundle, location: str, present: list[str]) -> str:
    """What someone in the scene would notice that differs from how the place is described: the
    weather, new things, changed colours. One short paragraph for their prompt, or ''."""
    look = wlook.read(world_dir)
    loc = bundle.locations.get(location)
    out = []
    if look.weather:
        out.append(f"It is {IS[look.weather]}{'' if loc is None or loc.kind in ('outdoor', 'area', 'region') else ' outside'}.")
    place = look.places.get(location)
    if place:
        for what, d in place.dyes.items():
            if d.name:
                out.append(f"The {what} {'are' if what.endswith('s') else 'is'} {d.words()}.")
        if place.light.color and place.light.name:
            out.append(f"The light is {place.light.name}.")
        elif place.light.level < 0.6:
            out.append("The lights are low.")
    new = [things.a(i.name if i.name.startswith("Christmas") else i.name[:1].lower() + i.name[1:]) for i in bundle.entities["item"].values() if i.at == location and i.look]
    if new:
        out.append("There is also " + ", ".join(sorted(set(new))) + " here.")
    for cid in present:
        c, worn, on = bundle.characters.get(cid), look.clothes.get(cid) or {}, look.outfits.get(cid)
        called = PART_NAMES
        if c and on and on.outfit in wardrobe.OUTFITS:
            out.append(f"{c.name} is wearing {_worn(look, cid)}.")
            kit = wardrobe.OUTFITS[on.outfit]
            called, worn = {**PART_NAMES, **kit.parts}, {p: d for p, d in worn.items() if p != kit.main[0]}
        if c and worn:
            bits = [f"{d.name}{'' if d.pattern == 'plain' else ' ' + _WORDS_FOR[d.pattern]} {called.get(p, p)}" for p, d in worn.items() if d.name]
            if bits:
                out.append(f"{c.name} has {'a ' if not bits[0].endswith(('s', 'hair')) else ''}{', '.join(bits)}.")
    return " ".join(out)
