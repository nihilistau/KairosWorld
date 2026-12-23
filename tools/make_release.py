"""The zip people download: everything git tracks at HEAD, plus the built interface.

    cd ui && npm ci && npm run build && cd ..
    python tools/make_release.py            # dist/Kairos-World-<version>.zip and its .sha256

It is made from git, not from the folder, so nobody's worlds, chats or keys can get in.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP = "Kairos-World"


def build(root: Path = ROOT, out: Path | None = None) -> Path:
    built = root / "ui" / "dist"
    if not (built / "index.html").is_file():
        raise SystemExit("ui/dist isn't built. Run: cd ui && npm ci && npm run build")
    version = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    out = out or root / "dist"
    out.mkdir(parents=True, exist_ok=True)
    tracked = subprocess.run(["git", "archive", "--format=zip", f"--prefix={TOP}/", "HEAD"],
                             cwd=root, check=True, capture_output=True).stdout
    path = out / f"{TOP}-{version}.zip"
    path.write_bytes(tracked)
    with zipfile.ZipFile(path, "a", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(built.rglob("*")):
            if p.is_file():
                z.write(p, f"{TOP}/ui/dist/{p.relative_to(built).as_posix()}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_name(path.name + ".sha256").write_text(f"{digest}  {path.name}\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    p = build()
    print(p, f"{p.stat().st_size / 2 ** 20:.1f} MB")
    sys.exit(0)
