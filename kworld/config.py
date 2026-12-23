"""Settings and model profiles.

`profiles/models/<name>.toml` says how to reach one model (any OpenAI-compatible server:
LM Studio, llama-server, vLLM, or a RunPod pod). `profiles/users/<name>.toml` is a person
using the app: which world they open and which character they play. `kworld.toml` at the
repo root holds the gateway's own settings.

What a person makes for themselves lives in `data/` (never committed): their worlds, their
profiles, the engine and models setup fetched. First-time setup writes `data/kworld.toml`,
which is read after `kworld.toml` and points the gateway there, so an update to the app never
touches anything of theirs.

Keys and tokens are never in these files: `api_key_file` names a file, or `api_key_env` an
environment variable.
"""

from __future__ import annotations

import json
import os
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]


class ConfigError(Exception):
    pass


@dataclass
class ModelProfile:
    name: str
    base_url: str
    model: str = ""
    dialect: str = "generic"           # "llamacpp" also sends top_k / repeat_penalty
    api_key_file: str = ""
    api_key_env: str = ""
    timeout_s: float = 120.0
    temperature: float = 0.8
    max_tokens: int = 600
    context_tokens: int = 16384
    extra: dict = field(default_factory=dict)

    def api_key(self) -> Optional[str]:
        if self.api_key_env and os.environ.get(self.api_key_env):
            return os.environ[self.api_key_env].strip()
        if self.api_key_file:
            p = Path(self.api_key_file)
            p = p if p.is_absolute() else ROOT / p
            if p.is_file():
                return p.read_text(encoding="utf-8").strip() or None
        return None


@dataclass
class UserProfile:
    name: str
    display_name: str
    world: str
    character: str
    model: str = "local"


@dataclass
class Settings:
    host: str = "127.0.0.1"
    port: int = 8830                    # beside Shannon (8800), Kairos (8810) and her RunPod test (8820)
    worlds_dir: Path = ROOT / "worlds"
    profiles_dir: Path = ROOT / "profiles"
    default_user: str = ""
    memory_worker: bool = True          # the background extractor; tests turn it off
    engine_stop: str = ""               # [shutdown] engine_stop: a command that stops the model engine
    data_dir: Path = ROOT / "data"      # what setup makes for this person; never committed
    var_dir: Path = ROOT / "var"        # runtime files: logs, setup's progress
    starters_dir: Path = ROOT / "worlds"    # the worlds the app ships, copied by setup, never played
    first_run: bool = False             # [setup] first_run: a fresh copy offers setup (see setup/first_run.py)


def _read_toml(path: Path) -> dict:
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except FileNotFoundError:
        raise ConfigError(f"{path} does not exist") from None
    except tomllib.TOMLDecodeError as err:
        raise ConfigError(f"{path}: {err}") from None


def write_toml(path: Path, data: dict, comment: str = "") -> None:
    """Write tables of strings, numbers, booleans and lists of strings (all setup needs)."""
    def val(v) -> str:
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            return repr(v)
        if isinstance(v, (list, tuple)):
            return "[" + ", ".join(val(x) for x in v) + "]"
        return json.dumps(str(v), ensure_ascii=False).replace("\x7f", "\\u007f")    # a JSON string is a TOML string
    lines = [f"# {comment}"] if comment else []

    def table(name: str, body: dict) -> None:
        lines.append(f"[{name}]")
        lines.extend(f"{k} = {val(v)}" for k, v in body.items() if not isinstance(v, dict))
        lines.append("")
        for k, v in body.items():
            if isinstance(v, dict):
                table(f"{name}.{k}", v)
    for name, body in data.items():
        table(name, body)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def load_settings(path: Optional[Path] = None) -> Settings:
    path = path or ROOT / "kworld.toml"
    s = Settings()
    s.data_dir = path.parent / "data"
    s.var_dir = path.parent / "var"
    s.starters_dir = path.parent / "worlds"
    _apply(s, path)
    _apply(s, s.data_dir / "kworld.toml")          # the person's own settings win
    return s


