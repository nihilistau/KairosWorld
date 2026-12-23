"""A pretend internet for setup: Hugging Face and GitHub listings, the files behind them, and an
"engine" small enough to run in a test. Nothing here opens a connection to anywhere.

    python tests/fake_hub.py <folder of a fresh copy> [port]    try the first run by hand with it
"""
from __future__ import annotations

import functools
import hashlib
import io
import json
import re
import sys
import tarfile
import time
from pathlib import Path

ENGINE = '''#!%s
import json, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port = int(sys.argv[sys.argv.index("--port") + 1])
SAID = "Oh, there you are. I was just about to put the kettle on."
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, body, kind="application/json"):
        self.send_response(200); self.send_header("content-type", kind); self.send_header("content-length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        self.out(json.dumps({"data": [{"id": "pretend-model"}]}).encode())
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        if body.get("stream"):
            parts = [json.dumps({"choices": [{"delta": {"content": w + " "}}]}) for w in SAID.split()]
            self.out("".join("data: %%s\\n\\n" %% p for p in parts + ["[DONE]"]).encode(), "text/event-stream")
        else:
            self.out(json.dumps({"choices": [{"message": {"content": SAID}}]}).encode())
print("listening on", port, flush=True)
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
''' % sys.executable


def _tar(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name, text in files.items():
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(text.encode()), 0o755
            tf.addfile(info, io.BytesIO(text.encode()))
    return buf.getvalue()


class Hub:
    """transport() answers the listings, stream() the downloads (with Range, so a pause resumes)."""

    def __init__(self, model_bytes: int = 200_000, slow: float = 0.0):
        self.model = b"GGUF" + bytes(model_bytes)
        self.engine = _tar({"llama-b1/llama-server": ENGINE, "llama-b1/LICENSE": "MIT"})
        self.slow, self.down, self.fetched = slow, False, []

    def resolve(self, host, port):
        return [(2, 1, 6, "", ("140.82.112.3", 443))]

    def transport(self, url, headers):
        from kworld.setup.net import CatalogueError
        if self.down:
            raise CatalogueError("network error: no route")
        if "/api/models/" in url:
            repo = re.search(r"/api/models/([^/]+/[^/]+)/", url).group(1)
            rows = [{"type": "file", "path": "README.md", "size": 5},
                    {"type": "file", "path": f"{repo.split('/')[1].lower()}-mmproj-q4_0.gguf", "size": 9, "lfs": {"oid": "0" * 64, "size": 9}},
                    {"type": "file", "path": f"{repo.split('/')[1]}-q4_0.gguf", "size": len(self.model),
                     "lfs": {"oid": hashlib.sha256(self.model).hexdigest(), "size": len(self.model)}}]
            return 200, {}, json.dumps(rows).encode()
        rows = [{"name": n, "size": len(self.engine), "digest": "sha256:" + hashlib.sha256(self.engine).hexdigest(),
                 "browser_download_url": f"https://github.com/ggml-org/llama.cpp/releases/download/b1/{n}"}
                for n in ("llama-b1-bin-ubuntu-x64.tar.gz", "llama-b1-bin-ubuntu-vulkan-x64.tar.gz")]
        return 200, {}, json.dumps([{"tag_name": "b1", "assets": rows}]).encode()

    def stream(self, url, headers):
        self.fetched.append((url, headers.get("Range", "")))
        data = self.model if "huggingface" in url else self.engine
        m = re.match(r"bytes=(\d+)-", headers.get("Range", ""))
        start = int(m.group(1)) if m else 0
        hdrs = {"content-length": str(len(data) - start)}
        if m:
            hdrs["content-range"] = f"bytes {start}-{len(data) - 1}/{len(data)}"
        return (206 if m else 200), hdrs, _Slow(data[start:], self.slow)

    def attach(self, installer):
        from kworld.setup import download
        from kworld.setup.net import Net
        installer.net = Net(transport=self.transport, resolve=self.resolve)
        installer.fetch = functools.partial(download.download, transport=self.stream, resolve=self.resolve)
        return installer


class _Slow(io.BytesIO):
    def __init__(self, data, wait):
        super().__init__(data)
        self.wait = wait

    def read(self, n=-1):
        time.sleep(self.wait)
        return super().read(min(n, 65536) if self.wait and n and n > 0 else n)


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(root))
    import uvicorn

    from kworld.config import load_settings
    from kworld.server import create_app
    app = create_app(load_settings())
    Hub(model_bytes=30_000_000, slow=0.04).attach(app.state.installer)
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[2]) if len(sys.argv) > 2 else 8830, log_level="warning")


if __name__ == "__main__":
    main()
