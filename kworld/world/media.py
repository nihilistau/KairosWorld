"""Pictures and videos in a world, and what brings each one up.

A media item is an entity (`media/<id>.yaml`, kind `media`) plus its file in `media/files/`.
It is found by what it is linked to:

- a character's portrait: an image linked to them, matching their mood (and outfit) best;
- a place's backdrop: an image linked to the place you're in, or to the building around it;
- a moment: media linked to an event that is happening where you are, to the beat an arc just
  reached, or whose keywords come up in the chat. Videos are for moments.

The whole media folder stays on the PC (gitignored) and travels in a world export.
"""

from __future__ import annotations

import random
import re
import secrets
from pathlib import Path
from typing import Any, Iterable, Optional

from kworld.world import store
from kworld.world.loader import WorldBundle, location_path
from kworld.world.schema import Media

IMAGE_EXT = {"png", "jpg", "jpeg", "webp", "gif", "avif"}
VIDEO_EXT = {"mp4", "webm", "mov", "m4v", "ogv"}
MAX_BYTES = 2 * 1024 ** 3


class MediaError(ValueError):
    pass


def files_dir(world_dir: Path) -> Path:
    return world_dir / "media" / "files"


def file_path(world_dir: Path, m: Media) -> Path:
    p = (files_dir(world_dir) / m.file).resolve()
    if files_dir(world_dir).resolve() not in p.parents:
        raise MediaError("media file outside the world's media folder")
    return p


def kind_of(filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext in IMAGE_EXT:
        return "image"
    if ext in VIDEO_EXT:
        return "video"
    raise MediaError(f"{filename!r}: images ({', '.join(sorted(IMAGE_EXT))}) or videos "
                     f"({', '.join(sorted(VIDEO_EXT))}) only")


def _slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]
    return s or "media"


def add(world_dir: Path, bundle: WorldBundle, filename: str, chunks: Iterable[bytes],
        **fields: Any) -> dict[str, Any]:
    """Store an uploaded file and its entity. `fields` may set name, links, keywords, mood, ..."""
    typ = kind_of(filename)
    ext = filename.rsplit(".", 1)[-1].lower()
    stem = _slug(filename.rsplit(".", 1)[0])
    taken = {i for by_id in bundle.entities.values() for i in by_id}
    mid = f"m-{stem}"
    while mid in taken:
        mid = f"m-{stem}-{secrets.token_hex(2)}"
    fname = f"{mid}.{ext}"
    dst = files_dir(world_dir) / fname
    dst.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    tmp = dst.with_suffix(dst.suffix + ".part")
    with tmp.open("wb") as fh:
        for chunk in chunks:
            size += len(chunk)
            if size > MAX_BYTES:
                fh.close()
                tmp.unlink(missing_ok=True)
                raise MediaError("file is larger than 2 GB")
            fh.write(chunk)
    if size == 0:
        tmp.unlink(missing_ok=True)
        raise MediaError("the file is empty")
    tmp.replace(dst)
    data = {"id": mid, "name": fields.pop("name", None) or filename.rsplit(".", 1)[0], "file": fname, "type": typ}
    data.update({k: v for k, v in fields.items() if v not in (None, "", [])})
    return store.save_entity(world_dir, "media", data, by="upload")


def all_media(bundle: WorldBundle) -> list[Media]:
    return list(bundle.entities.get("media", {}).values())


def as_dict(world_id: str, m: Media) -> dict[str, Any]:
    return {**m.model_dump(mode="json", exclude_defaults=True), "id": m.id, "name": m.name, "type": m.type,
            "url": f"/v1/worlds/{world_id}/media-file/{m.id}"}


def portrait(bundle: WorldBundle, cid: str, mood: Optional[str], outfit: Optional[str]) -> Optional[Media]:
    """The best image of a character for this mood and outfit, or None."""
    best, score = None, -1
    for m in all_media(bundle):
        if m.type != "image" or cid not in m.links or m.show in ("backdrop", "popup", "inline"):
            continue
        s = 1 + (4 if mood and m.mood == mood else 0) + (2 if outfit and m.outfit == outfit else 0)
        s -= 3 if (m.mood and mood and m.mood != mood) else 0
        if m.show == "portrait":
            s += 1
        if s > score:
            best, score = m, s
    return best


def backdrop(bundle: WorldBundle, location: str) -> Optional[Media]:
    """An image of the place you're in, or of the building or area around it."""
    for lid in reversed(location_path(bundle, location)):
        for m in all_media(bundle):
            if m.type == "image" and lid in m.links and m.show in ("auto", "backdrop") \
                    and not any(c in m.links for c in bundle.characters):
                return m
    return None


