"""The person's own world, made from a starter.

The worlds the app ships are starters: setup copies one into `data/worlds/`, gives the people
in it the names the person chose, applies what they changed, writes their profile and points
`data/kworld.toml` at all of it. The starters stay as shipped, so an update can replace them
and the person can always begin again from a clean one.
"""

from __future__ import annotations

import re
import shutil
import unicodedata
import uuid
from pathlib import Path
from typing import Any, Optional
from zoneinfo import ZoneInfo

from kworld.config import (ConfigError, Settings, UserProfile, load_user_profile, model_profiles, save_user_profile,
                           user_profiles, write_toml, _read_toml)
from kworld.setup import SetupError
from kworld.world import files, store
from kworld.world.loader import load_world
from kworld.world.rename import RenameError, rename_people, replacer

#: What a starter picks up when someone plays it in place; never part of a new copy.
LIVE = shutil.ignore_patterns("index.sqlite*", "log", "state.json", "story", "memory", "persona.local.md", "persona.draft.md")

#: How someone knows you: the label and the numbers a new world starts from.
RELATIONS = {
    "partner": (90, 90, 90), "spouse": (95, 95, 95), "best friend": (90, 90, 90), "friend": (70, 65, 60),
    "housemate": (60, 60, 65), "sibling": (80, 80, 95), "neighbour": (50, 45, 30), "colleague": (50, 50, 45),
    "crush": (75, 55, 40), "ex": (45, 40, 85), "someone new": (45, 35, 5)}

TRAITS = ["affectionate", "ambitious", "blunt", "bold", "calm", "caring", "cheeky", "competitive", "confident", "creative",
          "curious", "direct", "dreamy", "easygoing", "flirty", "funny", "gentle", "hot-headed", "impulsive", "independent",
          "jealous", "loyal", "mischievous", "moody", "nerdy", "opinionated", "optimistic", "organised", "patient", "playful",
          "private", "protective", "reserved", "romantic", "sarcastic", "sensitive", "shy", "stubborn", "tender", "thoughtful",
          "warm", "witty"]


