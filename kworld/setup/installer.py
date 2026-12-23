"""The engine and the model: work out the files, fetch them, unpack them, write the profile.

    plan(model, engine, dest)   every file with its size and published hash, read live from
                                Hugging Face and GitHub, against the free space there
    start(agreed=...)           fetch, check, unpack, convert if the engine needs it, write
                                profiles/models/my-engine.toml, then start the engine
    pause() / status()          stop for now (it resumes where it was) / how far it has got

The person agrees once, before anything is fetched: to the model's licence, and to running
this release of the engine from this publisher. That release's files are pinned by the hash
its publisher lists, so what runs is exactly what was agreed to. The browser can only start
the plan it was shown; it never sends an address or a file name to fetch.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import secrets
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Optional

from kworld import engine_launch
from kworld.config import ROOT, Settings, write_toml
from kworld.setup import SetupError, download, extract, github, hf, machine
from kworld.setup.net import CatalogueError, Net
from kworld.world.files import write_text_atomic

KITS = Path(__file__).with_name("kits.json")
PROFILE = engine_launch.PROFILE_ENGINE
SERVER_PROFILE = "my-server"


def kits() -> dict[str, Any]:
    return json.loads(KITS.read_text(encoding="utf-8"))


def _by_id(items: list[dict[str, Any]], iid: str, what: str) -> dict[str, Any]:
    for it in items:
        if it["id"] == iid:
            return it
    raise SetupError(f"There is no {what} called {iid!r}.")


def _first(files: list[dict[str, Any]], patterns: list[str], skip: tuple[str, ...] = ()) -> Optional[dict[str, Any]]:
    for pat in patterns:
        for f in files:
            name = f["path"].rsplit("/", 1)[-1]
            if fnmatch.fnmatchcase(name, pat) and not any(fnmatch.fnmatchcase(name.lower(), s) for s in skip):
                return f
    return None


def _unpacked(archive: Path) -> Path:
    name = archive.name
    for end in (".tar.gz", ".zip"):
        if name.endswith(end):
            return archive.with_name(name[: -len(end)])
    return archive.parent


def _find(folder: Path, name: str) -> Optional[Path]:
    return next((p for p in sorted(folder.rglob(name)) if p.is_file()), None) if folder.is_dir() else None


class Installer:
    """One per gateway. The job's state is a file, so a restart can pick it up again."""

    def __init__(self, settings: Settings, net: Net | None = None, fetch: Callable[..., Any] = download.download):
        self.settings = settings
        self.net = net
        self.fetch = fetch
        self.state_path = settings.var_dir / "setup.json"
        self._lock = threading.RLock()
        self._thread: Optional[threading.Thread] = None
        self._cancel = threading.Event()
        self._plan: Optional[dict[str, Any]] = None
        self._st: dict[str, Any] = self._read()
        self._saved = 0.0

    # -- state ------------------------------------------------------------------------------------

    def _read(self) -> dict[str, Any]:
        try:
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _save(self, **patch: Any) -> None:
        with self._lock:
            self._st.update(patch)
            write_text_atomic(self.state_path, json.dumps(self._st, indent=1))
            self._saved = time.monotonic()

    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def status(self) -> dict[str, Any]:
        """{stage: idle|downloading|unpacking|converting|starting|paused|failed|ready, ...}"""
        with self._lock:
            st = dict(self._st)
        plan = st.get("plan") or {}
        stage = st.get("stage", "idle")
        if stage in ("downloading", "unpacking", "converting", "starting") and not self.running():
            stage = "paused"                             # the gateway was closed part way
        return {"stage": stage, "current": st.get("current", ""), "done_bytes": st.get("done_bytes", 0),
                "total_bytes": plan.get("bytes", 0), "error": st.get("error", ""), "profile": st.get("profile", ""),
                "model": plan.get("model_title", ""), "engine": plan.get("engine_title", "")}

    # -- the plan ---------------------------------------------------------------------------------

    def plan(self, model_id: str, engine_id: str, dest: str = "", have: str = "") -> dict[str, Any]:
        """`have` is a folder where models may already be: a file there with the same name and
        size is checked against its hash and used instead of downloaded again."""
        k = kits()
        m = _by_id(k["models"], model_id, "model")
        e = _by_id(k["engines"], engine_id, "engine")
        hw = machine.hardware()
        if e["os"] != hw["os"]:
            raise SetupError(f"{e['title']} doesn't run on this kind of computer.")
        if e.get("native") and not m.get("native"):
            raise SetupError(f"The Kairos engine only runs the 26B. Pick that, or use llama.cpp for {m['title']}.")
        root = Path(dest) if dest.strip() else self.settings.data_dir
        if not root.is_absolute():
            raise SetupError("Give the folder's full path, such as D:\\Models.")
        try:
            files = hf.files(m["repo"], net=self.net)
            listing = github.releases(e["github"], net=self.net)
        except CatalogueError as err:
            raise SetupError(f"Couldn't look up the download: {err}. Check your internet connection and try again.") from None
        items: list[dict[str, Any]] = []
        for role in ("model", "draft"):
            if role == "draft" and (not m.get("draft") or e.get("native")):
                continue
            f = _first(files, m[role], ("*mmproj*",) + (("mtp*",) if role == "model" else ()))
            if f is None or not f.get("sha256"):
                raise SetupError(f"{m['title']} isn't laid out as expected at {m['repo']}, so setup can't check it. Pick another model.")
            name = f["path"].rsplit("/", 1)[-1]
            items.append({"role": role, "name": name, "size": f["size"], "sha256": f["sha256"],
                          "url": f"https://huggingface.co/{m['repo']}/resolve/main/{f['path']}",
                          "to": str(root / "models" / m["repo"].split("/")[1] / name)})
        assets = e["assets_cuda13"] if e.get("assets_cuda13") and machine.wants_cuda13(hw) else e["assets"]
        tag = ""
        for alternatives in assets:
            a = None
            for pat in alternatives:
                try:
                    a = github.latest_asset(e["github"], fnmatch.translate(pat), listing=listing)
                    break
                except CatalogueError:
                    continue
            if a is None:
                raise SetupError(f"{e['title']} has no download for this computer right now. Pick another engine.")
            tag = tag or a["tag"]
            items.append({"role": "engine", "name": a["name"], "size": a["size"], "sha256": a["sha256"], "url": a["url"],
                          "to": str(root / "engines" / e["id"] / a["tag"] / a["name"])})
        for it in items:
            to = Path(it["to"])
            if to.is_file() and to.stat().st_size == it["size"]:
                it["here"] = True
            elif it["role"] != "engine" and have.strip():
                found = self._already(Path(have), it["name"], it["size"])
                if found:
                    it["reuse"] = str(found)
        need = sum(i["size"] for i in items if not i.get("here") and not i.get("reuse"))
        # The engine is unpacked beside its archive; the Kairos engine also writes a converted model.
        room = need + 2 * sum(i["size"] for i in items if i["role"] == "engine")
        if e.get("native"):
            room += items[0]["size"]
        free = machine.free_gb(root) * 2 ** 30
        lic = k["licences"][m["licence"]]
        self._plan = {
            "model": m["id"], "model_title": m["title"], "engine": e["id"], "engine_title": e["title"],
            "publisher": e["github"], "release": tag, "dest": str(root), "items": items, "ctx": m.get("ctx", 16384),
            "bytes": sum(i["size"] for i in items), "need_bytes": need, "room_bytes": room, "free_bytes": int(free),
            "fits": free > room + 2 ** 30, "licence": lic, "uncensored": bool(m.get("uncensored")),
            "warning": k["uncensored_warning"] if m.get("uncensored") else ""}
        return self._plan

    @staticmethod
    def _already(folder: Path, name: str, size: int) -> Optional[Path]:
        if not folder.is_dir():
            return None
        for dirpath, dirs, names in os.walk(folder):
            if len(Path(dirpath).relative_to(folder).parts) >= 4:
                dirs[:] = []
            p = Path(dirpath) / name
            if name in names and p.stat().st_size == size:
                return p
        return None

    # -- the job ----------------------------------------------------------------------------------

    def start(self, agreed: bool = False, start_engine: bool = True) -> dict[str, Any]:
        """Begin the plan that was shown, or carry on with a paused one."""
        with self._lock:
            if self.running():
                raise SetupError("It is already under way.")
            carry_on = self._st.get("plan") if self._st.get("agreed") and self._st.get("stage") != "ready" else None
            plan = self._plan or carry_on
            if plan is None:
                raise SetupError("Pick a model and an engine first.")
            if not agreed and plan is not carry_on:
                raise SetupError("Agree to the licence and the engine first.")
            if not plan["fits"]:
                raise SetupError("There isn't enough room in that folder. Choose one on a bigger drive.")
            self._cancel = threading.Event()
            self._st = {"plan": plan, "agreed": True}
            self._save(stage="downloading", current="", done_bytes=0, error="", profile="")
            self._plan = None
            self._thread = threading.Thread(target=self._run, args=(plan, self._cancel, start_engine),
                                            name="kworld-setup", daemon=True)
            self._thread.start()
        return self.status()

    def pause(self) -> dict[str, Any]:
        self._cancel.set()
        t = self._thread
        if t is not None:
            t.join(timeout=5)
        return self.status()

    def wait(self, timeout: float = 60) -> None:
        if self._thread is not None:
            self._thread.join(timeout)

    def _run(self, plan: dict[str, Any], cancel: threading.Event, start_engine: bool) -> None:
        try:
            before = 0
            for it in plan["items"]:
                self._save(stage="downloading", current=it["name"], done_bytes=before)
                self._get(it, before, cancel)
                before += it["size"]
            self._save(stage="unpacking", current=plan["engine_title"], done_bytes=before)
            exe = self._unpack(plan, cancel)
            if _by_id(kits()["engines"], plan["engine"], "engine").get("native"):
                self._save(stage="converting", current=plan["model_title"])
                self._convert(plan, exe, cancel)
            self.write_profile(plan, exe)
            self._save(stage="starting", current=plan["engine_title"], profile=PROFILE)
            if start_engine and engine_launch.ensure_profile(self.settings, PROFILE, cancel=cancel) != 0 and not cancel.is_set():
                raise SetupError("Everything is downloaded, but the engine didn't start. " + engine_launch.log_tail(self.settings))
            self._save(stage="paused" if cancel.is_set() else "ready", current="")
        except (download.DownloadCancelled, extract.ExtractCancelled):
            self._save(stage="paused", current="")
        except (SetupError, CatalogueError, extract.ExtractError, OSError) as err:
            self._save(stage="paused" if cancel.is_set() else "failed", current="", error="" if cancel.is_set() else str(err))
        except Exception as err:  # a bug must show in the window, not vanish with the thread
            self._save(stage="failed", current="", error=f"{type(err).__name__}: {err}")

    def _get(self, it: dict[str, Any], before: int, cancel: threading.Event) -> None:
        to = Path(it["to"])
        if to.is_file() and to.stat().st_size == it["size"]:
            return
        to.parent.mkdir(parents=True, exist_ok=True)
        if it.get("reuse") and Path(it["reuse"]).is_file():
            self._save(current=f"{it['name']} (checking the copy you have)")
            if self._sha(Path(it["reuse"]), cancel) == it["sha256"]:
                try:
                    os.link(it["reuse"], to)             # same drive: no second copy
                except OSError:
                    shutil.copy2(it["reuse"], to)
                return
            self._save(current=it["name"])               # not the same file after all: fetch it

        def progress(done: int, total: Any = None) -> None:
            if time.monotonic() - self._saved > 1.0:
                self._save(done_bytes=before + done)
        self.fetch(it["url"], to, size=it["size"], sha256=it["sha256"], progress=progress, cancel=cancel)

    @staticmethod
    def _sha(path: Path, cancel: threading.Event) -> str:
        import hashlib
        h = hashlib.sha256()
        with path.open("rb") as fh:
            while chunk := fh.read(1 << 20):
                if cancel.is_set():
                    raise download.DownloadCancelled("paused")
                h.update(chunk)
        return h.hexdigest()

    def _unpack(self, plan: dict[str, Any], cancel: threading.Event) -> Path:
        """Each archive into its own folder, then the runtime libraries beside the engine,
        which only looks for them there. Returns the engine's program."""
        e = _by_id(kits()["engines"], plan["engine"], "engine")
        folders = []
        for it in plan["items"]:
            if it["role"] != "engine":
                continue
            archive, into = Path(it["to"]), _unpacked(Path(it["to"]))
            done = into.with_name(into.name + ".unpacked")
            if not done.is_file():
                # Unpack aside and rename, so an interrupted unpack never looks finished.
                part = into.with_name(into.name + ".part")
                shutil.rmtree(part, ignore_errors=True)
                shutil.rmtree(into, ignore_errors=True)
                (extract.extract_zip if archive.name.endswith(".zip") else extract.extract_tar)(archive, part, cancel=cancel)
                part.rename(into)
                done.write_text(it["sha256"], encoding="utf-8")
            folders.append(into)
        exe = next((p for p in (_find(f, e["exe"]) for f in folders) if p), None)
        if exe is None:
            raise SetupError(f"The download has no {e['exe']} in it. Pick another engine.")
        for folder in folders:
            if folder in exe.parents:
                continue
            for lib in folder.rglob("*.dll"):
                if not (exe.parent / lib.name).exists():
                    shutil.copy2(lib, exe.parent / lib.name)
        if os.name != "nt":
            exe.chmod(exe.stat().st_mode | 0o755)
        return exe

    @staticmethod
    def _converted(plan: dict[str, Any]) -> tuple[Path, Path, Path]:
        gguf = Path(next(i["to"] for i in plan["items"] if i["role"] == "model"))
        return gguf, gguf.with_suffix(".sp-model"), gguf.with_suffix(".sp-tokenizer")

    def _convert(self, plan: dict[str, Any], exe: Path, cancel: threading.Event) -> None:
        """The Kairos engine reads its own model format; its release ships the converter."""
        gguf, model, tok = self._converted(plan)
        if model.is_file() and tok.is_file():
            return
        tool = exe.parent / _by_id(kits()["engines"], plan["engine"], "engine")["transcoder"]
        if not tool.is_file():
            raise SetupError("This release of the Kairos engine has no model converter. Pick llama.cpp instead.")
        mp, tp = Path(f"{model}.part"), Path(f"{tok}.part")
        log = self.settings.var_dir / "convert.log"
        with log.open("wb") as fh:
            p = subprocess.Popen([str(tool), str(gguf), str(mp), str(tp), "--q4b", "--stream", "--verify"],
                                 stdout=fh, stderr=subprocess.STDOUT, cwd=tool.parent,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            while p.poll() is None:
                if cancel.wait(0.5):
                    p.kill()
                    p.wait()
                    raise download.DownloadCancelled("paused")
        if p.returncode != 0 or not mp.is_file() or not tp.is_file():
            raise SetupError("Converting the model failed: " + log.read_text(encoding="utf-8", errors="replace")[-300:].strip())
        os.replace(tp, tok)
        os.replace(mp, model)

    # -- the profile ------------------------------------------------------------------------------

    def write_profile(self, plan: dict[str, Any], exe: Path) -> Path:
        """profiles/models/my-engine.toml: where the engine answers and how to start it."""
        k = kits()
        e = _by_id(k["engines"], plan["engine"], "engine")
        env: dict[str, str] = {}
        if e.get("native"):
            port = k["ports"]["native"]
            _g, model, tok = self._converted(plan)
            command = [str(exe), "start", "--model", str(model), "--tokenizer", str(tok), "--port", str(port)]
            env = {**e["env"], "SP_MODEL_PATH": str(model), "SP_DAEMON_LOG": str(self.settings.var_dir / "engine-runtime.log"),
                   "SP_RECALL_REGISTRY": str(self.settings.var_dir / "engine-registry.jsonl")}
            gpu = machine.best_gpu(machine.hardware())
            if gpu and gpu["vram_gb"] < 11.5:
                env["SP_G4_MOE_CACHE_GB"] = str(float(max(1, int(gpu["vram_gb"]) - 6)))
            dialect = "sp"
        else:
            port = k["ports"]["llamacpp"]
            get = {i["role"]: i["to"] for i in plan["items"]}
            # No layer count: llama.cpp then fits the model to the card by itself, and a count
            # given by hand switches that off (found by Kairos's own setup).
            command = [str(exe), "-m", get["model"], "-c", str(plan["ctx"]), "--host", "127.0.0.1", "--port", str(port), "--jinja"]
            if get.get("draft"):
                command += ["-md", get["draft"], "--spec-type", "draft-mtp"]
            # llama.cpp answers any web page open on this computer unless it has a key, and what it
            # can tell them includes the prompt it is working on: someone's private chat.
            key = self.settings.data_dir / "secrets" / f"{PROFILE}.token"
            if not key.is_file():
                self._write_key(key, secrets.token_urlsafe(32))
            command += ["--api-key-file", str(key)]
            dialect = "llamacpp"
        data = {"engine": {"base_url": f"http://127.0.0.1:{port}", "model": "", "dialect": dialect, "timeout_s": 300},
                "generation": {"temperature": 0.8, "max_tokens": 600, "context_tokens": plan["ctx"]},
                "launch": {"command": [self._portable(a) for a in command], "wait_s": 600}}
        if dialect == "llamacpp":
            data["engine"]["api_key_file"] = self._key_path(key)
        if env:
            data["launch"]["env"] = {a: self._portable(v) for a, v in env.items()}
        path = self.settings.data_dir / "profiles" / "models" / f"{PROFILE}.toml"
        write_toml(path, data, f"Written by setup: {plan['model_title']} on {plan['engine_title']}, release {plan['release']}.")
        return path

    @staticmethod
    def _portable(value: str) -> str:
        """Paths inside this folder are written as {root}/..., so the folder can be moved."""
        root = str(ROOT)
        return "{root}" + value[len(root):].replace("\\", "/") if value.startswith(root + os.sep) else value

    def use_server(self, base_url: str, model: str = "", key: str = "", dialect: str = "generic") -> dict[str, Any]:
        """A model server the person runs themselves, or one on the internet."""
        from kworld.config import ModelProfile
        from kworld.llm import ModelClient, ModelError
        url = base_url.strip().rstrip("/")
        url = re.sub(r"/v1$", "", url)
        if not re.match(r"^https?://[^\s/?#@]+(/[^\s?#]*)?$", url):
            raise SetupError("That address doesn't look right. It should be like http://127.0.0.1:1234.")
        if dialect not in ("generic", "llamacpp", "sp"):
            raise SetupError("Unknown kind of server.")
        key_file = self.settings.data_dir / "secrets" / f"{SERVER_PROFILE}.token"
        if key.strip():
            self._write_key(key_file, key.strip())
        else:
            key_file.unlink(missing_ok=True)       # never send one server's key to another
        prof = ModelProfile(name=SERVER_PROFILE, base_url=url, model=model.strip(), dialect=dialect, api_key_file=str(key_file))
        client = ModelClient(prof)
        try:
            found = client.ping()["models"]
        except (ModelError, ValueError) as err:
            raise SetupError(f"No answer from {url}. Is it running, and is a model loaded? ({err})") from None
        finally:
            client.close()
        chat = [m for m in found if "embed" not in m.lower()]
        if not prof.model and dialect == "generic" and chat:
            prof.model = chat[0]
        data = {"engine": {"base_url": url, "model": prof.model, "dialect": dialect,
                           "api_key_file": self._key_path(key_file), "timeout_s": 300},
                "generation": {"temperature": 0.8, "max_tokens": 600, "context_tokens": 16384}}
        write_toml(self.settings.data_dir / "profiles" / "models" / f"{SERVER_PROFILE}.toml", data,
                   "Written by setup: a model server you run or rent.")
        return {"profile": SERVER_PROFILE, "models": found, "model": prof.model}

    @staticmethod
    def _write_key(path: Path, key: str) -> None:
        write_text_atomic(path, key)
        if os.name != "nt":
            path.chmod(0o600)

    @staticmethod
    def _key_path(p: Path) -> str:
        try:
            return p.relative_to(ROOT).as_posix()    # config.py reads it from the app's folder
        except ValueError:
            return str(p)
