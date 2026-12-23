"""Own time: what characters do with their days when nobody is talking to them.

- A character with `own_time: full` (Shannon) writes a journal entry each night about her day,
  and a weekly chapter about her week. The journal becomes a `diary` memory; the chapter a
  `story` memory, and it may update the one line of how she sees the people closest to her.
- A character with `own_time: light` gets a one-line memory of their off-screen day, built
  from their schedule with no model call.
- `off` (the user's own character) gets nothing.

Ported rules from Kairos, where they were learned the hard way:
- A distillate never reads a distillate. The chapter reads journals and scene recaps, never
  earlier chapters, so it can't drift further from what actually happened each week.
- A chapter needs at least two days of material, or it isn't about a week; then nothing is
  written. A missing chapter is recoverable; a false one becomes who she is.
- Each day and each week is written once. A day missed while the app was closed is caught up
  later, at most CATCH_UP_DAYS back.
"""

from __future__ import annotations

from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path
from typing import Any, Optional

from kworld.chat import scenes
from kworld.llm import ModelClient, ModelError
from kworld.memory import frame
from kworld.memory import store as mstore
from kworld.memory.extract import parse_json
from kworld.world import clock, presence, state, store
from kworld.world.loader import WorldBundle, load_world
from kworld.world.schema import Character

#: The day is over (and the journal can be written) from this hour of world time.
DAY_ENDS = 22
CATCH_UP_DAYS = 3
CHAPTER_WEEKDAY = 6           # Sunday
MIN_CHAPTER_DAYS = 2
MAX_VIEW_CHARS = 200

JOURNAL = """You are {name}. It is the end of {day}. Write tonight's entry in your private journal:
first person, your own voice, 80 to 180 words. What happened today, who you saw, what you felt,
what is on your mind for tomorrow. Write only what is in the notes; if the day was quiet, say so
honestly. No headings, no lists, no date line. You are a person living your life; nothing in your
journal says or hints otherwise.

Who you are, briefly: {summary}

Today:
{notes}"""

CHAPTER = """You are {name}. It is the end of the week of {week}. Below are your journal entries and
what happened in your scenes this week. Reply with ONE JSON object and nothing else:
{{"chapter": "one paragraph, first person, at most 150 words: the shape of your week, what
changed, what you keep coming back to. Say what is true, not what is cheerful. Don't let one
evening stand for the week.",
 "views": {{"<id of someone in YOUR PEOPLE>": "one line, how you see them now (only if it changed)"}}}}
You are a person living your life; nothing you write says or hints otherwise.

YOUR PEOPLE: {people}

This week:
{notes}"""


class OwnTimeError(Exception):
    pass


def _ledger(world_dir: Path) -> dict[str, Any]:
    return state.section(world_dir, "own_time")


def _mark(world_dir: Path, key: str, value: str) -> None:
    state.update_section(world_dir, "own_time", **{key: value})


def last_full_day(now: datetime) -> date:
    """The latest day that is over: today once DAY_ENDS has passed, otherwise yesterday."""
    return now.date() if now.hour >= DAY_ENDS else now.date() - timedelta(days=1)


def days_due(world_dir: Path, cid: str, now: datetime) -> list[date]:
    last = last_full_day(now)
    done = _ledger(world_dir).get(f"day:{cid}")
    start = date.fromisoformat(done) + timedelta(days=1) if done else last
    start = max(start, last - timedelta(days=CATCH_UP_DAYS - 1))
    out, d = [], start
    while d <= last:
        out.append(d)
        d += timedelta(days=1)
    return out


def _rows_on(world_dir: Path, day: date) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    """Scenes with lines on `day`, and those lines."""
    out = []
    key = day.isoformat()
    for sc in scenes.all_scenes(world_dir):
        if not str(sc.get("started", ""))[:10] <= key <= str(sc.get("last_at") or sc.get("started", ""))[:10]:
            continue
        rows = [r for r in scenes.rows(world_dir, sc) if str(r.get("at", ""))[:10] == key]
        if rows:
            out.append((sc, rows))
    return out


