"""The gateway's setup routes.

    GET  /v1/setup                 is it needed, this computer, what's missing, what's on offer
    GET  /v1/setup/status          how far the engine and model have got (cheap: it is polled)
    GET  /v1/setup/portrait/...    a starter character's picture
    POST /v1/setup/plan            {model, engine, dest?, have?}: the files, sizes and room
    POST /v1/setup/start           {agreed}: fetch it all (again to resume)
    POST /v1/setup/pause
    POST /v1/setup/server          {base_url, model?, key?, dialect?}: use a server you run
    POST /v1/setup/create          make the person's world and profile (see first_run.create)
    POST /v1/setup/model           {user, model}: play on another model
    POST /v1/engine                {"do": "start"|"stop", user?}
    GET  /v1/engine
    GET/POST /v1/tutorials/{user}
"""

from __future__ import annotations

import threading
from typing import Any

from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import FileResponse

from kworld import __version__, engine_launch
from kworld.config import ConfigError, Settings, load_model_profile, load_user_profile
from kworld.setup import SetupError, first_run, installer, machine, tutorials


def add(app: FastAPI, settings: Settings) -> None:
    ins = installer.Installer(settings)
    app.state.installer = ins
    engine: dict[str, Any] = {"starting": False, "error": ""}

    def refuse(err: Exception) -> HTTPException:
        return HTTPException(400, str(err))

    @app.get("/v1/setup")
    def setup_info(refresh: bool = False) -> dict[str, Any]:
        k = installer.kits()
        hw = machine.hardware(refresh)
        servers = machine.find_servers(k["servers"])
        return {
            "needed": first_run.needed(settings), "done": first_run.done(settings), "version": __version__,
            "hardware": hw, "suggest": machine.suggest(hw), "servers": servers,
            "checks": machine.checks(hw, settings.data_dir, servers, __version__),
            "engines": [{x: e.get(x) for x in ("id", "title", "about", "native")} for e in k["engines"] if e["os"] == hw["os"]],
            "models": [{x: m.get(x) for x in ("id", "title", "about", "approx_gb", "min_vram_gb", "min_ram_gb", "uncensored", "native")}
                       for m in k["models"]],
            "links": k["links"], "warning": k["uncensored_warning"], "dest": str(settings.data_dir),
            "starters": first_run.starters(settings), "traits": first_run.TRAITS, "relations": list(first_run.RELATIONS),
            "job": ins.status()}

    @app.get("/v1/setup/needed")
    def setup_needed() -> dict[str, Any]:
        return {"needed": first_run.needed(settings)}

    @app.get("/v1/setup/status")
    def setup_status() -> dict[str, Any]:
        return ins.status()

    @app.get("/v1/setup/portrait/{starter}/{character}")
    def setup_portrait(starter: str, character: str) -> FileResponse:
        p = first_run.portrait(settings, starter, character)
        if p is None:
            raise HTTPException(404, "no picture")
        return FileResponse(p)

    @app.post("/v1/setup/plan")
    def setup_plan(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            return ins.plan(str(body.get("model") or ""), str(body.get("engine") or ""),
                            str(body.get("dest") or ""), str(body.get("have") or ""))
        except SetupError as err:
            raise refuse(err) from None

    @app.post("/v1/setup/start")
    def setup_start(body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        try:
            return ins.start(agreed=body.get("agreed") is True)
        except SetupError as err:
            raise refuse(err) from None

    @app.post("/v1/setup/pause")
    def setup_pause() -> dict[str, Any]:
        return ins.pause()

    @app.post("/v1/setup/server")
    def setup_server(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            return ins.use_server(str(body.get("base_url") or ""), str(body.get("model") or ""),
                                  str(body.get("key") or ""), str(body.get("dialect") or "generic"))
        except SetupError as err:
            raise refuse(err) from None

    creating = threading.Lock()

    @app.post("/v1/setup/create")
    def setup_create(body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        """Once on a fresh copy. {"another": true} makes one more world from a starter later."""
        with creating:
            if not first_run.needed(settings) and not (body.get("another") is True and first_run.done(settings)):
                raise HTTPException(409, "This copy is already set up.")
            # An engine on its way is the one they mean, whichever window they started it from.
            if not body.get("model") and ins.status()["stage"] != "idle":
                body = {**body, "model": installer.PROFILE}
            try:
                out = first_run.create(settings, body)
                tutorials.begin(settings, out["user"], offer=not body.get("another"))
                return out
            except SetupError as err:
                raise refuse(err) from None

    @app.post("/v1/setup/model")
    def setup_model(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        if not first_run.done(settings):
            raise HTTPException(409, "Finish setting up first.")
        try:
            first_run.set_model(settings, str(body.get("user") or ""), str(body.get("model") or ""))
        except (SetupError, ConfigError) as err:
            raise refuse(err) from None
        return {"ok": True}

    # -- the engine --------------------------------------------------------------------------------

    def model_of(user: str) -> str:
        try:
            return load_user_profile(settings, user or settings.default_user).model
        except ConfigError as err:
            raise HTTPException(404, str(err)) from None

    def run_engine(name: str) -> None:
        try:
            ok = engine_launch.ensure_profile(settings, name) == 0
            engine["error"] = "" if ok else (engine_launch.log_tail(settings) or "It didn't start.")
        finally:
            engine["starting"] = False

    def start_engine(user: str = "") -> None:
        """In the background: a first load takes minutes, and the room should open meanwhile."""
        if not engine["starting"]:
            name = model_of(user)
            engine.update(starting=True, error="")
            threading.Thread(target=run_engine, args=(name,), name="kworld-engine", daemon=True).start()

    app.state.start_engine = start_engine

    @app.get("/v1/engine")
    def engine_state(user: str = "") -> dict[str, Any]:
        name = model_of(user)
        try:
            load_model_profile(settings, name)
            launch = engine_launch._launch_of(settings, name)
        except ConfigError:
            launch = {}
        return {"model": name, "can_start": bool(launch.get("command") or launch.get("dir")),
                "ours": engine_launch.own_pid(settings) is not None, **engine}

    @app.post("/v1/engine")
    def engine_do(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        if body.get("do") == "start":
            start_engine(str(body.get("user") or ""))
        elif body.get("do") == "stop":
            engine_launch.stop_own(settings)
        else:
            raise HTTPException(400, "do is start or stop")
        return engine_state(str(body.get("user") or ""))

    # -- lessons -----------------------------------------------------------------------------------

    @app.get("/v1/tutorials/{user}")
    def tutorial_view(user: str) -> dict[str, Any]:
        try:
            return tutorials.view(settings, user)
        except SetupError as err:
            raise refuse(err) from None

    @app.post("/v1/tutorials/{user}")
    def tutorial_op(user: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            load_user_profile(settings, user)
            return tutorials.op(settings, user, body)
        except (SetupError, ConfigError) as err:
            raise refuse(err) from None
