"""First-time setup: the computer check, the downloads, the person's own world, the lessons.
Everything runs against tests/fake_hub.py; no network and no model server."""
from __future__ import annotations

import shutil
import socket
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from fake_hub import Hub
from kworld import engine_launch
from kworld.config import ROOT, Settings, load_model_profile, load_settings, load_user_profile, user_profiles
from kworld.server import create_app
from kworld.setup import SetupError, extract, first_run, installer, machine, tutorials
from kworld.world import files, store
from kworld.world.loader import load_world
from kworld.world.rename import RenameError, rename_people

linux = pytest.mark.skipif(sys.platform != "linux", reason="the pretend engine is a Linux script")


@pytest.fixture(scope="session")
def shipped(tmp_path_factory) -> Path:
    """The starters as they ship, whatever has been played in this checkout."""
    d = tmp_path_factory.mktemp("copy")
    shutil.copytree(ROOT / "worlds", d / "worlds", ignore=first_run.LIVE)
    shutil.copytree(ROOT / "profiles", d / "profiles")
    return d / "worlds"


@pytest.fixture
def fresh(tmp_path, shipped) -> Settings:
    """A copy nobody has set up: the real starters, and an empty data folder."""
    return Settings(worlds_dir=shipped, profiles_dir=shipped.parent / "profiles", starters_dir=shipped,
                    data_dir=tmp_path / "data", var_dir=tmp_path / "var", first_run=True)


@pytest.fixture
def pc(monkeypatch):
    hw = {"os": "linux", "arch": "x86_64", "ram_gb": 64.0, "gpus": []}
    monkeypatch.setattr(machine, "hardware", lambda refresh=False: hw)
    monkeypatch.setattr(machine, "free_gb", lambda p: 500.0)
    return hw


def _port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# -- the computer ------------------------------------------------------------------------------------

NV = {"name": "NVIDIA GeForce RTX 2060", "vram_gb": 12.0, "vendor": "nvidia", "driver": "560.94"}


@pytest.mark.parametrize("hw, engine, model", [
    ({"os": "windows", "ram_gb": 64, "gpus": [NV]}, "llamacpp-cuda", "g4-moe"),
    ({"os": "windows", "ram_gb": 16, "gpus": [NV]}, "llamacpp-cuda", "g4-12b"),
    ({"os": "windows", "ram_gb": 64, "gpus": [{**NV, "vram_gb": 24.0}]}, "llamacpp-cuda", "g4-31b"),
    ({"os": "windows", "ram_gb": 32, "gpus": [{**NV, "driver": ""}]}, "llamacpp-vulkan", "g4-moe"),
    ({"os": "windows", "ram_gb": 32, "gpus": [{"name": "Radeon", "vram_gb": 16.0, "vendor": "amd"}]}, "llamacpp-vulkan", "g4-moe"),
    ({"os": "windows", "ram_gb": 16, "gpus": [{"name": "Intel", "vram_gb": 0.1, "vendor": "intel"}]}, "llamacpp-cpu", "g4-e4b"),
    ({"os": "linux", "ram_gb": 8, "gpus": []}, "llamacpp-linux", "g4-e2b"),
    ({"os": "mac", "ram_gb": 32, "gpus": []}, "llamacpp-mac", "g4-moe")])
def test_the_suggestion_suits_the_computer(hw, engine, model):
    s = machine.suggest(hw)
    assert (s["engine"], s["model"]) == (engine, model) and s["why"].startswith("You have")
    k = installer.kits()
    assert next(e for e in k["engines"] if e["id"] == engine)["os"] == hw["os"]
    assert model in {m["id"] for m in k["models"]}


def test_cuda_13_is_only_for_cards_that_need_it():
    assert not machine.wants_cuda13({"gpus": [NV]})
    new = {**NV, "name": "NVIDIA GeForce RTX 5070"}
    assert not machine.wants_cuda13({"gpus": [new]})            # its driver is too old
    assert machine.wants_cuda13({"gpus": [{**new, "driver": "581.10"}]})


