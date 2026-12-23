"""Playing an arc: the chat jumps to the start of the story and the cast plays it out.

`start` sets the scene: the arc's beats are reset, the clock moves on to its start time (never
back), the cast and your character are placed where it begins, a fresh scene opens and the
opening is narrated. Then each `step` is one line from whoever the director picks among the
cast, steered hard toward the current beat. You can type into the chat at any time; your line is
part of the same scene and the story carries on around it.

The engine moves the story on, not the model: after `MIN_LINES` lines on a beat it asks the
model a yes/no question about whether the beat has happened, and after `MAX_LINES` it moves on
anyway with a narrated "a little later". A beat with `where` moves everyone there first.
"""

from __future__ import annotations

import re
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterator, Optional

from kworld.chat import director, engine, scenes
from kworld.config import ModelProfile, UserProfile
from kworld.llm import ModelClient, ModelError
from kworld.memory import notes
from kworld.story import arcs
from kworld.world import clock, media, presence, state, store
from kworld.world.loader import load_world

MIN_LINES = 6
CHECK_EVERY = 3
MAX_LINES = 14
STAY_HOURS = 4


_LOCK = threading.RLock()     # a chat turn and a story step can finish at the same moment


class PlayError(Exception):
    pass


def _ledger(world_dir: Path) -> dict[str, Any]:
    return state.section(world_dir, "arcplay")


def playing(world_dir: Path) -> Optional[dict[str, Any]]:
    led = _ledger(world_dir)
    cur = scenes.current(world_dir)
    p = led.get("playing")
    if not p or not cur or cur["id"] != p.get("scene"):
        return None
    return p


def _set(world_dir: Path, value: Optional[dict[str, Any]]) -> None:
    state.update_section(world_dir, "arcplay", playing=value)


def _cast(bundle, arc) -> list[str]:
    ids = list(dict.fromkeys(([arc.protagonist] if arc.protagonist else []) + list(arc.cast)))
    return [i for i in ids if i in bundle.characters] or [c for c in bundle.characters]


def start(world_dir: Path, user: UserProfile, arc_id: str) -> dict[str, Any]:
    bundle = load_world(world_dir)
    arc = bundle.entities.get("arc", {}).get(arc_id)
    if arc is None:
        raise PlayError(f"no arc {arc_id!r}")
    if not arc.beats:
        raise PlayError("this arc has no beats to play")
    now = clock.world_now(bundle.world.clock)
    if arc.start_time and re.match(r"^\d\d:\d\d$", arc.start_time):
        h, m = map(int, arc.start_time.split(":"))
        target = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if target < now:
            target += timedelta(days=1)
        engine._skip(world_dir, bundle, (target - now).total_seconds() / 60)
        bundle = load_world(world_dir)
        now = clock.world_now(bundle.world.clock)
    me = bundle.characters.get(user.character)
    cast = _cast(bundle, arc)
    where = presence.everyone(bundle, world_dir, now)

    def place_of(cid):
        w = where.get(cid) if cid else None
        return w.location if w else None

    first = arc.beats[0].where
    # Where it begins is settled before anything is changed, so a story that can't start
    # leaves the arc's progress as it was.
    loc = next((l for l in (first, arc.start, place_of(arc.protagonist), place_of(me and me.id))
                if l and l in bundle.locations), None)
    if loc is None:
        raise PlayError("this story has nowhere to begin: give its first beat or the arc a place")
    data = arc.model_dump(mode="json", exclude_none=True)
    data = arcs.mark(data, 0, False, now.isoformat())       # from the start: every beat undone
    data["status"] = "running"
    store.save_entity(world_dir, "arc", data, by=f"play:{arc_id}")
    until = now + timedelta(hours=STAY_HOURS)
    for cid in cast:
        presence.place(world_dir, cid, loc, now, None if bundle.characters[cid].controlled_by else until, "")
    if me is not None:
        presence.place(world_dir, me.id, loc, now, None, "")
    present = sorted(set(cast) | ({me.id} if me else set()))
    scene = scenes.fresh_scene(world_dir, loc, now, present, arc=arc_id)
    opening = arc.opening or arc.premise or f"{arc.name} begins."
    row = scenes.narrate(world_dir, scene, now, opening)
    _set(world_dir, {"arc": arc_id, "scene": scene["id"], "beat": 0, "lines": 0, "start_row": 1})
    shown = [{"id": m.id, "type": m.type, "links": list(m.links)} for m in media.for_arc_start(bundle, arc_id)]
    return {"scene": scene["id"], "location": loc, "opening": row, "cast": cast, "media": shown}


