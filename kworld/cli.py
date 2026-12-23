"""Command line: `python -m kworld <command>`.

    serve                  start the gateway (http://127.0.0.1:8830 by default)
                           --engine also brings the model engine up; --open opens the browser
    engine-up              start the default user's model engine if it is not answering
    validate <world>       check a world folder and print every problem
    index <world>          rebuild a world's SQLite index
    ping <model-profile>   check a model server answers
    ask <model-profile> <text>   one chat message, for testing a profile
    probe <world> <model-profile>  consistency probes: do characters hold their ground?
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from kworld.config import ConfigError, load_model_profile, load_settings, user_profiles


def _world_path(settings, name: str) -> Path:
    p = Path(name)
    return p if (p / "world.yaml").is_file() else settings.worlds_dir / name


def _already_up(url: str) -> bool:
    """A second double-click should open the room, not fail because the port is taken."""
    import httpx
    try:
        return "worlds_dir" in httpx.get(url + "health", timeout=2, trust_env=False).json()
    except (httpx.HTTPError, ValueError):
        return False


def _open_when_up(server, url: str) -> None:
    import time
    import webbrowser
    for _ in range(120):
        if server.started:
            webbrowser.open(url)
            return
        time.sleep(0.25)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="kworld", description="Kairos-World")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve")
    s.add_argument("--host")
    s.add_argument("--port", type=int)
    s.add_argument("--engine", action="store_true", help="start the model engine too, in the background")
    s.add_argument("--open", action="store_true", help="open the room in the browser once it is up")
    sub.add_parser("engine-up").add_argument("--user", default="")
    sub.add_parser("validate").add_argument("world")
    sub.add_parser("index").add_argument("world")
    sub.add_parser("ping").add_argument("profile")
    im = sub.add_parser("import-kairos", help="import a Kairos/Shannon companion's memories and transcripts")
    im.add_argument("world")
    im.add_argument("character")
    im.add_argument("source", help="the companion's memory folder, e.g. path/to/var/memory")
    im.add_argument("--user", default="player", help="the user's character id")
    im.add_argument("--location", default=None, help="where imported transcript scenes happened")
    im.add_argument("--dry-run", action="store_true")
    im.add_argument("--force", action="store_true", help="import again even if done before")
    ex = sub.add_parser("extract", help="run the memory extractor over pending scenes now")
    ex.add_argument("world")
    ex.add_argument("profile")
    ex.add_argument("--chunks", type=int, default=5)
    sub.add_parser("bonds", help="how everyone sees everyone now: the file, the moment, and why").add_argument("world")
    pr = sub.add_parser("probe", help="run the consistency probes: do characters hold their ground?")
    pr.add_argument("world")
    pr.add_argument("profile")
    pr.add_argument("--file", default=None, help="probe file (default probes/<world>.yaml)")
    pr.add_argument("--variants", default="off,rules,model", help="any of off, rules, model")
    pr.add_argument("--only", default="", help="comma-separated probe ids")
    a = sub.add_parser("ask")
    a.add_argument("profile")
    a.add_argument("text")
    args = ap.parse_args(argv)
    settings = load_settings()

    if args.cmd == "engine-up":
        from kworld.engine_launch import ensure_engine
        return ensure_engine(settings, args.user)

    if args.cmd == "serve":
        import threading
        import webbrowser

        import uvicorn

        from kworld.server import create_app
        from kworld.setup.first_run import needed
        app = create_app(settings)
        server = uvicorn.Server(uvicorn.Config(app, host=args.host or settings.host, port=args.port or settings.port))
        app.state.server = server       # so Shut down can stop it cleanly
        url = f"http://127.0.0.1:{args.port or settings.port}/"
        if args.open and _already_up(url):
            print(f"Kairos-World is already running at {url}")
            webbrowser.open(url)
            return 0
        if args.engine and settings.default_user in user_profiles(settings) and not needed(settings):
            app.state.start_engine()
        if args.open:
            threading.Thread(target=_open_when_up, args=(server, url), daemon=True).start()
        server.run()
        return 0

    if args.cmd in ("validate", "index"):
        from kworld.world.index import rebuild_index
        from kworld.world.loader import load_world
        b = load_world(_world_path(settings, args.world))
        for p in b.problems:
            print(p)
        counts = ", ".join(f"{n} {k}s" for k, n in b.counts().items())
        print(f"{'OK' if b.ok else 'NOT OK'}: {b.path} ({counts})")
        if args.cmd == "index" and b.world is not None:
            print(f"index: {rebuild_index(b)}")
        return 0 if b.ok else 1

    if args.cmd == "import-kairos":
        from kworld.memory import import_kairos as ik
        from kworld.memory import store as mstore
        from kworld.world.loader import load_world
        wdir = _world_path(settings, args.world)
        b = load_world(wdir)
        if args.character not in b.characters or args.user not in b.characters:
            print("unknown character or user in that world", file=sys.stderr)
            return 2
        if not args.force and any(str(m.get("by", "")).startswith("kairos:") for m in mstore.load(wdir, args.character).rows):
            print("already imported; use --force to import again (duplicates are skipped)", file=sys.stderr)
            return 1
        src = Path(args.source)
        user_name = b.characters[args.user].name
        res = ik.import_registry(wdir, args.character, args.user, user_name, src, dry_run=args.dry_run)
        loc = args.location
        tr = ik.import_transcripts(wdir, src, args.user, args.character, loc or b.world.start_location,
                                   b.world.clock.timezone, dry_run=args.dry_run)
        review = ik.review_text(b.characters[args.character].name, src, res, tr)
        if not args.dry_run:
            rp = wdir / "characters" / args.character / "memory" / "import-review.md"
            rp.parent.mkdir(parents=True, exist_ok=True)
            rp.write_text(review, encoding="utf-8")
            print(f"review: {rp}")
        print(review.split("## Left out")[0])
        return 0

    if args.cmd == "bonds":
        from kworld.life import bonds
        from kworld.world import clock as wclock
        from kworld.world.loader import load_world
        wdir = _world_path(settings, args.world)
        base = load_world(wdir)
        now = wclock.world_now(base.world.clock)
        eff = bonds.effective(load_world(wdir), wdir, now)
        for cid, c in base.characters.items():
            for oid, r in c.relationships.items():
                e = eff.characters[cid].relationships.get(oid, r)
                moved = (e.warmth, e.trust) != (r.warmth, r.trust)
                print(f"{c.name:>8} -> {oid:<8} warmth {r.warmth:>3}{f' now {e.warmth}' if moved else ''}"
                      f"  trust {r.trust:>3}{f' now {e.trust}' if moved else ''}"
                      + (f"  | {e.tension}" if e.tension and e.tension != r.tension else ""))
        return 0

    if args.cmd == "probe":
        from kworld import probes
        try:
            profile = load_model_profile(settings, args.profile)
        except ConfigError as err:
            print(err, file=sys.stderr)
            return 2
        wdir = _world_path(settings, args.world)
        pf = Path(args.file) if args.file else Path(__file__).resolve().parents[1] / "probes" / f"{wdir.name}.yaml"
        variants = [v for v in args.variants.split(",") if v in probes.VARIANTS]
        only = [x for x in args.only.split(",") if x] or None
        probes.run(wdir, profile, pf, variants, only)
        return 0

    from kworld.llm import ModelClient, ModelError
    if args.cmd == "extract":
        from kworld.memory import worker
        from kworld.memory.extract import ExtractError
        try:
            client = ModelClient(load_model_profile(settings, args.profile))
        except ConfigError as err:
            print(err, file=sys.stderr)
            return 2
        try:
            n = worker.run_once(_world_path(settings, args.world), client, max_chunks=args.chunks)
            print(f"ran {n} chunk(s): {worker.status()}")
            return 0
        except ExtractError as err:
            print(err, file=sys.stderr)
            return 1
        finally:
            client.close()
    try:
        client = ModelClient(load_model_profile(settings, args.profile))
    except ConfigError as err:
        print(err, file=sys.stderr)
        return 2
    try:
        if args.cmd == "ping":
            info = client.ping()
            print(f"{info['profile']} at {info['base_url']}: {', '.join(info['models']) or '(no models listed)'}")
        else:
            print(client.chat([{"role": "user", "content": args.text}]))
        return 0
    except ModelError as err:
        print(err, file=sys.stderr)
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
