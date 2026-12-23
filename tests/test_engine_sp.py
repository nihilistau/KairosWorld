"""The Kairos engine (sp-daemon) wire: native /v1/chat stream and /v1/oneshot."""

import json

import httpx

from tests.conftest import PROFILES
from kworld.config import ModelProfile, ROOT, Settings, load_model_profile, load_user_profile
from kworld.llm import ModelClient, stream_chat, strip_control

SP = ModelProfile(name="kairos", base_url="http://engine", dialect="sp")


def client(handler):
    return ModelClient(SP, transport=httpx.MockTransport(handler))


def test_stream_reads_deltas_and_skips_kairos_events():
    def handler(req):
        assert req.url.path == "/v1/chat"
        body = json.loads(req.content)
        assert body["messages"][0]["content"] == "hi"
        assert body["byteexact"] is False   # the MoE checkpoint refuses the engine's ON default
        sse = ('data: {"delta": "Hel", "chat_id": 1}\n\n'
               'data: {"delta": "lo<chan"}\n\n'
               'data: {"delta": "nel|> there"}\n\n'
               'event: kairos\ndata: {"margin": -3}\n\n'
               'data: [DONE]\n\n')
        return httpx.Response(200, text=sse, headers={"content-type": "text/event-stream"})
    out = "".join(stream_chat(client(handler), [{"role": "user", "content": "hi"}]))
    assert out == "Hello there"


def test_oneshot_for_plain_calls():
    def handler(req):
        assert req.url.path == "/v1/oneshot"
        return httpx.Response(200, json={"text": "<|think|>hmm<channel|>Fine.", "ms": 3})
    assert client(handler).chat([{"role": "user", "content": "x"}]) == "Fine."


def test_error_event_is_a_model_error():
    import pytest
    from kworld.llm import ModelError

    def handler(req):
        return httpx.Response(200, text='data: {"error": "prefill too long"}\n\n')
    with pytest.raises(ModelError):
        "".join(stream_chat(client(handler), [{"role": "user", "content": "x"}]))


def test_profile_and_default():
    s = Settings(profiles_dir=PROFILES)
    p = load_model_profile(s, "kairos")
    assert p.dialect == "sp" and p.base_url.endswith(":3000")
    assert load_user_profile(s, "player").model == "kairos"
    assert strip_control("a<channel|>b") == "ab"
