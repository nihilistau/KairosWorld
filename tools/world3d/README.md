# The 3D house

The house of the starting world, modelled by hand (in code) to match the paintings in the world's media.
Blender runs as a Python module, bakes the lamplight into each model, and the app draws it live.

```
kw3d/core.py      scene, materials, boxes/lathes/tubes/sheets, lights, the painter's camera, spots
kw3d/tex.py       painted textures (plaster, timber, linen, stone, tiles, city at night ...)
kw3d/cloth.py     simulated cloth: pillows, bedding, throws, covers (cached)
kw3d/props.py     what several rooms share: black desk lamp, books, pictures, curtains, windows, room shell, candles
kw3d/build.py     preview, bake, export
kw3d/solve.py     finds the painter's camera from points you can see
kw3d/compare.py   painting beside render
places/<id>.py    one file per place, with build()
people/           the avatars
plan.json         the floor plan: size of each place, where it sits in the house, how it is turned, `open` if it has no walls
pack.mjs          squeezes a baked GLB (WebP, meshopt); --lite makes the miniature's copy
view/shot.mjs     photographs the app's own 3D view, headless
```

## One round

```bash
source tools/world3d/env.sh   # paths, and the helpers below (first-time setup is at its top)
kw preview kitchen            # Cycles from the painter's spot, seconds   -> out/kitchen/preview.png
kwcmp kitchen                 # painting beside it                        -> out/kitchen/compare.jpg
kw bake kitchen --draft && pack kitchen && shot kitchen   # what the app shows -> out/kitchen/app-compare.jpg
shot kitchen as=side yaw=0.35  # other angles: yaw, pitch, zoom, or cam=x,y,z,lx,ly,lz,fov (three.js axes)
kw bake kitchen && pack kitchen && packlite kitchen       # the real thing: 2048 lightmap
```

`compare` sheets hold: painting | render, then half-and-half overlay | light difference (red = render
too bright, blue = too dark).

## Into the app

```bash
python tools/world3d/publish.py [ids ...] [--world shannon]    # with the app's Python, not Blender's
```

copies whatever is packed into `worlds/<world>/scene3d/` and lists it in its `scene.yaml` (through the
store, so it is logged). A listed place shows up in two separate views:

- the **location view** (the world panel): the full model, in place of the location's pictures, with
  the avatars in it;
- the **Map's miniature**: the `--lite` copies cut down to 1 m walls on a plinth, with lawn between them and
  a little standing figure for everyone (`ui/src/world3d/miniature.js`; it picks out walls, fittings and
  lawns by material name, so keep names like `wall`, `window-frame`, `lawn`). `shot house` photographs it.

A place that isn't listed keeps its pictures and shows as a button under the miniature. Add `?debug3d=1` to the
room's address to reach the engine from the console as `document.querySelector('.view3d canvas').world3d`.

## Space

- A place's own space (Blender: Z up, metres): origin in the middle of the floor, the painting's back
  wall at +Y, its right-hand wall at +X, the painter toward -Y. In the app that is x, z up as y, -y as z.
- `plan.json` fixes each place's floor size `[W along X, D along Y]`. Fill the floor to that size: rooms
  sit wall to wall in the miniature. The painter may stand outside the room (walls are one-sided).
- Everything the painting shows beyond the place itself (neighbours' houses, the city, the pool seen
  from the patio) is `part='vista'`. Ceilings, roofs and outside walls that would hide the inside from
  above are `part='shell'`. The miniature hides both.

## Light

- `ambient(colour, strength)` is the soft fill. It passes through walls and ceilings (`ghost`), so
  shadows never go black, as in the paintings.
- Lamps are real `spot`/`point` lights; `area` panels stand in for window light and bounce.
- `clean=2` with vertex light smooths the bake's grain on one large soft thing (the car cover in `kw3d/cover.py`).
- Baked: `light='map'` (default) goes in the lightmap; `light='vertex'` into vertex colours, right for
  leaves and small things with many faces (needs enough vertices to hold a gradient); `light='none'` is
  for things that glow or are see-through.
- Shadows and light come only from the bake: move something and it has to be baked again.
- Both views use plain sRGB with no tone mapping, so a colour picked off the painting (after allowing
  for light) can be used as is.

## Things that move, and ways out