def stop(world_dir: Path) -> None:
    _set(world_dir, None)


def _beat_happened(client: ModelClient, goal: str, lines: list[str]) -> bool:
    q = ("Here is part of a scene:\n" + "\n".join(lines[-12:]) +
         f"\n\nHas this clearly happened in it: \"{goal}\"? Answer with one word, yes or no.")
    try:
        ans = client.chat([{"role": "user", "content": q}], temperature=0.0, max_tokens=4)
    except ModelError:
        return False
    return ans.strip().lower().startswith("y")


def step(world_dir: Path, user: UserProfile, profile: ModelProfile,
         client: Optional[ModelClient] = None) -> Iterator[dict[str, Any]]:
    """One line of the story, streamed like a chat turn, then maybe the beat moves on.
    Extra events: {"event": "beat", "index", "title"} and {"event": "end"}."""
    p = playing(world_dir)
    if p is None:
        yield {"event": "error", "message": "No story is playing here. Press Play on an arc to start one."}
        return
    s = engine.situation(world_dir, user)
    arc = s.bundle.entities.get("arc", {}).get(p["arc"])
    if arc is None or arcs.current(arc) is None:
        stop(world_dir)
        yield {"event": "end"}
        return
    i = arcs.current(arc)
    beat = arc.beats[i]
    scene = scenes.current(world_dir)
    rows = scenes.rows(world_dir, scene)
    cast = [c for c in _cast(s.bundle, arc) if c in s.present]
    voiced = [s.bundle.characters[c] for c in cast if not s.bundle.characters[c].controlled_by]
    if not voiced:
        yield {"event": "error", "message": "Nobody in the story is here to play it."}
        return
    last = next((r for r in reversed(rows) if r.get("speaker") != scenes.NARRATOR), None)
    pool = [v for v in voiced if not last or v.id != last.get("speaker")] or voiced
    picked = director.pick(pool, (last or {}).get("text", ""), rows, arc.protagonist, s.user.id, s.user)
    speaker = picked[0] if picked else pool[0]
    extra = _beat_block(beat.goal)
    own = client is None
    client = client or ModelClient(profile)
    before = len(rows)
    try:
        text = yield from engine._voice(world_dir, s, scene, speaker, profile, client, None, extra)
        if text is None:
            return
        lines = _recent_lines(world_dir, s.bundle, scene)
        yield from _progress(world_dir, s, arc, p, i, 1, client, lines)
    finally:
        notes.enqueue(world_dir, scene["id"], before, len(scenes.rows(world_dir, scene)))
        if own:
            client.close()


def _beat_block(goal: str) -> str:
    return (f"# What happens now\n{goal} Make it happen in this scene, through what you say and do, "
            "in your own way and at your own pace. Never mention stories or what is supposed to happen.")


def _recent_lines(world_dir: Path, bundle, scene: dict[str, Any]) -> list[str]:
    return [f"{bundle.characters[r['speaker']].name if r['speaker'] in bundle.characters else ''}: {r['text']}"
            for r in scenes.rows(world_dir, scene)[-12:] if r.get("speaker") != scenes.NARRATOR]


def _progress(world_dir: Path, s, arc, p: dict[str, Any], i: int, added: int,
              client: Optional[ModelClient], lines: list[str], force: bool = False) -> Iterator[dict[str, Any]]:
    """Count `added` lines toward beat `i`, and move the story on when the beat has happened
    (asked of the model every few lines), when it has run long, or when `force` (marked by hand)."""
    with _LOCK:
        now_p = playing(world_dir)
        arc_now = load_world(world_dir).entities.get("arc", {}).get(arc.id)
        if now_p is None or now_p.get("arc") != arc.id or arc_now is None or arcs.current(arc_now) != i:
            return                  # stopped, or another turn already moved it on
        yield from _progress_locked(world_dir, s, arc_now, now_p, i, added, client, lines, force)


