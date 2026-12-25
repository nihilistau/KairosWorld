"""One turn of a scene: the user says something, a character answers.

M1 is one-to-one: the director picks the main companion if they are present, otherwise the
first model-voiced character in the room. The many-character director comes in M4.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterator, Optional

from kworld.chat import director, prompt, scenes, stance
from kworld.memory import decay, notes, recall
from kworld.memory import store as mstore
from kworld.memory import worker
from kworld.life import bonds, initiative, needs
from kworld.config import ModelProfile, UserProfile
from kworld.llm import ModelClient, ModelError, stream_chat
from kworld.world import clock, media, moves, presence, state, store, wish
from kworld.world.loader import WorldBundle, load_world
from kworld.world.schema import Character

REMIND = ("Stay in the world. You are a person living this life, not a program, and nothing in "
          "your reply may say or hint otherwise. Answer again, in character.")


class TurnError(Exception):
    pass


@dataclass
class Situation:
    bundle: WorldBundle
    user: Character
    location: str
    present: list[str]
    now: datetime
    where: dict[str, presence.Whereabouts]


def situation(world_dir: Path, user: UserProfile) -> Situation:
    b = load_world(world_dir)
    if b.world is None:
        raise TurnError("world.yaml is invalid")
    me = b.characters.get(user.character)
    if me is None:
        raise TurnError(f"the profile's character {user.character!r} is not in this world")
    now = clock.world_now(b.world.clock)
    bonds.effective(b, world_dir, now)      # in memory only: never save a character from `b`
    where = presence.everyone(b, world_dir, now)
    loc = where[me.id].location
    present = [cid for cid, w in where.items() if w.location == loc]
    if me.id not in present:
        present.append(me.id)
    return Situation(b, me, loc, present, now, where)


def pick_speaker(s: Situation, rows: Optional[list[dict[str, Any]]] = None) -> Optional[Character]:
    """Who the room's portrait shows: whoever would answer a plain line now."""
    voiced = director.voiced_here(s.present, s.bundle.characters, s.user.id)
    main = s.bundle.world.main_companion if s.bundle.world else None
    picked = director.pick(voiced, "...", rows or [], main, s.user.id)
    return picked[0] if picked else None


def _clean(speaker: Character, text: str) -> tuple[Optional[str], str]:
    mood, text = prompt.split_mood(text)
    text = re.sub(rf"^\s*{re.escape(speaker.name)}\s*:\s*", "", text)
    return mood, text


def view(world_dir: Path, user: UserProfile, limit: int = 200) -> dict[str, Any]:
    """What the room shows: where you are, who is here with their moods, and the scene so far."""
    s = situation(world_dir, user)
    cur = scenes.current(world_dir)
    rows = scenes.rows(world_dir, cur, limit) if cur and cur.get("location") == s.location else []
    people = []
    for cid in s.present:
        c = s.bundle.characters[cid]
        st = state.character(world_dir, cid)
        people.append({"id": cid, "name": c.name, "role": c.role, "you": cid == s.user.id,
                       "mood": st["mood"], "outfit": st["outfit"], "doing": s.where[cid].doing})
    away = []
    for cid, w in s.where.items():
        if w.location != s.location:
            c = s.bundle.characters[cid]
            wl = s.bundle.locations.get(w.location)
            away.append({"id": cid, "name": c.name, "location": w.location,
                         "place": wl.name if wl else w.location, "doing": w.doing,
                         "nearby": presence.site(s.bundle, w.location) == presence.site(s.bundle, s.location)})
    loc = s.bundle.locations.get(s.location)
    speaker = pick_speaker(s, rows)
    return {"now": s.now.isoformat(), "time": prompt.say_time(s.now), "part_of_day": prompt.part_of_day(s.now),
            "location": {"id": s.location, "name": loc.name if loc else s.location,
                         "description": loc.description if loc else ""},
            "people": people, "away": away, "focus": speaker.id if speaker else None, "rows": rows,
            "scene": cur["id"] if rows else None}


def _names(bundle: WorldBundle, ids: list[str]) -> str:
    names = [bundle.characters[i].name for i in ids if i in bundle.characters]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1] if names else ""