def test_the_check_says_what_is_missing_and_where_to_get_it(tmp_path, monkeypatch):
    monkeypatch.setenv("SystemRoot", str(tmp_path))
    rows = {r["id"]: r for r in machine.checks({"os": "windows", "ram_gb": 8, "gpus": [{**NV, "driver": ""}]}, tmp_path, [], "1")}
    assert rows["driver"]["state"] == "missing" and rows["driver"]["link"].startswith("https://www.nvidia.com/")
    assert rows["vcredist"]["state"] == "missing" and rows["vcredist"]["link"].startswith("https://aka.ms/")
    assert rows["ram"]["state"] == "warn" and rows["server"]["state"] == "missing"


def test_running_model_servers_are_found():
    def handler(req):
        if req.url.port == 1234:
            return httpx.Response(200, json={"data": [{"id": "gemma"}, {"id": "text-embed-1"}]})
        if req.url.port == 11434:
            return httpx.Response(401)
        if req.url.port == 8000:
            return httpx.Response(200, text="<html>some other program</html>")
        raise httpx.ConnectError("refused")
    found = {s["id"]: s for s in machine.find_servers(installer.kits()["servers"], httpx.MockTransport(handler))}
    assert set(found) == {"lmstudio", "ollama"}
    assert found["lmstudio"]["models"] == ["gemma"] and found["ollama"]["state"] == "needs_key"


# -- the engine and the model ------------------------------------------------------------------------


def test_a_plan_shows_every_file_before_anything_is_fetched(fresh, pc):
    hub = Hub()
    ins = hub.attach(installer.Installer(fresh))
    p = ins.plan("g4-e2b", "llamacpp-linux")
    assert [i["role"] for i in p["items"]] == ["model", "engine"] and p["release"] == "b1" and p["fits"]
    assert "mmproj" not in p["items"][0]["name"]
    assert p["need_bytes"] == sum(i["size"] for i in p["items"])
    with pytest.raises(SetupError, match="Agree"):
        ins.start()
    assert not hub.fetched and not fresh.data_dir.exists()
    with pytest.raises(SetupError, match="doesn't run"):
        ins.plan("g4-e2b", "llamacpp-cuda")
    with pytest.raises(SetupError, match="full path"):
        ins.plan("g4-e2b", "llamacpp-linux", dest="models")
    hub.down = True
    with pytest.raises(SetupError, match="internet connection"):
        ins.plan("g4-e2b", "llamacpp-linux")


def test_a_full_disk_stops_it_before_it_starts(fresh, pc, monkeypatch):
    monkeypatch.setattr(machine, "free_gb", lambda p: 0.5)
    ins = Hub().attach(installer.Installer(fresh))
    assert not ins.plan("g4-e2b", "llamacpp-linux")["fits"]
    with pytest.raises(SetupError, match="room"):
        ins.start(agreed=True)


@linux
def test_it_fetches_unpacks_and_starts_the_engine(fresh, pc, monkeypatch):
    port, real = _port(), installer.kits()
    monkeypatch.setattr(installer, "kits", lambda: {**real, "ports": {"llamacpp": port, "native": 1}})
    ins = Hub().attach(installer.Installer(fresh))
    ins.plan("g4-e2b", "llamacpp-linux")
    ins.start(agreed=True)
    ins.wait()
    try:
        st = ins.status()
        assert (st["stage"], st["error"], st["profile"]) == ("ready", "", "my-engine")
        mine = Settings(profiles_dir=fresh.data_dir / "profiles")
        prof = load_model_profile(mine, "my-engine")
        assert prof.base_url == f"http://127.0.0.1:{port}" and prof.dialect == "llamacpp"
        assert engine_launch.own_pid(fresh)
        key = (fresh.data_dir / "secrets" / "my-engine.token").read_text(encoding="utf-8")
        launch = engine_launch._launch_of(mine, "my-engine")["command"]
        assert len(key) > 30 and prof.api_key() == key and "--api-key-file" in launch and key not in str(launch)
    finally:
        assert engine_launch.stop_own(fresh)
    assert engine_launch.own_pid(fresh) is None and not engine_launch.stop_own(fresh)


