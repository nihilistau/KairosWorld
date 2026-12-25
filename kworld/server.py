"""The gateway: a FastAPI app over the world folders.

M0 serves the world data (read, edit, validate, undo, search) and model checks. Chat,
scenes and the room UI arrive in M1.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import json
import re
from datetime import datetime

from fastapi import Body, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from kworld.chat import engine as chat
from kworld.chat import prompt as chat_prompt
from kworld.chat import scenes as scenes_mod
from kworld.life import autoplay as life_mod
from kworld.life import own_time
from kworld import engine_launch
from kworld.setup import first_run, routes as setup_routes
from kworld.world import rename as wrename
from kworld.story import arcs as story_arcs_mod
from kworld.story import play as story_play
from kworld.memory import extract as mextract
from kworld.memory import gossip as mgossip
from kworld.memory import decay as mdecay
from kworld.memory import knowledge
from kworld.world import packs
from kworld.memory import store as mstore
from kworld.memory import worker as mworker
from kworld.config import ROOT
from kworld.world import look as wlook
from kworld.world import media as wmedia
from kworld.world import presence
from kworld.world import scene3d as wscene3d
from kworld.world import things as wthings
from kworld.world import wardrobe as wwardrobe
from kworld.world import state as wstate

from kworld import __version__
from kworld.config import (ConfigError, Settings, UserProfile, load_model_profile, load_settings, load_user_profile, save_user_profile,
                           model_profiles, user_profiles)
from kworld.llm import ModelClient, ModelError
from kworld.world import clock as wclock
from kworld.world import index as windex
from kworld.world import moves as wmoves
from kworld.world import store
from kworld.world.loader import WorldBundle, load_world, location_path
from kworld.world.schema import KINDS, check_id


SHUTDOWN_GRACE_S = 75.0


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    app = FastAPI(title="Kairos-World", version=__version__)
    app.state.settings = settings

    # ── The gateway has no login, so it only answers this PC's own pages ──────────────────
    # Host must be a local name (a DNS-rebinding page can't pass as one), and a write from a
    # browser must come from the room itself: browsers send Origin / Sec-Fetch-Site on every
    # cross-site POST, PUT and DELETE, and a page can't forge them. Clients with neither header
    # (curl, the CLI, tests) are not browsers and pass.
    local_hosts = {"127.0.0.1", "localhost", "::1", "testserver", settings.host.lower()}

    def addr(netloc: str, scheme: str = "http") -> tuple[str, int]:
        from urllib.parse import urlsplit
        u = urlsplit(f"//{netloc}")
        try:
            port = u.port
        except ValueError:
            port = -1
        return (u.hostname or "").lower(), port or (443 if scheme == "https" else 80)

    @app.middleware("http")
    async def same_pc_only(request: Request, call_next):
        from fastapi.responses import JSONResponse
        from urllib.parse import urlsplit

        def refuse(why: str) -> JSONResponse:
            return JSONResponse({"detail": why}, status_code=403)

        host = request.headers.get("host", "")
        if host and addr(host)[0] not in local_hosts:
            return refuse("this gateway only answers on its own address")
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            if request.headers.get("sec-fetch-site", "") in ("cross-site", "same-site"):
                return refuse("cross-site request refused")
            origin = request.headers.get("origin")
            if origin is not None:
                o = urlsplit(origin)
                if origin == "null" or addr(o.netloc, o.scheme) != addr(host):
                    return refuse("cross-origin request refused")
        return await call_next(request)

    def world_dir(world_id: str) -> Path:
        try:
            check_id(world_id)
        except ValueError as err:
            raise HTTPException(400, str(err)) from None
        path = settings.worlds_dir / world_id
        if not (path / "world.yaml").is_file():
            raise HTTPException(404, f"no world {world_id!r}")
        return path

    def loaded(world_id: str, reindex: bool = False) -> WorldBundle:
        bundle = load_world(world_dir(world_id))
        if reindex or windex.stale(bundle.path):
            windex.rebuild_index(bundle)
        return bundle

    async def body_capped(request: Request, limit: int) -> bytes:
        """The request body, refused past `limit` bytes instead of held in memory whole."""
        if int(request.headers.get("content-length") or 0) > limit:
            raise HTTPException(413, f"too large: the most is {limit // 1024 ** 2} MB")
        buf = bytearray()
        async for chunk in request.stream():
            buf += chunk
            if len(buf) > limit:
                raise HTTPException(413, f"too large: the most is {limit // 1024 ** 2} MB")
        return bytes(buf)

    def need_kind(kind: str) -> None:
        if kind not in KINDS:
            raise HTTPException(404, f"unknown kind {kind!r}; one of {', '.join(KINDS)}")

    def bad(err: Exception) -> HTTPException:
        if isinstance(err, ValidationError):
            return HTTPException(422, [{"field": ".".join(map(str, e["loc"])), "message": e["msg"]} for e in err.errors()])
        return HTTPException(400, str(err))

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {"ok": True, "version": __version__, "worlds_dir": str(settings.worlds_dir)}

    # -- profiles ---------------------------------------------------------------------------------

    @app.get("/v1/profiles")
    def profiles() -> dict[str, Any]:
        users = []
        for name in user_profiles(settings):
            try:
                u = load_user_profile(settings, name)
                users.append(vars(u))
            except ConfigError as err:
                users.append({"name": name, "error": str(err)})
        return {"users": users, "models": model_profiles(settings), "default_user": settings.default_user}

    def _exit() -> None:
        import os
        import signal
        import threading
        server = getattr(app.state, "server", None)
        if server is not None:
            server.should_exit = True                            # uvicorn's own graceful stop
        else:
            signal.raise_signal(signal.SIGINT)
        # Out anyway if that hangs, but only after the shutdown memory pass has had its time
        # (it gives the model 45 s).
        t = threading.Timer(SHUTDOWN_GRACE_S, lambda: os._exit(0))
        t.daemon = True
        t.start()

    app.state.exit = _exit          # tests swap this out

    @app.get("/v1/shutdown")
    def shutdown_info() -> dict[str, Any]:
        return {"engine": bool(settings.engine_stop) or engine_launch.own_pid(settings) is not None}

    @app.post("/v1/shutdown")
    def shutdown(body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        """{"engine": bool}: stop the gateway, and the model engine too when asked: the one
        setup installed, or however kworld.toml says ([shutdown] engine_stop). Scenes and memories are files already;
        the gateway's own shutdown hook runs as usual."""
        import subprocess
        import threading
        out: dict[str, Any] = {"world": True, "engine": False}
        if body.get("engine") and settings.engine_stop:
            try:
                r = subprocess.run([settings.engine_stop], shell=settings.engine_stop.lower().endswith((".bat", ".cmd")),
                                   capture_output=True, text=True, timeout=30)
                out["engine"] = r.returncode == 0
                if r.returncode:
                    out["engine_error"] = (r.stderr or r.stdout).strip()[-300:]
            except (OSError, subprocess.SubprocessError) as err:
                out["engine_error"] = str(err)

        elif body.get("engine"):
            out["engine"] = engine_launch.stop_own(settings)
        app.state.installer.pause()     # a download picks up where it was next time

        threading.Timer(0.5, app.state.exit).start()
        return out

    @app.get("/v1/models/{name}/ping")
    def ping_model(name: str) -> dict[str, Any]:
        try:
            client = ModelClient(load_model_profile(settings, name))
        except ConfigError as err:
            raise HTTPException(404, str(err)) from None
        try:
            return {"ok": True, **client.ping()}
        except ModelError as err:
            return {"ok": False, "error": str(err)}
        finally:
            client.close()

    setup_routes.add(app, settings)

    # -- worlds -----------------------------------------------------------------------------------

    @app.get("/v1/worlds")
    def worlds() -> list[dict[str, Any]]:
        out = []
        if settings.worlds_dir.is_dir():
            for p in sorted(settings.worlds_dir.iterdir()):
                if (p / "world.yaml").is_file():
                    b = load_world(p)
                    out.append({"id": p.name, "name": b.world.name if b.world else p.name,
                                "ok": b.ok, "counts": b.counts()})
        return out

    @app.get("/v1/worlds/{world_id}")
    def world(world_id: str) -> dict[str, Any]:
        b = loaded(world_id)
        if b.world is None:
            raise HTTPException(422, [str(p) for p in b.problems])
        now = wclock.world_now(b.world.clock)
        return {"world": b.world.model_dump(mode="json"), "now": now.isoformat(), "ok": b.ok,
                "counts": b.counts(), "problems": [str(p) for p in b.problems]}

    @app.put("/v1/worlds/{world_id}")
    def put_world(world_id: str, data: dict[str, Any] = Body(...)) -> dict[str, Any]:
        path = world_dir(world_id)
        if data.get("id") != world_id:
            raise HTTPException(400, "a world's id cannot be changed here")
        try:
            return store.save_world(path, data)
        except (ValidationError, ValueError) as err:
            raise bad(err) from None

    @app.post("/v1/worlds/{world_id}/clock")
    def clock_action(world_id: str, action: dict[str, Any] = Body(...)) -> dict[str, Any]:
        b = loaded(world_id)
        if b.world is None:
            raise HTTPException(422, "world.yaml is invalid")
        c = b.world.clock
        what = action.get("do")
        try:
            if what == "skip":
                c = wclock.skip(c, float(action.get("minutes", 0)) * 60)
            elif what == "skip_to":
                c = wclock.skip(c, wclock.minutes_until(wclock.world_now(c), str(action.get("time", ""))) * 60)
            elif what == "pause":
                c = wclock.pause(c)
            elif what == "resume":
                c = wclock.resume(c)
            else:
                raise HTTPException(400, "do must be skip, pause or resume")
        except ValueError as err:
            raise bad(err) from None
        data = b.world.model_dump(mode="json", exclude_none=True)
        data["clock"] = c.model_dump(mode="json", exclude_none=True)
        store.save_world(b.path, data, by="clock")
        return {"now": wclock.world_now(c).isoformat(), "clock": data["clock"]}

    @app.get("/v1/worlds/{world_id}/validate")
    def validate(world_id: str) -> dict[str, Any]:
        b = loaded(world_id, reindex=True)
        return {"ok": b.ok, "problems": [vars(p) for p in b.problems], "counts": b.counts()}

    @app.get("/v1/worlds/{world_id}/history")
    def history(world_id: str, limit: int = 50) -> list[dict[str, Any]]:
        rows = store.history(world_dir(world_id), limit=limit)
        return [{k: r.get(k) for k in ("at", "by", "op", "kind", "id")} for r in rows]

    @app.post("/v1/worlds/{world_id}/undo")
    def undo(world_id: str) -> dict[str, Any]:
        path = world_dir(world_id)
        row = store.undo_last(path)
        if row is None:
            raise HTTPException(409, "nothing to undo")
        windex.rebuild_index(load_world(path))
        return {"undone": {k: row.get(k) for k in ("at", "op", "kind", "id")}}

    @app.get("/v1/worlds/{world_id}/search")
    def search(world_id: str, q: str) -> list[dict[str, str]]:
        b = loaded(world_id)
        return windex.search(b.path, q)

    # -- the room: chat with whoever is here --------------------------------------------------------

    def user_profile(name: str | None):
        name = name or settings.default_user
        if not name:
            raise HTTPException(400, "no user profile given and no default in kworld.toml")
        try:
            return load_user_profile(settings, name)
        except ConfigError as err:
            raise HTTPException(404, str(err)) from None

    def person_panel(world_id: str, path: Path, b, person: dict[str, Any], location: str) -> list[dict[str, Any]]:
        """A character's panel choices: media linked to them, plus the outfits in portraits/<mood>/."""
        cid = person["id"]
        out = wmedia.person_panel(b, world_id, cid, location)
        have = {x.get("outfit") for x in out if x["group"] == "outfit"}
        base = path / "characters" / cid / "portraits"
        mood = person.get("mood")
        if base.is_dir():
            folder = base / mood if mood and (base / mood).is_dir() else None
            names = sorted({p_.stem for p_ in (folder or base).rglob("*") if p_.suffix in (".png", ".webp", ".jpg")})
            for o in names:
                if o in have or o == "default":
                    continue
                q = f"mood={mood or ''}&outfit={o}"
                out.append({"id": f"portrait:{o}", "type": "image", "name": o, "group": "outfit", "outfit": o,
                            "mood": mood, "links": [cid],
                            "url": f"/v1/worlds/{world_id}/character/{cid}/portrait?{q}"})
        return out

    @app.get("/v1/worlds/{world_id}/room")
    def room(world_id: str, user: str | None = None) -> dict[str, Any]:
        path = world_dir(world_id)
        u = user_profile(user)
        try:
            out = chat.view(path, u)
        except chat.TurnError as err:
            raise HTTPException(422, str(err)) from None
        b = load_world(path)
        out["world"] = {"id": world_id, "name": b.world.name if b.world else world_id, "kind": b.world.kind if b.world else "companion"}
        out["user"] = vars(u)
        out["location"]["exits"] = presence.exits(b, out["location"]["id"])
        bd = wmedia.backdrop(b, out["location"]["id"])
        if bd is not None:
            out["backdrop"] = wmedia.as_dict(world_id, bd)
        now_ = datetime.fromisoformat(out["now"])
        out["panels"] = {
            "place": wmedia.place_panel(b, world_id, out["location"]["id"], now_),
            "people": {p_["id"]: person_panel(world_id, path, b, p_, out["location"]["id"])
                       for p_ in out["people"] if not p_.get("you")},
        }
        out["showing"] = [wmedia.as_dict(world_id, m_) for m_ in wmedia.for_events(b, out["location"]["id"], now_)]
        pl = story_play.playing(path)
        if pl:
            a = b.entities.get("arc", {}).get(pl["arc"])
            if a is not None and story_arcs_mod.current(a) is not None:
                cur = story_arcs_mod.current(a)
                out["playing"] = {**pl, "name": a.name, "beat_title": a.beats[cur].title,
                                  "beats": len(a.beats), "beat": cur,
                                  "beat_list": [{"title": bt.title, "goal": bt.goal, "done": bool(bt.done),
                                                 "media": [{"id": m_.id, "type": m_.type}
                                                           for m_ in wmedia.for_beat(b, a.id, i_)]}
                                                for i_, bt in enumerate(a.beats)]}
        lives = life_mod.live_needs(path, b, datetime.fromisoformat(out["now"]))
        for p_ in out["people"] + out["away"]:
            if p_["id"] in lives:
                p_["needs"] = lives[p_["id"]]["needs"]
                p_["desires"] = lives[p_["id"]]["desires"]
        return out

    @app.post("/v1/worlds/{world_id}/story/arcs/{arc_id}/play")
    def arc_play(world_id: str, arc_id: str, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        """Jump the chat to the start of the arc: reset its beats, set the scene, narrate the opening."""
        path = world_dir(world_id)
        u = user_profile(body.get("user"))
        try:
            return story_play.start(path, u, arc_id)
        except story_play.PlayError as err:
            raise HTTPException(400, str(err)) from None

    @app.post("/v1/worlds/{world_id}/story/play/step")
    def arc_step(world_id: str, body: dict[str, Any] = Body(default={})) -> StreamingResponse:
        """One line of the playing story, streamed like a chat turn."""
        path = world_dir(world_id)
        u = user_profile(body.get("user"))
        try:
            profile = load_model_profile(settings, body.get("model") or u.model)
        except ConfigError as err:
            raise HTTPException(404, str(err)) from None

        def events():
            for ev in story_play.step(path, u, profile):
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.post("/v1/worlds/{world_id}/story/play/beat-done")
    def arc_beat_done(world_id: str, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        """Mark the playing story's current beat done and move on (its pictures come back)."""
        try:
            return story_play.mark_done(world_dir(world_id), user_profile(body.get("user")))
        except story_play.PlayError as err:
            raise HTTPException(409, str(err)) from None

    @app.post("/v1/worlds/{world_id}/story/play/stop")
    def arc_stop(world_id: str) -> dict[str, Any]:
        story_play.stop(world_dir(world_id))
        return {"stopped": True}

    @app.post("/v1/worlds/{world_id}/play-as")
    def play_as(world_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        """{"user", "character"}: switch which character you play; the scene carries on."""
        path = world_dir(world_id)
        u = user_profile(body.get("user"))
        if u.world != world_id:
            raise HTTPException(400, f"profile {u.name!r} plays {u.world}, not {world_id}")
        try:
            out = chat.play_as(path, u, str(body.get("character", "")))
        except chat.TurnError as err:
            raise HTTPException(400, str(err)) from None
        save_user_profile(settings, UserProfile(name=u.name, display_name=u.display_name, world=u.world,
                                                character=out["character"], model=u.model))
        return out

    # -- media: pictures and videos -------------------------------------------------------------

    @app.get("/v1/worlds/{world_id}/media-list")
    def media_list(world_id: str, link: str | None = None, beat: str | None = None) -> dict[str, Any]:
        """`link`: anything linked to that id (an arc includes its beats); `beat`: one "arc:index"."""
        b = load_world(world_dir(world_id))
        ms = wmedia.all_media(b)
        if beat:
            ms = [m_ for m_ in ms if beat in m_.beats]
        if link:
            ms = [m_ for m_ in ms if link in m_.links or any(x.startswith(link + ":") for x in m_.beats)]
        return {"media": [wmedia.as_dict(world_id, m_) for m_ in sorted(ms, key=lambda x: x.id)]}

    @app.post("/v1/worlds/{world_id}/media-upload")
    async def media_upload(world_id: str, request: Request, filename: str, links: str = "", keywords: str = "",
                           mood: str = "", outfit: str = "", name: str = "", beats: str = "") -> dict[str, Any]:
        """The file is the request body (no form encoding); `filename` gives its type."""
        import tempfile
        path = world_dir(world_id)
        try:
            wmedia.kind_of(filename)
        except wmedia.MediaError as err:
            raise HTTPException(400, str(err)) from None
        with tempfile.TemporaryFile() as tmp:
            async for chunk in request.stream():
                tmp.write(chunk)
            tmp.seek(0)

            def chunks():
                while True:
                    c_ = tmp.read(1 << 20)
                    if not c_:
                        return
                    yield c_
            try:
                stored = wmedia.add(path, load_world(path), filename, chunks(), name=name or None,
                                  links=[x for x in links.split(",") if x], beats=[x for x in beats.split(",") if x],
                                  keywords=[x.strip() for x in keywords.split(",") if x.strip()],
                                  mood=mood or None, outfit=outfit or None)
            except (wmedia.MediaError, ValidationError) as err:
                raise bad(err) from None
        return wmedia.as_dict(world_id, load_world(path).entities["media"][stored["id"]])

    @app.get("/v1/worlds/{world_id}/media-file/{media_id}")
    def media_file(world_id: str, media_id: str) -> FileResponse:
        path = world_dir(world_id)
        m_ = load_world(path).entities.get("media", {}).get(media_id)
        if m_ is None:
            raise HTTPException(404, f"no media {media_id!r}")
        try:
            fp = wmedia.file_path(path, m_)
        except wmedia.MediaError as err:
            raise HTTPException(400, str(err)) from None
        if not fp.is_file():
            raise HTTPException(404, "the file is missing")
        return FileResponse(fp, headers={"Cache-Control": "max-age=3600"})

    @app.get("/v1/worlds/{world_id}/scene3d")
    def scene3d(world_id: str) -> dict[str, Any]:
        """The places and people that have a 3D model; {"places": {}} in a world without any."""
        path = world_dir(world_id)
        try:
            return wscene3d.manifest(path, world_id, wwardrobe.files(path))
        except wscene3d.Scene3DError as err:
            raise HTTPException(422, str(err)) from None

    @app.get("/v1/worlds/{world_id}/scene3d/file/{rel:path}")
    def scene3d_file(world_id: str, rel: str, v: str | None = None) -> FileResponse:
        path = world_dir(world_id)
        try:
            fp = wscene3d.file_path(path, rel)
        except wscene3d.Scene3DError as err:
            raise HTTPException(400, str(err)) from None
        if not fp.is_file():
            raise HTTPException(404, f"no model {rel!r}")
        # A url with a version never changes what it means, so the browser can keep it for good.
        cache = "max-age=31536000, immutable" if v else "no-cache"
        return FileResponse(fp, media_type=wscene3d.TYPES[fp.suffix.lower()], headers={"Cache-Control": cache})

    @app.get("/v1/worlds/{world_id}/life")
    def life_now(world_id: str) -> dict[str, Any]:
        """Everyone's needs, desires and what they're doing."""
        path = world_dir(world_id)
        b = load_world(path)
        return {"people": life_mod.live_needs(path, b, wclock.world_now(b.world.clock))}

    @app.post("/v1/worlds/{world_id}/life")
    def life_tick(world_id: str, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        """Let the world live a moment now: needs, moves, and maybe a scene among the others.
        {"quiet": true} treats you as away; {"model": false} skips scenes."""
        path = world_dir(world_id)
        u = user_profile(body.get("user"))
        client = None
        if body.get("model", True):
            try:
                client = ModelClient(load_model_profile(settings, u.model))
            except ConfigError:
                client = None
        try:
            return life_mod.tick(path, client, quiet=bool(body.get("quiet", True)))
        finally:
            if client is not None:
                client.close()

    @app.get("/v1/worlds/{world_id}/map")
    def world_map(world_id: str, user: str | None = None) -> dict[str, Any]:
        """Every place with who is there, and how far each is from the user's character."""
        path = world_dir(world_id)
        u = user_profile(user)
        try:
            s = chat.situation(path, u)
        except chat.TurnError as err:
            raise HTTPException(422, str(err)) from None
        b = s.bundle
        people: dict[str, list[dict[str, Any]]] = {}
        for cid, w in s.where.items():
            c = b.characters[cid]
            people.setdefault(w.location, []).append(
                {"id": cid, "name": c.name, "doing": w.doing, "why": w.why, "you": cid == s.user.id})
        places = []
        for lid, loc in b.locations.items():
            r = presence.route(b, s.location, lid)
            places.append({
                "id": lid, "name": loc.name, "kind": loc.kind, "parent": loc.parent,
                "description": loc.description, "connections": loc.connections, "travel": loc.travel_minutes,
                "map": loc.map.model_dump() if loc.map else None,
                "people": people.get(lid, []),
                "minutes": r[0] if r else None, "site": presence.site(b, lid),
            })
        return {"now": s.now.isoformat(), "time": chat_prompt.say_time(s.now),
                "day": s.now.strftime("%A"), "part_of_day": chat_prompt.part_of_day(s.now),
                "clock": b.world.clock.model_dump(mode="json", exclude_none=True),
                "here": s.location, "site": presence.site(b, s.location), "you": s.user.id,
                "with_you": [p for p in s.present if p != s.user.id],
                "skip_from": presence.SKIP_FROM_MINUTES, "places": places,
                "look": wlook.read(path).model_dump(mode="json"),
                "items": [{"id": i.id, "name": i.name, "at": i.at, "look": i.look.model_dump(mode="json")}
                          for i in b.entities["item"].values() if i.at and i.look]}

    @app.get("/v1/worlds/{world_id}/wish/list")
    def wish_list(world_id: str) -> dict[str, Any]:
        """What there is to ask for: the things, shelf by shelf, and who has which outfits."""
        path = world_dir(world_id)
        return {"things": wthings.catalogue(), "fabrics": list(wwardrobe.FABRICS),
                "outfits": {who: [{"id": k, "name": wwardrobe.OUTFITS[k].name, "ask": wwardrobe.a(k), "picture": wscene3d.file_url(path, world_id, rel[:-4] + ".webp")}
                                  for k, rel in found.items()] for who, found in wwardrobe.files(path).items()}}

    @app.post("/v1/worlds/{world_id}/wish")
    def wish(world_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        """{"user", "text", "around"}: change the world by asking. The answer says what changed and
        what couldn't, and lists the switches ({id, on}) for the app to flip. With "maybe", words
        that aren't plainly a change to the hour or the weather are left alone: {"wish": false}."""
        path = world_dir(world_id)
        if body.get("maybe") and not chat.wish.is_wish(str(body.get("text", ""))):
            return {"wish": False}
        u = user_profile(body.get("user"))
        try:
            return chat.ask(path, u, str(body.get("text", "")), body.get("around"),
                            lambda: ModelClient(load_model_profile(settings, body.get("model") or u.model)))
        except chat.TurnError as err:
            raise HTTPException(422, str(err)) from None

    @app.post("/v1/worlds/{world_id}/move")
    def move(world_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        """{"user", "to", "bring": [ids]}: go somewhere, with whoever you bring."""
        path = world_dir(world_id)
        u = user_profile(body.get("user"))
        try:
            return chat.go(path, u, str(body.get("to", "")), list(body.get("bring") or []))
        except chat.TurnError as err:
            raise HTTPException(409, str(err)) from None

    @app.post("/v1/worlds/{world_id}/call")
    def call(world_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        """{"user", "who"}: call someone in the same building to come to you."""
        path = world_dir(world_id)
        u = user_profile(body.get("user"))
        try:
            return chat.call(path, u, str(body.get("who", "")))
        except chat.TurnError as err:
            raise HTTPException(409, str(err)) from None

    @app.post("/v1/worlds/{world_id}/chat")
    def chat_turn(world_id: str, body: dict[str, Any] = Body(...)) -> StreamingResponse:
        path = world_dir(world_id)
        u = user_profile(body.get("user"))
        try:
            profile = load_model_profile(settings, body.get("model") or u.model)
            chat.situation(path, u)
        except ConfigError as err:
            raise HTTPException(404, str(err)) from None
        except chat.TurnError as err:
            raise HTTPException(422, str(err)) from None
        text = str(body.get("text", ""))[:8000]

        def events():
            # During a story (playing or paused) the turn is steered at the current beat and
            # its lines count toward it, so the story can move on from your own turns too.
            steer = story_play.turn_steer(path, u)
            client = chat.ModelClient(profile) if steer else None
            added = 0
            try:
                for ev in chat.run_turn(path, u, profile, text, client=client, extra=steer):
                    added += ev.get("event") in ("said", "done")
                    yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
                if steer:
                    for ev in story_play.after_turn(path, u, added, client):
                        yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
            finally:
                if client is not None:
                    client.close()

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.post("/v1/worlds/{world_id}/nudge")
    def nudge(world_id: str, body: dict[str, Any] = Body(default={})) -> StreamingResponse:
        """The room asks this when it has been quiet. Usually the answer is one "silent" event."""
        path = world_dir(world_id)
        u = user_profile(body.get("user"))
        try:
            profile = load_model_profile(settings, body.get("model") or u.model)
        except ConfigError as err:
            raise HTTPException(404, str(err)) from None

        def events():
            for ev in chat.speak_first(path, u, profile):
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # -- story: scenes, journals, chapters ---------------------------------------------------------

    @app.get("/v1/worlds/{world_id}/story/scenes")
    def story_scenes(world_id: str, limit: int = 300) -> list[dict[str, Any]]:
        path = world_dir(world_id)
        out = []
        for sc in scenes_mod.all_scenes(path)[-limit:][::-1]:
            out.append({k: sc.get(k) for k in ("id", "location", "started", "ended", "last_at", "present", "lines", "source", "kind", "arc", "imported")})
        return out

    @app.get("/v1/worlds/{world_id}/story/scenes/{scene_id}")
    def story_scene(world_id: str, scene_id: str) -> dict[str, Any]:
        path = world_dir(world_id)
        sc = next((s for s in scenes_mod.all_scenes(path) if s["id"] == scene_id), None)
        if sc is None:
            raise HTTPException(404, f"no scene {scene_id!r}")
        return {"scene": sc, "rows": scenes_mod.rows(path, sc)}

    @app.get("/v1/worlds/{world_id}/story/journal/{character_id}")
    def story_journal(world_id: str, character_id: str) -> dict[str, Any]:
        """A character's diary entries, chapters and off-screen days, newest first."""
        path = world_dir(world_id)
        rows = [r for r in mstore.load(path, character_id).live()
                if r.get("kind") in ("diary", "story") or (r.get("kind") == "event" and r.get("journal"))]
        rows.sort(key=lambda r: str(r.get("at", "")), reverse=True)
        return {"entries": rows}

    @app.get("/v1/worlds/{world_id}/story/arcs")
    def story_arcs(world_id: str) -> dict[str, Any]:
        b = loaded(world_id)
        out = []
        for a in b.entities.get("arc", {}).values():
            out.append({**a.model_dump(mode="json"), "current": story_arcs_mod.current(a)})
        return {"arcs": out, "templates": story_arcs_mod.templates()}

    @app.post("/v1/worlds/{world_id}/story/arcs")
    def new_story_arc(world_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        """{"template", "premise", "protagonist", "name"}: start an arc."""
        path = world_dir(world_id)
        b = load_world(path)
        hero = b.characters.get(str(body.get("protagonist") or ""))
        name = str(body.get("name") or "").strip() or None
        base = str(body.get("id") or (name or str(body.get("template", "arc")))).lower()
        aid = re.sub(r"[^a-z0-9]+", "-", base).strip("-")[:60] or "arc"
        taken = set(b.entities.get("arc", {}))
        n, cand = 2, aid
        while cand in taken:
            cand, n = f"{aid}-{n}", n + 1
        try:
            data = story_arcs_mod.new_arc(cand, str(body.get("template", "")), str(body.get("premise", "")),
                                          hero.id if hero else None, hero.name if hero else "the protagonist", name,
                                          [str(c) for c in body.get("cast") or []])
            return store.save_entity(path, "arc", data)
        except (story_arcs_mod.ArcError, ValidationError, ValueError) as err:
            raise bad(err) from None

    @app.post("/v1/worlds/{world_id}/story/arcs/{arc_id}/beat")
    def mark_beat(world_id: str, arc_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        """{"index", "done"}: mark a beat reached (or not, which also undoes the ones after it)."""
        path = world_dir(world_id)
        b = load_world(path)
        a = b.entities.get("arc", {}).get(arc_id)
        if a is None:
            raise HTTPException(404, f"no arc {arc_id!r}")
        try:
            data = story_arcs_mod.mark(a.model_dump(mode="json", exclude_none=True), int(body.get("index", -1)),
                                       bool(body.get("done", True)), wclock.world_now(b.world.clock).isoformat())
            return store.save_entity(path, "arc", data, by="user")
        except (story_arcs_mod.ArcError, ValueError) as err:
            raise HTTPException(400, str(err)) from None

    @app.post("/v1/worlds/{world_id}/own-time")
    def own_time_now(world_id: str, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        """Write whatever journals, chapters and off-screen days are due now."""
        path = world_dir(world_id)
        u = user_profile(body.get("user"))
        client = ModelClient(load_model_profile(settings, body.get("model") or u.model))
        try:
            return own_time.run_due(path, client)
        except own_time.OwnTimeError as err:
            raise HTTPException(502, str(err)) from None
        finally:
            client.close()

    @app.get("/v1/worlds/{world_id}/character/{character_id}/portrait")
    def portrait(world_id: str, character_id: str, mood: str | None = None, outfit: str | None = None):
        """portraits/<mood>/<outfit>.png, falling back to any outfit for the mood, then any picture."""
        check_id(character_id)
        wpath = world_dir(world_id)
        st = wstate.character(wpath, character_id)
        mood = mood or st["mood"]
        outfit = outfit or st["outfit"]
        mb = load_world(wpath)
        pick = wmedia.portrait(mb, character_id, mood, outfit)
        if pick is not None and (pick.mood == mood or not (wpath / "characters" / character_id / "portraits").is_dir()):
            try:
                return FileResponse(wmedia.file_path(wpath, pick), headers={"Cache-Control": "max-age=300"})
            except (wmedia.MediaError, OSError):
                pass
        base = wpath / "characters" / character_id / "portraits"
        if not base.is_dir():
            if pick is not None:
                return FileResponse(wmedia.file_path(wpath, pick), headers={"Cache-Control": "max-age=300"})
            raise HTTPException(404, "no portraits")
        exts = ("png", "webp", "jpg")
        tries = []
        if mood and outfit:
            tries += [base / mood / f"{outfit}.{e}" for e in exts]
        if mood and (base / mood).is_dir():
            tries += sorted(p for p in (base / mood).iterdir() if p.suffix[1:] in exts)
        tries += [base / f"default.{e}" for e in exts]
        tries += sorted(p for p in base.rglob("*") if p.suffix[1:] in exts)
        for p in tries:
            if p.is_file() and base in p.resolve().parents:
                return FileResponse(p, headers={"Cache-Control": "max-age=300"})
        raise HTTPException(404, "no portraits")

    @app.get("/v1/worlds/{world_id}/character/{character_id}/wardrobe")
    def wardrobe(world_id: str, character_id: str) -> dict[str, Any]:
        check_id(character_id)
        base = world_dir(world_id) / "characters" / character_id / "portraits"
        moods: dict[str, list[str]] = {}
        if base.is_dir():
            for d in sorted(p for p in base.iterdir() if p.is_dir()):
                moods[d.name] = sorted(p.stem for p in d.iterdir() if p.suffix in (".png", ".webp", ".jpg"))
        return {"moods": moods, "state": wstate.character(world_dir(world_id), character_id)}

    @app.put("/v1/worlds/{world_id}/character/{character_id}/state")
    def set_state(world_id: str, character_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        path = world_dir(world_id)
        if character_id not in load_world(path).characters:
            raise HTTPException(404, f"no character {character_id!r}")
        mood = body.get("mood")
        if mood is not None and mood not in wstate.MOODS:
            raise HTTPException(400, f"mood must be one of {', '.join(wstate.MOODS)}")
        return wstate.update_character(path, character_id, mood=mood, outfit=body.get("outfit"),
                                       doing=body.get("doing"))

    # -- memory -----------------------------------------------------------------------------------

    def need_character(path: Path, cid: str) -> None:
        check_id(cid)
        if cid not in load_world(path).characters:
            raise HTTPException(404, f"no character {cid!r}")

    @app.get("/v1/worlds/{world_id}/character/{character_id}/memories")
    def memories(world_id: str, character_id: str, retired: bool = False) -> dict[str, Any]:
        path = world_dir(world_id)
        need_character(path, character_id)
        m = mstore.load(path, character_id)
        live = m.live()
        rows = live if not retired else [r for r in m.rows if r["kind"] != "retire"]
        b = load_world(path)
        now = wclock.world_now(b.world.clock) if b.world else None
        led = mdecay.ledger(path, character_id)
        out = []
        for r in sorted(rows, key=lambda r: r.get("at", ""), reverse=True):
            s_ = mdecay.strength(r, now, led.get(r["id"])) if now else 1.0
            gone = m.retired_by.get(r["id"])
            out.append({**r, "retired_by": gone, "strength": round(s_, 2), "faded": s_ < mdecay.FADED,
                        "put_away": bool(gone and m.by_id.get(gone, {}).get("kind") == "retire"
                                         and m.by_id[gone].get("text") != "consolidated")})
        return {"memories": out, "live": len(live), "total": len(m.rows),
                "short": sum(1 for r in live if r.get("tier") == "short"),
                "faded": sum(1 for r in out if r["faded"] and not r["retired_by"])}

    @app.post("/v1/worlds/{world_id}/character/{character_id}/memories-bulk")
    def memories_bulk(world_id: str, character_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        """{"action": "forget" | "restore", "ids": [...]} or {"action": "forget", "faded": true}.
        Forget puts memories away (retired, kept forever); restore brings put-away ones back."""
        path = world_dir(world_id)
        need_character(path, character_id)
        action = body.get("action")
        m = mstore.load(path, character_id)
        ids = [str(i) for i in body.get("ids") or []]
        if action == "forget" and body.get("faded"):
            b = load_world(path)
            now = wclock.world_now(b.world.clock)
            led = mdecay.ledger(path, character_id)
            ids = [r["id"] for r in m.live() if not r.get("summary")
                   and mdecay.strength(r, now, led.get(r["id"])) < mdecay.FADED]
        if action == "forget":
            live = {r["id"] for r in m.live()}
            rows = [{"kind": "retire", "retires": i, "how": "user", "text": str(body.get("reason") or "put away")}
                    for i in ids if i in live]
            return {"done": len(mstore.append(path, character_id, rows)) if rows else 0}
        if action == "restore":
            n = 0
            for i in ids:
                r = m.by_id.get(i)
                gone = m.retired_by.get(i)
                if r is None or r["kind"] == "retire" or gone is None or m.by_id.get(gone, {}).get("kind") != "retire":
                    continue
                copy = {k: v for k, v in r.items() if k not in ("id", "retires")}
                mstore.append(path, character_id, [{**copy, "retires": gone, "how": "user"}])
                n += 1
            return {"done": n}
        raise HTTPException(400, "action must be forget or restore")

    @app.post("/v1/worlds/{world_id}/memory/consolidate")
    def memory_consolidate(world_id: str, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        """Turn short-term memories into long-term ones now ("sleep on it")."""
        from kworld.memory import consolidate as mcons
        path = world_dir(world_id)
        u = user_profile(body.get("user"))
        b = load_world(path)
        client = None
        if body.get("model", True):
            try:
                client = ModelClient(load_model_profile(settings, u.model))
            except ConfigError:
                client = None
        try:
            return {"done": mcons.run_all(path, client, wclock.world_now(b.world.clock))}
        finally:
            if client is not None:
                client.close()

    @app.get("/v1/worlds/{world_id}/character/{character_id}/memories/{memory_id}")
    def memory_history(world_id: str, character_id: str, memory_id: str) -> dict[str, Any]:
        path = world_dir(world_id)
        need_character(path, character_id)
        chain = mstore.load(path, character_id).history(memory_id)
        if not chain:
            raise HTTPException(404, f"no memory {memory_id!r}")
        return {"history": chain}

    @app.post("/v1/worlds/{world_id}/character/{character_id}/memories")
    def add_memory(world_id: str, character_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        path = world_dir(world_id)
        need_character(path, character_id)
        row = {k: body[k] for k in ("text", "kind", "about", "importance", "private") if k in body}
        row.setdefault("kind", "fact")
        row["how"] = "user"
        try:
            return mstore.append(path, character_id, [row])[0]
        except (mstore.MemoryError, ValueError, TypeError) as err:
            raise bad(err) from None

    @app.put("/v1/worlds/{world_id}/character/{character_id}/memories/{memory_id}")
    def revise_memory(world_id: str, character_id: str, memory_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        path = world_dir(world_id)
        need_character(path, character_id)
        extra = {k: body[k] for k in ("importance", "kind", "about", "private") if k in body}
        try:
            return mstore.revise(path, character_id, memory_id, str(body.get("text", "")).strip(), **extra)
        except (mstore.MemoryError, ValueError, TypeError) as err:
            raise bad(err) from None

    @app.delete("/v1/worlds/{world_id}/character/{character_id}/memories/{memory_id}")
    def forget_memory(world_id: str, character_id: str, memory_id: str, reason: str = "") -> dict[str, Any]:
        path = world_dir(world_id)
        need_character(path, character_id)
        try:
            return mstore.forget(path, character_id, memory_id, reason)
        except mstore.MemoryError as err:
            raise HTTPException(404, str(err)) from None

    @app.post("/v1/worlds/{world_id}/gossip")
    def gossip_now(world_id: str, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        """{"teller", "listener", "model"}: one talk between two people now (the cooldown is skipped).
        Without teller and listener: whoever is together and due."""
        path = world_dir(world_id)
        u = user_profile(body.get("user"))
        try:
            client = ModelClient(load_model_profile(settings, body.get("model") or u.model))
        except ConfigError as err:
            raise HTTPException(404, str(err)) from None
        try:
            if body.get("teller") and body.get("listener"):
                rows = mgossip.share(path, client, str(body["teller"]), str(body["listener"]))
                return {"told": rows}
            return {"pairs": mgossip.run_once(path, client, max_pairs=int(body.get("pairs", 1)))}
        except mgossip.GossipError as err:
            raise HTTPException(409, str(err)) from None
        finally:
            client.close()

    @app.get("/v1/worlds/{world_id}/memory/status")
    def memory_status(world_id: str) -> dict[str, Any]:
        path = world_dir(world_id)
        pend = mextract.pending(path)
        done = mextract.progress(path)
        from kworld.memory import notes as mnotes
        return {"worker": mworker.status().get(world_id), "pending_scenes": len(pend),
                "pending_notes": mnotes.pending(path),
                "pending_lines": sum(n - done.get(sc["id"], 0) for sc, n in pend)}

    @app.post("/v1/worlds/{world_id}/memory/extract")
    def memory_extract_now(world_id: str, user: str | None = None) -> dict[str, Any]:
        path = world_dir(world_id)
        u = user_profile(user)
        client = ModelClient(load_model_profile(settings, u.model))
        try:
            ran = mworker.run_once(path, client, max_chunks=1)
        except mextract.ExtractError as err:
            raise HTTPException(502, str(err)) from None
        finally:
            client.close()
        return {"ran": ran, "status": mworker.status().get(world_id)}

    # -- packs, the graph, profiles ----------------------------------------------------------------

    def pack_response(data: bytes, name: str) -> Response:
        return Response(data, media_type="application/zip",
                        headers={"Content-Disposition": f'attachment; filename="{name}.kwpack"'})

    @app.post("/v1/worlds/{world_id}/export")
    def export_pack(world_id: str, body: dict[str, Any] = Body(...)) -> Response:
        """{"refs": [{"kind", "id"}], "memories": bool} -> a .kwpack of those entities."""
        path = world_dir(world_id)
        refs = [(str(r.get("kind")), str(r.get("id"))) for r in body.get("refs") or []]
        try:
            data = packs.export_entities(path, refs, memories=bool(body.get("memories")))
        except packs.PackError as err:
            raise HTTPException(400, str(err)) from None
        name = refs[0][1] if len(refs) == 1 else f"{world_id}-{len(refs)}-things"
        return pack_response(data, name)

    @app.get("/v1/worlds/{world_id}/export-world")
    def export_world_pack(world_id: str) -> Response:
        try:
            return pack_response(packs.export_world(world_dir(world_id)), f"{world_id}-world")
        except packs.PackError as err:
            raise HTTPException(400, str(err)) from None

    @app.post("/v1/worlds/{world_id}/import")
    async def import_pack(world_id: str, request: Request) -> dict[str, Any]:
        """The body is a .kwpack of entities. Returns what was added, renamed and dropped."""
        path = world_dir(world_id)
        try:
            report = packs.import_entities(path, await body_capped(request, packs.MAX_PACK_BYTES))
        except (packs.PackError, ValidationError, store.StoreError, ValueError) as err:
            raise HTTPException(400, str(err)) from None
        windex.rebuild_index(load_world(path))
        return report.as_dict()

    @app.post("/v1/worlds-import")
    async def import_world_pack(request: Request, id: str | None = None) -> dict[str, Any]:
        settings.worlds_dir.mkdir(parents=True, exist_ok=True)
        try:
            return packs.import_world(settings.worlds_dir, await body_capped(request, packs.MAX_PACK_BYTES), id)
        except (packs.PackError, ValidationError, ValueError) as err:
            raise HTTPException(400, str(err)) from None

    @app.post("/v1/worlds-new")
    def make_world(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            p = packs.new_world(settings.worlds_dir, str(body.get("id", "")), str(body.get("name") or body.get("id")))
        except (packs.PackError, ValidationError, ValueError) as err:
            raise HTTPException(400, str(err)) from None
        return {"world": p.name}

    @app.get("/v1/worlds/{world_id}/graph")
    def world_graph(world_id: str, who: str | None = None) -> dict[str, Any]:
        """The world's live facts, or only what `who` knows (each marked common, saw or told)."""
        path = world_dir(world_id)
        b = loaded(world_id)
        facts = knowledge.all_facts(path)
        if who:
            if who not in b.characters:
                raise HTTPException(404, f"no character {who!r}")
            facts = knowledge.known_by(path, who, facts)
        names = {eid: e.name for by_id in b.entities.values() for eid, e in by_id.items()}
        return {"facts": facts, "names": names,
                "kinds": {eid: k for k, by_id in b.entities.items() for eid in by_id}}

    @app.put("/v1/profiles/users/{name}")
    def put_profile(name: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        wid = str(body.get("world", ""))
        b = load_world(world_dir(wid))
        ch = str(body.get("character", ""))
        if ch not in b.characters:
            raise HTTPException(400, f"{wid} has no character {ch!r}")
        model = str(body.get("model") or "local")
        if model not in model_profiles(settings):
            raise HTTPException(400, f"no model profile {model!r}")
        u = UserProfile(name=name, display_name=str(body.get("display_name") or name), world=wid,
                        character=ch, model=model)
        try:
            save_user_profile(settings, u)
        except ConfigError as err:
            raise HTTPException(400, str(err)) from None
        # The character this profile plays is the user's: the model must never voice it.
        c = b.characters[ch]
        if c.controlled_by != name:
            data = c.model_dump(mode="json")
            data["controlled_by"] = name
            data["role"] = "user" if c.role in ("cast", "npc") else c.role
            store.save_entity(b.path, "character", data, by=f"profile:{name}")
        return vars(u)

    # -- movements --------------------------------------------------------------------------------

    @app.get("/v1/worlds/{world_id}/moves")
    def list_moves(world_id: str) -> dict[str, Any]:
        """The movements the app comes with, and this world's own (saved as the `move` kind)."""
        b = loaded(world_id)
        return {"builtin": list(wmoves.BUILTINS.values()),
                "saved": [m.model_dump(mode="json") for m in wmoves.all_moves(b)]}

    # -- entities ---------------------------------------------------------------------------------

    @app.get("/v1/worlds/{world_id}/{kind}")
    def list_entities(world_id: str, kind: str) -> list[dict[str, Any]]:
        need_kind(kind)
        b = loaded(world_id)
        return [e.model_dump(mode="json") for e in b.entities[kind].values()]

    @app.get("/v1/worlds/{world_id}/{kind}/{entity_id}")
    def get_entity(world_id: str, kind: str, entity_id: str) -> dict[str, Any]:
        need_kind(kind)
        b = loaded(world_id)
        e = b.entities[kind].get(entity_id)
        if e is None:
            raise HTTPException(404, f"no {kind} {entity_id!r}")
        out: dict[str, Any] = {kind: e.model_dump(mode="json")}
        if kind == "character":
            out["persona"] = b.personas.get(entity_id, "")
        if kind == "location":
            out["path"] = location_path(b, entity_id)
            out["present"] = [c.id for c in b.characters.values() if c.location == entity_id]
        return out

    @app.put("/v1/worlds/{world_id}/{kind}/{entity_id}")
    def put_entity(world_id: str, kind: str, entity_id: str, data: dict[str, Any] = Body(...)) -> dict[str, Any]:
        need_kind(kind)
        path = world_dir(world_id)
        if data.get("id", entity_id) != entity_id:
            raise HTTPException(400, "the id in the body must match the URL")
        data["id"] = entity_id
        try:
            stored = store.save_entity(path, kind, data)
        except (ValidationError, store.StoreError, ValueError) as err:
            raise bad(err) from None
        b = load_world(path)
        windex.rebuild_index(b)
        return {"saved": stored, "problems": [str(p) for p in b.problems]}

    @app.put("/v1/worlds/{world_id}/character/{entity_id}/persona")
    def put_persona(world_id: str, entity_id: str, body: dict[str, str] = Body(...)) -> dict[str, Any]:
        path = world_dir(world_id)
        try:
            store.save_persona(path, entity_id, body.get("text", ""))
        except store.StoreError as err:
            raise HTTPException(404, str(err)) from None
        return {"saved": True}

    @app.post("/v1/worlds/{world_id}/character/{entity_id}/rename")
    def rename_character(world_id: str, entity_id: str, body: dict[str, str] = Body(...)) -> dict[str, Any]:
        """{"name"}: a new name everywhere it is written; the old one stays as an alias."""
        path = world_dir(world_id)
        try:
            names = wrename.rename_people(path, {entity_id: body.get("name", "")})
        except (wrename.RenameError, ValidationError) as err:
            raise bad(err) from None
        windex.rebuild_index(load_world(path))
        return {"renamed": names}

    @app.delete("/v1/worlds/{world_id}/{kind}/{entity_id}")
    def delete_entity(world_id: str, kind: str, entity_id: str) -> dict[str, Any]:
        need_kind(kind)
        path = world_dir(world_id)
        try:
            store.delete_entity(path, kind, entity_id)
        except store.StoreError as err:
            raise HTTPException(404, str(err)) from None
        b = load_world(path)
        windex.rebuild_index(b)
        return {"deleted": entity_id, "problems": [str(p) for p in b.problems]}

    if settings.memory_worker:
        def worlds_list() -> list[Path]:
            # Before setup, the worlds here are the starters: nobody lives in them, and life going on
            # in one would both spoil it and make this copy look like someone's own.
            if first_run.needed(settings):
                return []
            d = settings.worlds_dir
            return [p for p in sorted(d.iterdir()) if (p / "world.yaml").is_file()] if d.is_dir() else []

        def client_for(path: Path):
            for name in user_profiles(settings):
                try:
                    u = load_user_profile(settings, name)
                    if u.world == path.name:
                        return ModelClient(load_model_profile(settings, u.model))
                except ConfigError:
                    continue
            return None

        @app.on_event("startup")
        def start_worker() -> None:
            app.state.memory_worker = mworker.Worker(worlds_list, client_for)
            app.state.memory_worker.start()

        @app.on_event("shutdown")
        def stop_worker() -> None:
            w = getattr(app.state, "memory_worker", None)
            if w:
                w.stop.set()
            # Short-term memories become long-term ones when the gateway shuts down.
            from kworld.memory import consolidate as mcons
            for path in worlds_list():
                client = None
                try:
                    b = load_world(path)
                    if b.world is None or not any(mcons.short_rows(path, c) for c in b.characters):
                        continue
                    client = client_for(path)
                    if client is not None:
                        client._http.timeout = __import__("httpx").Timeout(45.0)
                    mcons.run_all(path, client, wclock.world_now(b.world.clock))
                except Exception:  # shutting down: never block it
                    pass
                finally:
                    if client is not None:
                        client.close()

    ui = ROOT / "ui" / "dist"
    if ui.is_dir():
        app.mount("/room", StaticFiles(directory=ui, html=True), name="room")

        @app.get("/")
        def home() -> RedirectResponse:
            return RedirectResponse("/room/")

    return app
