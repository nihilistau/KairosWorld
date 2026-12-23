#!/bin/sh
# Bake every place into the game: ./build.sh          or only some: ./build.sh library campus_cafe
# Needs: pip install bpy numpy scipy pillow pyoidn meshoptimizer
# SAMPLES (24) sets how clean the light is, SIZE its picture's side, KEEP where unfinished light is kept (a stopped bake goes on).
set -e
cd "$(dirname "$0")"
root=../../..
export KEEP="${KEEP:-$(cd $root && pwd)/var/bake}"
[ $# -gt 0 ] || set -- $(grep -l '^ID = ' *.py | sed 's/\.py$//')
for place; do
  case $place in library|shopping_mall|shannon_world|university|john_lucia_home) size=3072 ;; *) size=2048 ;; esac
  echo "== $place"
  python bake.py "$place" $root/ui/public/areas "${SIZE:-$size}" "${SAMPLES:-24}"
done
