"""Updating a personal copy from the clean source changes code and nothing else."""

import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("update_copy", Path(__file__).parents[1] / "tools" / "update_copy.py")
up = importlib.util.module_from_spec(spec)
spec.loader.exec_module(up)


def put(base: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        (base / name).parent.mkdir(parents=True, exist_ok=True)
        (base / name).write_bytes(text.encode())
    return base


@pytest.fixture
def copies(tmp_path):
    src = put(tmp_path / "clean", {
        "kworld/server.py": "new\n", "kworld/extra.py": "added\n", "kworld/same.py": "a\nb\n",
        "ui/src/App.jsx": "x", "ui/dist/index.html": "built", "kworld.toml": "clean", "README.md": "clean",
        "worlds/shannon/world.yaml": "clean", "profiles/users/player.toml": "clean", "probes/shannon.yaml": "clean"})
    dst = put(tmp_path / "mine", {
        "kworld/server.py": "old\n", "kworld/gone.py": "retired\n", "kworld/same.py": "a\r\nb\r\n",
        "kworld.toml": "mine", "README.md": "mine", "worlds/shannon/world.yaml": "mine",
        "worlds/shannon/story/x.jsonl": "mine", "profiles/users/me.toml": "mine", "probes/shannon.yaml": "mine",
        "start.bat": "mine", "var/secrets/key": "mine"})
    return src, dst


def snapshot(base: Path) -> dict[str, bytes]:
    return {p.relative_to(base).as_posix(): p.read_bytes() for p in base.rglob("*") if p.is_file()}


def test_code_moves_and_what_is_theirs_stays(copies):
    src, dst = copies
    before = snapshot(dst)
    assert up.main([str(dst)], source=src) == 0
    after = snapshot(dst)
    assert after["kworld/server.py"] == b"new\n" and after["kworld/extra.py"] == b"added\n"
    assert "kworld/gone.py" not in after
    assert after["kworld/same.py"] == b"a\r\nb\r\n"             # only the line endings differ: left alone
    for f in before:
        if not f.startswith("kworld/"):
            assert after[f] == before[f], f
    assert not any(f.startswith("profiles/users/player") for f in after)
    (backup,) = (dst / "var").glob("sync-backup-*")
    assert (backup / "kworld/server.py").read_bytes() == b"old\n"
    assert (backup / "kworld/gone.py").read_bytes() == b"retired\n"
    assert up.plan(src, dst) == {"add": [], "change": [], "remove": []}


def test_dry_run_and_wrong_folders_write_nothing(copies, tmp_path):
    src, dst = copies
    before = snapshot(dst)
    assert up.main([str(dst), "--dry-run"], source=src) == 0
    assert snapshot(dst) == before
    (tmp_path / "other").mkdir()
    assert up.main([str(tmp_path / "other")], source=src) == 2
    assert up.main([str(src)], source=src) == 2
    (src / "ui/dist/index.html").unlink()
    assert up.main([str(dst)], source=src) == 2
    assert snapshot(dst) == before
