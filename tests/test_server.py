import httpx
import pytest
from fastapi.testclient import TestClient

from tests.conftest import PROFILES
from kworld.config import ROOT, Settings, load_model_profile
from kworld.llm import ModelClient, ModelError
from kworld.server import create_app


@pytest.fixture
def client(world):
    s = Settings(worlds_dir=world.parent, profiles_dir=PROFILES, default_user="player", memory_worker=False)
    return TestClient(create_app(s))


def test_health_and_worlds(client):
    assert client.get("/health").json()["ok"]
    ws = client.get("/v1/worlds").json()
    assert ws[0]["id"] == "shannon" and ws[0]["ok"]


def test_world_has_sydney_time(client):
    w = client.get("/v1/worlds/shannon").json()
    assert w["now"].endswith(("+11:00", "+10:00"))


def test_profiles_list_users_and_models(client):
    p = client.get("/v1/profiles").json()
    assert p["users"][0]["character"] == "player"
    assert {"local", "llama-server", "runpod"} <= set(p["models"])


def test_entity_round_trip_and_validation(client):
    r = client.get("/v1/worlds/shannon/location/master-bedroom").json()
    assert r["path"] == ["shannon-world", "home", "master-bedroom"]
    assert set(r["present"]) == {"shannon", "player"}
    ok = client.put("/v1/worlds/shannon/item/lamp", json={"name": "Lamp", "at": "master-bedroom"})
    assert ok.status_code == 200 and ok.json()["problems"] == []
    bad = client.put("/v1/worlds/shannon/item/rug", json={"name": "Rug", "colour": "red"})
    assert bad.status_code == 422
    dangling = client.put("/v1/worlds/shannon/item/rug", json={"name": "Rug", "at": "nowhere"})
    assert "does not exist" in dangling.json()["problems"][0]
    assert client.get("/v1/worlds/shannon/validate").json()["ok"] is False
    assert client.post("/v1/worlds/shannon/undo").status_code == 200
    assert client.get("/v1/worlds/shannon/validate").json()["ok"] is True


def test_persona_edit(client):
    assert client.put("/v1/worlds/shannon/character/john/persona", json={"text": "# John\n\nLoud laugh."}).status_code == 200
    assert "Loud laugh" in client.get("/v1/worlds/shannon/character/john").json()["persona"]


def test_search(client):
    assert any(r["id"] == "lucia" for r in client.get("/v1/worlds/shannon/search", params={"q": "Lucia"}).json())


def test_clock_skip(client):
    before = client.get("/v1/worlds/shannon").json()["now"]
    r = client.post("/v1/worlds/shannon/clock", json={"do": "skip", "minutes": 120}).json()
    assert r["clock"]["paused_at"].startswith("2026-12-10T23:00")
    assert r["now"] > before


def test_unknown_world_and_kind(client):
    assert client.get("/v1/worlds/nope").status_code == 404
    assert client.get("/v1/worlds/shannon/spaceship").status_code == 404


def test_model_client_against_a_fake_server():
    loading = 0

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "gemma-4-26b"}]})
        if request.url.path == "/health":
            return httpx.Response(loading or 200, json={})
        body = request.read().decode()
        assert '"top_k"' in body  # llamacpp dialect
        return httpx.Response(200, json={"choices": [{"message": {"content": "hi"}}]})

    s = Settings(profiles_dir=PROFILES)
    c = ModelClient(load_model_profile(s, "llama-server"), transport=httpx.MockTransport(handler))
    assert c.ping()["models"] == ["gemma-4-26b"]
    assert c.chat([{"role": "user", "content": "hello"}]) == "hi"
    loading = 503       # llama-server lists its models before it can use them
    with pytest.raises(ModelError, match="loading"):
        c.ping()


def test_model_client_reports_a_dead_server():
    def handler(request):
        raise httpx.ConnectError("refused")

    c = ModelClient(load_model_profile(Settings(profiles_dir=PROFILES), "local"),
                    transport=httpx.MockTransport(handler))
    with pytest.raises(ModelError):
        c.ping()
    with pytest.raises(ModelError):
        c.chat([{"role": "user", "content": "x"}])
