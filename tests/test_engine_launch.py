"""kworld engine-up: leaves a running engine alone, starts one from [launch], and says so
when it cannot. No model server: the ping and the launch are stubbed."""
from __future__ import annotations

import subprocess

from kworld import engine_launch
from kworld.config import Settings


def _settings(tmp_path, launch: str = "") -> Settings:
    (tmp_path / "models").mkdir()
    (tmp_path / "users").mkdir()
    (tmp_path / "models" / "eng.toml").write_text(
        '[engine]\nbase_url = "http://127.0.0.1:9"\ndialect = "sp"\n' + launch, encoding="utf-8")
    (tmp_path / "users" / "me.toml").write_text(
        'world = "w"\ncharacter = "c"\nmodel = "eng"\n', encoding="utf-8")
    return Settings(profiles_dir=tmp_path, default_user="me")


def test_already_up_is_left_alone(tmp_path, monkeypatch):
    monkeypatch.setattr(engine_launch, "_answering", lambda c: True)
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError("launched")))
    assert engine_launch.ensure_engine(_settings(tmp_path, '[launch]\ndir = "x"\nprofile = "p"\n')) == 0


def test_no_launch_section_reports_down(tmp_path, monkeypatch):
    monkeypatch.setattr(engine_launch, "_answering", lambda c: False)
    assert engine_launch.ensure_engine(_settings(tmp_path)) == 1


def test_launches_from_section(tmp_path, monkeypatch):
    state = {"up": False, "argv": None, "cwd": None}
    monkeypatch.setattr(engine_launch, "_answering", lambda c: state["up"])

    def fake_run(argv, cwd, timeout):
        state.update(up=True, argv=argv, cwd=cwd)
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(engine_launch.subprocess, "run", fake_run)
    s = _settings(tmp_path, f'[launch]\ndir = "{tmp_path.as_posix()}"\nprofile = "agent-26b"\nwait_s = 5\n')
    assert engine_launch.ensure_engine(s) == 0
    assert state["argv"][-2:] == ["agent-26b", "5"] and str(state["cwd"]) == str(tmp_path)