def test_a_pause_carries_on_where_it_stopped_even_after_a_restart(fresh, pc):
    hub = Hub(model_bytes=8_000_000, slow=0.02)
    ins = hub.attach(installer.Installer(fresh))
    ins.plan("g4-e2b", "llamacpp-linux")
    ins.start(agreed=True, start_engine=False)
    part = next(iter(_wait_for(lambda: list(fresh.data_dir.rglob("*.gguf.part")))))
    _wait_for(lambda: part.stat().st_size > 200_000)
    assert ins.pause()["stage"] == "paused"
    again = hub.attach(installer.Installer(fresh))          # the gateway was closed and opened
    hub.slow = 0
    assert again.status()["stage"] == "paused"
    again.start(start_engine=False)                         # agreed to already
    again.wait()
    assert again.status()["stage"] == "ready"
    assert any(r.startswith("bytes=") for _u, r in hub.fetched)


def _wait_for(look, seconds=10):
    import time
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if (got := look()):
                return got
        except OSError:
            pass
        time.sleep(0.02)
    raise AssertionError("it never happened")


def test_a_file_that_is_not_what_was_published_is_refused(fresh, pc):
    hub = Hub()
    ins = hub.attach(installer.Installer(fresh))
    ins.plan("g4-e2b", "llamacpp-linux")
    hub.model = b"EVIL" + hub.model[4:]
    ins.start(agreed=True, start_engine=False)
    ins.wait()
    assert ins.status()["stage"] == "failed" and ins.status()["error"]
    assert not list(fresh.data_dir.rglob("*.gguf"))


def test_a_model_you_already_have_is_used(fresh, pc, tmp_path):
    hub = Hub()
    ins = hub.attach(installer.Installer(fresh))
    name = ins.plan("g4-e2b", "llamacpp-linux")["items"][0]["name"]
    have = tmp_path / "mine" / "deep"
    have.mkdir(parents=True)
    (have / name).write_bytes(hub.model)
    p = ins.plan("g4-e2b", "llamacpp-linux", have=str(tmp_path / "mine"))
    assert p["items"][0]["reuse"] and p["need_bytes"] == p["items"][1]["size"]
    ins.start(agreed=True, start_engine=False)
    ins.wait()
    assert ins.status()["stage"] == "ready"
    assert not any("huggingface" in u for u, _r in hub.fetched) and (have / name).is_file()


def test_the_kairos_engine_profile_carries_its_settings(fresh, monkeypatch):
    monkeypatch.setattr(machine, "hardware", lambda refresh=False: {"os": "windows", "ram_gb": 32, "gpus": [{**NV, "vram_gb": 8.0}]})
    ins = installer.Installer(fresh)
    plan = {"engine": "kairos-engine", "engine_title": "Kairos engine", "model_title": "26B", "release": "v1", "ctx": 16384,
            "items": [{"role": "model", "to": str(fresh.data_dir / "models" / "m" / "a.gguf")}]}
    path = ins.write_profile(plan, fresh.data_dir / "engines" / "sp-daemon.exe")
    launch = engine_launch._launch_of(Settings(profiles_dir=path.parents[1]), "my-engine")
    assert launch["env"]["SP_G4_MOE_CACHE_GB"] == "2.0" and launch["env"]["SP_MODEL_PATH"].endswith("a.sp-model")
    assert load_model_profile(Settings(profiles_dir=path.parents[1]), "my-engine").dialect == "sp"


def test_a_server_of_your_own(fresh, monkeypatch):
    from kworld import llm
    seen = []

    def handler(req):
        seen.append(req.headers.get("authorization"))
        return httpx.Response(200, json={"data": [{"id": "embed-x"}, {"id": "gemma"}]})
    real = llm.ModelClient
    monkeypatch.setattr(llm, "ModelClient", lambda prof: real(prof, transport=httpx.MockTransport(handler)))
    ins = installer.Installer(fresh)
    out = ins.use_server("http://127.0.0.1:1234/v1/", key="sk-secret")
    assert out["model"] == "gemma" and seen[-1] == "Bearer sk-secret"
    toml = (fresh.data_dir / "profiles" / "models" / "my-server.toml").read_text(encoding="utf-8")
    assert "sk-secret" not in toml and "api_key_file" in toml
    ins.use_server("http://127.0.0.1:9999")                 # another server never gets the first one's key
    assert seen[-1] is None
    for bad in ("", "ftp://x", "http://user:pw@host", "127.0.0.1:1234"):
        with pytest.raises(SetupError, match="address"):
            ins.use_server(bad)


