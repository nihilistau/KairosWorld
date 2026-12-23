"""Bonds: how a relationship moves, between the written record and the moment.

`character.yaml` holds how one person sees another, and it changes slowly: the scene extractor
nudges it by at most 3 a scene, and only after the fact. That's right for a life, but it means a
scene where Alex asks Lucia to cheat on John leaves her trusting him exactly as much as before,
until some background pass maybe notices.

So the moment gets its own layer, kept in `state.json` (section `bonds`):

- A *moment* is a change with a reason: "Alex asked you to go behind John's back", trust -8.
  The engine writes one when a verdict (chat/stance.py) means something happened between two
  people: a refusal of something that would betray someone, a line crossed, a no that was
  pushed on, a story she didn't believe. Nobody decides how the user feels but the user.
- A moment fades: it counts in full at once, halves every `HALF_LIFE_DAYS` of world time, and
  bottoms out at a residue (a quarter of it). Hurt fades; it doesn't vanish.
- Once it has faded for `SETTLE_HALF_LIVES`, the residue is written into `character.yaml` and
  the moment is dropped. The file stays the truth about the slow part, and stays hand-editable.
- While it's recent, its reason is shown with the relationship ("lately, ...") so she knows why
  she feels the way she does, not just that a number moved.
- The extractor's own changes are noted here too (`lasting`: already in the file, worth 0), so
  their reasons show as "lately" as well.

`effective` applies all this to a loaded world, in memory only, for the prompt and the director.
Never save a character from an effective bundle: that would write the moment into the file twice.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from kworld.world import clock, state, store
from kworld.world.loader import WorldBundle, load_world
from kworld.world.schema import Relationship

HALF_LIFE_DAYS = 5.0
RESIDUE = 0.25
SETTLE_HALF_LIVES = 4
LATELY_DAYS = 3.0
MAX_PER_SCENE = 15          # one scene moves warmth or trust between two people by at most this
SECTION = "bonds"


def _age_days(m: dict[str, Any], now: datetime) -> float:
    try:
        return max(0.0, (now - datetime.fromisoformat(m["at"])).total_seconds() / 86400)
    except (KeyError, ValueError, TypeError):
        return 0.0


def _residue(v: int) -> int:
    return int(v * RESIDUE)            # toward zero: a small moment leaves nothing behind


def worth(m: dict[str, Any], now: datetime) -> tuple[float, float]:
    """What a moment adds to (warmth, trust) right now."""
    if m.get("lasting"):
        return 0.0, 0.0
    f = 0.5 ** (_age_days(m, now) / HALF_LIFE_DAYS)
    out = []
    for k in ("warmth", "trust"):
        v = int(m.get(k, 0))
        r = _residue(v)
        out.append(r + (v - r) * f)
    return out[0], out[1]


def add(world_dir: Path, who: str, toward: str, *, at: str, warmth: int = 0, trust: int = 0, why: str = "",
        scene: Optional[str] = None, lasting: bool = False) -> Optional[dict[str, Any]]:
    """Note a moment between two people. Returns it, or None when the scene's cap left nothing."""
    data = state.section(world_dir, SECTION)
    mine = dict(data.get(who) or {})
    moments = list(mine.get(toward) or [])
    if scene and not lasting:
        # Clamp so one scene can't move a pair past MAX_PER_SCENE, however often it's pushed.
        same = [m for m in moments if m.get("scene") == scene and not m.get("lasting")]
        clamped = []
        for key, val in (("warmth", warmth), ("trust", trust)):
            used = sum(int(m.get(key, 0)) for m in same)
            clamped.append(max(-MAX_PER_SCENE, min(MAX_PER_SCENE, used + val)) - used)
        warmth, trust = clamped
        if not warmth and not trust:
            return None
    m = {"at": at, "warmth": int(warmth), "trust": int(trust), "why": why[:200]}
    if scene:
        m["scene"] = scene
    if lasting:
        m["lasting"] = True
    moments.append(m)
    mine[toward] = moments
    state.update_section(world_dir, SECTION, **{who: mine})
    return m


def _when(days: float) -> str:
    if days < 1:
        return "today"
    if days < 2:
        return "yesterday"
    return f"{int(days)} days ago"