def _arrival(s: Situation, moved: list[str], minutes: int) -> str:
    loc = s.bundle.locations.get(s.location)
    place = loc.name if loc else s.location
    who = _names(s.bundle, moved)
    lead = ""
    if minutes >= presence.SKIP_FROM_MINUTES:
        lead = f"{minutes} minutes later, "
    one = len(moved) == 1
    kind = loc.kind if loc else "building"
    if kind == "room":
        line = f"{lead}{who} {'comes' if one else 'come'} into the {place.lower()}."
    elif kind == "outdoor":
        line = f"{lead}{who} {'goes' if one else 'go'} out to the {place.lower()}."
    else:
        line = f"{lead}{who} {'arrives' if one else 'arrive'} at {place}."
    here = [cid for cid in s.present if cid not in moved]
    if here:
        bits = []
        for cid in here:
            d = s.where[cid].doing
            bits.append(s.bundle.characters[cid].name + (f" ({d})" if d else ""))
        line += " " + ", ".join(bits) + (" is" if len(here) == 1 else " are") + " here."
    else:
        line += " Nobody else is here."
    return line


def go(world_dir: Path, user: UserProfile, to: str, bring: Optional[list[str]] = None) -> dict[str, Any]:
    """Move the user's character (and anyone they bring) somewhere. Long trips move the clock."""
    s = situation(world_dir, user)
    try:
        trip = presence.move(s.bundle, world_dir, s.user, to, s.now, bring)
    except presence.MoveError as err:
        raise TurnError(str(err)) from None
    if trip["from"] == to:
        return {**trip, "said": None}
    if trip["minutes"] >= presence.SKIP_FROM_MINUTES:
        _skip(world_dir, s.bundle, trip["minutes"])
    after = situation(world_dir, user)
    scene = scenes.open_scene(world_dir, after.location, after.now, after.present)
    row = scenes.narrate(world_dir, scene, after.now, _arrival(after, trip["moved"], trip["minutes"]))
    worker.touch()
    return {**trip, "said": row}


def call(world_dir: Path, user: UserProfile, who: str) -> dict[str, Any]:
    """Call someone in the same building to come to you."""
    s = situation(world_dir, user)
    try:
        out = presence.call_over(s.bundle, world_dir, s.user, who, s.now)
    except presence.MoveError as err:
        raise TurnError(str(err)) from None
    if out["already"]:
        return {**out, "said": None}
    after = situation(world_dir, user)
    scene = scenes.open_scene(world_dir, after.location, after.now, after.present)
    name = s.bundle.characters[who].name
    row = scenes.narrate(world_dir, scene, after.now, f"{s.user.name} calls out, and {name} comes in.")
    return {**out, "said": row}


def ask(world_dir: Path, user: UserProfile, text: str, around: Any = None,
        client: Optional[Callable[[], ModelClient]] = None) -> dict[str, Any]:
    """Change the world by asking ("make it night, and it's raining"); see world/wish.py. `client`
    makes a model client, and is only called for words the rules can't read."""
    s = situation(world_dir, user)
    text = text.strip()[:wish.MAX_TEXT]
    if not text:
        raise TurnError("say what to change")
    near = wish.Around.of(around)
    others = [s.bundle.characters[c] for c in s.present if c != s.user.id]
    company = wish.Company(s.user, others, {c.id: moves.for_character(s.bundle, c.id) for c in others})
    mine = [i for i in s.bundle.entities["item"].values() if i.at == s.location and i.look]
    ops, unread = wish.read(text, company, near, mine)
    why = ""
    if unread and client is not None:
        worker.busy(True)
        try:
            model = client()
            try:
                more = wish.ask_model(model, unread, company, near)
            finally:
                model.close()
            ops, unread = ops + more, [] if more else unread
        except ModelError:
            why = " The chat model might have understood it, but it isn't running."
        finally:
            worker.busy(False)
    g = wish.grant(world_dir, user, s.location, company, s.now, ops, near)
    if unread:
        g.cannot.append(wish.unclear(unread))
    line = wish.told(g)
    row = None
    if line:
        after = situation(world_dir, user)
        row = scenes.narrate(world_dir, scenes.open_scene(world_dir, after.location, after.now, after.present), after.now, line)
        worker.touch()
    return {"changed": bool(g.done or g.switch), "said": wish.say(g) + why, "switch": g.switch, "perform": g.perform,
            "undo": len(g.done) > len(g.perform), "row": row}      # a movement is over when it is over: nothing to undo


