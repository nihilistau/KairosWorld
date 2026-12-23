"""Short lessons, and who has seen which.

The words are in tutorials.json. Progress is one small file per person in data/tutorials/. A
lesson is offered by itself only to someone who came in through first-time setup, so a person
who already knows their way around is never taught. Anyone can start one from Setup and help.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from kworld.config import PROFILE_NAME, Settings
from kworld.setup import SetupError
from kworld.world.files import write_text_atomic

LESSONS = Path(__file__).with_name("tutorials.json")
_LOCK = threading.Lock()


def lessons() -> list[dict[str, Any]]:
    return json.loads(LESSONS.read_text(encoding="utf-8"))["lessons"]


def _path(settings: Settings, user: str) -> Path:
    if not PROFILE_NAME.match(user or ""):
        raise SetupError("No such person.")
    return settings.data_dir / "tutorials" / f"{user}.json"


def _load(settings: Settings, user: str) -> dict[str, Any]:
    path = _path(settings, user)
    try:
        s = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        s = {}
    return {"offer": bool(s.get("offer")), "steps": dict(s.get("steps") or {}), "finished": list(s.get("finished") or [])}


def begin(settings: Settings, user: str, offer: bool = True) -> None:
    write_text_atomic(_path(settings, user), json.dumps({"offer": offer, "steps": {}, "finished": []}))


def view(settings: Settings, user: str) -> dict[str, Any]:
    return {**_load(settings, user), "lessons": lessons()}


def op(settings: Settings, user: str, body: dict[str, Any]) -> dict[str, Any]:
    """{"do": "step", lesson, step} | {"do": "finish", lesson} | {"do": "again", lesson}
    | {"do": "off"} | {"do": "on"}. Skipping a lesson finishes it."""
    do = body.get("do")
    known = {x["id"]: [s["id"] for s in x["steps"]] for x in lessons()}
    lesson = body.get("lesson")
    with _LOCK:
        s = _load(settings, user)
        if do in ("step", "finish", "again") and lesson not in known:
            raise SetupError("There is no such lesson.")
        if do == "step":
            seen = s["steps"].setdefault(lesson, [])
            if body.get("step") not in known[lesson]:
                raise SetupError("There is no such step.")
            if body["step"] not in seen:
                seen.append(body["step"])
            if set(known[lesson]) <= set(seen) and lesson not in s["finished"]:
                s["finished"].append(lesson)
        elif do == "finish":
            if lesson not in s["finished"]:
                s["finished"].append(lesson)
        elif do == "again":
            s["finished"] = [x for x in s["finished"] if x != lesson]
            s["steps"].pop(lesson, None)
        elif do in ("on", "off"):
            s["offer"] = do == "on"
        else:
            raise SetupError("Nothing to do.")
        write_text_atomic(_path(settings, user), json.dumps(s))
    return view(settings, user)