def _apply(s: Settings, path: Path) -> None:
    if path.is_file():
        raw = _read_toml(path)
        gw = raw.get("gateway", {})
        s.host = gw.get("host", s.host)
        s.port = int(gw.get("port", s.port))
        if "worlds_dir" in raw.get("paths", {}):
            s.worlds_dir = (path.parent / raw["paths"]["worlds_dir"]).resolve()
        if "profiles_dir" in raw.get("paths", {}):
            s.profiles_dir = (path.parent / raw["paths"]["profiles_dir"]).resolve()
        s.default_user = raw.get("users", {}).get("default", s.default_user)
        s.first_run = bool(raw.get("setup", {}).get("first_run", s.first_run))
        stop = str(raw.get("shutdown", {}).get("engine_stop", "") or "")
        if stop:
            sp = Path(stop)
            s.engine_stop = str(sp if sp.is_absolute() else (path.parent / sp).resolve())


PROFILE_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")


def _check_name(kind: str, name: str) -> None:
    """Profile names come from requests: only a slug may become a file name."""
    if not isinstance(name, str) or not PROFILE_NAME.match(name):
        raise ConfigError(f"no {kind} profile {name!r} (a profile name is a lowercase slug)")


def model_profiles(settings: Settings) -> list[str]:
    folder = settings.profiles_dir / "models"
    return sorted(p.stem for p in folder.glob("*.toml")) if folder.is_dir() else []


def load_model_profile(settings: Settings, name: str) -> ModelProfile:
    _check_name("model", name)
    path = settings.profiles_dir / "models" / f"{name}.toml"
    if not path.is_file():
        if name == "my-engine":         # setup writes it once the download is done
            raise ConfigError("the engine is still being set up. Setup and help shows how far it has got")
        known = ", ".join(model_profiles(settings)) or "none"
        raise ConfigError(f"no model profile {name!r} (known: {known})")
    raw = _read_toml(path)
    eng = raw.get("engine", {})
    gen = raw.get("generation", {})
    if not eng.get("base_url"):
        raise ConfigError(f"{path}: [engine] base_url is required")
    known_keys = {"base_url", "model", "dialect", "api_key_file", "api_key_env", "timeout_s"}
    return ModelProfile(
        name=name,
        base_url=str(eng["base_url"]).rstrip("/"),
        model=eng.get("model", ""),
        dialect=eng.get("dialect", "generic"),
        api_key_file=eng.get("api_key_file", ""),
        api_key_env=eng.get("api_key_env", ""),
        timeout_s=float(eng.get("timeout_s", 120.0)),
        temperature=float(gen.get("temperature", 0.8)),
        max_tokens=int(gen.get("max_tokens", 600)),
        context_tokens=int(gen.get("context_tokens", 16384)),
        extra={k: v for k, v in eng.items() if k not in known_keys},
    )


def user_profiles(settings: Settings) -> list[str]:
    folder = settings.profiles_dir / "users"
    return sorted(p.stem for p in folder.glob("*.toml")) if folder.is_dir() else []


def load_user_profile(settings: Settings, name: str) -> UserProfile:
    _check_name("user", name)
    path = settings.profiles_dir / "users" / f"{name}.toml"
    if not path.is_file():
        raise ConfigError(f"no user profile {name!r} (known: {', '.join(user_profiles(settings)) or 'none'})")
    raw = _read_toml(path)
    try:
        return UserProfile(name=name, display_name=raw.get("display_name", name), world=raw["world"],
                           character=raw["character"], model=raw.get("model", "local"))
    except KeyError as err:
        raise ConfigError(f"{path}: {err.args[0]!r} is required") from None


def save_user_profile(settings: Settings, profile: UserProfile) -> Path:
    """Write a user profile. Profiles are plain TOML so they can be edited by hand too."""
    if not PROFILE_NAME.match(profile.name):
        raise ConfigError("a profile name is a lowercase slug: a-z, 0-9, '-' and '_'")
    def q(s: str) -> str:
        return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'
    path = settings.profiles_dir / "users" / f"{profile.name}.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = (f"display_name = {q(profile.display_name)}\nworld = {q(profile.world)}\n"
            f"character = {q(profile.character)}\nmodel = {q(profile.model)}\n")
    path.write_text(text, encoding="utf-8")
    return path