The app walks people through the places, so what opens or can be used is marked in `build()`:
`movable(objs, name, motion, at, amount, axis)` keeps a door, slider, drawer or tap as a part of its own with its
origin on the hinge or track; `way_out(place, at, facing, part)` marks a doorway; `usable(what, at, facing, part)` marks a
tap, lamp, stove ... They travel as `extras.kw` on nodes of the GLB: `{part, motion, axis, amount, open}`, `{exit, part}`,
`{use, part}`. The lamps themselves are listed under `lights` in place.json.

## People and their movements

```bash
kwpy -m people.make <id>                        # the whole person -> out/people/<id>.glb (keep each under about 6 MB)
kwpy -m people.make <id> --raw                  # also keeps the unsqueezed copy, which the next line works on
kwpy -m people.make <id> --clips[=walk,wave]    # only the movements again: a minute or two
shot kitchen people=<id>:hob clip=wave t=1.2    # any moment of any clip, in a place
```

What they can change into is made after that, a file for each (two or three minutes; a list of names makes several):

```
kwpy -m people.outfits <id> sundress robe       # -> out/wardrobe/<id>/<outfit>.glb; no names: all that person has
kwpy -m people.outfits <id> robe --poses=sit    # quicker, to look at: only standing and the poses named
node ../../ui/dev/pictures.mjs --outfits        # after publish.py: the small pictures for the Browse list
```

A new one is a few lines in `made()`, and its name, words and parts in `kworld/world/wardrobe.py`. Cut it again when the
person's body or poses change.

Loops: `stand idle2 talk lean cook sit sit2 perch lounge recline lie swim walk turnL turnR`. Once, starting and ending
in `stand`: `wave nod shake shrug laugh point think beckon reach sip`. All stay on the spot: the app moves the person.
What it needs to know of each is in the model, `gltf.scene.userData.clips[name]`:

| | |
|---|---|
| `seconds` | how long it lasts |
| `speed` | `walk`: metres per second at which the feet don't slide (play it at `wanted / speed`): shannon 1.15, lucia 1.22, player 1.30, john 1.35 |
| `turn` | `turnL`, `turnR`: degrees per second, + to their left |
| `once`, `hand` | plays once; the hand that does it (`L`, `R`) |
| `peak`, `at` | `reach`: when (seconds) the fingertips are where (x to their left, up, ahead; metres, 1.10 m up) |
| `cup` | `sip`: the hand `bone`, the cup's middle `at` and its `up`, both in that bone's own axes |

`userData.sole` is the height of the shoe under the foot. Everything done standing or walking wears one cloth shape
(`fit-stand`), so clips can be blended freely; sitting ones have their own. `smile` and `blink` belong to the app: raise
`smile` while `laugh` plays. `sit2` wants a backrest 30 to 40 cm above the seat. Hands are kept out of the body by `people/touch.py`.

## Effects the app adds (`mat(fx=...)` or `tag(fx=...)`)

`rainglass` drops on a window (UVs in metres; `amount=`, `strings=` 0..1 beads strung down wandering trails) · `wet` puddled ground that mirrors the scene (`wet=` 0..1,
`wetblur=` 0..5, `ripple=`, `glints=` 0..1.5: lights drawn down the ground in level slivers, `rag=` 1..4 torn puddle edges, `spit=` 0..1 ticks of rain) · `water` pools and baths (`deep=`, `pale=` hex colours, `glow=`; `calm=1` for the drawn, clear kind, whose knobs stand by `calmWater` in fx.js) · `flame` ·
`steam` drifting wisps on a plane (`amount=`, `tint=`, `seed=`, `soft=` 0..1) · `glass` clear glass (`rim=` 0..1 lights its turned-away edges, `rimtint=`) · `backdrop` a glowing picture.
One mirror height per place (its first wet or water surface; `waterLevel` in the info overrides it).

`build()` may return extra info for the app: `rain` ({size, at, count, opacity, slant, thick, clear} or a list), `look`
(ink, bloom, brush, vignette, grain, lift, saturation, contrast, focus), `halo` (strength of the glow round
flames, 1), `probe` (where reflections are
photographed from, three.js axes), `rim`, `fill`, `limits` (how far the view may turn, in radians: yaw, left (when a
wall stands on that side), up, down; near and far as zoom).

Out of focus: `look={'focus': [from, to, pixels]}` blurs what lies past `from`..`to` metres; `mat(soft=1)`
blurs one material wherever it is (for things seen beside or behind rain on glass).

## Rules

- No pixels from the paintings go into the models. Everything is modelled or drawn.
- One-sided faces: if something vanishes, its faces look the wrong way.
- Keep a place under about 200k triangles and its packed GLB under about 4 MB.
