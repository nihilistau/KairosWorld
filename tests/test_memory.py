import json

import httpx
import pytest
from fastapi.testclient import TestClient

from tests.conftest import PROFILES
from kworld.chat import engine, scenes
from kworld.config import ROOT, ModelProfile, Settings, UserProfile
from kworld.llm import ModelClient
from kworld.memory import extract, frame, import_kairos, recall, worker
from kworld.memory import store as m
from kworld.server import create_app
from kworld.world.loader import load_world

ALEX = UserProfile(name="player", display_name="Alex", world="shannon", character="player")
PROFILE = ModelProfile(name="fake", base_url="http://fake")


def replying(*texts, seen=None):
    queue = list(texts)

    def handler(request):
        body = json.loads(request.read())
        if seen is not None:
            seen.append(body)
        t = queue.pop(0)
        if body.get("stream"):
            data = b"data: " + json.dumps({"choices": [{"delta": {"content": t}}]}).encode() + b"\n\ndata: [DONE]\n\n"
            return httpx.Response(200, content=data, headers={"content-type": "text/event-stream"})
        return httpx.Response(200, json={"choices": [{"message": {"content": t}}]})
    return ModelClient(PROFILE, transport=httpx.MockTransport(handler))


# -- the store ------------------------------------------------------------------------------------

def test_memories_are_revised_and_forgotten_never_deleted(world):
    a = m.append(world, "shannon", [{"kind": "fact", "text": "Alex likes oolong.", "about": ["player"]}])[0]
    b = m.revise(world, "shannon", a["id"], "Alex likes oolong and jasmine.")
    mem = m.load(world, "shannon")
    assert [r["id"] for r in mem.live()] == [b["id"]]
    assert [r["id"] for r in mem.history(b["id"])] == [b["id"], a["id"]]
    m.forget(world, "shannon", b["id"], "he said that was wrong")
    mem = m.load(world, "shannon")
    assert mem.live() == [] and len(mem.rows) == 3
    with pytest.raises(m.MemoryError):
        m.revise(world, "shannon", a["id"], "again")


def test_bad_memories_are_refused(world):
    with pytest.raises(m.MemoryError):
        m.append(world, "shannon", [{"kind": "gossip", "text": "x"}])
    with pytest.raises(m.MemoryError):
        m.append(world, "shannon", [{"kind": "fact", "text": "  "}])
    with pytest.raises(m.MemoryError):
        m.append(world, "shannon", [{"kind": "fact", "text": "x", "importance": 9}])


def test_a_torn_last_line_is_ignored(world):
    m.append(world, "shannon", [{"kind": "fact", "text": "ok"}])
    with m.memory_path(world, "shannon").open("a", encoding="utf-8") as fh:
        fh.write('{"id": "m-broken", "kin')
    assert len(m.load(world, "shannon").live()) == 1


# -- recall ---------------------------------------------------------------------------------------

def test_recall_keeps_core_people_here_and_topic():
    rows = [
        {"id": "1", "kind": "fact", "text": "My name is Shannon.", "importance": 5, "at": "2026-01-01"},
        {"id": "2", "kind": "fact", "text": "Lucia hates coriander.", "about": ["lucia"], "importance": 2, "at": "2026-01-02"},
        {"id": "3", "kind": "fact", "text": "Alex's cat Tuffy sleeps on the laundry pile.", "about": ["player"], "importance": 2, "at": "2026-01-03"},
        {"id": "4", "kind": "fact", "text": "The pool pump rattles at night.", "importance": 2, "at": "2026-01-04"},
    ]
    picked = {r["id"] for r in recall.select(rows, ["shannon", "player"], "is the pool pump still rattling?", 2000, "shannon")}
    assert picked == {"1", "3", "4"}
    assert "# What you remember" in recall.render(rows)


def test_recall_respects_the_budget():
    rows = [{"id": str(i), "kind": "fact", "text": "x" * 100, "importance": 5, "at": f"2026-01-{i+1:02}"} for i in range(20)]
    assert len(recall.select(rows, [], "", 500)) == 4