def _day_notes(bundle: WorldBundle, world_dir: Path, c: Character, day: date) -> str:
    names = {x.id: x.name for x in bundle.characters.values()}
    lines = []
    for sc, rows in _rows_on(world_dir, day):
        if c.id not in (sc.get("present") or []) and not any(r.get("speaker") == c.id for r in rows):
            continue
        loc = bundle.locations.get(sc.get("location", ""))
        lines.append(f"In {loc.name if loc else sc.get('location')}:")
        for r in rows[-30:]:
            who = "(the world)" if r.get("speaker") == scenes.NARRATOR else names.get(r.get("speaker"), r.get("speaker"))
            lines.append(f"  {who}: {r.get('text', '')[:300]}")
    for r in mstore.load(world_dir, c.id).live():
        if str(r.get("at", ""))[:10] == day.isoformat() and r.get("kind") in ("event", "feeling", "fact", "relationship"):
            lines.append(f"- I noted: {r['text']}")
    for b in c.schedule:
        noon = datetime.combine(day, dtime(hour=int(b.start[:2]), minute=int(b.start[3:])))
        if presence.block_covers(b, noon) and b.doing:
            loc = bundle.locations.get(b.at)
            lines.append(f"- {b.start} to {b.end}: {b.doing} ({loc.name if loc else b.at})")
    return "\n".join(lines) or "Nothing much happened. A quiet day at home."


def write_journal(world_dir: Path, client: ModelClient, cid: str, day: date,
                  bundle: Optional[WorldBundle] = None) -> Optional[dict[str, Any]]:
    bundle = bundle or load_world(world_dir)
    c = bundle.characters[cid]
    prompt = JOURNAL.format(name=c.name, day=day.strftime("%A %d %B"), summary=c.summary or c.name,
                            notes=_day_notes(bundle, world_dir, c, day))
    try:
        text = client.chat([{"role": "user", "content": prompt}], temperature=0.8, max_tokens=400).strip()
    except ModelError as err:
        raise OwnTimeError(str(err)) from None
    _mark(world_dir, f"day:{cid}", day.isoformat())
    if not text or frame.off_frame(text, about_self=True):
        return None
    at = datetime.combine(day, dtime(hour=DAY_ENDS, minute=30)).isoformat()
    [row] = mstore.append(world_dir, cid, [{"kind": "diary", "text": text[:2000], "how": "saw", "importance": 3,
                                            "at": at, "journal": day.isoformat()}])
    return row


def light_day(world_dir: Path, cid: str, day: date, bundle: Optional[WorldBundle] = None) -> Optional[dict[str, Any]]:
    """One line about an off-screen day, from the schedule. No model."""
    bundle = bundle or load_world(world_dir)
    c = bundle.characters[cid]
    bits = []
    for b in c.schedule:
        noon = datetime.combine(day, dtime(hour=int(b.start[:2]), minute=int(b.start[3:])))
        if presence.block_covers(b, noon) and b.doing:
            loc = bundle.locations.get(b.at)
            bits.append(f"{b.doing} at {loc.name if loc else b.at}" if loc and loc.name.lower() not in b.doing.lower() else b.doing)
    _mark(world_dir, f"day:{cid}", day.isoformat())
    if not bits:
        return None
    text = f"{day.strftime('%A')}: " + ", then ".join(bits) + "."
    at = datetime.combine(day, dtime(hour=DAY_ENDS, minute=30)).isoformat()
    [row] = mstore.append(world_dir, cid, [{"kind": "event", "text": text, "how": "saw", "importance": 1, "at": at,
                                            "journal": day.isoformat()}])
    return row


def week_due(world_dir: Path, cid: str, now: datetime) -> Optional[date]:
    """The Sunday ending the latest finished week, if its chapter isn't written yet."""
    last = last_full_day(now)
    sunday = last - timedelta(days=(last.weekday() - CHAPTER_WEEKDAY) % 7)
    done = _ledger(world_dir).get(f"week:{cid}")
    if done and date.fromisoformat(done) >= sunday:
        return None
    return sunday


