"""What ships is a clean starting point: no one's play, memories, private paths or explicit text.

This looks only at files git tracks, so it never judges what a person writes in their own worlds,
and it is skipped in a copy that isn't a git checkout.
"""

import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = re.compile(r"/(state\.json|index\.sqlite|persona\.(local|draft)\.md)|/(story|log|memory)/")
EXPLICIT = re.compile(r"\b(sex(ual|ually)?|naked|nude|topless|panties|lingerie|orgasm|blow ?job|cock|fuck\w*)\b", re.I)
PC_PATH = re.compile(r"\b[A-Z]:[\\/](Files|Projects|Users)[\\/]", re.I)


def tracked() -> list[Path]:
    if not (ROOT / ".git").exists():
        pytest.skip("not a git checkout")
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [ROOT / f for f in out.decode("utf-8").split("\0") if f and (ROOT / f).is_file()]


def text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return ""


def test_worlds_ship_without_anyones_play():
    for p in tracked():
        rel = p.relative_to(ROOT).as_posix()
        if not rel.startswith("worlds/"):
            continue
        assert not RUNTIME.search(rel), f"{rel} is live data"
        assert not EXPLICIT.search(rel) and not EXPLICIT.search(text(p)), f"{rel}: keep shipped content to innuendo"
        if rel.endswith("facts.jsonl"):
            for line in text(p).splitlines():
                assert json.loads(line).get("source") == "seed", f"{rel}: a fact learned in play: {line[:120]}"


def test_shipped_profiles_are_the_placeholder_player():
    users = sorted(p.stem for p in tracked() if p.parent == ROOT / "profiles" / "users")
    assert users == ["player", "player-lighthouse"]


def test_no_file_holds_a_path_from_someones_pc():
    for p in tracked():
        assert not PC_PATH.search(text(p)), p.relative_to(ROOT).as_posix()
