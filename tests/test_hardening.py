"""The gateway's guards and the data-safety fixes from the 2026-12-13 review."""

import io
import json
import zipfile

import httpx
import pytest
from fastapi.testclient import TestClient

from tests.conftest import PROFILES
from kworld.chat import engine, scenes
from kworld.config import ConfigError, ModelProfile, Settings, load_model_profile, load_user_profile
from kworld.llm import ModelClient
from kworld.memory import notes, recall
from kworld.memory import store as mstore
from kworld.server import create_app
from kworld.story import play
from kworld.world import packs, store
from kworld.world.loader import load_world
from tests.test_memory import ALEX, PROFILE, replying

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def app_client(world, **kw):
    app = create_app(Settings(worlds_dir=world.parent, profiles_dir=PROFILES, default_user="player",
                              memory_worker=False, **kw))
    app.state.exit = lambda: None
    return TestClient(app)


def pack(names: dict[str, bytes], kind: str = "world") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("manifest.json", json.dumps({"format": packs.FORMAT, "type": kind, "world": "x", "entities": []}))
        for n, b in names.items():
            z.writestr(n, b)
    return buf.getvalue()


# -- packs ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["world/..\\..\\evil.txt", "world/C:/evil.txt", "/world/evil.txt",
                                  "world/../evil.txt"])
def test_packs_with_escaping_paths_are_refused(world, name):
    with pytest.raises(packs.PackError, match="unsafe path"):
        packs.import_world(world.parent, pack({name: b"x"}))
    assert not (world.parent.parent / "evil.txt").exists()


def test_a_pack_that_unpacks_too_big_is_refused(world, monkeypatch):
    monkeypatch.setattr(packs, "MAX_UNPACKED_BYTES", 100)
    with pytest.raises(packs.PackError, match="unpacks to more"):
        packs.import_world(world.parent, pack({"world/world.yaml": b"x" * 200}))


def test_import_bodies_are_capped(world, monkeypatch):
    monkeypatch.setattr(packs, "MAX_PACK_BYTES", 10)
    r = app_client(world).post("/v1/worlds-import", content=b"x" * 50)
    assert r.status_code == 413


def test_media_travels_in_a_pack_with_its_file_and_beats(world, tmp_path):
    c = app_client(world)
    m = c.post("/v1/worlds/shannon/media-upload", params={"filename": "Candles.png", "beats": "storm-night:0",
                                                          "links": "shannon"}, content=PNG).json()
    data = packs.export_entities(world, [("arc", "storm-night"), ("media", m["id"])])
    other = tmp_path / "other" / "shannon"
    import shutil
    shutil.copytree(world, other)
    rep = packs.import_entities(other, data)
    new_arc = rep.renamed["storm-night"]
    new_m = rep.renamed[m["id"]]
    got = load_world(other).entities["media"][new_m]
    assert got.beats == [f"{new_arc}:0"] and got.links == ["shannon"]
    assert (other / "media" / "files" / got.file).read_bytes() == PNG


# -- the gateway only answers this PC's own pages ---------------------------------------------------