def for_beat(bundle: WorldBundle, arc_id: str, index: int) -> list[Media]:
    key = f"{arc_id}:{index}"
    return [m for m in all_media(bundle) if key in m.beats]


def for_arc_start(bundle: WorldBundle, arc_id: str) -> list[Media]:
    return [m for m in all_media(bundle) if arc_id in m.links or f"{arc_id}:start" in m.beats]


def for_events(bundle: WorldBundle, location: str, now) -> list[Media]:
    """Media of events happening now, here."""
    out = []
    for ev in bundle.entities.get("event", {}).values():
        if ev.status == "cancelled" or ev.where not in location_path(bundle, location):
            continue
        happening = ev.status == "happening"
        if ev.when and not happening:
            try:
                happening = ev.when <= now and (ev.until is None or now < ev.until)
            except TypeError:
                happening = False
        if happening:
            out += [m for m in all_media(bundle) if ev.id in m.links]
    return out


def for_words(bundle: WorldBundle, text: str, limit: int = 2, location: Optional[str] = None,
              present: Optional[Iterable[str]] = None) -> list[Media]:
    """Media whose keywords come up in `text` (whole words, any case).

    Given where you are and who is here, a clip of a place only comes up in that place (or the
    building around it) and a clip of people only when one of them is here."""
    low = " " + re.sub(r"[^a-z0-9']+", " ", (text or "").lower()) + " "
    here = set(location_path(bundle, location)) if location else None
    who = set(present) if present is not None else None
    hits = []
    for m in all_media(bundle):
        places = set(m.links) & set(bundle.locations)
        people = set(m.links) & set(bundle.characters)
        if here is not None and places and not places & here:
            continue
        if who is not None and people and not people & who:
            continue
        for k in m.keywords:
            k2 = " " + re.sub(r"[^a-z0-9']+", " ", k.lower()).strip() + " "
            if k2.strip() and k2 in low:
                hits.append(m)
                break
    # Several clips for the same words take turns at random rather than the first always winning.
    random.shuffle(hits)
    return hits[:limit]


# -- what the room's picture panels can show ----------------------------------------------------

def _entry(world_id: str, m: Media, group: str, **extra: Any) -> dict[str, Any]:
    return {"id": m.id, "type": m.type, "name": m.name, "url": f"/v1/worlds/{world_id}/media-file/{m.id}",
            "group": group, "links": list(m.links), **{k: v for k, v in extra.items() if v is not None}}


def place_panel(bundle: WorldBundle, world_id: str, location: str, now=None) -> list[dict[str, Any]]:
    """Every picture and video of where you are, nearest place first.

    Groups: "here" (pictures of this place), "around" (of the building or area around it),
    "video" (clips of the place), "event" (of something happening here now), "object" (of
    things here). Anything that also shows a character belongs to the characters' panel."""
    chars = set(bundle.characters)
    path = location_path(bundle, location)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(m: Media, group: str, **extra: Any) -> None:
        if m.id not in seen:
            seen.add(m.id)
            out.append(_entry(world_id, m, group, **extra))

    for lid in reversed(path):
        loc = bundle.locations.get(lid)
        ms = [m for m in all_media(bundle) if lid in m.links and not chars & set(m.links)]
        # a backdrop first, then the rest, each in id order
        for m in sorted(ms, key=lambda x: (x.type != "image", x.show != "backdrop", x.id)):
            group = "video" if m.type == "video" else ("here" if lid == location else "around")
            add(m, group, place=loc.name if loc else lid)
    if now is not None:
        for m in for_events(bundle, location, now):
            add(m, "event")
    for it in bundle.entities.get("item", {}).values():
        if it.at == location:
            for m in all_media(bundle):
                if it.id in m.links and not chars & set(m.links):
                    add(m, "object", place=it.name)
    return out


def person_panel(bundle: WorldBundle, world_id: str, cid: str, location: str) -> list[dict[str, Any]]:
    """A character's pictures and videos: outfits (portraits), scenes of them here, and clips.

    Groups: "outfit" (a portrait; `outfit` and `mood` say which), "scene" (a picture of them
    in this place or the area around it), "video" (a clip of them here, or of them anywhere)."""
    places = set(bundle.locations)
    here = set(location_path(bundle, location))
    out: list[dict[str, Any]] = []
    for m in sorted(all_media(bundle), key=lambda x: x.id):
        if cid not in m.links:
            continue
        at = places & set(m.links)
        if at and not at & here:
            continue                                    # them somewhere else
        if m.type == "video":
            out.append(_entry(world_id, m, "video"))
        elif at:
            out.append(_entry(world_id, m, "scene"))
        elif m.show in ("auto", "portrait"):
            out.append(_entry(world_id, m, "outfit", outfit=m.outfit, mood=m.mood))
    return out
