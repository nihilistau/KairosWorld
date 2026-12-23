# Full size areas outside the house

One Python file per place (`john_lucia_lounge.py` is the worked example) on top of `kit.py`. Everything is modelled and drawn
in code: no pixels of the paintings are used, and nothing is downloaded.

    python <place>.py out.jpg [samples]      # build it and render the painter's view (12 samples to look, 24 to judge)

Each file has `ID`, `VIEW` (the painter's eye) and `build()`, which leaves the finished scene in Blender. `PLAN.md` says how big
each place is, what is behind the painter, its exits, its moving parts and what can be used.

## Working on a place

1. **Find the painter's eye first.** Take the painting's horizon and vanishing points, guess a few true sizes (a door is 2.05 m,
   a seat .45, a table .74, a counter .95-1.05), and fit the camera to 10 to 20 matched points with least squares. Then use
   `VIEW.on(px, py, 'z', 0)` and its kin to read where things stand from the painting's pixels instead of guessing.
2. Set the rooms' planes down as real architecture (walls with thickness, frames, skirting), then the big things, then small ones.
3. Render, put it beside the painting, list the biggest differences in order, fix them, repeat. Judge at the same crop, at full
   size: first layout and size, then colour and light, then detail and surface.
4. Look the other way too: move the camera (`View((x, y, 1.6), yaw, pitch, 800)`) to what the painter could not see.

## Rules

- Metres, x east, y north, z up. Floor at z = 0. The place is closed: a floor under every reachable spot, walls or a backdrop on
  all sides, a ceiling if it is a room.
- Surfaces come from `mat(name, ...)` with a picture made by `noise`, `wood`, `planks` or your own numpy code. Patterns are laid
  on in metres, so give `size`. Keep to about 40 surfaces and pictures of at most 1024 (one 2048 for a backdrop).
- The light is baked afterwards, so use real lights (`point`, `spot`, `area`, `sky`), each where a lamp or window is, plus one soft
  `area` fill if the room is too dark. Glowing surfaces use `glow`.
- About 250 000 triangles for a room and 400 000 for a street. Spend them on what the painting shows close up; no hidden faces.
- Anything that moves or is used is its own object with its origin on the hinge or track, and carries `mark(...)`. Ways out are
  `way(place id, at, turn, part)`. Everything that belongs together and never moves is joined with `join`.
- Rain on glass is in `night.py` (`rain()`); see how the lounge hangs it in its panes and paints the city behind them.
- Leave people out. Invented words on signs and books only; no real brands.

## Into the game

    ./build.sh                 # bake every place into ui/public/areas; ./build.sh library for one
    python bake.py <module> <out folder> [light size] [samples]

`bake.py` puts all the light into pictures, joins what stays put, and writes `<id>.glb` with `<id>-light.webp` (and
`<id>-lamps.webp`: the part that lamps with a switch give). It takes 5 to 30 minutes a place; `KEEP` and `MINUTES` cut that up.
`ui/src/play/areas.js` makes a place of the game from it; how bright each one is shown is in `LOOK` there. Look at one with
`cd ui && npx vite` and `/room/dev/area.html?id=<place id>&free=1`.

What marks become:

- `use`: `lamp` can be switched, `tap` and `coffee` run, `music` plays, `read` is a book or a sign; a use the game does not know
  is something to look at. `sit` and `lie` need `seats` and `face`.
- `motion`: `hinge`, `slide`, `lift` and `spin` move by `amount`. `door-x-w` and `door-x-e` (or `-n`, `-s`) are two leaves of one door.
- `way`: a way out the world does not have stays shut; one that the model lacks gets a plain door in a free bit of wall.
- Lamps that light people are the 12 strongest `point` and `spot` lights. `area` fills are only in the picture.
- Thin things that fold through themselves (cushions with a deep `crease`) show black holes: keep their insides inside.
- `CLEAR = [(x0, y0, x1, y1)]` names paths that leaves may hang over: there `leaf`, `blade` and `bark` do not stop feet.
- Feet step up .22 m at most, and everything walked on lies between the floor and that height: keep steps and sills under it.
- Rain, mist and glow cards do not stop feet when their surface is called `streaks`, `falling`, `halo`, `mist`, `haze` or `splash`.
