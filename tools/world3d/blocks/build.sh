#!/bin/sh
# Bake every block: build.sh <out folder> [size] [samples] [how many at once]
cd "$(dirname "$0")" || exit 1
python3 -c "import json;[print(b['id']) for b in json.load(open('../../../ui/src/blockmap/neighbourhood.json'))['blocks']]" |
  xargs -P "${4:-2}" -I{} sh -c 'python3 -W ignore bake.py {} "$0" "$1" "$2" | grep triangles' "$1" "${2:-2048}" "${3:-24}"
