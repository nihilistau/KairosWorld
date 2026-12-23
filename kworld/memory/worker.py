"""The background writer: when the room has been quiet a while, it runs the extractor over
scenes, and when there is nothing left to read, lets people who are together gossip.

One thread per gateway. It never runs while a reply is being written (it waits for
`IDLE_SECONDS` of quiet after the last turn), and it does at most `CHUNK` lines per model call,
so a long imported day is read in pieces. A failure is logged and retried later; it never
touches the chat.
"""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import Callable, Optional

from kworld.llm import ModelClient
from kworld.life import own_time
from kworld.memory import extract, gossip, notes

log = logging.getLogger("kworld.memory")

IDLE_SECONDS = 90
CHUNK = 40
POLL_SECONDS = 20
NOTE_POLL_SECONDS = 4
NOTE_QUIET_SECONDS = 3

_last_activity = 0.0
_busy = 0
_status: dict[str, dict] = {}


_busy_lock = threading.Lock()


def busy(on: bool) -> None:
    """A reply is being written: the model is taken, so per-turn notes wait."""
    global _busy
    with _busy_lock:
        _busy = max(0, _busy + (1 if on else -1))


def touch() -> None:
    """Called on every chat turn, so the worker stays out of the way."""
    global _last_activity
    _last_activity = time.monotonic()


def status() -> dict[str, dict]:
    return dict(_status)


def run_once(world_dir: Path, client: ModelClient, max_chunks: int = 1) -> int:
    """Extract up to `max_chunks` chunks from pending scenes. Returns how many ran."""
    ran = 0
    for scene, total in extract.pending(world_dir):
        done = extract.progress(world_dir).get(scene["id"], 0)
        while done < total and ran < max_chunks:
            upto = min(total, done + CHUNK)
            counts = extract.extract_scene(world_dir, client, scene, upto=upto)
            _status[world_dir.name] = {"scene": scene["id"], "upto": upto, "of": total, "wrote": counts,
                                       "at": time.time()}
            done = upto
            ran += 1
        if ran >= max_chunks:
            break
    return ran


class Worker(threading.Thread):
    """Per-turn notes go as soon as no reply is being written (a few seconds after a turn).
    Everything heavier waits for IDLE_SECONDS of quiet: own time (journals, the nightly
    consolidation), the world's life while you're away, scene recaps, then gossip."""

    def __init__(self, worlds: Callable[[], list[Path]], client_for: Callable[[Path], Optional[ModelClient]]):
        super().__init__(name="kworld-memory", daemon=True)
        self.worlds = worlds
        self.client_for = client_for
        self.stop = threading.Event()

    def run(self) -> None:
        while not self.stop.wait(NOTE_POLL_SECONDS):
            for w in self.worlds():
                if _busy or time.monotonic() - _last_activity < NOTE_QUIET_SECONDS:
                    break
                quiet = time.monotonic() - _last_activity >= IDLE_SECONDS
                if not notes.pending(w) and not (quiet and self._tick_due(w)):
                    continue
                client = self.client_for(w)
                if client is None:
                    continue
                try:
                    if notes.pending(w):
                        n = notes.run_once(w, client, max_items=2)
                        _status[w.name] = {"notes": n, "at": time.time()}
                    elif quiet:
                        self._idle_work(w, client)
                except (extract.ExtractError, gossip.GossipError, own_time.OwnTimeError) as err:
                    log.warning("memory: %s: %s", w.name, err)
                    _status[w.name] = {"error": str(err), "at": time.time()}
                    self.stop.wait(300)  # model down or confused: back off
                except Exception:  # never let the thread die
                    log.exception("memory worker")
                finally:
                    client.close()

    _next_idle: dict = {}

    def _tick_due(self, w: Path) -> bool:
        return time.monotonic() >= self._next_idle.get(w.name, 0.0)

    def _idle_work(self, w: Path, client: ModelClient) -> None:
        self._next_idle[w.name] = time.monotonic() + POLL_SECONDS
        from kworld.life import bonds
        bonds.settle(w)                 # faded moments into character.yaml; no model call
        wrote = own_time.run_due(w, client)
        if any(wrote.values()):
            _status[w.name] = {"own_time": wrote, "at": time.time()}
            return
        lived = life_tick(w, client)
        if lived:
            _status[w.name] = {"life": lived, "at": time.time()}
            return
        if run_once(w, client, max_chunks=1) == 0:
            talked = gossip.run_once(w, client, max_pairs=1)
            if talked:
                _status[w.name] = {"gossip": talked, "at": time.time()}


def life_tick(world_dir: Path, client: Optional[ModelClient]) -> dict:
    """The world's own life while you're away (needs, moves, scenes between characters)."""
    try:
        from kworld.life import autoplay
    except ImportError:
        return {}
    return autoplay.tick(world_dir, client)
