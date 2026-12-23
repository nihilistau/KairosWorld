"""The world's entity types, one pydantic model each.

Every entity lives in its own file inside a world folder. These models are what a file must
hold; unknown keys are refused so a typo in a hand-edited file fails loudly instead of being
ignored. Free-form extras go in `notes`.

IDs are lowercase slugs and are unique across the whole world (a character and a location can
never share one), so any reference can be resolved without knowing its kind.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def check_id(value: str) -> str:
    if not ID_RE.match(value):
        raise ValueError(f"id {value!r} must be a lowercase slug: a-z, 0-9, '-' and '_', at most 64")
    return value


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Entity(Strict):
    id: str
    name: str
    aliases: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    notes: str = ""

    @field_validator("id")
    @classmethod
    def _id(cls, v: str) -> str:
        return check_id(v)


# -- the world ------------------------------------------------------------------------------------


class Clock(Strict):
    """How a world's time runs.

    `real`: world time is real time in `timezone`, plus `offset_seconds` (a skip moves the
    offset forward, so a world can skip along and still tick in real time afterwards).
    `paused`: time stands at `paused_at` until resumed.
    """

    mode: Literal["real", "paused"] = "real"
    timezone: str = "UTC"
    offset_seconds: float = 0.0
    paused_at: Optional[datetime] = None


class World(Strict):
    id: str
    name: str
    description: str = ""
    kind: Literal["companion", "story"] = "companion"
    clock: Clock = Field(default_factory=Clock)
    start_location: str
    main_companion: Optional[str] = None
    format: int = 1

    @field_validator("id")
    @classmethod
    def _id(cls, v: str) -> str:
        return check_id(v)


# -- characters -----------------------------------------------------------------------------------


class Relationship(Strict):
    """How ONE character sees another. The other direction is a separate record on the other
    character, and the two can disagree."""

    label: str = ""                       # partner, friend, housemate, classmate, ...
    warmth: int = Field(50, ge=0, le=100)
    trust: int = Field(50, ge=0, le=100)
    familiarity: int = Field(10, ge=0, le=100)
    view: str = ""                        # a line or two: how I see them
    tension: str = ""                     # what's unresolved between us, if anything


class Stance(Strict):
    """Where a character stands: what holds them steady when someone pushes. Each list is a few
    short lines in their own terms. The engine weighs a request or claim against these (and
    against the relationships) before the model voices the answer; see chat/stance.py."""

    wants: list[str] = Field(default_factory=list)     # what they're after, now and in life
    opinions: list[str] = Field(default_factory=list)  # views they hold and will argue for
    wont: list[str] = Field(default_factory=list)      # lines they won't cross, whoever asks
    friction: list[str] = Field(default_factory=list)  # what's bothering them lately


class ScheduleBlock(Strict):
    """Where a character usually is. Days are mon..sun; times are HH:MM in the world clock."""

    days: list[Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]]
    start: str
    end: str
    at: str
    doing: str = ""

    @field_validator("start", "end")
    @classmethod
    def _hhmm(cls, v: str) -> str:
        if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", v):
            raise ValueError(f"time {v!r} must be HH:MM")
        return v


class Character(Entity):
    pronouns: str = "they/them"
    age: Optional[int] = None
    role: Literal["companion", "user", "cast", "npc"] = "cast"
    controlled_by: Optional[str] = None   # a user profile id: then the model never voices them
    summary: str = ""
    traits: list[str] = Field(default_factory=list)
    likes: list[str] = Field(default_factory=list)
    dislikes: list[str] = Field(default_factory=list)
    appearance: str = ""
    home: Optional[str] = None            # a location id
    location: Optional[str] = None        # where they are when nothing else says otherwise (see presence.py)
    mood: str = "neutral"
    own_time: Literal["full", "light", "off"] = "light"
    autonomy: bool = True                 # moves around on her own to meet her needs when not scheduled
    schedule: list[ScheduleBlock] = Field(default_factory=list)
    relationships: dict[str, Relationship] = Field(default_factory=dict)
    stance: Stance = Field(default_factory=Stance)


# -- places, things, happenings, groups ----------------------------------------------------------


class MapSpot(Strict):
    """Where a place sits on its parent's map, in percent of the map's width and height."""

    x: float = Field(ge=0, le=100)
    y: float = Field(ge=0, le=100)


class Location(Entity):
    kind: Literal["region", "area", "building", "room", "outdoor"] = "room"
    parent: Optional[str] = None
    description: str = ""
    connections: list[str] = Field(default_factory=list)
    travel_minutes: dict[str, int] = Field(default_factory=dict)   # missing means 1 minute
    map: Optional[MapSpot] = None
    affords: list[str] = Field(default_factory=list)  # sleep, eat, cook, wash, swim, read, relax, ... (see life/needs.py)


class Item(Entity):
    description: str = ""
    at: Optional[str] = None              # a location id
    held_by: Optional[str] = None         # a character id


class Event(Entity):
    when: Optional[datetime] = None
    until: Optional[datetime] = None
    where: Optional[str] = None
    who: list[str] = Field(default_factory=list)
    description: str = ""
    status: Literal["planned", "happening", "done", "cancelled"] = "planned"


class Group(Entity):
    kind: str = "group"                   # household, couple, friends, class, ...
    members: list[str] = Field(default_factory=list)
    home: Optional[str] = None
    description: str = ""


class Beat(Strict):
    """One step of an arc: what should happen, not how."""

    title: str
    goal: str
    where: Optional[str] = None           # a location id: playing the arc moves the cast there for this beat
    done: Optional[str] = None            # world time it was reached
    scene: Optional[str] = None           # the scene that reached it


class Arc(Entity):
    """A story arc: a shape (one of the templates), a premise, and its beats in order.
    The engine moves through the beats; characters are only nudged toward the next one."""

    template: str = "man-in-a-hole"
    premise: str = ""
    protagonist: Optional[str] = None     # a character id
    cast: list[str] = Field(default_factory=list)   # who is steered by it; empty = everyone
    status: Literal["planned", "running", "done"] = "running"
    beats: list[Beat] = Field(default_factory=list)
    start: Optional[str] = None           # a location id: where Play begins (else the protagonist's place)
    start_time: Optional[str] = None      # HH:MM: Play moves the clock on to this time (never back)
    opening: str = ""                     # the narration that opens the story when it is played


class Media(Entity):
    """A picture or a video, and what it belongs to. The file is `media/files/<file>`.

    `links` are ids of anything in the world (characters, places, things, events, arcs, groups);
    `beats` are "arc-id:index"; `keywords` are words that bring it up when said in the chat.
    For a character's portrait, `mood` and `outfit` say which one it is."""

    file: str
    type: Literal["image", "video"] = "image"
    description: str = ""
    links: list[str] = Field(default_factory=list)
    beats: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    mood: Optional[str] = None
    outfit: Optional[str] = None
    show: Literal["auto", "portrait", "backdrop", "popup", "inline"] = "auto"


#: kind name -> (model, folder name inside a world)
KINDS: dict[str, tuple[type[Entity], str]] = {
    "character": (Character, "characters"),
    "location": (Location, "locations"),
    "item": (Item, "items"),
    "event": (Event, "events"),
    "group": (Group, "groups"),
    "arc": (Arc, "arcs"),
    "media": (Media, "media"),
}
