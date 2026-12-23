"""Speaking first: when a character says something without being spoken to.

Ported from Kairos's impulse rules, whose first line is the whole idea: silence is the default
and speech is earned. A companion who won't stop talking is worse than one who never starts.

`decide` is pure (no files, no model, the clock passed in), so the policy is tested on its own:

- only a character with `own_time: full` who is in the room with you;
- never twice without you answering (her last line can't be after your last line);
- never right after she asked you something: she's waiting for you;
- only after the room has been quiet IDLE_MINUTES (real time, since your last line or hers);
- only if you've said something in this scene in the last ACTIVE_HOURS (you're around);
- never in quiet hours (QUIET_FROM to QUIET_UNTIL, world time);
- at most COOLDOWN_MINUTES apart and MAX_PER_DAY a day.

When she may speak, `reason` says what about, in order: something from her journal she hasn't
brought up yet (raised once, then never again), otherwise a light check-in.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Optional

IDLE_MINUTES = 6.0
ACTIVE_HOURS = 3.0
COOLDOWN_MINUTES = 45.0
MAX_PER_DAY = 4
QUIET_FROM = 23
QUIET_UNTIL = 7

QUESTION = re.compile(r"\?[\"')\]]*\s*$")


@dataclass
class Decision:
    speak: bool
    why: str
    reason: Optional[dict[str, Any]] = None


def _real(row: dict[str, Any]) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(row.get("real_at") or row.get("at"))
    except (TypeError, ValueError):
        return None


def decide(*, speaker: str, user: str, rows: list[dict[str, Any]], world_now: datetime, real_now: datetime,
           ledger: dict[str, Any], journal: Optional[dict[str, Any]] = None) -> Decision:
    hour = world_now.hour
    if QUIET_FROM <= hour or hour < QUIET_UNTIL:
        return Decision(False, "quiet hours")
    mine = [r for r in rows if r.get("speaker") == speaker]
    theirs = [r for r in rows if r.get("speaker") == user]
    if not theirs:
        return Decision(False, "you haven't said anything in this scene")
    last_user = _real(theirs[-1])
    if last_user is None or real_now - last_user > timedelta(hours=ACTIVE_HOURS):
        return Decision(False, "you haven't been around for a while")
    if mine and rows.index(mine[-1]) > rows.index(theirs[-1]):
        if QUESTION.search(mine[-1].get("text", "").strip()):
            return Decision(False, "she asked you something and is waiting")
        return Decision(False, "she spoke last; it's your turn")
    last_any = _real(rows[-1]) or last_user
    if real_now - last_any < timedelta(minutes=IDLE_MINUTES):
        return Decision(False, "the room hasn't been quiet long enough")
    last_spoke = ledger.get("last")
    if last_spoke and real_now - datetime.fromisoformat(last_spoke) < timedelta(minutes=COOLDOWN_MINUTES):
        return Decision(False, "she spoke up recently")
    today = world_now.date().isoformat()
    if ledger.get("day") == today and int(ledger.get("count", 0)) >= MAX_PER_DAY:
        return Decision(False, "she's spoken up enough today")
    raised = set(ledger.get("raised", []))
    if journal and f"journal:{journal.get('id')}" not in raised:
        return Decision(True, "something from her journal", {"kind": "journal", "key": f"journal:{journal['id']}",
                                                             "text": journal.get("text", "")})
    return Decision(True, "a quiet moment", {"kind": "check_in", "key": None})


def note_spoke(ledger: dict[str, Any], world_now: datetime, real_now: datetime, key: Optional[str]) -> dict[str, Any]:
    today = world_now.date().isoformat()
    out = dict(ledger)
    out["count"] = (int(out.get("count", 0)) if out.get("day") == today else 0) + 1
    out["day"] = today
    out["last"] = real_now.isoformat()
    if key:
        out["raised"] = sorted(set(out.get("raised", [])) | {key})[-200:]
    return out


def nudge(reason: dict[str, Any], name: str) -> str:
    """The line added to her prompt when she speaks first."""
    if reason.get("kind") == "journal":
        return ("(Nobody has said anything for a few minutes. Something you wrote in your journal last night is "
                f"still on your mind: \"{reason['text'][:600]}\" Bring up whatever part of it you'd actually "
                "mention, naturally, the way a person does. Don't say you wrote it in a journal unless you want to.)")
    return ("(Nobody has said anything for a few minutes. Say something small and natural if you feel like it: "
            "a thought, something you noticed, a question. One or two sentences.)")
