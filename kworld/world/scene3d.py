"""The world's hand-made 3D models: which places and people have one, and where the files are.

`scene3d/scene.yaml` lists them; the models sit beside it:

    scene3d/<place>.glb        the place, light baked in
    scene3d/<place>.lite.glb   a small copy for the Map's miniature of the house
    scene3d/<place>.json       the painter's camera, the lamps, and spots where people can be
    scene3d/people/<id>.glb    a person, with a clip per pose
    scene3d/wardrobe/<id>/     what that person can change into (wardrobe.py)

They are made by tools/world3d and put here by its publish.py. A place or person without a model
is simply not listed, and the app falls back to pictures and the flat map.
"""

from __future__ import annotations

import json
from pathlib import Path, PurePosixPath
from typing import Any, Optional
from urllib.parse import quote

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

FOLDER = "scene3d"
TYPES = {".glb": "model/gltf-binary", ".webp": "image/webp", ".json": "application/json"}


class Scene3DError(Exception):
    pass


def _check_path(p: Optional[str]) -> Optional[str]:
    """A path inside scene3d/ to a file this module may serve."""
    if p is None:
        return None
    pp = PurePosixPath(p)
    if (not p or "\\" in p or ":" in p or "\0" in p or pp.is_absolute()
            or any(x.startswith(".") for x in pp.parts) or pp.suffix.lower() not in TYPES):
        raise ValueError(f"not a model file: {p!r}")
    return p


class Plan(BaseModel):
    """Where a place sits in its house: the middle of its floor, in metres, its turn in degrees, and
    whether it is open to the sky (the Map's miniature gives it no walls)."""
    model_config = ConfigDict(extra="forbid")
    at: list[float] = Field(min_length=2, max_length=3)
    rot: float = 0
    open: bool = False


class Place3D(BaseModel):
    model_config = ConfigDict(extra="forbid")
    glb: str
    lite: Optional[str] = None
    size: list[float] = Field(min_length=2, max_length=2)
    plan: Optional[Plan] = None

    _paths = field_validator("glb", "lite")(_check_path)


class Scene3D(BaseModel):
    model_config = ConfigDict(extra="forbid")
    yaw: float = 0                                  # the way the Map's miniature faces, in degrees
    places: dict[str, Place3D] = {}
    people: dict[str, str] = {}

    @field_validator("people")
    @classmethod
    def _people(cls, v: dict[str, str]) -> dict[str, str]:
        for p in v.values():
            _check_path(p)
        return v


def read(world_dir: Path) -> Scene3D:
    path = world_dir / FOLDER / "scene.yaml"
    if not path.is_file():
        return Scene3D()
    try:
        return Scene3D.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    except (yaml.YAMLError, ValidationError) as err:
        raise Scene3DError(f"{FOLDER}/scene.yaml: {err}") from None


def file_path(world_dir: Path, rel: str) -> Path:
    """`scene3d/<rel>`, refused unless it is a model file that really is inside the folder."""
    try:
        _check_path(rel)
    except ValueError as err:
        raise Scene3DError(str(err)) from None
    root = (world_dir / FOLDER).resolve()
    path = (root / rel).resolve()
    if root not in path.parents:
        raise Scene3DError(f"not a model file: {rel!r}")
    return path


def file_url(world_dir: Path, world_id: str, rel: Optional[str]) -> Optional[str]:
    """Where the app gets a model file, or None when it isn't there."""
    if rel is None:
        return None
    path = file_path(world_dir, rel)
    if not path.is_file():
        return None
    st = path.stat()
    return f"/v1/worlds/{world_id}/{FOLDER}/file/{quote(rel)}?v={st.st_mtime_ns // 1000:x}-{st.st_size:x}"


def manifest(world_dir: Path, world_id: str, wardrobe: Optional[dict[str, dict[str, str]]] = None) -> dict[str, Any]:
    """What the room needs to draw the world in 3D. Each url carries the file's version, so the
    browser can keep it until the model changes. Entries whose file is missing are left out."""
    scene = read(world_dir)

    def url(rel: Optional[str]) -> Optional[str]:
        return file_url(world_dir, world_id, rel)

    places: dict[str, Any] = {}
    for pid, p in scene.places.items():
        glb = url(p.glb)
        if glb is None:
            continue
        info: dict[str, Any] = {}
        side = file_path(world_dir, str(PurePosixPath(p.glb).with_suffix(".json")))
        if side.is_file():
            try:
                info = json.loads(side.read_text(encoding="utf-8"))
            except json.JSONDecodeError as err:
                raise Scene3DError(f"{FOLDER}/{side.name}: {err}") from None
        places[pid] = {**info, "id": pid, "glb": glb, "lite": url(p.lite), "size": p.size,
                       "plan": p.plan.model_dump() if p.plan else None}
    people = {cid: u for cid, rel in scene.people.items() if (u := url(rel))}
    clothes = {cid: {k: u for k, rel in have.items() if (u := url(rel))} for cid, have in (wardrobe or {}).items()}
    return {"yaw": scene.yaw, "places": places, "people": people, "wardrobe": clothes}
