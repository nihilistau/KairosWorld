#!/bin/sh
# Installs Kairos-World in this folder (Linux and Mac). Safe to run again.
#   ./install.sh [--no-start]
set -e
cd "$(dirname "$0")"

PY=
for p in python3.13 python3.12 python3.11 python3; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then PY=$p; break; fi
done
if [ ! -x .venv/bin/python ]; then
  if [ -z "$PY" ]; then
    echo "Python 3.11 or newer is needed. On Ubuntu or Debian: sudo apt install python3 python3-venv. On a Mac: https://www.python.org/downloads/"
    exit 1
  fi
  echo "Setting up Python ($PY)"
  "$PY" -m venv .venv || { rm -rf .venv; echo "Python's venv part is missing. On Ubuntu or Debian: sudo apt install python3-venv"; exit 1; }
fi
.venv/bin/python -m pip install --disable-pip-version-check --quiet -e .

if [ ! -f ui/dist/index.html ]; then
  if ! command -v npm >/dev/null 2>&1; then
    echo "Node.js is needed to build the interface once: https://nodejs.org. A release download has it built already."
    exit 1
  fi
  echo "Building the interface"
  (cd ui && npm ci --no-fund --no-audit && npm run build)
fi

echo "Installed. Open it any time with ./kworld.sh"
[ "$1" = "--no-start" ] || exec ./kworld.sh
