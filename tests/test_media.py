"""Pictures and videos: upload, link, and where they show up."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from tests.conftest import PROFILES
from kworld.chat import engine, scenes
from kworld.config import ROOT, Settings
from kworld.server import create_app
from kworld.story import play
from kworld.world import media, store
from kworld.world.loader import load_world
from tests.test_memory import ALEX, PROFILE, replying

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"0" * 64


@pytest.fixture
def client(world):
    s = Settings(worlds_dir=world.parent, profiles_dir=PROFILES, default_user="player", memory_worker=False)
    return TestClient(create_app(s))


def up(client, name, data, **q):
    r = client.post("/v1/worlds/shannon/media-upload", params={"filename": name, **q}, content=data)
    assert r.status_code == 200, r.text
    return r.json()


def test_upload_link_and_serve(client, world):
    m = up(client, "Shannon by the pool.png", PNG, links="shannon,pool", mood="bright", keywords="pool party")
    assert m["id"] == "m-shannon-by-the-pool" and m["type"] == "image" and m["links"] == ["shannon", "pool"]
    assert (world / "media" / "files" / "m-shannon-by-the-pool.png").read_bytes() == PNG
    assert client.get(f"/v1/worlds/shannon/media-file/{m['id']}").content == PNG
    listed = client.get("/v1/worlds/shannon/media-list", params={"link": "shannon"}).json()["media"]
    assert [x["id"] for x in listed] == [m["id"]]
    # the generic editor can change it like any entity
    got = client.get(f"/v1/worlds/shannon/media/{m['id']}").json()
    assert got["media"]["keywords"] == ["pool party"]
    assert client.post("/v1/worlds/shannon/media-upload", params={"filename": "x.exe"}, content=b"x").status_code == 400


def test_a_linked_picture_is_her_portrait_for_that_mood(client, world):
    up(client, "bright.png", PNG, links="shannon", mood="bright")
    r = client.get("/v1/worlds/shannon/character/shannon/portrait", params={"mood": "bright"})
    assert r.status_code == 200 and r.content == PNG


def test_backdrops_events_and_keywords(client, world):
    up(client, "Master bedroom.png", PNG, links="master-bedroom")
    up(client, "Fireworks.mp4", MP4, keywords="fireworks")
    room = client.get("/v1/worlds/shannon/room").json()
    assert room["backdrop"]["id"] == "m-master-bedroom"
    list(engine.run_turn(world, ALEX, PROFILE, "Shall we watch the fireworks?",
                         client=replying("[mood: bright] Yes!")))
    rows = scenes.rows(world, scenes.current(world))
    assert rows[-2]["media"] == [{"id": "m-fireworks", "type": "video", "links": []}]
    # an event happening here shows its video
    store.save_entity(world, "event", {"id": "nye", "name": "New Year's Eve", "where": "home", "status": "happening"})
    data = load_world(world).entities["media"]["m-fireworks"].model_dump(mode="json")
    data["links"] = ["nye"]
    store.save_entity(world, "media", data)
    room = client.get("/v1/worlds/shannon/room").json()
    assert [m["id"] for m in room["showing"]] == ["m-fireworks"]


def test_beats_bring_their_media(client, world):
    up(client, "Storm.mp4", MP4, links="storm-night")
    m = up(client, "Candles.png", PNG)
    data = load_world(world).entities["media"][m["id"]].model_dump(mode="json")
    data["beats"] = ["storm-night:0"]
    store.save_entity(world, "media", data)
    out = client.post("/v1/worlds/shannon/story/arcs/storm-night/play", json={}).json()
    assert out["media"] == [{"id": "m-storm", "type": "video", "links": ["storm-night"]}]
    b = load_world(world)
    assert [x.id for x in media.for_beat(b, "storm-night", 0)] == [m["id"]]


def test_upload_straight_onto_a_beat_and_list_it(client, world):
    m = up(client, "Towel.png", PNG, beats="storm-night:1")
    assert load_world(world).entities["media"][m["id"]].beats == ["storm-night:1"]
    got = client.get("/v1/worlds/shannon/media-list", params={"beat": "storm-night:1"}).json()["media"]
    assert [x["id"] for x in got] == [m["id"]]
    assert client.get("/v1/worlds/shannon/media-list", params={"beat": "storm-night:0"}).json()["media"] == []


def test_playing_room_lists_beats_and_mark_done_returns_beat_media(client, world):
    m = up(client, "Candles.png", PNG, beats="storm-night:0")
    client.post("/v1/worlds/shannon/story/arcs/storm-night/play", json={})
    pl = client.get("/v1/worlds/shannon/room").json()["playing"]
    assert pl["beat"] == 0 and len(pl["beat_list"]) == pl["beats"]
    assert pl["beat_list"][0]["media"] == [{"id": m["id"], "type": "image"}] and not pl["beat_list"][0]["done"]
    out = client.post("/v1/worlds/shannon/story/play/beat-done", json={}).json()
    assert out["media"] == [{"id": m["id"], "type": "image", "links": []}] and out["ended"] is False
    pl = client.get("/v1/worlds/shannon/room").json()["playing"]
    assert pl["beat"] == 1 and pl["beat_list"][0]["done"]


def test_beat_done_without_a_story_is_refused(client):
    assert client.post("/v1/worlds/shannon/story/play/beat-done", json={}).status_code == 409


def test_shutdown_stops_the_world_and_only_runs_a_named_engine_stop(world, tmp_path):
    import time
    stop = tmp_path / "stop.bat"
    stop.write_text("@echo off\r\necho stopped> \"%~dp0stopped.txt\"\r\n", encoding="utf-8")
    s = Settings(worlds_dir=world.parent, profiles_dir=PROFILES, default_user="player",
                 memory_worker=False, engine_stop=str(stop))
    app = create_app(s)
    exited = []
    app.state.exit = lambda: exited.append(True)
    c = TestClient(app)
    assert c.get("/v1/shutdown").json() == {"engine": True}
    assert c.post("/v1/shutdown", json={"engine": False}).json()["engine"] is False
    assert not (tmp_path / "stopped.txt").exists()
    assert c.post("/v1/shutdown", json={"engine": True}).json()["engine"] is True
    assert (tmp_path / "stopped.txt").exists()
    time.sleep(1.2)
    assert len(exited) == 2

    plain = TestClient(create_app(Settings(worlds_dir=world.parent, profiles_dir=PROFILES, memory_worker=False)))
    plain.app.state.exit = lambda: None
    assert plain.get("/v1/shutdown").json() == {"engine": False}


def test_room_panels_show_the_place_and_each_person(client, world):
    up(client, "Master bedroom.png", PNG, links="master-bedroom")
    up(client, "Home outside.png", PNG, links="home")
    up(client, "Rain on the window.mp4", MP4, links="master-bedroom")
    up(client, "Shannon bright bodysuit.png", PNG, links="shannon", mood="bright", outfit="bodysuit")
    up(client, "Shannon in bed.png", PNG, links="shannon,master-bedroom")
    up(client, "Shannon at the mall.png", PNG, links="shannon,shopping-mall")
    up(client, "Shannon waves.mp4", MP4, links="shannon")
    port = world / "characters" / "shannon" / "portraits" / "calm"
    port.mkdir(parents=True)
    (port / "lace-set.png").write_bytes(PNG)
    room = client.get("/v1/worlds/shannon/room").json()
    assert room["location"]["id"] == "master-bedroom"
    place = room["panels"]["place"]
    # this room first (its backdrop leading), then the house around it, clips apart
    assert [(m["id"], m["group"]) for m in place] == [
        ("m-master-bedroom", "here"), ("m-rain-on-the-window", "video"), ("m-home-outside", "around")]
    people = room["panels"]["people"]
    assert "player" not in people and "shannon" in people
    got = {(m["id"], m["group"]) for m in people["shannon"]}
    assert ("m-shannon-bright-bodysuit", "outfit") in got
    assert ("m-shannon-in-bed", "scene") in got
    assert ("m-shannon-waves", "video") in got
    assert not any(i == "m-shannon-at-the-mall" for i, _ in got)      # her somewhere else
    lace = next(m for m in people["shannon"] if m["id"] == "portrait:lace-set")
    assert client.get(lace["url"]).content == PNG


def test_keyword_clips_only_come_up_where_they_belong(client, world):
    up(client, "Pool clip.mp4", MP4, links="lucia,pool", keywords="swim")
    up(client, "Bed clip.mp4", MP4, links="shannon,master-bedroom", keywords="cuddle")
    b = load_world(world)
    assert [m.id for m in media.for_words(b, "a cuddle?", location="master-bedroom", present=["player", "shannon"])] == ["m-bed-clip"]
    assert media.for_words(b, "a swim?", location="master-bedroom", present=["player", "shannon"]) == []
    assert media.for_words(b, "a cuddle?", location="kitchen", present=["player", "shannon"]) == []
    assert [m.id for m in media.for_words(b, "a swim?")] == ["m-pool-clip"]     # no place given: anywhere