def test_cross_site_writes_and_foreign_hosts_are_refused(world):
    c = app_client(world)
    assert c.post("/v1/shutdown", json={}, headers={"Origin": "http://evil.example"}).status_code == 403
    assert c.post("/v1/shutdown", json={}, headers={"Origin": "null"}).status_code == 403
    assert c.post("/v1/shutdown", json={}, headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert c.get("/v1/profiles", headers={"Host": "evil.example"}).status_code == 403
    # the room itself, and clients that aren't browsers, still work
    ok = {"Host": "127.0.0.1:8830", "Origin": "http://127.0.0.1:8830", "Sec-Fetch-Site": "same-origin"}
    assert c.post("/v1/shutdown", json={}, headers=ok).status_code == 200
    assert c.post("/v1/shutdown", json={}).status_code == 200
    assert c.get("/v1/profiles", headers={"Host": "localhost:8830"}).status_code == 200


def test_profile_names_cannot_walk_out_of_the_profiles_folder(world):
    s = Settings(profiles_dir=PROFILES)
    for bad in ("../player", "..\\x", "a/b", "C:x"):
        with pytest.raises(ConfigError):
            load_model_profile(s, bad)
        with pytest.raises(ConfigError):
            load_user_profile(s, bad)
    assert app_client(world).get("/v1/worlds/shannon/room", params={"user": "../users/player"}).status_code == 404


# -- memory -----------------------------------------------------------------------------------------

def failing():
    return ModelClient(PROFILE, transport=httpx.MockTransport(lambda r: httpx.Response(500, text="down")))


def test_a_note_the_model_fails_on_goes_back_on_the_queue(world):
    list(engine.run_turn(world, ALEX, PROFILE, "I hid the keys in the garage.",
                         client=replying("[mood: calm] Noted.")))
    assert notes.pending(world) == 1
    notes.run_once(world, failing())
    q = notes._queue(world)
    assert len(q) == 1 and q[0]["tries"] == 1
    got = {"points": {"shannon": [{"text": "Alex hid the keys in the garage.", "importance": 3}]}, "facts": []}
    notes.run_once(world, replying(json.dumps(got)))
    assert notes.pending(world) == 0
    assert any("garage" in r["text"] for r in mstore.all_rows(world, "shannon"))


def test_recall_keeps_what_matters_most_when_the_budget_is_tight(world):
    mstore.append(world, "shannon", [
        {"kind": "event", "text": "Lucia and I went to the markets.", "about": ["lucia"], "importance": 2,
         "tier": "long", "at": "2026-12-05T10:00:00+11:00"},
        {"kind": "event", "text": "Alex fixed the aircon in the lounge.", "importance": 2,
         "tier": "long", "at": "2026-12-08T10:00:00+11:00"},
    ])
    b = load_world(world)
    now = __import__("kworld.world.clock", fromlist=["x"]).world_now(b.world.clock)
    # room for one line: the memory the conversation is about wins over the older one about Lucia
    budget = int(60 / recall.SHARES["related"])
    text, _ = recall.layers(world, "shannon", ["shannon", "player", "lucia"], "is the aircon fixed?", "",
                            budget, now)
    assert "aircon" in text and "markets" not in text


def test_a_failed_retry_keeps_the_reply_already_shown(world):
    calls = []

    def handler(req):
        body = json.loads(req.read())
        calls.append(body)
        if body.get("stream"):
            t = "[mood: calm] As an AI language model I can't. But sure, the keys are in the garage."
            data = b"data: " + json.dumps({"choices": [{"delta": {"content": t}}]}).encode() + b"\n\ndata: [DONE]\n\n"
            return httpx.Response(200, content=data, headers={"content-type": "text/event-stream"})
        return httpx.Response(500, text="down")
    evs = list(engine.run_turn(world, ALEX, PROFILE, "Where are the keys?",
                               client=ModelClient(PROFILE, transport=httpx.MockTransport(handler))))
    done = [e for e in evs if e["event"] == "done"]
    assert done and "garage" in done[0]["row"]["text"] and len(calls) == 2


# -- story and scenes -------------------------------------------------------------------------------

def test_a_story_with_nowhere_to_begin_leaves_its_progress_alone(world, monkeypatch):
    arc = load_world(world).entities["arc"]["storm-night"].model_dump(mode="json", exclude_none=True)
    arc.pop("start", None)
    for bt in arc["beats"]:
        bt.pop("where", None)
    arc["beats"][0]["done"] = "2026-12-01T10:00:00+11:00"
    store.save_entity(world, "arc", arc)
    monkeypatch.setattr(play.presence, "everyone", lambda *a, **k: {})
    with pytest.raises(play.PlayError, match="nowhere to begin"):
        play.start(world, ALEX, "storm-night")
    assert load_world(world).entities["arc"]["storm-night"].beats[0].done


def test_a_torn_line_in_a_scene_log_is_skipped(world):
    list(engine.run_turn(world, ALEX, PROFILE, "Hi.", client=replying("[mood: calm] Hey.")))
    scene = scenes.current(world)
    with scenes._scene_file(world, scene).open("a", encoding="utf-8") as fh:
        fh.write('{"at": "2026-12-10T21:0')
    assert [r["text"] for r in scenes.rows(world, scene)] == ["Hi.", "Hey."]
    assert app_client(world).get("/v1/worlds/shannon/room").status_code == 200


def test_facts_that_put_a_voiced_character_behind_a_screen_are_not_kept(world):
    from kworld.memory import frame
    b = load_world(world)
    assert frame.fact_off_frame(b, "shannon", "is_an_ai", "shannon", "Shannon is a digital consciousness.")
    assert frame.fact_off_frame(b, "shannon", "feels", "sensations", "Shannon feels simulated sensations.")
    assert not frame.fact_off_frame(b, "shannon", "likes", "rain", "Shannon likes the sound of rain.")
    assert not frame.fact_off_frame(b, "shannon", "is_studying", "orch-or",
                                    "Shannon is studying the Orch OR theory of quantum consciousness.")
    # about the person you play, ordinary work words are fine
    assert not frame.fact_off_frame(b, "player", "works_on", "code", "Alex is writing code for the watch.")


def test_handing_back_a_character_never_leaves_them_a_user(world):
    data = load_world(world).entities["character"]["john"].model_dump(mode="json", exclude_none=True)
    data.update(role="user")                     # set by hand, as the real world once had it
    store.save_entity(world, "character", data)
    engine.play_as(world, ALEX, "john")
    engine.play_as(world, UserProfileFor("john"), "player")
    john = load_world(world).entities["character"]["john"]
    assert john.role == "cast" and not john.controlled_by


def UserProfileFor(character):
    from kworld.config import UserProfile
    return UserProfile(name="player", display_name="Alex", world="shannon", character=character)
