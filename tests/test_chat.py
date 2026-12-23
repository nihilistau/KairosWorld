import json

import httpx
import pytest
from fastapi.testclient import TestClient

from tests.conftest import PROFILES
from kworld.chat import engine, prompt, scenes
from kworld.config import ROOT, ModelProfile, Settings, UserProfile
from kworld.llm import ModelClient
from kworld.server import create_app
from kworld.world import state
from kworld.world.loader import load_world

ALEX = UserProfile(name="player", display_name="Alex", world="shannon", character="player")
PROFILE = ModelProfile(name="fake", base_url="http://fake")


def sse(*pieces: str) -> bytes:
    out = b""
    for p in pieces:
        out += b"data: " + json.dumps({"choices": [{"delta": {"content": p}}]}).encode() + b"\n\n"
    return out + b"data: [DONE]\n\n"


def fake(replies: list, seen: list | None = None):
    """A model server that streams the next canned reply, and answers non-stream calls too."""
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.read())
        if seen is not None:
            seen.append(body)
        reply = replies.pop(0)
        if body.get("stream"):
            pieces = reply if isinstance(reply, list) else [reply]
            return httpx.Response(200, content=sse(*pieces), headers={"content-type": "text/event-stream"})
        text = "".join(reply) if isinstance(reply, list) else reply
        return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})
    return ModelClient(PROFILE, transport=httpx.MockTransport(handler))


def test_shannon_answers_the_player_and_both_lines_are_kept(world):
    seen: list = []
    client = fake([["[mood: ", "bright] Hey", " you. Coffee?"]], seen)
    events = list(engine.run_turn(world, ALEX, PROFILE, "Morning, gorgeous.", client=client))
    kinds = [e["event"] for e in events]
    assert kinds[0] == "said" and kinds[1] == "speaker" and kinds[-1] == "done"
    assert events[1]["id"] == "shannon"
    streamed = "".join(e["text"] for e in events if e["event"] == "delta")
    assert streamed == "Hey you. Coffee?"
    assert "[mood" not in streamed
    assert events[-1]["mood"] == "bright"
    assert state.character(world, "shannon")["mood"] == "bright"
    rows = scenes.rows(world, scenes.current(world))
    assert [r["speaker"] for r in rows] == ["player", "shannon"]
    system = seen[0]["messages"][0]["content"]
    assert "Alex, your partner" in system and "Master bedroom" in system


def test_history_is_sent_back_with_her_mood(world):
    seen: list = []
    client = fake(["[mood: calm] Hi.", "[mood: soft] Still here."], seen)
    list(engine.run_turn(world, ALEX, PROFILE, "Hi", client=client))
    list(engine.run_turn(world, ALEX, PROFILE, "You there?", client=client))
    msgs = seen[1]["messages"]
    assert [m["role"] for m in msgs] == ["system", "user", "assistant", "user"]
    assert msgs[2]["content"] == "[mood: calm] Hi."


def test_a_reply_that_breaks_the_world_is_asked_for_again(world):
    client = fake(["[mood: calm] As an AI, I don't sleep.", "[mood: smirk] I slept like a rock, thanks."])
    events = list(engine.run_turn(world, ALEX, PROFILE, "Sleep well?", client=client))
    assert any(e["event"] == "replace" for e in events)
    assert events[-1]["row"]["text"] == "I slept like a rock, thanks."
    assert events[-1]["mood"] == "smirk"


def test_her_name_prefix_is_removed(world):
    client = fake([["Shan", "non: ", "[mood: bright] Hi!"]])
    events = list(engine.run_turn(world, ALEX, PROFILE, "Hello", client=client))
    assert events[-1]["row"]["text"] == "Hi!"
    assert "".join(e["text"] for e in events if e["event"] == "delta") == "Hi!"


