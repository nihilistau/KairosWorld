"""World time. Every reader asks `world_now`; only `skip`, `pause` and `resume` change it."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo

from kworld.world.schema import Clock


def world_now(clock: Clock, real_now: Optional[datetime] = None) -> datetime:
    tz = ZoneInfo(clock.timezone)
    if clock.mode == "paused" and clock.paused_at is not None:
        at = clock.paused_at
        return (at if at.tzinfo else at.replace(tzinfo=tz)).astimezone(tz)
    real = real_now or datetime.now(timezone.utc)
    return (real + timedelta(seconds=clock.offset_seconds)).astimezone(tz)


def skip(clock: Clock, seconds: float) -> Clock:
    """Move the world forward (never back). A paused world moves its paused time."""
    if seconds < 0:
        raise ValueError("a world can skip forward, not back")
    if clock.mode == "paused" and clock.paused_at is not None:
        return clock.model_copy(update={"paused_at": clock.paused_at + timedelta(seconds=seconds)})
    return clock.model_copy(update={"offset_seconds": clock.offset_seconds + seconds})


def pause(clock: Clock, real_now: Optional[datetime] = None) -> Clock:
    if clock.mode == "paused":
        return clock
    return clock.model_copy(update={"mode": "paused", "paused_at": world_now(clock, real_now)})


def resume(clock: Clock, real_now: Optional[datetime] = None) -> Clock:
    """Carry on from the paused moment: the offset becomes paused time minus real time."""
    if clock.mode != "paused" or clock.paused_at is None:
        return clock
    real = real_now or datetime.now(timezone.utc)
    offset = (world_now(clock) - real).total_seconds()
    return clock.model_copy(update={"mode": "real", "paused_at": None, "offset_seconds": offset})


def minutes_until(now: datetime, hhmm: str) -> float:
    """Minutes from `now` to the next time the clock reads `hhmm` (tomorrow if it has passed)."""
    h, m = (int(x) for x in hhmm.split(":"))
    target = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return (target - now).total_seconds() / 60
