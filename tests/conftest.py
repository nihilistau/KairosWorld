import shutil
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
# Tests run on their own frozen copy of the Shannon world and their own profiles, so editing
# the real world or playing as someone else never breaks the suite.
FIXTURES = ROOT / "tests" / "fixtures"
PROFILES = FIXTURES / "profiles"


@pytest.fixture
def world(tmp_path: Path) -> Path:
    """A private copy of the Shannon world, so tests can edit it."""
    dst = tmp_path / "worlds" / "shannon"
    shutil.copytree(FIXTURES / "worlds" / "shannon", dst, ignore=shutil.ignore_patterns(
        "index.sqlite*", "log", "state.json", "story", "memory", "persona.local.md", "persona.draft.md"))
    # Freeze the world at Thursday 10 Dec 2026, 9 pm in Sydney, so schedules never make a test
    # depend on the time it runs. Nobody's schedule covers that moment.
    w = yaml.safe_load((dst / "world.yaml").read_text(encoding="utf-8"))
    w["clock"].update(mode="paused", paused_at=THURSDAY_9PM)
    (dst / "world.yaml").write_text(yaml.safe_dump(w, sort_keys=False), encoding="utf-8")
    return dst


THURSDAY_9PM = "2026-12-10T21:00:00+11:00"