def test_nobody_to_answer(world):
    import yaml
    p = world / "characters" / "shannon" / "character.yaml"
    d = yaml.safe_load(p.read_text(encoding="utf-8"))
    d["location"] = "kitchen"
    p.write_text(yaml.safe_dump(d), encoding="utf-8")
    events = list(engine.run_turn(world, ALEX, PROFILE, "Anyone?", client=fake([])))
    assert events[-1]["event"] == "error"


def test_a_dead_model_is_an_error_event_not_a_crash(world):
    def handler(request):
        raise httpx.ConnectError("refused")
    client = ModelClient(PROFILE, transport=httpx.MockTransport(handler))
    events = list(engine.run_turn(world, ALEX, PROFILE, "Hi", client=client))
    assert events[-1]["event"] == "error"
    assert scenes.rows(world, scenes.current(world))[-1]["speaker"] == "player"  # his line is kept


def test_a_new_scene_starts_after_a_long_quiet(world):
    from datetime import timedelta
    s = engine.situation(world, ALEX)
    a = scenes.open_scene(world, s.location, s.now)
    scenes.append(world, a, {"at": s.now.isoformat(), "speaker": "player", "text": "x"})
    assert scenes.open_scene(world, s.location, s.now + timedelta(hours=1))["id"] == a["id"]
    b = scenes.open_scene(world, s.location, s.now + timedelta(hours=5))
    assert b["id"] != a["id"]
    assert (world / "story" / "scenes" / "index.jsonl").is_file()


def test_split_mood_and_world_breaks():
    assert prompt.split_mood("[MOOD:+bright] hey") == ("bright", "hey")
    assert prompt.split_mood("[mood: flirty] hey") == (None, "hey")
    assert prompt.split_mood("hey [mood: calm] there") == (None, "hey there")
    assert prompt.breaks_world("Well, as an AI language model...")
    assert prompt.breaks_world("I'm an AI, remember")
    assert not prompt.breaks_world("I said I'd fix the aircon")


def test_room_and_chat_over_http(world, monkeypatch):
    s = Settings(worlds_dir=world.parent, profiles_dir=PROFILES, default_user="player", memory_worker=False)
    app = create_app(s)
    replies = ["[mood: soft] Come here."]
    real = engine.ModelClient
    monkeypatch.setattr(engine, "ModelClient", lambda profile: fake(replies))
    c = TestClient(app)
    room = c.get("/v1/worlds/shannon/room").json()
    assert room["location"]["id"] == "master-bedroom" and room["focus"] == "shannon"
    with c.stream("POST", "/v1/worlds/shannon/chat", json={"text": "Hey"}) as r:
        events = [json.loads(line[5:]) for line in r.iter_lines() if line.startswith("data:")]
    assert events[-1]["event"] == "done"
    room = c.get("/v1/worlds/shannon/room").json()
    assert [r["text"] for r in room["rows"]] == ["Hey", "Come here."]
    assert {p["id"]: p["mood"] for p in room["people"]}["shannon"] == "soft"
    monkeypatch.setattr(engine, "ModelClient", real)


def test_portrait_falls_back(world):
    s = Settings(worlds_dir=world.parent, profiles_dir=PROFILES, memory_worker=False)
    c = TestClient(create_app(s))
    assert c.get("/v1/worlds/shannon/character/john/portrait").status_code == 404
    pdir = world / "characters" / "shannon" / "portraits" / "calm"
    pdir.mkdir(parents=True)
    (pdir / "mesh-top.png").write_bytes(b"\x89PNG fake")
    assert c.get("/v1/worlds/shannon/character/shannon/portrait").status_code == 200
    assert c.get("/v1/worlds/shannon/character/shannon/portrait?mood=bright").status_code == 200
    assert c.get("/v1/worlds/shannon/character/shannon/wardrobe").json()["moods"] == {"calm": ["mesh-top"]}
    assert c.put("/v1/worlds/shannon/character/shannon/state", json={"mood": "nope"}).status_code == 400