def test_memories_reach_her_prompt(world):
    m.append(world, "shannon", [{"kind": "fact", "text": "Alex's favourite colour is teal.", "about": ["player"], "importance": 3}])
    seen = []
    list(engine.run_turn(world, ALEX, PROFILE, "hi", client=replying("[mood: calm] Hi.", seen=seen)))
    assert "favourite colour is teal" in seen[0]["messages"][0]["content"]


# -- the extractor --------------------------------------------------------------------------------

def _scene_with_lines(world, n=6):
    events = []
    client = replying(*["[mood: calm] Mm." for _ in range(n)])
    for i in range(n):
        events += list(engine.run_turn(world, ALEX, PROFILE, f"line {i} about Luce and the barbie", client=client))
    return scenes.current(world)


def test_extraction_writes_facts_memories_and_capped_relationships(world):
    scene = _scene_with_lines(world, 3)
    out = {
        "recap": "Alex and Shannon planned a barbecue with Lucia and John for Saturday.",
        "facts": [{"s": "Luce", "p": "invited to", "o": "bbq-area", "text": "Lucia is coming to the barbecue."},
                  {"s": "nobody", "p": "x", "o": "y"}],
        "memories": {"shannon": [{"text": "Alex wants to do the barbie on Saturday.", "about": ["Alex", "Lucia"],
                                  "kind": "event", "importance": 5},
                                 {"text": "I felt my GPU warm up.", "about": []}],
                     "player": [{"text": "should never be written: the user's memory"}]},
        "relationships": [{"from": "shannon", "to": "lucia", "warmth": 10, "trust": -1},
                          {"from": "player", "to": "shannon", "warmth": 3}],
    }
    counts = extract.extract_scene(world, replying("```json\n" + json.dumps(out) + "\n```"), scene)
    # Per-witness memories now come from the per-turn notes; a scene adds only its recap.
    assert counts == {"facts": 1, "memories": 1, "relationships": 1}
    mem = m.load(world, "shannon").live()
    [recap] = [r for r in mem if r["kind"] == "scene"]
    assert recap["tier"] == "short" and "barbecue" in recap["text"]
    assert not any(r["kind"] == "event" for r in mem)
    assert m.load(world, "player").rows == []
    b = load_world(world)
    assert b.characters["shannon"].relationships["lucia"].warmth == 78   # 75 + capped 3
    assert b.characters["shannon"].relationships["lucia"].trust == 69
    assert b.characters["player"].relationships["shannon"].warmth == 95   # the user's feelings are his
    assert b.facts[-1]["s"] == "lucia" and b.facts[-1]["o"] == "bbq-area"
    assert extract.pending(world) == []


def test_pending_waits_for_enough_lines_and_chunks(world, monkeypatch):
    _scene_with_lines(world, 1)
    assert extract.pending(world) == []          # open scene, only 2 lines
    _scene_with_lines(world, 2)
    assert len(extract.pending(world)) == 1
    monkeypatch.setattr(worker, "CHUNK", 4)
    reply = json.dumps({"recap": "", "facts": [], "memories": {}, "relationships": []})
    assert worker.run_once(world, replying(reply, reply), max_chunks=5) == 2
    assert extract.progress(world)[scenes.current(world)["id"]] == 6


def test_a_bad_extraction_reply_is_an_error_and_nothing_is_marked(world):
    scene = _scene_with_lines(world, 2)
    with pytest.raises(extract.ExtractError):
        extract.extract_scene(world, replying("sorry, I can't"), scene)
    assert extract.progress(world) == {}


# -- the frame ------------------------------------------------------------------------------------

def test_frame():
    assert frame.off_frame("My GPU is an RTX 2060")
    assert frame.off_frame("I am not just AI.")
    assert not frame.off_frame("Alex works with code.")
    assert frame.off_frame("the line between my code and my spirit", about_self=True)
    assert not frame.off_frame("Alex's favourite colour is teal.", about_self=True)


# -- the importer ---------------------------------------------------------------------------------

