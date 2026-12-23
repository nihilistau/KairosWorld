"""What this computer has: graphics card, memory, disk, the parts setup needs, and any model
server that already answers. Only looks; changes nothing."""

from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Optional

import httpx

#: A graphics card with less than this is treated as none: the model would not fit on it.
USEFUL_VRAM_GB = 3.5
_LOCK = threading.Lock()
_CACHE: dict[str, Any] = {}


def os_name() -> str:
    return {"Windows": "windows", "Darwin": "mac"}.get(platform.system(), "linux")


def _nvidia() -> list[dict[str, Any]]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    try:
        out = subprocess.run([exe, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    gpus = []
    for line in out.strip().splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) == 3 and parts[1].isdigit():
            gpus.append({"name": parts[0], "vram_gb": round(int(parts[1]) / 1024, 1),
                         "vendor": "nvidia", "driver": parts[2]})
    return gpus


def _registry_gpus() -> list[dict[str, Any]]:
    """Every display adapter Windows knows, with its real memory (WMI stops counting at 4 GB)."""
    try:
        import winreg
    except ImportError:
        return []
    out: list[dict[str, Any]] = []
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    for i in range(16):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{base}\{i:04d}") as k:
                name = str(winreg.QueryValueEx(k, "DriverDesc")[0])
                try:
                    mem = int(winreg.QueryValueEx(k, "HardwareInformation.qwMemorySize")[0])
                except (OSError, TypeError, ValueError):
                    mem = 0
        except OSError:
            continue
        low = name.lower()
        vendor = "nvidia" if "nvidia" in low else "amd" if "amd" in low or "radeon" in low else "intel" if "intel" in low else ""
        if vendor and not any(g["name"] == name for g in out):
            out.append({"name": name, "vram_gb": round(mem / 2 ** 30, 1), "vendor": vendor})
    return out


def _linux_gpus() -> list[dict[str, Any]]:
    out = []
    for p in sorted(Path("/sys/class/drm").glob("card[0-9]*/device/mem_info_vram_total")):
        try:
            out.append({"name": "AMD graphics card", "vram_gb": round(int(p.read_text()) / 2 ** 30, 1), "vendor": "amd"})
        except (OSError, ValueError):
            continue
    return out


def _ram_gb() -> float:
    try:
        if os.name == "nt":
            import ctypes

            class Mem(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            *[(n, ctypes.c_ulonglong) for n in ("total", "avail", "tpage", "apage", "tvirt", "avirt", "ext")]]
            m = Mem()
            m.dwLength = ctypes.sizeof(Mem)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return round(m.total / 2 ** 30, 1)
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30, 1)
    except (OSError, ValueError, AttributeError):
        return 0.0


def free_gb(folder: Path) -> float:
    p = Path(folder)
    while not p.is_dir() and p != p.parent:
        p = p.parent
    try:
        return round(shutil.disk_usage(p).free / 2 ** 30, 1)
    except OSError:
        return 0.0


def hardware(refresh: bool = False) -> dict[str, Any]:
    with _LOCK:
        if refresh or not _CACHE:
            nv = _nvidia()
            others = [g for g in _registry_gpus() + _linux_gpus() if not (nv and g["vendor"] == "nvidia")]
            _CACHE.update(os=os_name(), arch=platform.machine().lower(), gpus=nv + others, ram_gb=_ram_gb())
        return {**_CACHE, "gpus": [dict(g) for g in _CACHE["gpus"]]}


def best_gpu(hw: dict[str, Any]) -> Optional[dict[str, Any]]:
    good = [g for g in hw.get("gpus", []) if (g.get("vram_gb") or 0) >= USEFUL_VRAM_GB]
    return max(good, key=lambda g: g["vram_gb"]) if good else None


def suggest(hw: dict[str, Any]) -> dict[str, str]:
    """The engine and model that suit this computer, and why, in a sentence."""
    gpu = best_gpu(hw)
    ram = hw.get("ram_gb") or 0
    system = hw.get("os")
    if system == "windows":
        engine = "llamacpp-cpu" if gpu is None else "llamacpp-cuda" if gpu["vendor"] == "nvidia" and gpu.get("driver") else "llamacpp-vulkan"
    elif system == "mac":
        engine = "llamacpp-mac"
    else:
        engine = "llamacpp-linux-vulkan" if gpu else "llamacpp-linux"
    # A Mac's graphics share the system memory, so most of that memory counts as the card's.
    vram = ram * 0.7 if system == "mac" else gpu["vram_gb"] if gpu else 0
    if vram >= 23 and ram >= 30:
        model, why = "g4-31b", "the biggest model fits"
    elif vram >= 7.5 and ram >= 22:
        model, why = "g4-moe", "the recommended model fits, partly on the card and partly in memory"
    elif vram >= 7.5:
        model, why = "g4-12b", "the 12B fits on the card; the 26B wants 24 GB of memory"
    elif ram >= 12:
        model, why = "g4-e4b", "a small model will keep up; the bigger ones would be slow"
    else:
        model, why = "g4-e2b", "only the smallest model will fit comfortably"
    has = f"{gpu['name']} with {gpu['vram_gb']:.0f} GB" if gpu else "no graphics card big enough to help"
    if system == "mac":
        has = "this Mac"
    return {"engine": engine, "model": model, "why": f"You have {has} and {ram:.0f} GB of memory, so {why}."}