def test_a_tar_cannot_write_outside_its_folder(tmp_path):
    import io
    import tarfile
    bad = tmp_path / "bad.tar.gz"
    with tarfile.open(bad, "w:gz") as tf:
        info = tarfile.TarInfo("../escaped.txt")
        info.size = 2
        tf.addfile(info, io.BytesIO(b"hi"))
    with pytest.raises(extract.ExtractError):
        extract.extract_tar(bad, tmp_path / "in")
    assert not (tmp_path / "escaped.txt").exists()


# -- the person's own world --------------------------------------------------------------------------


def test_setup_is_only_for_a_fresh_copy(fresh, tmp_path):
    assert first_run.needed(fresh)
    fresh.first_run = False                                 # a copy whose kworld.toml doesn't ask for it
    assert not first_run.needed(fresh)
    fresh.first_run, fresh.worlds_dir = True, tmp_path / "worlds"
    (fresh.worlds_dir / "w" / "story" / "scenes" / "2026-01-01").mkdir(parents=True)
    assert not first_run.needed(fresh)                      # someone lives here already


def test_skipping_everything_still_makes_a_world(fresh):
    out = first_run.create(fresh, {})
    assert not first_run.needed(fresh) and first_run.done(fresh)
    b = load_world(fresh.worlds_dir / out["world"])
    assert b.ok and load_user_profile(fresh, out["user"]).world == out["world"]
    assert fresh.default_user == out["user"] and user_profiles(fresh) == [out["user"]]


def test_your_names_and_changes_go_everywhere(fresh):
    before = {p: p.read_bytes() for p in fresh.starters_dir.rglob("*") if p.is_file() and "index.sqlite" not in p.name}
    s = next(x for x in first_run.starters(fresh) if x["kind"] == "companion")
    main = s["people"][0]
    out = first_run.create(fresh, {
        "starter": s["id"], "timezone": "Australia/Sydney", "you": {"name": "Robin Vale", "pronouns": "she/her", "summary": "Bakes."},
        "people": {main["id"]: {"name": "Mara", "age": "34", "traits": ["blunt", "warm"], "wont": ["be rushed"],
                                "relation": "someone new", "more": f"{main['name']} plays the cello."}}})
    assert out["user"] == "robin-vale" and out["world"] == "robin-vale-s-world"
    w = fresh.worlds_dir / out["world"]
    b = load_world(w)
    c, me = b.characters[main["id"]], b.characters[s["you"]["id"]]
    assert (c.name, c.age, c.traits, c.stance.wont) == ("Mara", 34, ["blunt", "warm"], ["be rushed"])
    assert (me.name, me.pronouns, me.summary, me.controlled_by) == ("Robin Vale", "she/her", "Bakes.", "robin-vale")
    assert c.relationships[me.id].label == "someone new" and c.relationships[me.id].warmth < 60
    assert c.summary == "Someone Robin Vale has only just met."
    persona = b.personas[main["id"]]
    assert "Mara plays the cello." in persona and "You have only just met Robin Vale." in persona
    assert b.world.clock.timezone == "Australia/Sydney"
    text = "\n".join(p.read_text(encoding="utf-8") for p in w.rglob("*") if p.suffix in (".yaml", ".md", ".jsonl"))
    import re
    for old in (main["name"], s["you"]["name"]):
        assert not re.search(rf"(?<!\w){old}(?!\w)", text), f"{old} is still in the new world"
    assert not list(w.glob("log/*"))
    assert before == {p: p.read_bytes() for p in before}, "a starter was changed"


def test_every_starter_can_be_set_up_and_two_live_side_by_side(fresh):
    ids = {first_run.create(fresh, {"starter": s["id"], "world_name": "Home"})["world"] for s in first_run.starters(fresh)}
    assert len(ids) == len(first_run.starters(fresh)) >= 2


