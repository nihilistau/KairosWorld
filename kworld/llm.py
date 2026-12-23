"""A small client for the model servers a profile can name.

Two wire shapes behind one call shape:

- any OpenAI-compatible chat server (LM Studio, llama-server, vLLM, a RunPod pod);
- the Kairos engine (`dialect = "sp"`): Shannon's own Rust + CUDA sp-daemon, which speaks its
  native `/v1/chat` (a `{"delta"}` event stream) and `/v1/oneshot` (one reply that leaves the
  daemon's resident conversation cache alone).

Retries once on a dropped connection; anything else is the caller's to handle.
"""

from __future__ import annotations

import json
import re
from typing import Any, Iterable

import httpx

from kworld.config import ModelProfile


class ModelError(Exception):
    pass


class ModelClient:
    def __init__(self, profile: ModelProfile, transport: httpx.BaseTransport | None = None):
        self.profile = profile
        headers = {"Content-Type": "application/json"}
        key = profile.api_key()
        if key:
            headers["Authorization"] = f"Bearer {key}"
        self._http = httpx.Client(base_url=profile.base_url, headers=headers,
                                  timeout=profile.timeout_s, transport=transport)

    def close(self) -> None:
        self._http.close()

    @property
    def native(self) -> bool:
        return self.profile.dialect == "sp"

    def ping(self) -> dict[str, Any]:
        """Ask the server which models it has. Raises ModelError when it can't be reached."""
        if self.native:
            try:
                r = self._http.get("/v1/metrics", timeout=10.0)
                r.raise_for_status()
            except httpx.HTTPError as err:
                raise ModelError(f"{self.profile.name}: the Kairos engine at {self.profile.base_url} "
                                 f"is not answering ({err})") from None
            return {"profile": self.profile.name, "base_url": self.profile.base_url, "models": ["kairos-engine"]}
        try:
            if self.profile.dialect == "llamacpp" and self._http.get("/health", timeout=10.0).status_code == 503:
                raise ModelError(f"{self.profile.name}: still loading the model")
            r = self._http.get("/v1/models", timeout=10.0)
            r.raise_for_status()
        except httpx.HTTPError as err:
            raise ModelError(f"{self.profile.name}: {self.profile.base_url} is not answering ({err})") from None
        data = r.json()
        ids = [m.get("id", "") for m in data.get("data", []) if isinstance(m, dict)]
        return {"profile": self.profile.name, "base_url": self.profile.base_url, "models": ids}

    def chat(self, messages: Iterable[dict[str, str]], **overrides: Any) -> str:
        if self.native:
            return self._oneshot(list(messages), **overrides)
        body: dict[str, Any] = {
            "messages": list(messages),
            "temperature": overrides.pop("temperature", self.profile.temperature),
            "max_tokens": overrides.pop("max_tokens", self.profile.max_tokens),
            "stream": False,
        }
        if self.profile.model:
            body["model"] = self.profile.model
        if self.profile.dialect == "llamacpp":
            body.setdefault("top_k", self.profile.extra.get("top_k", 40))
            body.setdefault("repeat_penalty", self.profile.extra.get("repeat_penalty", 1.08))
        body.update(overrides)
        last: Exception | None = None
        for _ in range(2):
            try:
                r = self._http.post("/v1/chat/completions", json=body)
                r.raise_for_status()
                choice = r.json()["choices"][0]
                return (choice.get("message") or {}).get("content") or ""
            except (httpx.ConnectError, httpx.RemoteProtocolError, httpx.ReadError) as err:
                last = err
                continue
            except httpx.HTTPStatusError as err:
                raise ModelError(f"{self.profile.name}: HTTP {err.response.status_code}: {err.response.text[:300]}") from None
            except (KeyError, IndexError, ValueError) as err:
                raise ModelError(f"{self.profile.name}: unexpected reply shape ({err})") from None
        raise ModelError(f"{self.profile.name}: connection failed twice ({last})")

    def _oneshot(self, messages: list[dict[str, str]], **overrides: Any) -> str:
        """The Kairos engine's one-reply call. Falls back to its streaming /v1/chat on an
        engine too old to have /v1/oneshot."""
        p = self.profile
        body = {"messages": messages,
                "temperature": float(overrides.pop("temperature", p.temperature)),
                "max_tokens": int(overrides.pop("max_tokens", p.max_tokens)),
                "deadline_s": max(1.0, p.timeout_s - 5.0)}
        try:
            r = self._http.post("/v1/oneshot", json=body)
            if r.status_code == 404:
                return "".join(stream_chat(self, messages, temperature=body["temperature"],
                                           max_tokens=body["max_tokens"]))
            r.raise_for_status()
            return strip_control(r.json().get("text", ""))
        except httpx.HTTPStatusError as err:
            raise ModelError(f"{p.name}: HTTP {err.response.status_code}: {err.response.text[:300]}") from None
        except httpx.HTTPError as err:
            raise ModelError(f"{p.name}: the Kairos engine at {p.base_url} failed ({err})") from None
        except ValueError as err:
            raise ModelError(f"{p.name}: unexpected reply shape ({err})") from None


