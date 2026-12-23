"""The walkable world's own logic (walking, acting, voices) is JavaScript; its tests run in node."""

import shutil
import subprocess
from pathlib import Path

import pytest

UI = Path(__file__).resolve().parents[1] / "ui"


@pytest.mark.skipif(shutil.which("node") is None, reason="node isn't installed")
def test_play_js():
    files = sorted(str(p) for p in (UI / "test").glob("*.test.mjs"))
    r = subprocess.run(["node", "--test", *files], capture_output=True, text=True, encoding="utf-8", cwd=UI, timeout=120)
    assert r.returncode == 0, r.stdout[-4000:] + r.stderr[-2000:]
