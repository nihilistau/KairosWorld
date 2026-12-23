"""The world's own life: what happens while you're not steering it.

Run by the background worker when the room has been quiet (and from `POST /life`):

1. Needs drift for everyone who lives on their own (`autonomy`, not your character).
2. Whoever has no schedule block and nothing on moves to meet their most pressing need: up to
   the kitchen to cook, into the pool for a swim, to the couch with a book, or to find you for
   company. A move into or out of your room is narrated there.
3. People who find themselves together play out a short scene with each other, in their own
   voices, like Shannon's own time in Kairos. Away from you it is an off-screen scene you can
   read in the Story app; in your room it happens only after you've been quiet for
   `ROOM_QUIET_MINUTES`, so it's there in the chat when you come back. Each exchange is noted
   into everyone's memory like any other.

Limits keep it a background hum: one scene per tick, a cooldown per group, a cap per real hour.
"""

from __future__ import annotations

import random
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from kworld.chat import director, engine, scenes
from kworld.life import bonds, needs
from kworld.llm import ModelClient
from kworld.memory import notes
from kworld.world import clock, presence, state
from kworld.world.loader import WorldBundle, load_world

ROOM_QUIET_MINUTES = 8
SCENE_COOLDOWN_MINUTES = 45      # world minutes before the same group plays another scene
MAX_SCENES_PER_HOUR = 3          # real hour
LINES = (4, 6)

OPENERS = (
    "(You're with {others}. Carry on with what you're doing; say something if you have something to say.)",
    "({others} is here too. Talk the way you would on an ordinary {part}.)",
)


def _quiet_seconds() -> float:
    from kworld.memory import worker
    return time.monotonic() - worker._last_activity


def _autonomous(bundle: WorldBundle) -> list:
    return [c for c in bundle.characters.values()
            if c.autonomy and c.own_time != "off" and not c.controlled_by]


def _near(bundle: WorldBundle, c, here: str) -> list[str]:
    """Places she'd go: rooms in the building she's in, then her home's, then the rest nearby."""
    out: list[str] = []
    def dist(lid: str) -> int:
        r = presence.route(bundle, here, lid)
        return r[0] if r else 999
    for root in (presence.site(bundle, here), c.home and presence.site(bundle, c.home)):
        if not root:
            continue
        rooms = [lid for lid, loc in bundle.locations.items()
                 if lid not in out and loc.kind in ("room", "outdoor") and presence.site(bundle, lid) == root]
        out += sorted(rooms, key=dist)
    for lid, loc in bundle.locations.items():
        if lid in out or loc.kind not in ("room", "outdoor", "building", "area"):
            continue
        r = presence.route(bundle, here, lid)
        if r and r[0] <= 30:
            out.append(lid)
    return out


def _narrate(bundle: WorldBundle, world_dir: Path, now: datetime, user_locs: set[str], c, frm: str, to: str,
             doing: str) -> Optional[dict[str, Any]]:
    cur = scenes.current(world_dir)
    if not cur or cur.get("location") not in user_locs:
        return None
    loc_to = bundle.locations.get(to)
    if frm == cur["location"] and to != frm:
        text = f"{c.name} gets up and heads to the {loc_to.name.lower() if loc_to else to}, {doing}."
    elif to == cur["location"] and frm != to:
        text = f"{c.name} comes in" + ("." if doing.startswith("with ") else f", {doing}.")
    else:
        return None
    return scenes.narrate(world_dir, cur, now, text)


def live_needs(world_dir: Path, bundle: WorldBundle, now: datetime) -> dict[str, dict[str, Any]]:
    """Everyone's needs and desires right now, for the room and the character panel."""
    where = presence.everyone(bundle, world_dir, now)
    out = {}
    for c in _autonomous(bundle):
        w = where[c.id]
        pl = presence.placement(world_dir, c.id, now) or {}
        with_people = any(o != c.id and x.location == w.location for o, x in where.items())
        vals = needs.current(world_dir, c.id, now, pl.get("activity"), with_people)
        out[c.id] = {"needs": vals, "desires": needs.desires(c, vals, now.hour), "doing": w.doing,
                     "activity": pl.get("activity", "")}
    return out


def move_people(world_dir: Path, bundle: WorldBundle, now: datetime, quiet: bool) -> list[dict[str, Any]]:
    where = presence.everyone(bundle, world_dir, now)
    users = [c for c in bundle.characters.values() if c.controlled_by]
    user_locs = {where[u.id].location for u in users}
    moves = []
    for c in _autonomous(bundle):
        w = where[c.id]
        pl = presence.placement(world_dir, c.id, now) or {}
        with_people = any(o != c.id and x.location == w.location for o, x in where.items())
        vals = needs.current(world_dir, c.id, now, pl.get("activity"), with_people)
        needs.save(world_dir, c.id, now, vals, pl.get("activity"), with_people)
        if w.why == "schedule":
            continue                                   # her day has a plan; it wins
        if w.location in user_locs and not quiet:
            continue                                   # never walks out mid-conversation
        if pl and pl.get("activity") and w.until:
            continue                                   # still doing what she chose
        if pl and not pl.get("activity") and w.until and not quiet:
            continue                                   # came along with you; stays a while
        company = None
        if users and any(u.id in c.relationships for u in users):
            company = where[users[0].id].location
        choice = needs.choose(bundle, c, vals, now, w.location, _near(bundle, c, w.location), company)
        if choice is None:
            continue
        a = choice.activity
        doing = f"with {users[0].name}" if a.key == "company" and users else a.doing
        presence.place(world_dir, c.id, choice.location, now, now + timedelta(minutes=a.minutes), doing, a.key)
        needs.save(world_dir, c.id, now, vals, a.key, with_people)
        row = _narrate(bundle, world_dir, now, user_locs, c, w.location, choice.location, doing)
        moves.append({"who": c.id, "from": w.location, "to": choice.location, "activity": a.key,
                      "narrated": bool(row)})
    return moves