@pytest.mark.parametrize("body, says", [
    ({"starter": "../../etc"}, "starter"), ({"people": {"nobody": {"name": "X"}}}, "nobody"),
    ({"you": "Robin"}, "understands"), ({"you": {"name": "<b>"}}, "characters")])
def test_a_bad_request_leaves_nothing_behind(fresh, body, says):
    with pytest.raises(SetupError, match=says):
        first_run.create(fresh, body)
    assert first_run.needed(fresh)
    assert not (fresh.data_dir / "worlds").exists() and not list(fresh.data_dir.glob("tmp/*"))


def test_people_in_a_starter_are_adults(fresh):
    s = first_run.starters(fresh)[0]
    for age in ("17", "abc", "500"):
        with pytest.raises(SetupError, match="age"):
            first_run.create(fresh, {"starter": s["id"], "people": {s["people"][0]["id"]: {"age": age}}})


def test_your_settings_win_over_the_shipped_ones(tmp_path, monkeypatch):
    from kworld import config
    (tmp_path / "kworld.toml").write_text('[users]\ndefault = "player"\n[setup]\nfirst_run = true\n', encoding="utf-8")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    assert config.load_settings(tmp_path / "kworld.toml").default_user == "player"
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "kworld.toml").write_text(
        '[paths]\nworlds_dir = "worlds"\nprofiles_dir = "profiles"\n[users]\ndefault = "robin"\n', encoding="utf-8")
    s = config.load_settings(tmp_path / "kworld.toml")
    assert s.default_user == "robin" and s.worlds_dir == (tmp_path / "data" / "worlds").resolve()


# -- new names later ---------------------------------------------------------------------------------


def test_renaming_later_keeps_the_old_name_findable(world):
    b = load_world(world)
    c = b.characters["shannon"]
    names = rename_people(world, {"shannon": "Mara"})
    after = load_world(world)
    assert names == {c.name: "Mara"} and after.ok
    assert after.characters["shannon"].name == "Mara" and c.name in after.characters["shannon"].aliases
    with pytest.raises(RenameError, match="both"):
        rename_people(world, {"shannon": after.characters["lucia"].name.upper()})
    for bad in ("", "x" * 61, "a<b", "...") :
        with pytest.raises(RenameError):
            rename_people(world, {"shannon": bad} if bad else {"nobody": "x"})


def test_two_people_can_swap_names(world):
    b = load_world(world)
    x, y = b.characters["john"].name, b.characters["lucia"].name
    rename_people(world, {"john": y, "lucia": x})
    after = load_world(world)
    assert (after.characters["john"].name, after.characters["lucia"].name) == (y, x)


# -- lessons -----------------------------------------------------------------------------------------


def test_lessons_are_offered_once_and_can_be_skipped(fresh):
    assert not tutorials.view(fresh, "me")["offer"]         # someone who never came through setup
    tutorials.begin(fresh, "me")
    first = tutorials.lessons()[0]
    for s in first["steps"]:
        v = tutorials.op(fresh, "me", {"do": "step", "lesson": first["id"], "step": s["id"]})
    assert v["finished"] == [first["id"]]
    other = tutorials.lessons()[1]["id"]
    assert other in tutorials.op(fresh, "me", {"do": "finish", "lesson": other})["finished"]
    assert first["id"] not in tutorials.op(fresh, "me", {"do": "again", "lesson": first["id"]})["finished"]
    assert not tutorials.op(fresh, "me", {"do": "off"})["offer"]
    for bad in ({"do": "finish", "lesson": "nope"}, {"do": "dance"}):
        with pytest.raises(SetupError):
            tutorials.op(fresh, "me", bad)
    with pytest.raises(SetupError):
        tutorials.view(fresh, "../me")


