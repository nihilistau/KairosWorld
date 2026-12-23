"""Needs, desires and what a character does next when nobody is steering them.

Needs run from 0 (desperate) to 100 (fine) and drift with world time: energy, hunger,
hygiene, social, fun and comfort. What a character is doing changes the drift: asleep, energy
comes back; eating, hunger goes away; with people, social fills.

A desire is what the lowest needs and the character's likes add up to ("wants something to
eat", "wants a swim"). Desires go into the character's prompt, so she mentions them, and into
`choose`, which picks her next activity and a place that affords it.

The engine owns all of this. The model is told how she feels; it never sets a number.
State lives in `state.json` (section `needs`), so a missing file only means everyone starts fine.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from kworld.world import state
from kworld.world.loader import WorldBundle
from kworld.world.schema import Character, Location

NEEDS = ("energy", "hunger", "hygiene", "social", "fun", "comfort")

#: points lost per world hour when nothing is helping
DECAY = {"energy": 4.0, "hunger": 6.0, "hygiene": 3.0, "social": 4.0, "fun": 5.0, "comfort": 3.0}
#: below this a need becomes a desire; below LOW it is urgent
WANT = 55.0
LOW = 25.0


@dataclass(frozen=True)
class Activity:
    key: str
    affords: str              # what a place must afford
    doing: str                # the line shown and told to the model
    minutes: int
    gives: dict               # need -> points per hour while doing it
    hours: tuple = (0, 24)    # when it makes sense (start hour inclusive, end exclusive; may wrap)


ACTIVITIES: dict[str, Activity] = {a.key: a for a in (
    Activity("sleep", "sleep", "asleep", 420, {"energy": 13, "comfort": 3}, (22, 8)),
    Activity("nap", "rest", "having a nap", 45, {"energy": 16, "comfort": 6}, (12, 18)),
    Activity("eat", "eat", "having something to eat", 30, {"hunger": 120, "comfort": 6}, (6, 23)),
    Activity("cook", "cook", "cooking", 50, {"hunger": 70, "fun": 10, "hygiene": -2}, (7, 21)),
    Activity("wash", "wash", "having a shower", 20, {"hygiene": 200, "comfort": 20}, (6, 24)),
    Activity("bath", "bath", "having a long bath", 45, {"hygiene": 120, "comfort": 40, "fun": 10}, (16, 24)),
    Activity("swim", "swim", "swimming laps", 40, {"fun": 40, "energy": -12, "hygiene": -6}, (6, 20)),
    Activity("read", "read", "reading", 60, {"fun": 22, "comfort": 14}, (7, 24)),
    Activity("relax", "relax", "curled up on the couch", 60, {"comfort": 22, "fun": 14, "energy": 3}, (8, 24)),
    Activity("sun", "outdoors", "lying in the sun", 40, {"comfort": 18, "fun": 16}, (9, 17)),
    Activity("garden", "outdoors", "pottering in the garden", 45, {"fun": 18, "comfort": 6, "hygiene": -6}, (8, 18)),
    Activity("massage", "massage", "unwinding in the massage room", 40, {"comfort": 40, "fun": 6}, (10, 23)),
    Activity("chores", "chores", "doing the laundry", 40, {"comfort": 14, "fun": -4}, (8, 20)),
    Activity("tinker", "tinker", "tinkering in the garage", 60, {"fun": 22}, (9, 21)),
    Activity("shop", "shop", "browsing the shops", 90, {"fun": 26, "social": 8, "energy": -4}, (9, 20)),
    Activity("study", "study", "studying", 90, {"fun": -4, "comfort": -2}, (8, 22)),
    Activity("company", "", "looking for company", 20, {"social": 30}, (7, 23)),
)}

#: which need an activity mainly serves, for choosing
SERVES = {"energy": ("sleep", "nap", "relax"), "hunger": ("eat", "cook"), "hygiene": ("wash", "bath"),
          "social": ("company", "shop"), "fun": ("swim", "read", "relax", "sun", "garden", "shop", "tinker"),
          "comfort": ("bath", "massage", "relax", "sun", "chores")}

#: words in a place's name or id -> what it affords, when the place doesn't list it
_INFER = (
    (("bedroom", "guest-room"), ("sleep", "rest", "read")), (("kitchen",), ("cook", "eat")),
    (("food-court", "cafe", "café", "bar", "dining"), ("eat",)), (("bathroom", "ensuite"), ("wash", "bath")),
    (("pool",), ("swim", "outdoors")), (("lounge", "living"), ("relax", "rest", "read")),
    (("library",), ("read", "study")), (("patio", "backyard", "garden", "bbq", "deck"), ("outdoors", "relax")),
    (("massage",), ("massage",)), (("laundry",), ("chores",)), (("garage", "workshop"), ("tinker",)),
    (("mall", "shop"), ("shop",)), (("university", "campus", "lecture"), ("study",)),
)


def affordances(loc: Location) -> set[str]:
    if loc.affords:
        return set(loc.affords)
    key = " " + re.sub(r"[^a-z0-9é]+", " ", f"{loc.id} {loc.name}".lower()) + " "
    out: set[str] = set()
    for words, gives in _INFER:
        if any(f" {w.replace('-', ' ')}" in key for w in words):
            out |= set(gives)
    return out


def _in_hours(a: Activity, hour: int) -> bool:
    s, e = a.hours
    return s <= hour < e if s < e else (hour >= s or hour < e)


# -- the numbers ----------------------------------------------------------------------------------


def _ledger(world_dir: Path) -> dict[str, Any]:
    return state.section(world_dir, "needs")


def fresh() -> dict[str, float]:
    return {n: 80.0 for n in NEEDS}


def current(world_dir: Path, cid: str, now: datetime, activity: Optional[str] = None,
            with_people: bool = False) -> dict[str, float]:
    """Needs at `now`, from the last saved values plus the drift since (not saved)."""
    row = _ledger(world_dir).get(cid) or {}
    vals = {n: float(row.get(n, 80.0)) for n in NEEDS}
    try:
        then = datetime.fromisoformat(row["at"]) if row.get("at") else now
    except ValueError:
        then = now
    hours = max(0.0, min(48.0, (now - then).total_seconds() / 3600.0))
    act = ACTIVITIES.get(activity or row.get("activity") or "")
    social_here = with_people or bool(row.get("with_people"))
    for n in NEEDS:
        rate = -DECAY[n]
        if act and n in act.gives:
            rate = act.gives[n] if act.gives[n] > 0 else rate + act.gives[n]
        if n == "social" and social_here:
            rate = 10.0
        if n in ("hunger", "hygiene") and act and act.key == "sleep":
            rate *= 0.4
        vals[n] = max(0.0, min(100.0, vals[n] + rate * hours))
    return {n: round(v, 1) for n, v in vals.items()}


def save(world_dir: Path, cid: str, now: datetime, vals: dict[str, float], activity: Optional[str],
         with_people: bool) -> None:
    led = _ledger(world_dir)
    led[cid] = {**vals, "at": now.isoformat(), "activity": activity or "", "with_people": with_people}
    state.update_section(world_dir, "needs", **{cid: led[cid]})


def satisfy(world_dir: Path, cid: str, now: datetime, need: str, points: float) -> None:
    """Something happened that met a need at once (a meal brought over, a long talk)."""
    vals = current(world_dir, cid, now)
    vals[need] = min(100.0, vals[need] + points)
    row = _ledger(world_dir).get(cid) or {}
    save(world_dir, cid, now, vals, row.get("activity"), bool(row.get("with_people")))


# -- desires --------------------------------------------------------------------------------------

_WANT_TEXT = {"energy": "tired", "hunger": "hungry", "hygiene": "in need of a shower", "social": "lonely",
              "fun": "bored", "comfort": "restless and wanting to get comfortable"}


def desires(c: Character, vals: dict[str, float], hour: int) -> list[str]:
    """Plain lines: how she feels and what she'd like, most pressing first."""
    out = []
    for n in sorted(NEEDS, key=lambda n: vals[n]):
        if vals[n] >= WANT:
            break
        strong = "very " if vals[n] < LOW else "a bit " if vals[n] > 40 else ""
        out.append(f"You're {strong}{_WANT_TEXT[n]}.")
    like = _liked_activity(c, hour)
    if like and vals["fun"] < 70:
        out.append(f"You'd like to {like}.")
    return out[:3]