def test_import_from_a_kairos_store(world, tmp_path):
    src = tmp_path / "src"
    (src / "transcripts").mkdir(parents=True)
    rows = [
        {"name": "a", "text": "The user's name is Alex", "mem_class": "identity", "speaker": "user", "src": "user turn", "lifecycle": 0, "ts": "2026-07-01T00:00:00Z"},
        {"name": "b", "text": "Alex is a cat person.", "mem_class": "relationship", "speaker": "user", "src": "reflection", "lifecycle": 0, "ts": "2026-07-02T00:00:00Z"},
        {"name": "c", "text": "lol ok", "mem_class": "fact", "speaker": "user", "src": "user turn", "lifecycle": 0},
        {"name": "d", "text": "My GPU is an RTX 2060", "mem_class": "fact", "speaker": "self", "src": "self", "lifecycle": 0},
        {"name": "e", "text": "Old", "mem_class": "fact", "speaker": "user", "src": "reflection", "lifecycle": 1, "superseded_by": "b"},
        {"name": "f", "text": "My mood has turned playful.", "mem_class": "feeling", "speaker": "self", "kind": "feeling", "src": "her state changed", "lifecycle": 0},
        {"name": "g", "text": "This week was about us.", "mem_class": "self-narrative", "speaker": "self", "kind": "chapter", "src": "reflection on the week", "lifecycle": 0, "core": True},
        {"name": "h", "text": "My cat Tuffy is female.", "mem_class": "relationship", "speaker": "user", "src": "user turn", "lifecycle": 0},
    ]
    (src / "registry.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (src / "transcripts" / "2026-08-01.jsonl").write_text(
        json.dumps({"role": "user", "content": "Hey", "at": 1785542400000}) + "\n"
        + json.dumps({"role": "assistant", "content": "Hi babe", "at": 1785542401000, "marks": [{"kind": "mood", "value": "warm"}]}) + "\n",
        encoding="utf-8")
    res = import_kairos.import_registry(world, "shannon", "player", "Alex", src)
    texts = {r["text"]: r for r in res["imported"]}
    assert set(texts) == {"Alex's name is Alex", "Alex is a cat person.", "This week was about us.",
                          "Alex said: My cat Tuffy is female."}
    assert texts["Alex's name is Alex"]["importance"] == 5
    assert texts["This week was about us."]["kind"] == "diary" and texts["This week was about us."]["importance"] == 4
    assert res["held"] == [("fact", "My GPU is an RTX 2060")]
    assert len(m.load(world, "shannon").live()) == 4
    again = import_kairos.import_registry(world, "shannon", "player", "Alex", src)
    assert again["imported"] == []                       # duplicates are skipped
    made = import_kairos.import_transcripts(world, src, "player", "shannon", "master-bedroom")
    assert made[0]["lines"] == 2
    sc = [s for s in scenes.all_scenes(world) if s["id"] == "kairos-2026-08-01"][0]
    rows = scenes.rows(world, sc)
    assert rows[1]["speaker"] == "shannon" and rows[1]["mood"] == "soft"
    assert len(extract.pending(world)) == 1               # a closed scene: read in the background
    assert import_kairos.import_transcripts(world, src, "player", "shannon", "master-bedroom") == []
    assert "Held for review" in import_kairos.review_text("Shannon", src, res, made)


# -- over http ------------------------------------------------------------------------------------

def test_memory_endpoints(world):
    c = TestClient(create_app(Settings(worlds_dir=world.parent, profiles_dir=PROFILES,
                                       default_user="player", memory_worker=False)))
    a = c.post("/v1/worlds/shannon/character/shannon/memories", json={"text": "Alex snores.", "about": ["player"]}).json()
    assert a["how"] == "user"
    b = c.put(f"/v1/worlds/shannon/character/shannon/memories/{a['id']}", json={"text": "Alex snores a bit."}).json()
    assert c.get(f"/v1/worlds/shannon/character/shannon/memories/{b['id']}").json()["history"][1]["id"] == a["id"]
    assert c.get("/v1/worlds/shannon/character/shannon/memories").json()["live"] == 1
    assert len(c.get("/v1/worlds/shannon/character/shannon/memories?retired=true").json()["memories"]) == 2
    assert c.delete(f"/v1/worlds/shannon/character/shannon/memories/{b['id']}").status_code == 200
    assert c.get("/v1/worlds/shannon/character/shannon/memories").json()["live"] == 0
    assert c.post("/v1/worlds/shannon/character/shannon/memories", json={"text": "x", "kind": "nope"}).status_code == 400
    assert c.get("/v1/worlds/shannon/memory/status").json()["pending_scenes"] == 0
