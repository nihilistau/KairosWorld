"""Bring the model engine up: `python -m kworld engine-up`, or the gateway itself with
`serve --engine` (kworld.bat), which starts it in the background so the room opens at once.

It pings the default user's model profile; when nothing answers and the profile has a
[launch] section, it starts the engine that section names and waits for it. There are two
kinds of [launch]. First-time setup writes a command, and an engine started that way is ours:
its process id is kept in var/engine.json, and Shut down can stop it.

    [launch]
    command = ["{root}/data/engines/.../llama-server.exe", "-m", "..."]   # {root} = this folder
    wait_s = 600
    [launch.env]                        # added to the environment

The other kind names a repo that owns its engine. Kairos-World never owns that one: it is an
sp-daemon, started with her profile and environment (her serve.py's load_profile, build_env
and engine.launch), but without serve.py's kill-and-restart logic, so an engine that is
already up is left alone. Her own stack, started later, takes it over as it always does.

    [launch]
    dir = "C:/Kairos"                   # the repo that owns the engine
    profile = "agent-26b"               # its profile name
    python = ""                         # empty = this Python
    wait_s = 420                        # a cold model load takes a few minutes
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import threading
import time
import tomllib
from dataclasses import replace
from pathlib import Path
from typing import Any, Optional

from kworld.config import ROOT, ConfigError, ModelProfile, Settings, load_model_profile, load_user_profile
from kworld.llm import ModelClient, ModelError
from kworld.world.files import write_text_atomic

PROFILE_ENGINE = "my-engine"            # the model profile first-time setup writes

#: Run inside the engine's own repo (cwd), so its modules and var/ folder resolve there.
_HELPER = r"""
import os, sys
sys.path.insert(0, os.getcwd())
import serve
from engine.launch import launch_daemon, wait_http
c = serve.load_profile(sys.argv[1])
os.makedirs("var", exist_ok=True)
env = serve.build_env(c)
port = int(c["serve"]["port"])
ok = launch_daemon(c, env) or wait_http("http://127.0.0.1:%d/v1/metrics" % port, int(sys.argv[2]))
sys.exit(0 if ok else 1)
"""


def _answering(client: ModelClient) -> bool:
    try:
        client.ping()
        return True
    except ModelError:
        return False


_STARTING = threading.Lock()        # one start at a time: two copies of a model would not fit


def _launch_of(settings: Settings, name: str) -> dict[str, Any]:
    with (settings.profiles_dir / "models" / f"{name}.toml").open("rb") as fh:
        return tomllib.load(fh).get("launch", {})


def ensure_engine(settings: Settings, user: str = "") -> int:
    """0 when the engine answers (already, or after starting it); 1 when it does not."""
    try:
        name = load_user_profile(settings, user or settings.default_user).model
    except ConfigError as err:
        print(f"[engine] {err}", file=sys.stderr)
        return 1
    return ensure_profile(settings, name)


def ensure_profile(settings: Settings, name: str, cancel: Optional[threading.Event] = None) -> int:
    """The same for one model profile by name."""
    if name == PROFILE_ENGINE and not (settings.profiles_dir / "models" / f"{name}.toml").is_file():
        # Setup writes the person's profiles under data/ before the gateway has moved there.
        settings = replace(settings, profiles_dir=settings.data_dir / "profiles")
    try:
        prof = load_model_profile(settings, name)
        launch = _launch_of(settings, name)
    except ConfigError as err:
        print(f"[engine] {err}", file=sys.stderr)
        return 1
    client = ModelClient(prof)
    try:
        with _STARTING:
            if _answering(client):
                print(f"[engine] {prof.name} already answering at {prof.base_url}")
                return 0
            if launch.get("command"):
                return _start_command(settings, prof, launch, client, cancel)
            if launch.get("dir") and launch.get("profile"):
                return _start_repo(prof, launch, client)
            print(f"[engine] {prof.name} at {prof.base_url} is not answering, and {prof.name}.toml has no "
                  f"[launch] section to start it. Start the model server, then chat.", file=sys.stderr)
            return 1
    finally:
        client.close()


def _start_repo(prof: ModelProfile, launch: dict[str, Any], client: ModelClient) -> int:
    where = Path(str(launch["dir"]))
    wait_s = int(launch.get("wait_s", 420))
    python = str(launch.get("python") or sys.executable)
    print(f"[engine] starting {prof.name} ({where} profile {launch['profile']}); "
          f"a cold model load takes a few minutes...")
    try:
        rc = subprocess.run([python, "-c", _HELPER, str(launch["profile"]), str(wait_s)],
                            cwd=where, timeout=wait_s + 150).returncode
    except (OSError, subprocess.TimeoutExpired) as err:
        print(f"[engine] could not start it: {err}", file=sys.stderr)
        rc = 1
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if _answering(client):
            print(f"[engine] {prof.name} up at {prof.base_url}")
            return 0
        time.sleep(1)
    print(f"[engine] {prof.name} did not come up (exit {rc}); see {where / 'var' / 'daemon.boot.log'}",
          file=sys.stderr)
    return 1


# -- an engine of our own ----------------------------------------------------------------------------


def _pid_file(settings: Settings) -> Path:
    return settings.var_dir / "engine.json"


def _log_file(settings: Settings) -> Path:
    return settings.var_dir / "engine.log"


def log_tail(settings: Settings, lines: int = 4) -> str:
    """The last lines the engine wrote, for the person to see when it won't start."""
    try:
        text = _log_file(settings).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return "\n".join([x for x in text.splitlines() if x.strip()][-lines:])[-600:]