def _liked_activity(c: Character, hour: int) -> Optional[str]:
    words = " ".join(c.likes).lower()
    for key, phrase in (("swim", "go for a swim"), ("read", "curl up with a book"), ("cook", "cook something"),
                        ("bath", "have a long bath"), ("garden", "potter in the garden"), ("shop", "go to the shops"),
                        ("sun", "lie in the sun"), ("massage", "have a massage")):
        if key in words and _in_hours(ACTIVITIES.get(key) or ACTIVITIES["relax"], hour):
            return phrase
    return None


def prompt_block(c: Character, vals: dict[str, float], hour: int) -> str:
    lines = desires(c, vals, hour)
    return ("# How you feel\n" + " ".join(lines)) if lines else ""


# -- choosing what to do --------------------------------------------------------------------------


@dataclass
class Choice:
    activity: Activity
    location: str
    why: str


def _jitter(*parts: str) -> float:
    h = hashlib.sha256("|".join(parts).encode()).digest()
    return h[0] / 255.0


def choose(bundle: WorldBundle, c: Character, vals: dict[str, float], now: datetime, here: str,
           near: list[str], company_at: Optional[str] = None) -> Optional[Choice]:
    """The next activity and where. `near` is the places she'd go (her home's rooms first).
    None when nothing is pressing enough to get up for."""
    hour = now.hour
    slot = now.strftime("%Y%m%d%H") + str(now.minute // 20)
    likes = " ".join(c.likes).lower()
    best: Optional[tuple[float, Activity, str]] = None
    for need in NEEDS:
        deficit = max(0.0, 100.0 - vals[need])
        if vals[need] >= 70:
            continue
        for key in SERVES[need]:
            a = ACTIVITIES[key]
            if not _in_hours(a, hour):
                continue
            if key == "sleep" and vals["energy"] > 45 and not (hour >= 23 or hour < 6):
                continue
            if key == "company":
                if not company_at or company_at == here:
                    continue
                places = [company_at]
            else:
                places = [p for p in near if p in bundle.locations and a.affords in affordances(bundle.locations[p])]
            if not places:
                continue
            score = deficit * (1.0 + (0.3 if key in likes else 0.0)) + 10 * _jitter(c.id, slot, key)
            if vals[need] < LOW:
                score += 40
            dark = hour >= 19 or hour < 7
            if dark and a.affords != "swim":
                places.sort(key=lambda p: bundle.locations[p].kind == "outdoor")   # indoors after dark
            place = here if here in places else places[0]
            if best is None or score > best[0]:
                best = (score, a, place)
    if best is None:
        return None
    return Choice(best[1], best[2], f"{best[1].key} ({min(vals.values()):.0f} lowest)")