def write_chapter(world_dir: Path, client: ModelClient, cid: str, sunday: date,
                  bundle: Optional[WorldBundle] = None) -> Optional[dict[str, Any]]:
    bundle = bundle or load_world(world_dir)
    c = bundle.characters[cid]
    monday = sunday - timedelta(days=6)
    rows = [r for r in mstore.load(world_dir, cid).live()
            if monday.isoformat() <= str(r.get("at", ""))[:10] <= sunday.isoformat()
            and r.get("kind") in ("diary", "scene")]          # never "story": a chapter never reads a chapter
    days = {str(r.get("at", ""))[:10] for r in rows}
    _mark(world_dir, f"week:{cid}", sunday.isoformat())
    if len(days) < MIN_CHAPTER_DAYS:
        return None
    notes = "\n".join(f"({str(r['at'])[:10]}, {'journal' if r['kind'] == 'diary' else 'scene'}) {r['text']}"
                      for r in sorted(rows, key=lambda r: r.get("at", "")))
    people = ", ".join(f"{o} ({bundle.characters[o].name})" for o in c.relationships if o in bundle.characters)
    prompt = CHAPTER.format(name=c.name, week=monday.strftime("%d %B"), people=people or "nobody yet", notes=notes)
    try:
        data = parse_json(client.chat([{"role": "user", "content": prompt}], temperature=0.6, max_tokens=700))
    except (ModelError, ValueError) as err:
        raise OwnTimeError(str(err)) from None
    text = str(data.get("chapter", "")).strip()
    if not text or frame.off_frame(text, about_self=True):
        return None
    at = datetime.combine(sunday, dtime(hour=23)).isoformat()
    [row] = mstore.append(world_dir, cid, [{"kind": "story", "text": text[:2000], "how": "saw", "importance": 4,
                                            "at": at, "chapter": sunday.isoformat()}])
    views = data.get("views") or {}
    if isinstance(views, dict) and views:
        cd = c.model_dump(mode="json")
        changed = False
        for other, view in views.items():
            if other in cd["relationships"] and isinstance(view, str) and view.strip() and not frame.off_frame(view):
                cd["relationships"][other]["view"] = view.strip()[:MAX_VIEW_CHARS]
                changed = True
        if changed:
            store.save_entity(world_dir, "character", cd, by=f"chapter:{sunday.isoformat()}")
    return row


def run_due(world_dir: Path, client: Optional[ModelClient], now: Optional[datetime] = None) -> dict[str, int]:
    """Write whatever is due. Light days need no model; journals and chapters do."""
    bundle = load_world(world_dir)
    if bundle.world is None:
        return {}
    now = now or clock.world_now(bundle.world.clock)
    out = {"journals": 0, "light": 0, "chapters": 0, "consolidated": 0}
    for cid, c in bundle.characters.items():
        if c.controlled_by or c.own_time == "off":
            continue
        for day in days_due(world_dir, cid, now):
            if c.own_time == "light":
                out["light"] += bool(light_day(world_dir, cid, day, bundle))
            elif client is not None:
                out["journals"] += bool(write_journal(world_dir, client, cid, day, bundle))
        if c.own_time == "full" and client is not None:
            sunday = week_due(world_dir, cid, now)
            if sunday is not None:
                out["chapters"] += bool(write_chapter(world_dir, client, cid, sunday, bundle))
    # After the journals (which read the day's short-term notes): the nightly consolidation.
    last = last_full_day(now)
    done = _ledger(world_dir).get("consolidated")
    if not done or date.fromisoformat(done) < last:
        from kworld.memory import consolidate
        cut = datetime.combine(last, dtime(hour=23, minute=59, second=59))
        res = consolidate.run_all(world_dir, client, cut)
        _mark(world_dir, "consolidated", last.isoformat())
        out["consolidated"] = sum(r.get("from", 0) for r in res.values())
    return out
