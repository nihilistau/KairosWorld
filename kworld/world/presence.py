"""Who is where, right now. The engine decides this; the model is only told.

A character's whereabouts at a moment come from, in order:

1. a placement in `state.json`: the engine moved them (they walked somewhere with you, you
   called them over, or they are your own character). A placement can carry an `until`; after
   that it lapses and the next rule takes over. Your own character's placement never lapses.
2. their schedule: the first block whose day and hours cover the moment.
3. their `location` in character.yaml, then their `home`, then the world's start location.

Routes run over location `connections` (both ways), weighted by `travel_minutes` (looked up on
either end; a missing entry means one minute, the walk between rooms).
"""

from __future__ import annotations

import heapq
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from kworld.world import state
from kworld.world.loader import WorldBundle, location_path
from kworld.world.schema import Character, ScheduleBlock

DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
#: How long someone who came along with you stays before their own day takes over again.
STAY_HOURS = 2.0
#: Trips at least this long move the world clock forward by the travel time.
SKIP_FROM_MINUTES = 5


@dataclass
class Whereabouts:
    id: str
    location: str
    doing: str = ""
    why: str = "default"        # placed | schedule | default
    until: Optional[str] = None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _mins(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def block_covers(block: ScheduleBlock, now: datetime) -> bool:
    """Does the block cover `now`? A block whose end is before its start runs past midnight,
    and its days name the day it starts."""
    start, end = _mins(block.start), _mins(block.end)
    t = now.hour * 60 + now.minute
    today = DAYS[now.weekday()]
    yesterday = DAYS[(now.weekday() - 1) % 7]
    if start < end:
        return today in block.days and start <= t < end
    return (today in block.days and t >= start) or (yesterday in block.days and t < end)


def scheduled(c: Character, now: datetime) -> Optional[ScheduleBlock]:
    for b in c.schedule:
        if block_covers(b, now):
            return b
    return None


def _placement(world_dir: Path, cid: str, now: datetime) -> Optional[dict[str, Any]]:
    p = state.character(world_dir, cid).get("placed")
    if not isinstance(p, dict) or not p.get("at"):
        return None
    until = p.get("until")
    if until:
        try:
            if datetime.fromisoformat(until) <= now:
                return None
        except ValueError:
            return None
    return p


def where(bundle: WorldBundle, world_dir: Path, c: Character, now: datetime) -> Whereabouts:
    p = _placement(world_dir, c.id, now)
    if p and p["at"] in bundle.locations:
        return Whereabouts(c.id, p["at"], p.get("doing", ""), "placed", p.get("until"))
    b = scheduled(c, now)
    if b and b.at in bundle.locations:
        return Whereabouts(c.id, b.at, b.doing, "schedule", None)
    start = bundle.world.start_location if bundle.world else None
    for loc in (c.location, c.home, start):
        if loc and loc in bundle.locations:
            return Whereabouts(c.id, loc, "", "default")
    return Whereabouts(c.id, start or "", "", "default")


def everyone(bundle: WorldBundle, world_dir: Path, now: datetime) -> dict[str, Whereabouts]:
    return {cid: where(bundle, world_dir, c, now) for cid, c in bundle.characters.items()}


def at(bundle: WorldBundle, world_dir: Path, location: str, now: datetime) -> list[str]:
    return [cid for cid, w in everyone(bundle, world_dir, now).items() if w.location == location]


# -- routes ---------------------------------------------------------------------------------------


def _edges(bundle: WorldBundle) -> dict[str, dict[str, int]]:
    g: dict[str, dict[str, int]] = {lid: {} for lid in bundle.locations}
    for lid, loc in bundle.locations.items():
        for other in loc.connections:
            if other not in bundle.locations:
                continue
            back = bundle.locations[other].travel_minutes.get(lid)
            m = loc.travel_minutes.get(other, back if back is not None else 1)
            g[lid][other] = min(g[lid].get(other, m), m)
            g[other][lid] = min(g[other].get(lid, m), m)
    return g


def route(bundle: WorldBundle, start: str, goal: str) -> Optional[tuple[int, list[str]]]:
    """Quickest way from `start` to `goal`: (minutes, [start, ..., goal]), or None."""
    if start == goal:
        return 0, [start]
    g = _edges(bundle)
    if start not in g or goal not in g:
        return None
    seen: dict[str, int] = {start: 0}
    prev: dict[str, str] = {}
    heap = [(0, start)]
    while heap:
        d, n = heapq.heappop(heap)
        if n == goal:
            path = [goal]
            while path[-1] != start:
                path.append(prev[path[-1]])
            return d, path[::-1]
        if d > seen.get(n, 1 << 30):
            continue
        for m, w in g[n].items():
            nd = d + w
            if nd < seen.get(m, 1 << 30):
                seen[m] = nd
                prev[m] = n
                heapq.heappush(heap, (nd, m))
    return None


def exits(bundle: WorldBundle, location: str) -> list[dict[str, Any]]:
    """The places you can step straight into from here, nearest first, with the minutes each takes.
    `out` marks the building or area this place is part of: its way out."""
    loc = bundle.locations.get(location)
    mine = loc.connections if loc else []
    near = sorted(_edges(bundle).get(location, {}).items(),
                  key=lambda e: (e[1], mine.index(e[0]) if e[0] in mine else len(mine)))
    return [{"id": lid, "name": bundle.locations[lid].name, "minutes": m,
             "out": bool(loc and loc.parent == lid)} for lid, m in near]


def site(bundle: WorldBundle, location: str) -> str:
    """The building or area a place belongs to (the child of the region): 'home' for the kitchen."""
    path = location_path(bundle, location)
    for lid in path:
        loc = bundle.locations.get(lid)
        if loc and loc.kind in ("building", "area"):
            return lid
    return path[1] if len(path) > 1 else location


# -- moving people --------------------------------------------------------------------------------


class MoveError(Exception):
    pass


def place(world_dir: Path, cid: str, location: str, now: datetime, until: Optional[datetime] = None,
          doing: str = "", activity: Optional[str] = None) -> None:
    placed = {"at": location, "since": now.isoformat(), "until": until.isoformat() if until else None, "doing": doing}
    if activity:
        placed["activity"] = activity
    state.update_character(world_dir, cid, placed=placed)


def placement(world_dir: Path, cid: str, now: datetime) -> Optional[dict[str, Any]]:
    """The engine's live placement of a character, if any (see `where`)."""
    return _placement(world_dir, cid, now)


def move(bundle: WorldBundle, world_dir: Path, mover: Character, to: str, now: datetime,
         bring: Optional[list[str]] = None) -> dict[str, Any]:
    """Move `mover` (the user's character) to `to`, with anyone in `bring` who is with them.

    Returns {"from", "to", "minutes", "path", "moved", "arrive"}: `arrive` is the world time on
    arrival. The caller skips the clock by `minutes` when it is at least SKIP_FROM_MINUTES.
    """
    if to not in bundle.locations:
        raise MoveError(f"there is no place called {to!r}")
    here = where(bundle, world_dir, mover, now)
    r = route(bundle, here.location, to)
    if r is None:
        raise MoveError(f"there is no way from {here.location} to {to}")
    minutes, path = r
    company = []
    for cid in bring or []:
        c = bundle.characters.get(cid)
        if c is None:
            raise MoveError(f"nobody called {cid!r} is in this world")
        if where(bundle, world_dir, c, now).location != here.location:
            raise MoveError(f"{c.name} isn't here to come along")
        company.append(c)
    arrive = now + timedelta(minutes=minutes) if minutes >= SKIP_FROM_MINUTES else now
    place(world_dir, mover.id, to, arrive, None if mover.controlled_by else arrive + timedelta(hours=STAY_HOURS))
    for c in company:
        place(world_dir, c.id, to, arrive, None if c.controlled_by else arrive + timedelta(hours=STAY_HOURS),
              doing=f"with {mover.name}")
    return {"from": here.location, "to": to, "minutes": minutes, "path": path,
            "moved": [mover.id] + [c.id for c in company], "arrive": arrive.isoformat()}


def call_over(bundle: WorldBundle, world_dir: Path, caller: Character, who: str, now: datetime) -> dict[str, Any]:
    """Ask someone in the same building or area to come to the caller. Further away, they can't hear."""
    c = bundle.characters.get(who)
    if c is None:
        raise MoveError(f"nobody called {who!r} is in this world")
    mine = where(bundle, world_dir, caller, now).location
    theirs = where(bundle, world_dir, c, now)
    if theirs.location == mine:
        return {"who": who, "to": mine, "already": True}
    if site(bundle, theirs.location) != site(bundle, mine):
        where_name = bundle.locations[theirs.location].name if theirs.location in bundle.locations else theirs.location
        raise MoveError(f"{c.name} is at {where_name}, too far away to hear you")
    place(world_dir, who, mine, now, now + timedelta(hours=STAY_HOURS), doing=f"with {caller.name}")
    return {"who": who, "from": theirs.location, "to": mine, "already": False}