# Gemma imitates its own template markers in prose ("<channel|>", "<|think|>"); these never
# reach a person or a store. Ported from Shannon's one door (stream_processor.py).
_CTRL_NAME = r"(?:[a-z]+[_|])*(?:thought|think|channel)(?:s|ing|er)?(?:[_|][a-z]+)*"
_CTRL_PAIR = re.compile(r"<\s*\|?\s*/?\s*(?:" + _CTRL_NAME + r")\s*\|?\s*>.*?<\s*\|?\s*/?\s*(?:"
                        + _CTRL_NAME + r")\s*\|?\s*>", re.S | re.I)
_CTRL_SURFACE = re.compile(r"<[^<>\s]*\|[^<>\s]*>|<\s*\|?\s*/?\s*" + _CTRL_NAME + r"\s*\|?\s*>", re.I)


def strip_control(text: str) -> str:
    return _CTRL_SURFACE.sub("", _CTRL_PAIR.sub("", text or ""))


def _stream_lines(resp: httpx.Response):
    for line in resp.iter_lines():
        line = line.strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            return
        yield data


def _stream_native(client: "ModelClient", messages: list[dict[str, str]], **overrides: Any):
    """The Kairos engine's /v1/chat: `data: {"delta": ...}` lines; `event: kairos` lines carry
    the engine's continuation impulse and are skipped; `{"error"}` is a failed prefill."""
    p = client.profile
    body: dict[str, Any] = {"messages": messages,
                            "temperature": overrides.pop("temperature", p.temperature),
                            "max_tokens": overrides.pop("max_tokens", p.max_tokens),
                            # The engine defaults byte-exact decode ON when the field is absent,
                            # and the Gemma 4 MoE checkpoint refuses it ("SP_BYTEEXACT not
                            # implemented for the expert branch"). Shannon's harness sends false.
                            "byteexact": bool(p.extra.get("byteexact", False))}
    for k in ("top_p", "top_k", "repetition_penalty", "eot_bias"):
        if k in p.extra:
            body[k] = p.extra[k]
    body.update(overrides)
    held = ""
    try:
        with client._http.stream("POST", "/v1/chat", json=body) as resp:
            if resp.status_code >= 400:
                resp.read()
                raise ModelError(f"{p.name}: HTTP {resp.status_code}: {resp.text[:300]}")
            event = "message"
            for line in resp.iter_lines():
                line = line.strip()
                if line.startswith("event:"):
                    event = line[6:].strip()
                    continue
                if not line.startswith("data:"):
                    continue
                data, name, event = line[5:].strip(), event, "message"
                if data == "[DONE]":
                    break
                if name != "message":
                    continue
                try:
                    evt = json.loads(data)
                except ValueError:
                    continue
                if isinstance(evt, dict) and evt.get("error") and not evt.get("delta"):
                    raise ModelError(f"{p.name}: the Kairos engine refused the turn ({evt['error']})")
                piece = evt.get("delta", "") if isinstance(evt, dict) else ""
                if not piece:
                    continue
                # Hold back anything that might be the start of a template marker.
                held += piece
                cut = held.rfind("<")
                if cut >= 0 and ">" not in held[cut:] and len(held) - cut < 24:
                    safe, held = held[:cut], held[cut:]
                else:
                    safe, held = held, ""
                safe = strip_control(safe)
                if safe:
                    yield safe
        rest = strip_control(held)
        if rest:
            yield rest
    except httpx.HTTPError as err:
        raise ModelError(f"{p.name}: the Kairos engine at {p.base_url} failed mid-reply ({err})") from None


def stream_chat(client: "ModelClient", messages: list[dict[str, str]], **overrides: Any):
    """Yield text pieces as the server writes them."""
    import json as _json

    p = client.profile
    if client.native:
        if p.extra.get("stream", True) is False:
            yield client._oneshot(messages, **overrides)
            return
        yield from _stream_native(client, messages, **overrides)
        return
    body: dict[str, Any] = {
        "messages": messages,
        "temperature": overrides.pop("temperature", p.temperature),
        "max_tokens": overrides.pop("max_tokens", p.max_tokens),
        "stream": True,
    }
    if p.model:
        body["model"] = p.model
    if p.dialect == "llamacpp":
        body.setdefault("top_k", p.extra.get("top_k", 40))
        body.setdefault("repeat_penalty", p.extra.get("repeat_penalty", 1.08))
    body.update(overrides)
    try:
        with client._http.stream("POST", "/v1/chat/completions", json=body) as resp:
            if resp.status_code >= 400:
                resp.read()
                raise ModelError(f"{p.name}: HTTP {resp.status_code}: {resp.text[:300]}")
            for data in _stream_lines(resp):
                try:
                    delta = _json.loads(data)["choices"][0].get("delta") or {}
                except (ValueError, KeyError, IndexError):
                    continue
                piece = delta.get("content")
                if piece:
                    yield piece
    except httpx.HTTPError as err:
        raise ModelError(f"{p.name}: {p.base_url} failed mid-reply ({err})") from None