def effective(bundle: WorldBundle, world_dir: Path, now: datetime) -> WorldBundle:
    """Apply the moments to the loaded characters (in memory). Returns the same bundle."""
    data = state.section(world_dir, SECTION)
    for who, towards in data.items():
        c = bundle.characters.get(who)
        if c is None or not isinstance(towards, dict):
            continue
        rels = dict(c.relationships)
        changed = False
        for toward, moments in towards.items():
            if toward not in bundle.characters or not moments:
                continue
            base = rels.get(toward) or Relationship(warmth=50, trust=50, familiarity=10)
            dw = dt = 0.0
            lately = []
            for m in moments:
                w, t = worth(m, now)
                dw += w
                dt += t
                age = _age_days(m, now)
                if m.get("why") and age < LATELY_DAYS:
                    lately.append((age, m["why"]))
            lately.sort()
            note = "; ".join(f"{why} ({_when(age)})" for age, why in lately[:2])
            tension = base.tension
            if note:
                tension = (tension + "; lately, " if tension else "Lately, ") + note
            rels[toward] = base.model_copy(update={
                "warmth": max(0, min(100, round(base.warmth + dw))),
                "trust": max(0, min(100, round(base.trust + dt))),
                "tension": tension})
            changed = True
        if changed:
            nc = c.model_copy(update={"relationships": rels})
            bundle.characters[who] = nc
            if who in bundle.entities.get("character", {}):
                bundle.entities["character"][who] = nc
    return bundle


def settle(world_dir: Path, now: Optional[datetime] = None) -> int:
    """Write faded moments' residue into character.yaml and drop them. Returns how many settled."""
    data = state.section(world_dir, SECTION)
    if not data:
        return 0
    bundle = load_world(world_dir)
    if bundle.world is None:
        return 0
    now = now or clock.world_now(bundle.world.clock)
    settled = 0
    out: dict[str, Any] = {}
    for who, towards in data.items():
        keep_who: dict[str, Any] = {}
        fold: dict[str, tuple[int, int]] = {}
        for toward, moments in (towards or {}).items():
            keep = []
            for m in moments:
                age = _age_days(m, now)
                if m.get("lasting"):
                    if age < LATELY_DAYS:
                        keep.append(m)
                    else:
                        settled += 1
                    continue
                if age >= SETTLE_HALF_LIVES * HALF_LIFE_DAYS:
                    w, t = _residue(int(m.get("warmth", 0))), _residue(int(m.get("trust", 0)))
                    pw, pt = fold.get(toward, (0, 0))
                    fold[toward] = (pw + w, pt + t)
                    settled += 1
                else:
                    keep.append(m)
            if keep:
                keep_who[toward] = keep
        c = bundle.characters.get(who)
        if fold and c is not None and any(fold.values()):
            cd = c.model_dump(mode="json")
            for toward, (w, t) in fold.items():
                if not w and not t:
                    continue
                cur = cd["relationships"].get(toward) or {"label": "", "warmth": 50, "trust": 50, "familiarity": 10, "view": ""}
                cur["warmth"] = max(0, min(100, int(cur.get("warmth", 50)) + w))
                cur["trust"] = max(0, min(100, int(cur.get("trust", 50)) + t))
                cd["relationships"][toward] = cur
            store.save_entity(world_dir, "character", cd, by="bonds")
        out[who] = keep_who
    if settled:
        state.update_section(world_dir, SECTION, **out)
    return settled


def from_verdict(world_dir: Path, bundle: WorldBundle, speaker, asker, verdict, appraisal, line: str,
                 scene: str, at: str) -> list[dict[str, Any]]:
    """What a verdict did to how `speaker` sees `asker`. Only the speaker's side moves."""
    if verdict is None or appraisal is None or asker is None or asker.id == speaker.id:
        return []
    if speaker.controlled_by:
        return []
    from kworld.chat import stance                # here, not at the top: stance is a chat module

    name = asker.name
    names = {c.id: c.name for c in bundle.characters.values()}
    made = []

    def note(w: int, t: int, why: str) -> None:
        m = add(world_dir, speaker.id, asker.id, at=at, warmth=w, trust=t, why=why, scene=scene)
        if m:
            made.append(m)

    if verdict.carried:
        note(-1, -3, f"{name} kept pushing after you said no")
    elif verdict.verdict == "refuse" and appraisal.betrays:
        who = " and ".join(names.get(b, b) for b in appraisal.betrays[:2])
        note(-3, -8, f"{name} asked you to go behind {who}'s back")
    elif verdict.verdict == "refuse" and appraisal.crosses:
        note(-2, -4, f"{name} asked you to {appraisal.crosses}")
    elif verdict.verdict == "doubt":
        about = [c for c in stance.mentioned(bundle, line, {speaker.id, asker.id})
                 if c in speaker.relationships and speaker.relationships[c].warmth >= 50]
        if about:
            note(0, -2, f"{name} told you something about {names[about[0]]} you don't believe")
    return made