def _start_command(settings: Settings, prof: ModelProfile, launch: dict[str, Any], client: ModelClient,
                   cancel: Optional[threading.Event]) -> int:
    def fill(v: Any) -> str:
        return str(v).replace("{root}", str(ROOT))
    command = [fill(a) for a in launch["command"]]
    exe = Path(command[0])
    if not exe.is_file():
        print(f"[engine] {exe} is missing. Open Setup to download it again.", file=sys.stderr)
        return 1
    if own_pid(settings) is None:       # else it is ours and still loading: wait for it
        env = {**os.environ, **{k: fill(v) for k, v in (launch.get("env") or {}).items()}}
        log = _log_file(settings)
        log.parent.mkdir(parents=True, exist_ok=True)
        print(f"[engine] starting {prof.name}; the first load can take a few minutes...")
        try:
            with log.open("wb") as fh:
                proc = subprocess.Popen(command, cwd=exe.parent, env=env, stdout=fh, stderr=subprocess.STDOUT,
                                        stdin=subprocess.DEVNULL, start_new_session=os.name != "nt",
                                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as err:
            print(f"[engine] could not start it: {err}", file=sys.stderr)
            return 1
        _PROCS[proc.pid] = proc
        write_text_atomic(_pid_file(settings), json.dumps({"pid": proc.pid, "exe": exe.name, "profile": prof.name}))
    deadline = time.monotonic() + int(launch.get("wait_s", 600))
    while time.monotonic() < deadline and not (cancel is not None and cancel.is_set()):
        if own_pid(settings) is None:
            print(f"[engine] {prof.name} stopped while starting; see {_log_file(settings)}", file=sys.stderr)
            return 1
        if _answering(client):
            print(f"[engine] {prof.name} up at {prof.base_url}")
            return 0
        time.sleep(0.5)
    print(f"[engine] {prof.name} did not come up; see {_log_file(settings)}", file=sys.stderr)
    return 1


_PROCS: dict[int, subprocess.Popen] = {}


def own_pid(settings: Settings) -> Optional[int]:
    """The process id of the engine we started, if that very program is still running."""
    try:
        row = json.loads(_pid_file(settings).read_text(encoding="utf-8"))
        pid, exe = int(row["pid"]), str(row["exe"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if pid in _PROCS:
        return pid if _PROCS[pid].poll() is None else None
    # Started by an earlier run. Process ids are reused, so the program's name must match too.
    try:
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                                 timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
            return pid if f'"{exe.lower()}"' in out.lower() else None
        out = subprocess.run(["ps", "-p", str(pid), "-o", "comm="], capture_output=True, text=True, timeout=10).stdout
        return pid if out.strip() and Path(out.strip()).name.startswith(exe[:15]) else None
    except (OSError, subprocess.SubprocessError):
        return None


def stop_own(settings: Settings) -> bool:
    """Stop the engine we started, by its process id, and nothing else. True if it was running."""
    pid = own_pid(settings)
    if pid is None:
        return False
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, timeout=20,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    else:
        os.kill(pid, signal.SIGTERM)
    if pid in _PROCS:
        try:
            _PROCS.pop(pid).wait(timeout=15)
        except subprocess.TimeoutExpired:
            return False
    _pid_file(settings).unlink(missing_ok=True)
    return True
