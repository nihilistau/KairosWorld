"""What people can wear in the 3D world besides the clothes they were modelled in.

An outfit is cut for one person by tools/world3d/people/outfits.py and lies beside their model:
`scene3d/people/<who>.glb` has `scene3d/wardrobe/<who>/<outfit>.glb`. Who has what is read from the
files, so a new one only has to be put there. What someone has on now is in look.yaml.
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import NamedTuple, Optional

from kworld.world import scene3d

FOLDER = "wardrobe"


class Outfit(NamedTuple):
    name: str                       # after "a", unless it is plural or stands for a set
    words: str
    parts: dict[str, str]           # what of it can be recoloured -> what that is called here
    main: tuple[str, ...]           # what "a red one" colours
    does: str = ""                  # how someone puts it on, where "changes into a ..." doesn't fit


_DRESS = {"dress": "dress", "shoes": "shoes"}
OUTFITS: dict[str, Outfit] = {
    "sundress": Outfit("sundress", r"(?:sun|summer|floral|flowery|cotton) ?dress(?:es)?", _DRESS, ("dress",)),
    "black-dress": Outfit("little black dress", r"(?:little )?black (?:cocktail |party |evening )?dress(?:es)?|little (?:[a-z]+ ){0,3}dress(?:es)?|(?:cocktail|party|evening|pencil) dress(?:es)?|lbds?", _DRESS, ("dress",)),
    "maxi-dress": Outfit("maxi dress", r"maxi(?:[ -]?dress(?:es)?)?|(?:long|full[ -]length|linen) (?:[a-z]+ ){0,3}dress(?:es)?|gowns?(?! room)", _DRESS, ("dress",)),
    "nightie": Outfit("nightie", r"night(?:ie|y|ies| ?dress(?:es)?|[ -]?gowns?)|slip(?: dress(?:es)?)?|negligees?|chemises?", {"dress": "nightie", "shoes": "slippers"}, ("dress",)),
    "robe": Outfit("bathrobe", r"(?:bath ?|dressing[ -]?|towelling )?(?:robes?)|dressing[ -]?gowns?", {"dress": "robe", "shoes": "slippers"}, ("dress",)),
    "tee-and-shorts": Outfit("t-shirt and shorts", r"(?:t-?shirt|tee|top|singlet)(?: ?shirt)? with (?:denim |jean )?shorts|(?:denim |jean )?shorts(?: with (?:a )?(?:t-?shirt|tee|top))?|(?:summer|holiday) clothes", {"top": "t-shirt", "bottoms": "shorts", "shoes": "sandals"}, ("top",)),
    "knit-and-trousers": Outfit("knit and trousers", r"(?:knit|jumper|sweater|pullover) with (?:trousers|pants|chinos|slacks)|(?:winter|warm|smart) clothes", {"top": "knit", "bottoms": "trousers", "shoes": "shoes"}, ("top",)),
    "pyjamas": Outfit("pyjamas", r"pyjamas?|pajamas?|pjs?|jammies|sleep ?wear|night ?(?:clothes|wear)|bed ?clothes", {"top": "pyjama top", "bottoms": "pyjama bottoms", "shoes": "slippers"}, ("top", "bottoms")),
    "gym-wear": Outfit("gym clothes", r"(?:gym|work ?out|sports?|yoga|running|exercise|training) ?(?:wear|clothes|gear|outfits?|kit|things)|active ?wear", {"top": "gym top", "bottoms": "gym bottoms", "shoes": "sneakers"}, ("top",)),
    "swimwear": Outfit("swimwear", r"swim(?:ming)? ?(?:wear|suits?|costumes?|shorts|trunks|things|gear|clothes)|bathers|togs|rash ?(?:vests?|guards?|shirts?)|board ?shorts|beach ?wear", {"top": "swim top", "bottoms": "swim shorts", "shoes": "sandals"}, ("top", "bottoms")),
}
_WORDS = {k: re.compile(rf"\b(?:{o.words})\b") for k, o in OUTFITS.items()}
#: "a dress" by itself, not "dress her"
A_DRESS = re.compile(r"(?<!^)\b(?:dress|frock)(?:es)?\b(?! (?:up|down|her|him|them|me)\b)")
#: what a garment can be made of, as people call it
FABRICS = {"satin": r"satin|silk(?:y|en)?", "velvet": r"velvet(?:y)?", "linen": r"linen", "cotton": r"cotton", "denim": r"denim", "leather": r"leather"}
_FABRIC = {k: re.compile(rf"\b(?:{v})\b") for k, v in FABRICS.items()}
#: back into the clothes they came in
OWN = re.compile(r"\b(?:(?:own|normal|usual|first|old|regular|everyday|ordinary|original|previous|jeans and) )+(?:clothes|clothing|outfit|things)\b|\b(?:back (?:in|into|to) )(?:her|his|my|their) (?:clothes|jeans)\b|\bget changed back\b")


def files(world_dir: Path) -> dict[str, dict[str, str]]:
    """Who has which outfits: {who: {outfit: its file inside scene3d/}}."""
    out: dict[str, dict[str, str]] = {}
    try:
        people = scene3d.read(world_dir).people
    except scene3d.Scene3DError:
        return out
    for who, rel in people.items():
        folder = f"{FOLDER}/{PurePosixPath(rel).stem}"
        have = {k: f"{folder}/{k}.glb" for k in OUTFITS if (world_dir / scene3d.FOLDER / folder / f"{k}.glb").is_file()}
        if have:
            out[who] = have
    return out


def find(text: str) -> Optional[tuple[str, int, int]]:
    """The outfit named, and where in the words."""
    found = [(m.start(), -m.end(), k) for k, rx in _WORDS.items() if (m := rx.search(text))]
    if not found:
        m = A_DRESS.search(text)
        return ("dress", m.start(), m.end()) if m else None
    start, end, k = min(found)
    return k, start, -end


def fabric_of(text: str) -> str:
    return next((k for k, rx in _FABRIC.items() if rx.search(text)), "")


def a(outfit: str) -> str:
    name = OUTFITS[outfit].name
    return name if name in ("pyjamas", "gym clothes", "swimwear") else f"a {name}"


def wearing(outfit: str, color: str = "", fabric: str = "", pattern: str = "") -> str:
    """"a red velvet sundress"."""
    name = OUTFITS[outfit].name
    bits = [x for x in (pattern, "" if color == fabric else color, fabric) if x]
    made = " ".join(["little", *bits, "dress"] if color and outfit == "black-dress" else [*bits, name])
    return made if name in ("pyjamas", "gym clothes", "swimwear") else ("an " if made[:1] in "aeiou" else "a ") + made
