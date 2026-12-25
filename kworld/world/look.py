"""How the world looks right now, where that differs from how it was made: the weather, the colour
of clothes and furniture, who has changed into what, how the lights are set.

It is one small file, `look.yaml`, beside `world.yaml`. A world nobody has changed has no such
file, and then everything looks as it was modelled. It is written through `store.save_look`, so
each change is logged and can be taken back. New things in a place are ordinary items (schema.Item
with a `look`). People ask for changes in words; that is wish.py.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal, Optional

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

FILE = "look.yaml"
WEATHER = ("clear", "cloudy", "fog", "drizzle", "rain", "storm", "snow")
PATTERNS = ("plain", "stripes", "checks", "dots")
#: What can be recoloured on a person. The app knows which parts of each model these are.
PARTS = ("top", "tee", "bottoms", "dress", "shoes", "hair")

Hex = Field(pattern=r"^#[0-9a-f]{6}$")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Dye(_Strict):
    color: str = Hex
    name: str = ""                                    # the words it was asked for in, such as "dark red"
    pattern: Literal["plain", "stripes", "checks", "dots"] = "plain"
    mark: Optional[str] = Field(None, pattern=r"^#[0-9a-f]{6}$")    # the pattern's own colour, when one was named
    mark_name: str = ""

    def words(self) -> str:
        """How it reads: "white with red stripes"."""
        return f"{self.name or 'grey'}{'' if self.pattern == 'plain' else ' with ' + (self.mark_name + ' ' if self.mark_name else '') + self.pattern}"


class Light(_Strict):
    level: float = Field(1.0, ge=0.05, le=2)          # 1 is as modelled
    color: Optional[str] = Field(None, pattern=r"^#[0-9a-f]{6}$")
    name: str = ""


class PlaceLook(_Strict):
    dyes: dict[str, Dye] = {}                         # what in the place -> its new colour
    light: Light = Field(default_factory=Light)


class Worn(_Strict):
    outfit: str = Field(pattern=r"^[a-z0-9-]{1,40}$")               # see wardrobe.py
    fabric: Literal["", "satin", "velvet", "linen", "cotton", "denim", "leather"] = ""


class Look(_Strict):
    weather: Optional[Literal["clear", "cloudy", "fog", "drizzle", "rain", "storm", "snow"]] = None
    clothes: dict[str, dict[str, Dye]] = {}           # character id -> part -> its new colour
    outfits: dict[str, Worn] = {}                     # character id -> what they changed into
    places: dict[str, PlaceLook] = {}


def read(world_dir: Path) -> Look:
    """A missing or broken file is an unchanged world: a bad colour must never stop a scene."""
    try:
        return Look.model_validate(yaml.safe_load((world_dir / FILE).read_text(encoding="utf-8")) or {})
    except (OSError, UnicodeDecodeError, yaml.YAMLError, ValidationError):
        return Look()