def _progress_locked(world_dir: Path, s, arc, p: dict[str, Any], i: int, added: int,
                     client: Optional[ModelClient], lines: list[str], force: bool) -> Iterator[dict[str, Any]]:
    before = int(p.get("lines", 0))
    n = before + added
    checks = client is not None and n >= MIN_LINES and (n // CHECK_EVERY) > (before // CHECK_EVERY)
    if not (force or n >= MAX_LINES or (checks and _beat_happened(client, arc.beats[i].goal, lines))):
        _set(world_dir, {**p, "lines": n})
        return
    beat = arc.beats[i]
    now = clock.world_now(load_world(world_dir).world.clock)
    scene = scenes.current(world_dir)
    data = arcs.mark(arc.model_dump(mode="json", exclude_none=True), i, True, now.isoformat(), scene and scene["id"])
    store.save_entity(world_dir, "arc", data, by="user" if force else f"play:{arc.id}")
    shown = [{"id": m.id, "type": m.type, "links": list(m.links)} for m in media.for_beat(load_world(world_dir), arc.id, i)]
    yield {"event": "beat", "index": i, "title": beat.title, "media": shown}
    nxt = i + 1 if i + 1 < len(arc.beats) else None
    if nxt is None:
        if scene:
            scenes.narrate(world_dir, scene, now, "And that, for now, is how it went.")
        stop(world_dir)
        yield {"event": "end"}
        return
    where = arc.beats[nxt].where
    if where and where in s.bundle.locations and where != s.location:
        _move_cast(world_dir, s, arc, where, now)
    elif scene:
        scenes.narrate(world_dir, scene, now, "A little later.")
    _set(world_dir, {**p, "scene": scenes.current(world_dir)["id"], "beat": nxt, "lines": 0})


def _live(world_dir: Path, user: UserProfile):
    """(situation, arc, ledger, beat index) for the story playing here, or None."""
    p = playing(world_dir)
    if p is None:
        return None
    s = engine.situation(world_dir, user)
    arc = s.bundle.entities.get("arc", {}).get(p["arc"])
    if arc is None or arcs.current(arc) is None:
        return None
    return s, arc, p, arcs.current(arc)


def turn_steer(world_dir: Path, user: UserProfile) -> str:
    """While a story plays (running or paused), a chat turn is steered at the current beat too."""
    live = _live(world_dir, user)
    if live is None:
        return ""
    _s, arc, _p, i = live
    return _beat_block(arc.beats[i].goal)


def after_turn(world_dir: Path, user: UserProfile, added: int,
               client: Optional[ModelClient]) -> Iterator[dict[str, Any]]:
    """A chat turn during a story counts toward its beat, like the story's own lines."""
    live = _live(world_dir, user)
    if live is None or added <= 0:
        return
    s, arc, p, i = live
    yield from _progress(world_dir, s, arc, p, i, added, client, _recent_lines(world_dir, s.bundle, scenes.current(world_dir)))


def mark_done(world_dir: Path, user: UserProfile) -> dict[str, Any]:
    """Mark the playing story's current beat done by hand and move on, as the engine would."""
    live = _live(world_dir, user)
    if live is None:
        raise PlayError("No story is playing here.")
    s, arc, p, i = live
    out: dict[str, Any] = {"media": [], "ended": False}
    for ev in _progress(world_dir, s, arc, p, i, 0, None, [], force=True):
        if ev["event"] == "beat":
            out["media"] = ev["media"]
        elif ev["event"] == "end":
            out["ended"] = True
    return out


def _move_cast(world_dir: Path, s, arc, to: str, now: datetime) -> None:
    until = now + timedelta(hours=STAY_HOURS)
    who = [c for c in s.present if c in _cast(s.bundle, arc) or c == s.user.id]
    for cid in who:
        presence.place(world_dir, cid, to, now, None if s.bundle.characters[cid].controlled_by else until, "")
    scene = scenes.fresh_scene(world_dir, to, now, who, arc=arc.id)
    loc = s.bundle.locations[to]
    scenes.narrate(world_dir, scene, now, f"Later, at {loc.name}.")