def _skip(world_dir: Path, bundle: WorldBundle, minutes: float) -> None:
    c = clock.skip(bundle.world.clock, minutes * 60)
    data = bundle.world.model_dump(mode="json", exclude_none=True)
    data["clock"] = c.model_dump(mode="json", exclude_none=True)
    store.save_world(world_dir, data, by="clock")


def run_turn(world_dir: Path, user: UserProfile, profile: ModelProfile, text: str,
             client: Optional[ModelClient] = None, extra: str = "") -> Iterator[dict[str, Any]]:
    """Record what the user said, then stream the replies as events. The director picks who
    answers; several people can answer in turn, each in their own generation.

    {"event": "said", "row": ...}        the user's line, as stored
    {"event": "speaker", "id", "name"}  who is answering now
    {"event": "delta", "text"}           a piece of the reply (mood tag already removed)
    {"event": "replace", "text"}         the whole reply again, when it had to be asked for twice
    {"event": "done", "row", "mood"}     the reply as stored (then maybe another speaker)
    {"event": "error", "message"}

    `extra` is added to every speaker's prompt (a playing story steers turns at its beat).
    """
    worker.touch()
    s = situation(world_dir, user)
    scene = scenes.open_scene(world_dir, s.location, s.now, s.present)
    before = scenes.rows(world_dir, scene)
    text = text.strip()
    if text:
        said = {"at": s.now.isoformat(), "speaker": s.user.id, "text": text}
        shown = media.for_words(s.bundle, text, location=s.location, present=s.present)
        if shown:
            said["media"] = [{"id": m.id, "type": m.type, "links": list(m.links)} for m in shown]
        row = scenes.append(world_dir, scene, said)
        yield {"event": "said", "row": row}

    voiced = director.voiced_here(s.present, s.bundle.characters, s.user.id)
    main = s.bundle.world.main_companion if s.bundle.world else None
    queue = director.pick(voiced, text, before, main, s.user.id, s.user)
    if not queue:
        yield {"event": "error", "message": "Nobody else is here to answer."}
        return

    own = client is None
    client = client or ModelClient(profile)
    spoken: list[str] = []
    start = len(before)
    worker.busy(True)
    try:
        while queue and len(spoken) < director.MAX_SPEAKERS:
            speaker = queue.pop(0)
            if speaker.id in spoken:
                continue
            reply = yield from _voice(world_dir, s, scene, speaker, profile, client, None, extra)
            if reply is None:
                break
            spoken.append(speaker.id)
            nxt = director.follow_up(reply, voiced, spoken + [c.id for c in queue])
            if nxt is not None:
                queue.append(nxt)
        worker.touch()
    finally:
        worker.busy(False)
        notes.enqueue(world_dir, scene["id"], start, len(scenes.rows(world_dir, scene)))
        if own:
            client.close()


def _cast_cut(bundle: WorldBundle, speaker: Character, text: str) -> str:
    """The cast check: a reply stops where it starts writing someone else's lines."""
    others = [n for c in bundle.characters.values() if c.id != speaker.id for n in (c.name, *c.aliases)]
    if not others:
        return text
    pat = re.compile(r"(^|\n)\s*[*_]{0,2}(" + "|".join(re.escape(n) for n in others) + r")[*_]{0,2}\s*:", re.IGNORECASE)
    m = pat.search(text)
    return text[:m.start()].rstrip() if m else text