def wants_cuda13(hw: dict[str, Any]) -> bool:
    """RTX 50-series cards need the CUDA 13 build; older cards are safest on 12."""
    for g in hw.get("gpus", []):
        if g.get("vendor") == "nvidia" and re.search(r"RTX\s*(PRO\s*)?50\d\d|Blackwell", g["name"], re.I):
            m = re.match(r"(\d+)", str(g.get("driver") or ""))
            return bool(m and int(m.group(1)) >= 580)
    return False


def checks(hw: dict[str, Any], dest: Path, servers: list[dict[str, Any]], version: str) -> list[dict[str, Any]]:
    """The parts Kairos-World uses: {id, title, state: ok|warn|missing, detail, link?}."""
    out = [{"id": "python", "title": "Python", "state": "ok", "detail": f"Version {sys.version.split()[0]}."}]
    if hw["os"] == "windows":
        nvidia_name = next((g["name"] for g in hw["gpus"] if g["vendor"] == "nvidia"), None)
        driver = next((g.get("driver") for g in hw["gpus"] if g.get("driver")), None)
        if nvidia_name:
            out.append({"id": "driver", "title": "NVIDIA driver", "state": "ok", "detail": f"Version {driver}."} if driver else
                       {"id": "driver", "title": "NVIDIA driver", "state": "missing", "link": "https://www.nvidia.com/en-us/drivers/",
                        "detail": f"{nvidia_name} is here, but its driver isn't answering. Install the current one, then check again."})
        sys32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
        have = all((sys32 / f).is_file() for f in ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll"))
        out.append({"id": "vcredist", "title": "Microsoft Visual C++ runtime", "state": "ok", "detail": "Installed."} if have else
                   {"id": "vcredist", "title": "Microsoft Visual C++ runtime", "state": "missing",
                    "link": "https://aka.ms/vs/17/release/vc_redist.x64.exe", "detail": "The model engine needs it. A small free download from Microsoft."})
    gpu = best_gpu(hw)
    out.append({"id": "gpu", "title": "Graphics card", "state": "ok", "detail": f"{gpu['name']}, {gpu['vram_gb']:.0f} GB."} if gpu else
               {"id": "gpu", "title": "Graphics card", "state": "ok" if hw["os"] == "mac" else "warn",
                "detail": "Built into this Mac." if hw["os"] == "mac" else "None that can run a model. It still works on the processor, only slower."})
    ram = hw["ram_gb"]
    out.append({"id": "ram", "title": "Memory", "state": "ok" if ram >= 15 else "warn",
                "detail": f"{ram:.0f} GB." + ("" if ram >= 15 else " Use a small model, or a model on another computer.")})
    free = free_gb(dest)
    out.append({"id": "disk", "title": "Disk space", "state": "ok" if free >= 25 else "warn",
                "detail": f"{free:.0f} GB free." + ("" if free >= 25 else " The recommended model needs about 16 GB; you can choose another drive.")})
    up = [s for s in servers if s["state"] == "ok"]
    out.append({"id": "server", "title": "Model engine", "state": "ok", "detail": f"{', '.join(s['title'] for s in up)} is already running."} if up else
               {"id": "server", "title": "Model engine", "state": "missing", "detail": "Not running yet. The next step sets one up."})
    return out


def find_servers(known: list[dict[str, Any]], transport: httpx.BaseTransport | None = None) -> list[dict[str, Any]]:
    """Which of the usual model servers answer on this computer, and the models they have."""
    def look(s: dict[str, Any]) -> Optional[dict[str, Any]]:
        base = f"http://127.0.0.1:{s['port']}"
        row = {"id": s["id"], "title": s["title"], "base_url": base, "dialect": s["dialect"], "models": []}
        try:
            with httpx.Client(base_url=base, timeout=1.5, transport=transport, trust_env=False) as c:
                r = c.get("/v1/metrics" if s["dialect"] == "sp" else "/v1/models")
                if r.status_code in (401, 403):
                    return {**row, "state": "needs_key"}
                if r.status_code != 200:
                    return None
                if r.text.lstrip().startswith("<"):       # some other program's web page
                    return None
                if s["dialect"] == "sp":
                    return {**row, "state": "ok", "models": ["kairos-engine"]}
                data = r.json()
                rows = data.get("data") if isinstance(data, dict) else None
                if not isinstance(rows, list):
                    return None
                ids = [str(m["id"]) for m in rows if isinstance(m, dict) and m.get("id")]
                return {**row, "state": "ok", "models": [i for i in ids if "embed" not in i.lower()]}
        except (httpx.HTTPError, ValueError):
            return None

    with ThreadPoolExecutor(max_workers=len(known) or 1) as ex:
        return [r for r in ex.map(look, known) if r]