def _groups(bundle: WorldBundle, world_dir: Path, now: datetime) -> dict[str, list[str]]:
    by_loc: dict[str, list[str]] = {}
    for cid, w in presence.everyone(bundle, world_dir, now).items():
        by_loc.setdefault(w.location, []).append(cid)
    return by_loc


def play_scene(world_dir: Path, bundle: WorldBundle, client: ModelClient, location: str, cast: list[str],
               now: datetime, in_room: bool, lines: int, rng: random.Random) -> dict[str, Any]:
    """A short scene among `cast` (all model-voiced) at `location`."""
    where = presence.everyone(bundle, world_dir, now)
    present = [cid for cid, w in where.items() if w.location == location]
    if in_room:
        scene = scenes.open_scene(world_dir, location, now, present)
    else:
        scene = scenes.side_scene(world_dir, location, now, present, kind="offscreen")
    start = len(scenes.rows(world_dir, scene))
    voiced = [bundle.characters[c] for c in cast]
    said = 0
    last = ""
    spoken: list[str] = []
    for i in range(lines):
        rows = scenes.rows(world_dir, scene)
        if i == 0:
            speaker = rng.choice(voiced)
        else:
            picked = director.pick([v for v in voiced if v.id != spoken[-1]] or voiced, last, rows, None, spoken[-1])
            speaker = picked[0] if picked else voiced[i % len(voiced)]
        others = [bundle.characters[c].name for c in cast if c != speaker.id]
        nudge = None
        if i == 0:
            from kworld.chat.prompt import part_of_day
            nudge = rng.choice(OPENERS).format(others=" and ".join(others) or "Nobody", part=part_of_day(now))
        text = engine.voice_once(world_dir, bundle, scene, speaker, present, location, now, where,
                                 client.profile, client, nudge=nudge)
        if not text:
            break
        said += 1
        last = text
        spoken.append(speaker.id)
        now = now + timedelta(minutes=1) if not in_room else now
    end = len(scenes.rows(world_dir, scene))
    if not in_room:
        scenes.close_side_scene(world_dir, scene)
    notes.enqueue(world_dir, scene["id"], start, end)
    return {"scene": scene["id"], "location": location, "cast": cast, "lines": said, "in_room": in_room}


def scenes_due(world_dir: Path, bundle: WorldBundle, now: datetime, quiet: bool,
               real_now: float) -> list[tuple[str, list[str], bool]]:
    led = state.section(world_dir, "autoplay")
    recent = [t for t in led.get("real", []) if real_now - t < 3600]
    if len(recent) >= MAX_SCENES_PER_HOUR:
        return []
    users = {c.id for c in bundle.characters.values() if c.controlled_by}
    out = []
    for loc, ids in _groups(bundle, world_dir, now).items():
        cast = sorted(i for i in ids if i not in users and bundle.characters[i].role != "npc"
                      and bundle.characters[i].own_time != "off")
        if len(cast) < 2:
            continue
        in_room = bool(users & set(ids))
        if in_room and not quiet:
            continue
        last = led.get("group:" + "+".join(cast))
        if last:
            try:
                if (now - datetime.fromisoformat(last)).total_seconds() < SCENE_COOLDOWN_MINUTES * 60:
                    continue
            except ValueError:
                pass
        out.append((loc, cast, in_room))
    return out


def tick(world_dir: Path, client: Optional[ModelClient], now: Optional[datetime] = None,
         quiet: Optional[bool] = None, seed: Optional[int] = None) -> dict[str, Any]:
    bundle = load_world(world_dir)
    if bundle.world is None:
        return {}
    now = now or clock.world_now(bundle.world.clock)
    quiet = (_quiet_seconds() >= ROOM_QUIET_MINUTES * 60) if quiet is None else quiet
    out: dict[str, Any] = {}
    moves = move_people(world_dir, bundle, now, quiet)
    if moves:
        out["moves"] = moves
    if client is None:
        return out
    due = scenes_due(world_dir, bundle, now, quiet, time.time())
    if due:
        rng = random.Random(seed if seed is not None else time.time())
        loc, cast, in_room = due[0]
        bundle = bonds.effective(load_world(world_dir), world_dir, now)   # in memory only
        res = play_scene(world_dir, bundle, client, loc, cast, now, in_room, rng.randint(*LINES), rng)
        led = state.section(world_dir, "autoplay")
        real = [t for t in led.get("real", []) if time.time() - t < 3600] + [time.time()]
        state.update_section(world_dir, "autoplay", **{"group:" + "+".join(cast): now.isoformat(), "real": real})
        out["scene"] = res
    return out
