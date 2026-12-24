# source tools/world3d/env.sh      paths and one-line helpers for the 3D house
# First time: uv venv --python 3.13 ~/w3d/.venv && uv pip install --python ~/w3d/.venv/bin/python bpy==5.3.1 pillow scikit-image
#             (cd tools/world3d && npm install) && (cd ui && npm install)
# Reference paintings go in $KW3D_REF as m-<place>.jpg (they live in the world's media folder, not in git).
export KW="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export KW3D_HOME="${KW3D_HOME:-$HOME/w3d}" PYTHONPATH="$KW"
export KW3D_CACHE="$KW3D_HOME/cache" KW3D_OUT="$KW3D_HOME/out" KW3D_REF="$KW3D_HOME/ref"
kwpy() { ( cd "$KW3D_HOME" && .venv/bin/python "$@" ); }
kw() { ( set -o pipefail; kwpy -m kw3d "$@" 2>&1 | { grep -v "^Fra\|^$\|render  \|INFO\|^ERROR\|^Info" || true; } ); }
kwcmp() { kwpy -m kw3d.compare "$KW3D_REF/m-$1.jpg" "$KW3D_OUT/$1/${2:-preview}.png" "$KW3D_OUT/$1/${3:-compare}.jpg"; }
pack() { cp "$KW3D_OUT/$1/place.glb" "/tmp/pk-$1.glb" && node "$KW/pack.mjs" "/tmp/pk-$1.glb" "$KW3D_OUT/$1/packed.glb" 2>&1 | grep "MB\|rror"; }
packlite() { cp "$KW3D_OUT/$1/place.glb" "/tmp/pk-$1.glb" && node "$KW/pack.mjs" "/tmp/pk-$1.glb" "$KW3D_OUT/$1/lite.glb" --lite 2>&1 | grep "MB\|rror"; }
# shot <place> [as=name] [yaw= pitch= zoom= cam= people=id:spot shape=open:1,blink:0.5 clip= open=1 size=WxH]; with no `as`, also compares with the painting
shot() {
  local p=$1 n=app a rest=(); shift
  for a in "$@"; do case $a in as=*) n=${a#as=};; *) rest+=("$a");; esac; done
  node "$KW/view/shot.mjs" "$p" "$KW3D_OUT/$p/$n.png" "${rest[@]}" || return 1
  if [ "$n" = app ] && [ -f "$KW3D_REF/m-$p.jpg" ]; then kwcmp "$p" app app-compare; else echo "$KW3D_OUT/$p/$n.png"; fi
}