def test_lessons_point_at_things_that_exist():
    """An app renamed in the UI would leave a lesson pointing at nothing."""
    ui = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "ui" / "src").rglob("*.js*"))
    walk = {"walk", "look", "door", "talk", "free-camera", "menu"}
    for lesson in tutorials.lessons():
        assert len({s["id"] for s in lesson["steps"]}) == len(lesson["steps"])
        for s in lesson["steps"]:
            if s.get("open"):
                assert f"'{s['open']}'" in ui, s
            done = s.get("done_when", "")
            if done.startswith("did:"):
                assert done[4:] in walk and f"'{done[4:]}'" in ui, s
            elif done:
                assert done == "said" or done.split(":")[0] in ("open", "saved"), s


# -- the gateway -------------------------------------------------------------------------------------


def test_the_whole_first_run_through_the_gateway(fresh, pc, monkeypatch):
    monkeypatch.setattr(machine, "find_servers", lambda known: [])
    app = create_app(fresh)
    Hub().attach(app.state.installer)
    c = TestClient(app)
    assert c.get("/v1/setup/needed").json() == {"needed": True}
    info = c.get("/v1/setup").json()
    assert info["starters"] and info["checks"] and info["suggest"]["model"] in {m["id"] for m in info["models"]}
    assert "/setup/portrait/" and c.get("/v1/setup/portrait/..%2f..%2f/x").status_code == 404
    p = info["starters"][0]
    assert all(x["portrait"] for x in p["people"])
    who = p["people"][0]
    assert c.get(f"/v1/setup/portrait/{p['id']}/{who['id']}").headers["content-type"].startswith("image/")
    assert c.post("/v1/setup/plan", json={"model": "nope", "engine": "llamacpp-linux"}).status_code == 400
    assert c.post("/v1/setup/plan", json={"model": "g4-e2b", "engine": "llamacpp-linux"}).json()["fits"]
    assert c.post("/v1/setup/start", json={}).status_code == 400
    assert c.post("/v1/setup/model", json={"user": "player", "model": "local"}).status_code == 409
    made = c.post("/v1/setup/create", json={"you": {"name": "Robin"}, "model": "my-engine"}).json()
    assert c.get("/v1/setup/needed").json() == {"needed": False}
    assert c.post("/v1/setup/create", json={}).status_code == 409
    assert c.get(f"/v1/worlds/{made['world']}/room", params={"user": made["user"]}).status_code == 200
    assert c.get(f"/v1/tutorials/{made['user']}").json()["offer"] is True
    assert c.get("/v1/engine", params={"user": made["user"]}).json()["can_start"] is False    # not downloaded yet
    again = c.post("/v1/setup/create", json={"another": True, "starter": info["starters"][-1]["id"]})
    assert again.status_code == 200 and again.json()["user"] != made["user"]
    assert c.post("/v1/setup/model", json={"user": made["user"], "model": "local"}).status_code == 200


def test_nothing_happens_in_a_starter_while_setup_is_open(fresh):
    """Left open for five minutes, the background life once began in the starters, so the copy
    looked lived in and the walkthrough was refused at its last step."""
    fresh.memory_worker = True
    with TestClient(create_app(fresh)) as c:
        worlds = c.app.state.memory_worker.worlds
        assert worlds() == []
        made = c.post("/v1/setup/create", json={}).json()
        assert [p.name for p in worlds()] == [made["world"]]


def test_a_download_under_way_is_the_engine_you_get(fresh, pc):
    """Found by the first person to try it: walking on past a download that was already running
    left them on LM Studio's profile, with an engine nobody used."""
    app = create_app(fresh)
    Hub().attach(app.state.installer)
    c = TestClient(app)
    c.post("/v1/setup/plan", json={"model": "g4-e2b", "engine": "llamacpp-linux"})
    app.state.installer.start(agreed=True, start_engine=False)
    assert c.post("/v1/setup/create", json={"you": {"name": "Robin"}}).json()["model"] == "my-engine"
    app.state.installer.wait()


def test_another_site_cannot_drive_setup(fresh):
    c = TestClient(create_app(fresh))
    for path in ("start", "create", "server", "plan"):
        assert c.post(f"/v1/setup/{path}", json={}, headers={"Origin": "https://evil.example"}).status_code == 403


def test_this_copy_asks_for_setup():
    assert load_settings(Path(ROOT / "kworld.toml")).first_run is True