def _voice(world_dir: Path, s: Situation, scene: dict[str, Any], speaker: Character, profile: ModelProfile,
           client: ModelClient, nudge: Optional[str] = None, extra: str = ""):
    """One character's reply, streamed. Returns the stored text, or None after an error."""
    yield {"event": "speaker", "id": speaker.id, "name": speaker.name}
    try:
        rows = scenes.rows(world_dir, scene)
        recent = " ".join(r.get("text", "") for r in rows[-6:])
        asked = next((r.get("text", "") for r in reversed(rows) if r.get("speaker") != speaker.id), "")
        budget = max(1200, profile.context_tokens * prompt.CHARS_PER_TOKEN // 6)
        names = {c.id: c.name for c in s.bundle.characters.values()}
        block, recalled = recall.layers(world_dir, speaker.id, s.present, asked, recent, budget, s.now, names)
        if speaker.autonomy and speaker.own_time != "off" and not speaker.controlled_by:
            pl = presence.placement(world_dir, speaker.id, s.now) or {}
            feel = needs.prompt_block(speaker, needs.current(world_dir, speaker.id, s.now, pl.get("activity"),
                                                             len(s.present) > 1), s.now.hour)
            extra = "\n\n".join(x for x in (feel, extra) if x)
        decay.note_recalled(world_dir, speaker.id, recalled, s.now)
        verdict, appraisal, asker = stance.judge(
            s.bundle, speaker, rows, scene["id"], state.section(world_dir, "stance").get(speaker.id, {}),
            str(profile.extra.get("appraise", "rules")), client)
        stand = stance.block(verdict, asker) if verdict else ""
        if verdict and appraisal and verdict.verdict != "none":
            state.update_section(world_dir, "stance", **{speaker.id: stance.log_entry(
                verdict, appraisal, scene["id"], len(rows))})
            bonds.from_verdict(world_dir, s.bundle, speaker, asker, verdict, appraisal,
                               rows[-1].get("text", ""), scene["id"], s.now.isoformat())
        msgs = prompt.build_messages(s.bundle, speaker, s.present, s.location, s.now, rows,
                                     profile.context_tokens, profile.max_tokens, block,
                                     where=s.where, extra=extra, stand=stand)
        if nudge:
            if msgs[-1]["role"] == "user":
                msgs[-1] = {"role": "user", "content": msgs[-1]["content"] + "\n\n" + nudge}
            else:
                msgs.append({"role": "user", "content": nudge})
        raw = ""
        shown = 0
        head_done = False
        for piece in stream_chat(client, msgs):
            raw += piece
            if not head_done:
                # Hold the start back until the mood tag is complete, so it never flashes up.
                stripped = raw.lstrip()
                if stripped.startswith("[") and "]" not in stripped and len(stripped) < 40:
                    continue
                after = prompt.ANY_TAG.sub("", stripped).lstrip()
                if len(after) <= len(speaker.name) + 1 and f"{speaker.name}:".startswith(after):
                    continue  # might be "Shannon:" on its way; wait to see
                head_done = True
            mood, clean = _clean(speaker, raw)
            clean = _cast_cut(s.bundle, speaker, clean)
            if len(clean) > shown:
                yield {"event": "delta", "text": clean[shown:]}
                shown = len(clean)
        mood, clean = _clean(speaker, raw)
        cut = _cast_cut(s.bundle, speaker, clean)
        if cut != clean:
            clean = cut
            yield {"event": "replace", "text": clean}

        if prompt.breaks_world(clean):
            retry = msgs + [{"role": "assistant", "content": raw}, {"role": "user", "content": f"({REMIND})"}]
            try:
                again = client.chat(retry)
            except ModelError:
                again = ""          # the retry failed: keep the reply that was already shown
            mood2, clean2 = _clean(speaker, again)
            clean2 = _cast_cut(s.bundle, speaker, clean2)
            if clean2 and not prompt.breaks_world(clean2):
                mood, clean = mood2 or mood, clean2
                yield {"event": "replace", "text": clean}
        if not clean:
            yield {"event": "error", "message": f"{speaker.name} didn't answer (the model returned nothing)."}
            return None
        if mood:
            state.update_character(world_dir, speaker.id, mood=mood)
        now = clock.world_now(s.bundle.world.clock)
        row = {"at": now.isoformat(), "speaker": speaker.id, "text": clean,
               "mood": mood or state.character(world_dir, speaker.id)["mood"]}
        shown = media.for_words(s.bundle, clean, location=s.location, present=s.present)
        if shown:
            row["media"] = [{"id": m.id, "type": m.type, "links": list(m.links)} for m in shown]
        if nudge:
            row["unprompted"] = True
        if verdict and verdict.verdict != "none":
            row["stand"] = verdict.verdict
        out = scenes.append(world_dir, scene, row)
        yield {"event": "done", "row": out, "mood": out["mood"]}
        return clean
    except ModelError as err:
        yield {"event": "error", "message": str(err)}
        return None


def voice_once(world_dir: Path, bundle: WorldBundle, scene: dict[str, Any], speaker: Character,
               present: list[str], location: str, now: datetime, where: dict, profile: ModelProfile,
               client: ModelClient, nudge: Optional[str] = None, extra: str = "",
               events: Optional[list] = None) -> Optional[str]:
    """One line from one character with nobody steering: the world's own scenes and arc play.
    Returns the stored text (None if the model failed); `events` collects what a room would see."""
    s = Situation(bundle, None, location, present, now, where)   # type: ignore[arg-type]
    gen = _voice(world_dir, s, scene, speaker, profile, client, nudge, extra)
    try:
        while True:
            ev = next(gen)
            if events is not None and ev.get("event") in ("speaker", "done", "error"):
                events.append(ev)
    except StopIteration as stop:
        return stop.value


def speak_first(world_dir: Path, user: UserProfile, profile: ModelProfile,
                client: Optional[ModelClient] = None) -> Iterator[dict[str, Any]]:
    """Maybe say something unprompted. Yields {"event": "silent", "why"} when the rules say no
    (most of the time), otherwise the same events as a turn."""
    s = situation(world_dir, user)
    main = s.bundle.world.main_companion if s.bundle.world else None
    full = [c for c in director.voiced_here(s.present, s.bundle.characters, s.user.id) if c.own_time == "full"]
    full.sort(key=lambda c: c.id != main)
    if not full:
        yield {"event": "silent", "why": "nobody here keeps their own time"}
        return
    speaker = full[0]
    cur = scenes.current(world_dir)
    rows = scenes.rows(world_dir, cur) if cur and cur.get("location") == s.location else []
    lately = (s.now - timedelta(days=2)).date().isoformat()
    journals = [r for r in mstore.load(world_dir, speaker.id).live()
                if r.get("kind") == "diary" and r.get("journal", "") >= lately]
    ledger = state.section(world_dir, "initiative").get(speaker.id, {})
    real_now = datetime.now(timezone.utc)
    d = initiative.decide(speaker=speaker.id, user=s.user.id, rows=rows, world_now=s.now, real_now=real_now,
                          ledger=ledger, journal=journals[-1] if journals else None)
    if not d.speak:
        yield {"event": "silent", "why": d.why}
        return
    scene = scenes.open_scene(world_dir, s.location, s.now, s.present)
    own = client is None
    client = client or ModelClient(profile)
    try:
        said = yield from _voice(world_dir, s, scene, speaker, profile, client, initiative.nudge(d.reason, speaker.name))
    finally:
        if own:
            client.close()
    if said is not None:
        state.update_section(world_dir, "initiative", **{speaker.id: initiative.note_spoke(
            ledger, s.now, real_now, d.reason.get("key"))})


def play_as(world_dir: Path, user: UserProfile, character_id: str) -> dict[str, Any]:
    """Hand your character back to the model and take over another one, mid-scene.

    Everything carries over: the scene goes on, the character you leave remembers what you did
    as them (each exchange is noted for everyone present, yours included) and stays where you
    left them for a while; the one you take keeps their memories and place. Returns the new
    character id and the previous one."""
    b = load_world(world_dir)
    if character_id not in b.characters:
        raise TurnError(f"there is nobody called {character_id!r} in this world")
    old = b.characters.get(user.character)
    new = b.characters[character_id]
    if old is not None and old.id == new.id:
        return {"character": new.id, "previous": old.id}
    if new.controlled_by and new.controlled_by != user.name:
        raise TurnError(f"{new.name} is being played by {new.controlled_by}")
    now = clock.world_now(b.world.clock)
    roles = state.section(world_dir, "played_roles")
    if old is not None:
        data = old.model_dump(mode="json")
        data["controlled_by"] = None
        back = roles.get(old.id, old.role)
        data["role"] = "cast" if back == "user" else back      # the model never voices a "user"
        store.save_entity(world_dir, "character", data, by=f"play-as:{user.name}")
        w = presence.where(b, world_dir, old, now)
        presence.place(world_dir, old.id, w.location, now, now + timedelta(hours=presence.STAY_HOURS), w.doing)
    data = new.model_dump(mode="json")
    if new.id not in roles:
        state.update_section(world_dir, "played_roles", **{new.id: new.role})
    data["controlled_by"] = user.name
    if new.role in ("cast", "npc"):
        data["role"] = "user"
    store.save_entity(world_dir, "character", data, by=f"play-as:{user.name}")
    w = presence.where(load_world(world_dir), world_dir, new, now)
    presence.place(world_dir, new.id, w.location, now, None, "")
    return {"character": new.id, "previous": old.id if old else None}
