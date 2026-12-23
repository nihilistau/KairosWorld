#!/bin/sh
# Opens Kairos-World at http://127.0.0.1:8830 and starts its model engine in the background.
cd "$(dirname "$0")"
PY=.venv/bin/python
[ -x "$PY" ] || PY=python3
exec "$PY" -m kworld serve --engine --open "$@"