def _slug(text: str, fallback: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")[:28].strip("-") or fallback


def played(worlds_dir: Path) -> bool:
    return worlds_dir.is_dir() and any(worlds_dir.glob("*/story/scenes/*"))


def done(settings: Settings) -> bool:
    return (settings.data_dir / "kworld.toml").is_file()


def needed(settings: Settings) -> bool:
    """Only a fresh copy: one that asks for setup, hasn't had it, and whose worlds nobody has
    played. An install that already has someone's world in it is never interrupted."""
    return settings.first_run and not done(settings) and not played(settings.worlds_dir)


# -- what the walkthrough shows ---------------------------------------------------------------------


def starters(settings: Settings) -> list[dict[str, Any]]:
    out = []
    if not settings.starters_dir.is_dir():
        return out
    for p in sorted(settings.starters_dir.iterdir()):
        if not (p / "world.yaml").is_file():
            continue
        b = load_world(p)
        you = _you(b)
        if b.world is None or you is None:
            continue
        order = sorted((c for c in b.characters.values() if c.id != you.id),
                       key=lambda c: (c.id != b.world.main_companion, c.role not in ("companion", "cast"), c.name))
        out.append({
            "id": p.name, "name": b.world.name, "kind": b.world.kind, "description": b.world.description,
            "you": {"id": you.id, "name": you.name, "pronouns": you.pronouns, "summary": you.summary},
            "people": [{"id": c.id, "name": c.name, "pronouns": c.pronouns, "age": c.age, "summary": c.summary,
                        "traits": c.traits, "likes": c.likes, "dislikes": c.dislikes, "appearance": c.appearance, "wont": c.stance.wont,
                        "persona": b.personas.get(c.id, ""), "main": c.id == b.world.main_companion,
                        "relation": c.relationships[you.id].label if you.id in c.relationships else "",
                        "portrait": _portrait(p, c.id) is not None}
                       for c in order if c.role != "npc"],
            "places": len(b.locations)})
    # The companion world is what most people come for.
    return sorted(out, key=lambda s: (s["kind"] != "companion", s["name"]))


def _you(b) -> Optional[Any]:
    return next((c for c in b.characters.values() if c.role == "user"), None)


def _portrait(world_dir: Path, cid: str) -> Optional[Path]:
    base = world_dir / "characters" / cid / "portraits"
    pics = [p for p in sorted(base.rglob("*")) if p.suffix.lower() in (".png", ".webp", ".jpg")] if base.is_dir() else []
    if pics:
        return next((p for p in pics if p.parent.name == "neutral"), pics[0])
    # Someone without a portraits folder may have a picture in Pictures and videos instead.
    for y in sorted((world_dir / "media").glob("*.yaml")):
        m = files.read_yaml(y) or {}
        f = world_dir / "media" / "files" / str(m.get("file") or "")
        if m.get("show") == "portrait" and m.get("links") == [cid] and f.is_file() and f.suffix.lower() in (".png", ".webp", ".jpg"):
            return f
    return None


def portrait(settings: Settings, starter: str, cid: str) -> Optional[Path]:
    """Both names are checked against what is really there, never joined to a path as given."""
    s = next((x for x in starters(settings) if x["id"] == starter), None)
    if s is None or cid not in {c["id"] for c in s["people"]}:
        return None
    return _portrait(settings.starters_dir / starter, cid)


# -- making it theirs -------------------------------------------------------------------------------


def _strings(value: Any, limit: int = 24) -> list[str]:
    if isinstance(value, str):
        value = value.split(",")
    return [t for t in dict.fromkeys(" ".join(str(v).split())[:80] for v in value or []) if t][:limit]


def _text(value: Any, limit: int = 20000) -> str:
    return str(value or "").strip()[:limit]


def create(settings: Settings, body: dict[str, Any]) -> dict[str, Any]:
    """{starter, world_name, timezone, model, you: {name, pronouns, summary}, people: {id:
    {name, pronouns, age, summary, traits, likes, dislikes, appearance, persona, relation,
    more}}}. Anything left out stays as the starter has it. Nothing is kept if it fails."""
    options = starters(settings)
    if not options:
        raise SetupError("There are no starter worlds in this copy of Kairos-World. Download it again.")
    starter = next((s for s in options if s["id"] == (body.get("starter") or options[0]["id"])), None)
    if starter is None:
        raise SetupError("There is no starter world by that name.")
    you, people = body.get("you") or {}, body.get("people") or {}
    if not isinstance(you, dict) or not isinstance(people, dict) or not all(isinstance(p, dict) for p in people.values()):
        raise SetupError("That isn't a set-up Kairos-World understands.")
    unknown = set(people) - {p["id"] for p in starter["people"]}
    if unknown:
        raise SetupError(f"There is nobody called {sorted(unknown)[0]!r} in that world.")
    zone = _text(body.get("timezone"), 80)
    try:
        ZoneInfo(zone)
    except Exception:       # unknown, empty or malformed: the world keeps the starter's
        zone = ""

    root = settings.data_dir
    worlds, profiles = root / "worlds", root / "profiles"
    your_name = " ".join(_text(you.get("name"), 60).split()) or starter["you"]["name"]
    world_name = " ".join(_text(body.get("world_name"), 80).split()) or f"{your_name}'s world"
    wid = _free(_slug(world_name, "my-world"), {p.name for p in worlds.iterdir()} if worlds.is_dir() else set())
    taken = set(user_profiles(Settings(profiles_dir=profiles)))
    user = _free(_slug(your_name, "me"), taken)

    part = root / "tmp" / uuid.uuid4().hex
    try:
        shutil.copytree(settings.starters_dir / starter["id"], part, ignore=LIVE)
        names = {starter["you"]["id"]: your_name, **{cid: p["name"] for cid, p in people.items() if _text(p.get("name"))}}
        # What the person typed may still say a name they changed afterwards.
        sub = replacer(rename_people(part, names, by="setup", fresh=True))
        you, people = _said(you, sub), {cid: _said(p, sub) for cid, p in people.items()}
        _apply(part, starter, you, people, user, your_name)
        w = files.read_yaml(part / "world.yaml")
        w.update(id=wid, name=world_name)
        w["clock"] = {"mode": "real", "timezone": zone or (w.get("clock") or {}).get("timezone", "UTC")}
        store.save_world(part, w, by="setup")
        shutil.rmtree(part / "log", ignore_errors=True)          # undo must not walk back into the starter
        b = load_world(part)
        if not b.ok:
            raise SetupError("The new world has a problem: " + str(next(p for p in b.problems if p.level == "error")))
        worlds.mkdir(parents=True, exist_ok=True)
        part.rename(worlds / wid)
    except (RenameError, ValueError) as err:
        raise err if isinstance(err, SetupError) else SetupError(str(err)) from None
    finally:
        shutil.rmtree(part, ignore_errors=True)

    _shipped_models(settings, profiles)
    mine = Settings(profiles_dir=profiles)
    # The engine's profile may still be on its way: setup writes it when the download is done.
    model = body.get("model") or ""
    if model not in ("my-engine", *model_profiles(mine)):
        model = next((m for m in ("my-engine", "my-server") if m in model_profiles(mine)), "local")
    save_user_profile(mine, UserProfile(name=user, display_name=your_name, world=wid, character=starter["you"]["id"], model=model))
    _point_at(settings, user)
    return {"user": user, "world": wid, "model": model}


def _said(p: dict[str, Any], sub) -> dict[str, Any]:
    def said(k: str, v: Any) -> Any:
        if k in ("likes", "dislikes", "wont") and isinstance(v, list):
            return [sub(x) if isinstance(x, str) else x for x in v]
        return sub(v) if k in ("summary", "persona", "more", "appearance") and isinstance(v, str) else v
    return {k: said(k, v) for k, v in p.items()}


def _free(want: str, taken: set[str]) -> str:
    n, out = 2, want
    while out in taken:
        out, n = f"{want}-{n}", n + 1
    return out


def _apply(world: Path, starter: dict[str, Any], you: dict[str, Any], people: dict[str, Any], user: str, your_name: str) -> None:
    b = load_world(world)
    me = b.characters[starter["you"]["id"]]
    data = files.read_yaml(files.entity_path(world, "character", me.id))
    data["controlled_by"] = user
    if _text(you.get("pronouns"), 40):
        data["pronouns"] = _text(you["pronouns"], 40)
    if _text(you.get("summary")):
        data["summary"] = _text(you["summary"], 1000)
    was = {p["id"]: p for p in starter["people"]}
    for cid, p in people.items():
        c = files.read_yaml(files.entity_path(world, "character", cid))
        for k in ("pronouns", "summary", "appearance"):
            if k in p and _text(p[k]):
                c[k] = _text(p[k], 2000)
        for k in ("traits", "likes", "dislikes"):
            if k in p:
                c[k] = _strings(p[k])
        if p.get("age") not in (None, ""):
            c["age"] = _age(p["age"])
        if "wont" in p:
            c["stance"] = {**(c.get("stance") or {}), "wont": _strings(p["wont"])}
        persona = _text(p["persona"]) if _text(p.get("persona")) else b.personas.get(cid, "").strip()
        relation = " ".join(_text(p.get("relation"), 60).split())
        if relation and relation != was[cid]["relation"]:
            warmth, trust, known = RELATIONS.get(relation.lower(), (60, 55, 40))
            numbers = {"label": relation, "warmth": warmth, "trust": trust, "familiarity": known}
            c.setdefault("relationships", {})[me.id] = dict(numbers)
            data.setdefault("relationships", {})[cid] = dict(numbers)
            persona = _new_bond(persona, your_name, relation)
            if not _text(p.get("summary")):         # it may still call them your partner
                c["summary"] = (f"Someone {your_name} has only just met." if relation.lower() == "someone new"
                                else f"{your_name}'s {relation}.")
        if _text(p.get("more")):
            persona += f"\n\n## More about you\n{_text(p['more'], 4000)}"
        store.save_entity(world, "character", c, by="setup")
        if persona and persona != b.personas.get(cid, "").strip():
            store.save_persona(world, cid, persona + "\n", by="setup")
    store.save_entity(world, "character", data, by="setup")


def _new_bond(persona: str, your_name: str, relation: str) -> str:
    """Personas talk to the character ("you"). A section about you and them is replaced, since it
    describes the old bond; without one, a new section says it outranks what is above."""
    title = f"## You and {your_name}"
    text = f"{title}\n{your_name} is your {relation}."
    if relation.lower() == "someone new":
        text = f"{title}\nYou have only just met {your_name}."
    old = re.compile(rf"(?ms)^{re.escape(title)}[ \t]*$.*?(?=^## |\Z)")
    text += " If anything else here says you know each other another way, this is the truth.\n"
    if old.search(persona):
        return old.sub(lambda _m: text + "\n", persona, count=1).strip()
    return f"{persona}\n\n{text}".strip()


def _age(value: Any) -> int:
    try:
        age = int(value)
    except (TypeError, ValueError):
        raise SetupError("An age is a whole number.") from None
    if not 18 <= age <= 120:
        raise SetupError("The people in a starter world are adults: an age is 18 or more.")
    return age


def _shipped_models(settings: Settings, profiles: Path) -> None:
    """The ready-made model profiles, so the person can switch to LM Studio or RunPod later."""
    src, dst = settings.starters_dir.parent / "profiles" / "models", profiles / "models"
    dst.mkdir(parents=True, exist_ok=True)
    for p in sorted(src.glob("*.toml")) if src.is_dir() else []:
        try:
            if not (dst / p.name).exists() and "launch" not in _read_toml(p):    # a [launch] names one PC's folders
                shutil.copy2(p, dst / p.name)
        except ConfigError:
            continue


def _point_at(settings: Settings, user: str) -> None:
    """From now on the gateway reads the person's folder: this run, and every one after."""
    root = settings.data_dir
    path = root / "kworld.toml"
    if not path.is_file():
        write_toml(path, {"paths": {"worlds_dir": "worlds", "profiles_dir": "profiles"}, "users": {"default": user}},
                   "Written by setup. Your settings: they win over kworld.toml in the app's folder.")
        settings.default_user = user
    settings.worlds_dir, settings.profiles_dir = (root / "worlds").resolve(), (root / "profiles").resolve()


def set_model(settings: Settings, user: str, model: str) -> None:
    """Point a person's profile at another model (setup run again later)."""
    try:
        u = load_user_profile(settings, user)
    except ConfigError as err:
        raise SetupError(str(err)) from None
    if model != "my-engine" and model not in model_profiles(settings):
        raise SetupError(f"There is no model profile called {model!r}.")
    u.model = model
    save_user_profile(settings, u)
