# Progress

## 2026-12-10 — M0, the skeleton

- World format: one YAML file per entity (character, location, item, event, group), `world.yaml`,
  `graph/facts.jsonl`. Pydantic schema refuses unknown keys and bad ids.
- Loader and validator: reports missing references, wrong kinds, duplicate ids, id/file
  mismatches, parent loops and one-way connections, without raising.
- Store: atomic writes, `log/changes.jsonl` with before/after text, undo (undo is itself undoable).
- SQLite index rebuilt from the files: aliases, full-text search, facts, relationships.
- World clock: real time in the world's timezone plus an offset; skip, pause, resume.
- Model profiles: local LM Studio, llama-server, RunPod; an OpenAI-compatible client with ping and chat.
- Gateway (FastAPI, port 8830): worlds, entities CRUD, persona, validate, history, undo, search, clock, profiles.
- Shannon world, hand-written: 4 characters, 24 locations, 2 groups, 1 item, 4 seed facts.
- Tests: 24 passed, no model needed.

Next: M1, one-to-one chat with Shannon in the room.

## 2026-12-10 — M1, one-to-one chat

- Scene engine (`kworld/chat/`): the user's line is logged, the director picks who answers
  (the main companion if present), the prompt is built persona first so it stays cached, and
  the reply streams back as server-sent events.
- Mood: replies start with `[mood: x]` from the portrait moods (bright, calm, soft, smirk,
  sharp, wide, down). It is stripped from the text, stored in `state.json`, and changes the portrait.
- World guard: a reply that talks about being an AI or a model is asked for again once.
- Scenes: one JSONL per scene under `story/scenes/<date>/`; a new scene after 3 hours of quiet
  or a change of place.
- Room UI (`ui/`, React + Vite): top bar (world, place, world time, model light, skin picker),
  portrait with mood, streaming chat, dock of the planned apps. Skins are plain CSS files.
- Shannon's portraits copied from her Shannon avatar folder (28 stills, 7 moods x 4 outfits), gitignored.
- Tests: 34 passed, no model needed. Checked in a browser against a fake streaming model.

Next: M2, memory, the Kairos importer and the clean persona draft.

## 2026-12-10 — M2, memory and the import

- Per-character memory (`kworld/memory/store.py`): append-only JSONL, revise and forget append
  rows that retire the old one; every memory keeps how it was learned and its history.
- Recall (`recall.py`): core, about who is here, on topic (rare-word overlap), and lately; rendered
  into the speaker's prompt within a budget.
- Extractor (`extract.py`): after a scene, in idle time, the model writes a recap, world facts,
  each witness's own memories and capped relationship changes (+/-3 per scene). Ids are
  reconciled from names and nicknames. A background worker runs it after 90 s of quiet, 40 lines
  per call.
- World frame (`frame.py`): memories that describe a character as software or a machine are kept out.
- Importer (`import_kairos.py`, `python -m kworld import-kairos`): a companion's registry
  becomes memories, with doubtful rows held for review and noise skipped; transcript days become past
  scenes that the extractor reads in the background. Writes `import-review.md`.
- `persona.local.md` (never committed) overrides `persona.md`. Clean persona drafted for review.
- Memory app in the room: search, filter, add, edit (keeps history), forget.
- Tests: 47 passed.

Next: M3, world and time (locations, schedules, presence, the Map).

## 2026-12-10 — M3, world and time

- Presence (`kworld/world/presence.py`): where someone is comes from a placement in `state.json`
  (they went somewhere with you, or were called over, for two hours), then their schedule, then
  their default place. Overnight schedule blocks work.
- Routes over location connections with travel minutes (rooms are a minute apart). Trips of five
  minutes or more move the world clock on by the travel time.
- Moving (`POST /move`): you go, with whoever you bring. A new scene opens and the world adds a
  line ("Alex and Shannon come into the kitchen. ..."), which the model sees in brackets.
  Calling someone over (`POST /call`) only works inside the same building or area.
- The prompt now says what the people present are doing, what the speaker is doing, and where
  the people she knows probably are.
- Clock: skip to the next morning, midday, evening or night (`skip_to`), as well as by minutes.
- Map app: the neighbourhood with travel times on the roads, and each building's rooms like a
  floor plan, with who is where. Go, bring people, call people over, pause or skip the clock.
  Places take an optional `map: {x, y}` spot; places without one are laid out in a circle.
- Shannon world: map spots, and first schedules (Shannon's morning coffee, swims, Saturday at the
  mall with Lucia; John and Lucia at the university, library and campus cafe).
- Tests: 56 passed. Tests freeze the world clock at a Thursday 9 pm so schedules never flake.

Next: M4, many characters (director, turn-taking, gossip).

## 2026-12-10 — M4, many characters

- Director (`kworld/chat/director.py`), rules only: people you name answer in the order you named
  them (nicknames count); "you two", "guys", "everyone" gets everyone, the main companion first;
  otherwise whoever you were talking to, then the main companion, then whoever is warmest to you.
  Sending nothing hands the floor to whoever has been quiet longest. A reply that asks someone a
  question by name lets them answer. At most three replies per turn, each its own generation.
- Cast check: a reply is cut where it starts writing another character's lines ("John: ...").
- Gossip (`kworld/memory/gossip.py`): characters who are together and trust each other (>= 50)
  pass on up to two things per talk, at most once every six world hours per pair. The engine
  picks what could be told (no private memories, feelings, diary or quotes, nothing the listener
  already knows or first said, no surprises about the listener); the model picks and words it as
  the listener's memory. It's stored as `how: told`, `by: <teller>`, `origin: <first memory>`.
  The background worker runs gossip once there is nothing left to extract. `POST /gossip` runs a
  talk on demand.
- Memory app: shows "told by Lucia", and lists everyone's memories, not only who is in the room.
- Tests: 63 passed, including the plan's check: news Alex tells Lucia reaches Shannon at the
  mall on Saturday, attributed to Lucia, and comes back to her when it's mentioned.

Next: M5, editors and packs.

## 2026-12-10 — M5, editors and packs

- Packs (`kworld/world/packs.py`): export any characters, places, objects, events or groups as a
  `.kwpack` (a zip with a manifest); a character brings its persona and portraits, and its
  memories when asked. Importing renames clashing ids (`john` -> `john-2`), rewrites references
  inside the pack, and drops links to things the target world doesn't have, listing each.
  Whole worlds export without their index and change log and import as a new world.
- New empty worlds (`POST /worlds-new`), user profiles written from the app (`PUT /profiles/users/<name>`;
  the character a profile plays becomes `controlled_by` it, so the model never voices it).
- Knowledge (`kworld/memory/knowledge.py`): which world facts a character knows: seeded facts are
  common knowledge, others come from scenes they were in or were told about.
- Apps: Characters (with persona, schedule), Locations (connections, travel minutes, map spot),
  Objects, Events; Relationships (both directions side by side, and a web); Knowledge graph
  (everything, or what one character knows); Worlds (make, export, import, undo, profiles, switch
  who is playing).
- Fixed: two requests rebuilding the index at once could collide on a shared temp file.
- Tests: 70 passed, including the plan's check: a character exported from one world imports
  cleanly into another.

Next: M6, own time.

## 2026-12-10 — M6, own time

- `kworld/life/own_time.py`: after 10 pm world time Shannon (`own_time: full`) writes a journal
  entry about her day from that day's scenes, notes and schedule (a `diary` memory); on Sundays a
  weekly chapter (a `story` memory, importance 4) that may also update how she sees the people
  closest to her. John and Lucia (`light`) get a one-line memory of their day from their schedule,
  with no model call. Missed days are caught up, three at most. Ported Kairos rules: a chapter
  never reads a chapter, and needs at least two days of material or nothing is written.
- `kworld/life/initiative.py`: speaking first, ported from Kairos's impulse rules. Silence is the
  default: never twice without you answering, never after she asked you something, only after six
  quiet minutes while you're around, not between 11 pm and 7 am, 45 minutes apart, four a day at
  most. She brings up something from last night's journal once, otherwise a small check-in. The
  room asks `POST /nudge` after five quiet minutes; the server decides. Unprompted lines are marked.
- The background worker writes what's due before extracting and gossiping.
- Story app: journals, chapters and off-screen days per character (her Kairos diary included),
  and every scene by day.
- Tests: 76 passed, including the plan's check: a simulated week writes seven journals, one
  chapter and the others' days, and a day of polling stays within the limits.

Next: M7, story worlds.

## 2026-12-10 — M7, story worlds

- Arcs: a world can hold story arcs (`arcs/*.yaml`) built from seven shape templates (rags to
  riches, riches to rags, man in a hole, double man in a hole, Icarus, Cinderella, Oedipus). Each
  arc has a premise, a protagonist, a cast and beats in order.
- Steering: the current beat goes into the prompt of the characters in the arc as "where the
  story is heading", with a rule never to mention stories, arcs or beats.
- Beats advance only through the engine: after a scene of at least six lines the extractor may
  propose that the current beat happened; one beat per scene, never skipping ahead. You can also
  mark a beat done or undo it in the Story app (undo also undoes the later beats).
- New example world "The Lighthouse" (a harbour town in Tasmania, paused clock): you as a
  stranger at the Anchor bar, Mara the keeper's daughter, Pike the publican and Tom the
  fisherman, with the arc "The light" about Mara. Profile "Alex (The Lighthouse)" plays it.
- Story app: Arcs tab (new arc from a template, beats with Mark done / Not yet).
- Tests: 81 passed.

All milestones M0 to M7 done.

## 2026-12-10 — M8, a living world (after the plan)

- Kairos engine: `profiles/models/kairos.toml` (`dialect = "sp"`) talks to Shannon's own sp-daemon
  on :3000: its native `/v1/chat` stream and `/v1/oneshot`, with Gemma's template markers stripped.
  It can be a profile's default.
- Portraits: the room keeps the last picture that loaded and retries a failed one, so a busy
  gateway no longer leaves her as a letter.
- Memory, reworked: after every exchange the main points go into each present character's
  short-term memory (yours included) and world facts into the graph (`memory/notes.py`). Her
  prompt has four layers: her life so far (a summary), what she knows (graph facts about who is
  here), earlier today (short-term), and what this brings to mind (related long-term memories,
  weighted by how strongly they're still held). Memories fade by importance unless recalled
  (`memory/decay.py`). At 10 pm and when the gateway stops, today's points become a few
  long-term memories and the summary is rewritten (`memory/consolidate.py`). The scene reader
  now writes only recaps, facts and relationship changes. Memory app: today/faded markers,
  strength, select and put away, put away faded, bring back, Sleep on it.
- Needs and desires (`life/needs.py`): energy, hunger, hygiene, social, fun, comfort drift with
  world time; places afford activities (from `affords`, or guessed from the name); characters
  with no schedule block go and meet their needs, and their desires go into their prompt.
- The world's own life (`life/autoplay.py`): moves into or out of your room are narrated;
  characters who are together play out short scenes among themselves, off-screen or in your
  room after 8 quiet minutes; each is noted into their memories.
- Play an arc (`story/play.py`): Play jumps the chat to the arc's start (clock on to its start
  time, cast placed, fresh scene, opening narrated) and the cast plays it line by line; the
  engine moves beats on (a yes/no check after 6 lines, or after 14 anyway) and moves everyone
  when a beat has a place. Shannon's world has a planned arc, "Storm night".
- Play as: switch which character you play mid-scene; the one you leave goes back to the model
  with what you did as them.
- Pictures and videos (`world/media.py`, Media app): upload, link to characters (portrait by
  mood), places (backdrop), objects, events (pop up when happening), arc openings and beats, and
  keywords (shown in the chat). Editors show and upload linked media.
- Tests: 105 passed.

### 2026-12-10 — Playing a story: beats in the chat, turns while paused, shut down

- While an arc plays, its beats are listed under the play bar (done, now, to come), with
  Mark done on the current beat (moves the story on as the engine would: next place, "a little
  later", the beat's pictures pop up) and pictures or videos added to a beat right there.
- Turns during a story (paused or not) are steered at the current beat, and your line and the
  replies count toward it, so the beat can be reached from your own turns.
- Beats take pictures and videos like events: in the arc editor, the Story app and the play bar
  (`media-upload?beats=arc:i`, `media-list?beat=arc:i`).
- Shut down button in the top bar: stops the gateway, and the model engine too when
  `kworld.toml` names how (`[shutdown] engine_stop`). Kairos-World-Live names its own engine's
  stop script; this repo names none, so it never stops Shannon's engine.
- Engine: `/v1/chat` sends `byteexact: false` (the Gemma 4 MoE refuses the engine's default).
- Tests: 99 passed; 13 assume the default cast and fail while the world is played as someone else.

### 2026-12-13 — Hardening from the code review

- Packs: paths with `\`, `:` or a leading `/` are refused and every write is checked to land
  inside its folder; packs are capped (2 GB sent, 4 GB unpacked, 50k files). Media entries now
  travel with their file, and their links and beats follow renamed ids.
- The gateway only answers its own address (Host check), and refuses browser writes from other
  sites (Origin / Sec-Fetch-Site). Profile names must be slugs before they become file names.
- Memory: a note the model fails on goes back on the queue instead of being lost; recall trims
  by priority, then shows in time order; a failed "stay in the world" retry keeps the reply
  already shown; `revise` / `forget` check and append under the store lock.
- Story: `play.start` settles where to begin before it resets anything; progress updates take
  a lock and re-read the arc, so a chat turn and a story step can't clobber each other.
- Scene logs skip a torn line; index reads close their connection; the index rebuilds when it
  is older than the change log, so engine writes no longer leave search stale.
- Shut down stops uvicorn through its own handle and only force-exits after 75 s.
- Tests run on a frozen fixture world and profiles (`tests/fixtures/`), plus one test that the
  real worlds load clean. Tests: 127 passed.

## 2026-12-13 — kworld.bat starts the engine
- Chat failed with "connection refused" because kworld.bat only started the gateway; the
  `kairos` engine (Shannon's sp-daemon on :3000) had to be started from the Shannon repo.
- New `python -m kworld engine-up`: pings the default user's model profile and, when it is down
  and the profile has a `[launch]` section, starts that engine and waits. kworld.bat runs it
  before `serve`. `kairos.toml` launches Shannon's `agent-26b` profile. Tests: 130 passed.

### 2026-12-14 — Facts stay in the world; play-as hands characters back properly

- Graph facts about a character the model voices are held to the strict "behind a screen" test
  (digital, data, simulated, AI...), as her own memories are; studying consciousness is still
  fine. Six such facts in Shannon's world (from imported Kairos scenes) were retired, not deleted:
  a retire row copies the fact's s/p/o, names it in `retires` and is marked `retired`.
- Play-as never hands a character back to the model as `user` (John was left as a user nobody
  played after switching back). John is `cast` again.
- `docs/generate-assets-prompts.md`: the prompts behind the Shannon world's pictures and videos.
- Tests: 132 passed.

### 2026-12-14 — Picture panels for the world and the people here

- The room's stage is now three panels: the world (pictures and clips of where you are), the
  people here (one tile each, resized to fit however many are present) and the chat. Each drags
  by its title, resizes from its corner and folds to its title bar (double-click the title).
- Layouts: four built-ins (Side by side, Theatre, People first, Chat only) from the ⊞ button in
  the top bar. Any can be saved over, restored (↺), saved as a new one, or made the default;
  panels can be locked. Kept per user in the browser. Narrow screens stack the panels.
- Pill menus: the world panel has Auto, this place, Around (the building or area), Clips,
  Happening (events here now), Things here, and All (every picture tiled). Each person has Auto
  (the engine's mood and outfit), Outfits, Scenes (them in this place) and Clips; picking an
  outfit offers "Wear" to change what they have on. Picks are kept per world and place.
- The room view sends `panels`: `place` (nearest place first, backdrop leading) and `people`
  (media linked to each person, plus the outfits in `portraits/<mood>/`). Pictures of someone
  in another place are left out.
- Story pictures and videos (beats, events happening here) play in the tile of whoever they
  show, else the world panel, unless the layout says pop-ups or that panel is folded.
  Beat media now carries its links. Tests: 133 passed (the shutdown test that runs a .bat is
  Windows-only and fails on Linux, as before).
- Follow-up: pictures and videos now fit their panel (whole picture shown on a blurred fill)
  instead of being cropped; the Media app's list scrolls instead of squeezing the thumbnails.
- Keyword clips: a video whose keywords come up in the chat now plays in the panels (of the
  person it shows, else the world panel). Keywords only match clips of this place and of people
  who are here; several clips for the same words take turns at random. Tests: 134 passed.

## 2026-12-16 — Characters hold their ground

- Stance (`chat/stance.py`) and bonds (`life/bonds.py`), with probes: see `docs/decisions.md`.

## 2026-12-23 — A clean, generic starting point

- The Shannon world ships as a starting point: the player is Alex (id `player`, they/them), Shannon,
  Lucia and John have written base personas under the same headings, and the only facts are the seed
  facts. Two example arcs ("Storm night", "A night off") and an example event ("Pool night").
- It ships with pictures: every place, John and Lucia's outfits and scenes, and Shannon in seven moods.
- `tools/update_copy.py` updates a personal copy from this one: code only, old files backed up,
  worlds, profiles and settings never touched.
- `tests/test_shipped_content.py` keeps play data, private paths and explicit text out of what ships.
- New worlds and world files without a timezone use UTC instead of Sydney.

## 2026-12-23 — Install, first-time setup and lessons

- `install.bat` / `install.sh` make a `.venv`, build the interface if the copy has none, offer a
  shortcut and open the app. `kworld.bat` / `kworld.sh` start the gateway with the engine loading in the
  background. `tools/make_release.py` and a release workflow make the zip.
- First-time setup (`kworld/setup/`, `ui/src/setup/`): you, the engine and model, the people, the look.
  Ported from Kairos's setup centre: live Hugging Face and GitHub lookups, allowed hosts only, hash
  checks, resumable downloads. Models: Gemma 4 in five sizes and two uncensored. Engines: llama.cpp
  (CUDA, Vulkan, CPU, Linux, Mac) and the Kairos engine.
- A person's own world is a copy of a starter in `data/worlds/`, with names changed everywhere
  (`kworld/world/rename.py`). The Characters app can rename someone everywhere later too.
- Nine lessons (`kworld/setup/tutorials.json`), offered once each, skippable, for both interfaces.
- Setup and help app: lessons, engine start and stop, change model, computer check, another world.
- Tests run against `tests/fake_hub.py`; none touch the network.
- Not run yet: the Kairos engine path from setup (download, convert, start), Vulkan, Mac.


## 2026-12-23 — The street-block map

- The Map app's neighbourhood is now a 3D miniature of nine connected street blocks: homes, the
  mall, shops, the home block, the street and park, the terraces, the university, flats. Three
  zoom levels (all, one block, one building) by scrolling, clicking or the crumbs. People stand
  on it as figures, and their names show on the label of the place they are in.
- Worlds whose sites are not laid out on the blocks (such as lighthouse) keep the pin map.
- Models are made in code in `tools/world3d/blocks` (no pixels of the paintings) and their light is
  baked in Blender: `tools/world3d/blocks/build.sh ../../../ui/public/blockmap`. Needs `bpy`,
  `pyoidn` and `pillow`; nothing of that is needed to run the app.
- `ui/dev/blockmap.html` shows the map alone while working on it.
- The home on its block follows its painting, with the pool, deck and barbecue down its east side.
- Plan for the eight walkable areas outside the house: `tools/world3d/areas/PLAN.md`.
- Review 1 (look 6.5, match 5.5 of 10) and its fixes: light pictures are cleaned with Open Image
  Denoise; the chosen block stands out by distance from its kerb, not by tile; every spot has its own
  camera; big glass shows a room (shelves and green lamps, the cafe's counter, the food stalls); the
  cafe and food court have neon words; what stands between the camera and its target thins out.

## 2026-12-23 — 2.0: the world you walk around in

- A second interface, `ui/src/play/`, puts the whole app inside the 3D world. "Step inside (2.0)" in
  the top bar opens it, and the phone in 2.0 goes back to the original. The choice is kept.
- First person (keys, click to walk, drag or mouse lock) and a free camera (F). Doors swing, slide,
  fold and lift, show the next room through the doorway, and are walked straight through.
- People walk, sit, gesture, idle and talk, driven by the engine's presence, moods and replies. Words
  float by whoever says them; the other apps are on the phone; the block map is on M.
- Every sound is made in the browser (rooms, rain, doors, taps, steps, babbled voices). No files.
- Places without a model are plain stand-in rooms with stand-in figures, so every place in any world
  can be walked. Models go in through `ui/src/play/source.js`; the house is next.
- `ui/test/*.test.mjs` test the walk grid and the acting; pytest runs them when Node is there.

## 2026-12-23 — 2.0: rooms you can use, before the models

- A place without a model is furnished for what its name says it is (`play/kinds.js`,
  `play/furnish.js`): sixteen kinds, from kitchen and bathroom to cafe, library, pool and square.
- What would work in life works: taps, bath (it fills), shower, stove, barbecue, fire, coffee machine,
  fridge, wardrobe, washer, TV, music, candles, lamps, headlights, string lights, pool lights.
- People do what the engine says they are doing at the right spot: cook at the stove (and light it),
  serve behind the counter, swim, garden, read, eat, fold. With no plan, they use what the room has.
- Outside, the sky and light follow the world's clock, with dawn and dusk.
- `ui/dev/rooms.html` shows every kind of room at once (`?top=1` from above, `?on=1` all switched on).

## 2026-12-23 — 2.0: light and materials like the paintings

- 2.0 has its own renderer, `ui/src/play/render/`. The scene is drawn in linear HDR light with a
  second picture beside it (normals, roughness, metal), and the rest is made from those.
- Light all round comes from a sky painted for the hour (`sky.js`) and from the room itself, caught in
  every direction from its middle with bounced light (`probe.js`). It is taken again when a lamp is
  switched or the hour changes, and is lined up with the walls so reflections sit where they should.
- Sixteen painted surfaces (plaster, floorboards, cloth, stone ...) with colour, relief and roughness,
  in metres, on every object, door and stand-in figure (`surfaces.js`). No image files.
- Then, in `pipeline.js`: shade in corners, contact shadows, screen reflections, haze round lamps and
  with distance, temporal anti-aliasing that also lets the scene be drawn smaller, motion blur from
  how each thing really moved, glow, eyes that adjust, film-like tone and grain, rain.
- The menu has Picture (Automatic, Low to Ultra), Motion blur and "Hold to 30 frames a second".
  Automatic follows the time the graphics card takes. A lamp redraws its shadows only when needed.
- Rooms are darker and warmer, with windows onto the rainy city, real cone lamps, curtains, framed
  pictures, draped cloth and cushions. Lamps and windows follow the hour.
- `ui/dev/rooms.html` now draws through the game's renderer (`?level=`, `?time=`, `?show=1` to `5`).
- Not measured yet on a real graphics card: the build machine has none.

## 2026-12-23 — 2.0: the modelled house and people

- Where a world has hand-made models (`scene3d/`, see `tools/world3d/README.md`), 2.0 uses them: all
  sixteen places of the house, and Shannon, John, Lucia and the player. A place or person without one
  still gets a furnished room or a stand-in figure. `play/model.js` turns a model into a place;
  `play/source.js` chooses.
- Ways out, spots and things to use come from the model's own marks (`extras.kw`), then from
  `play/house.js`, then from what can be worked out (a clear stretch of wall for a door).
- Doors in the models are cut out along their hinges and open like the others. Ground that is wet and
  water reflect the place. Lamps have one switch per room. Open sides outside are fenced or hedged.
- The baked light is the evening's. People and open doors still shade it, and outside the sky adds the
  day on top, so noon looks like noon. Indoors it stays evening whatever the hour.
- The modelled people walk, sit, lie, swim, cook, gesture and talk with the same movement as the
  stand-ins. Seated hands rest on the thighs, there is a reclining posture for loungers, and clothes
  take their sitting or lying folds.
- Pointing at things in a detailed room is quick again: `play/sight.js` keeps a search tree of each
  place's triangles. Door names that would cover each other now give way to the nearest.

## 2026-12-23 — The areas outside the house, full size

- Eight places modelled in code to match their paintings, and made up where the painter could not see:
  the street, the mall, the food court, the university quad, the campus cafe, the library, and John
  and Lucia's lane and lounge. `tools/world3d/areas`: `kit.py` (shapes, surfaces, light), one file a
  place, `README.md` (how to work on one), `PLAN.md` (sizes, exits, what moves and what is used).
- `build.sh` bakes their light and writes them to `ui/public/areas` (a .glb, a light picture and one
  that says which light goes when lamps are switched off). `index.json` lists the places with a model.
- In 2.0 a place with a model is loaded by `ui/src/play/areas.js`; marks in the file become doors,
  seats, lamps and things to use (`marks.js`). Any other place, or a failed load, gets the plain room.
- `ui/dev/area.html?id=<place>` shows one place through the real 2.0 renderer from the painter's eye.
- The three outdoor places have rain, haze and a wet road; street lamps leave long streaks in it. `LOOK` in `areas.js` holds
  how each place is graded.
- Every way in and out was walked both ways, every seat sat on and every thing used, by a script driving the real game code.
- The places stay at night, as painted, whatever the hour. Not measured yet on a real graphics card.
- Wet and polished ground is a real mirror of the place (`mirror` in `LOOK`), and deep shadows are pulled to charcoal (`dark`).
- Feet and the camera follow small rises such as a footpath or a verandah; `rises` in `areas.js` finds them in the model.
- First review round: two reviewers compared every place with its painting, and all eight were reworked and baked again.
- Second review round: far things go soft (`blur`), rain on windows stays crisp, table tops catch windows and signs (`gloss`),
  and all eight places and the block map were reworked and baked again after three more reviews.
- Third review round: fine detail in all eight places. Stones in wet ground keep their edges and joints (`rim` and `cut` of `mirror`).
- Known differences: reflections in the lane are wider than painted, and only one height in a place
  is a true mirror (table tops use the caught reflection instead).

## 2026-12-23 — 2.0: a soft distance

- A place can ask for a lens that is sharp up close and softer far off: `place.look.blur = {from, to, max}`,
  in metres and as a share of the picture's height. Off unless a place asks, and off at picture level Low.
- See-through things marked `material.userData.sharp` stay crisp in front of it, like drops on a window.
- `ui/dev/area.html` can slide the picture up or down (`shift`) instead of tilting the eye, so walls stay
  upright when a place is compared with its painting.

## 2026-12-23 — The house and its people in 3D

- `tools/world3d` (README there): sixteen places of the house, modelled in code to match their paintings, and
  four avatars: Shannon, Lucia, John and the player. `publish.py` puts finished models into a world's `scene3d/`.
- The world panel shows the place in 3D with whoever is there, instead of the location's pictures. The Map's
  house opens as a miniature with a figure for everyone; places without a model keep their pictures.
- Three rounds of independent review against the paintings, each followed by a rebuild of every place and person.
- Every place is closed on all sides and can be walked in. Doors, sliders, gates, the garage shutter, taps, washers, fridge,
  ovens, lids, drawers and curtains are parts of their own, and exits and things to use are marked in the
  models (`extras.kw`), so 2.0 reads them from there.
- Avatars have 25 movements (idles, sitting, lying, walking, turning, ten gestures) and faces that can blink,
  smile, raise the brows and open or round the mouth. Eyes and head turn to whoever speaks.
- Known: rooms keep their evening light at any hour; not measured on a real graphics card yet.

## 2026-12-24 — 2.0: the house can be used

- 2.0 reads every way out, moving part, seat and thing to use from the house models' own marks; `play/house.js` keeps
  only what they don't say (where water and flames start, a few more places to stand).
- Doors, sliders and garden gates are the models' own and show the next place through them, two at once if two are open.
  Curtains close, drawers, fridge, freezer, ovens and the cooler open, taps have handles, the barbecue has its lid, and a
  washing machine is opened, loaded and shut. The garage door comes all the way down.
- Each lamp takes its share of the room's light with it, a switch works them all, and candles go out.
- Mouths open and round with the vowels people say.
- Water and steam are as dim as the room they are in.
- A node test reads the shipped models: every mark must mean something, and house.js may only name marks that exist.
- Fixed: walking on quickly could put you back in the room before, when an older answer from the engine came in late.
- Known: the garage door leads nowhere yet, because the front of the house has no garage in its painting.

## 2026-12-24 — New faces

- All four avatars have refitted heads: the fit now allows for how far the painted heads tilt up, which had made mouths
  wide and jaws long at eye level. New skin, lips, brows and stubble, hair with tapered ends, and a gentler `smile`.
- Known: closed eyes on John and the player show two lines; the player's look is made up, as there is no painting.

## 2026-12-24 — 2.0: finer rain

- Falling rain is thin, slanted streaks about a pixel wide at any picture size, short far off and longer close by, as in
  the paintings. `air.rain` still sets how much of it there is (0 to 1).

## 2026-12-24 — Updating a personal copy can bring the 3D models

- `tools/update_copy.py --models <world> --player <id>` also copies that world's `scene3d/`. The figure that is
  `player` here goes to the copy's own character. Models only the copy has are kept, and the rest of the
  world is still never touched.

## 2026-12-24 — Movements: an editor for what people's bodies do

- New window "Movements" (the dock and the phone in 2.0): anyone's figure on a stage, every built-in gesture and action to look
  at, and your own to make. Pull a hand, foot or the hips and the limb follows, or turn any joint by itself, fingers too.
  A movement is a few poses on a line of time; poses can be dragged, copied, flipped and eased.
- A movement says when it is used: words the person says or does, words you say, coming in, leaving, talking, listening,
  a mood, idle moments, instead of a built-in one, or a button when you click them. It can be kept to some people, places
  and moods. Built-in ones take the same settings and can be put back.
- People are told which movements they have, so the model can write them (`*takes a bow*`).
- Saved as `worlds/<id>/moves/*.yaml` like everything else: logged, undone, exported and loaded. Three come with
  Shannon's world: a twirl, a bow and a cheer.
- Whoever is sitting or walking does only the upper half of a movement made for standing, unless you ask for it: then
  they get up first.
- The Change side of the box in 2.0 takes them too: "Shannon, take a bow", "make everyone dance", "John, stop".
- Known: only 2.0 plays them, the original interface keeps the models' own poses. Not measured on a real graphics card.

## 2026-12-24 — 2.0: change the world by asking

- The box at the bottom of 2.0 has two sides, Say and Change (key C). On Change you ask in plain words: "make it night,
  and it's raining", "make the sofa dark red", "give Shannon a white top with red stripes", "dim the lights", "add a
  Christmas tree", "put flowers on the table", "undo". "Make it night" also works from Say. The answer says what changed,
  and has an Undo.
- `world/wish.py` reads the words with rules, so it works with no model running. Only what the rules can't read goes to the
  chat model, and every change is checked by the engine. What was asked for is kept in `worlds/<id>/look.yaml` (weather,
  clothes, colours, lights) and as items with a `look`; characters are told of it and can remark on it.
- The hour and the weather show everywhere: a sky with sun, moon, stars, cloud, fog and snow, daylight and sun through
  the windows of modelled rooms, snow on roofs and ground, rain on the glass, lightning with thunder, and wind. Rooms no
  longer stay evening at every hour.
- 24 things can be added; seats can be sat on, lamps, candles, fires and speakers used, and big ones are walked round.
- Clothes, hair, walls, furniture and more take a colour, with stripes, checks or dots, without a new model.
- Fixed: the mall took over a minute to open, looking for a wall to put a door in; it now takes seconds.
- Known: people change the colour and pattern of what they wear, not the garment itself (see the next entry). The
  original interface's 3D views do not show these changes yet. Not yet tried on a real graphics card.

## 2026-12-24 — 2.0: a key for the mouse

- ` (or the Mouse look button, or L) captures the mouse, in first person and in the free camera: moving it looks around
  and a click uses what is in the middle of the view. ` again or Esc gives the pointer back.
- The talk box, the phone, the map, a trip question and the buttons round a person borrow the pointer, and it is
  captured again when they close. In the talk box ` is just a letter.
- While captured, your own look wins over the turning that walking to a door or a thing does by itself.

## 2026-12-24 — 2.0: clothes to change into, and a hundred more things

- People can change clothes by asking: "put Shannon in a sundress", "give Lucia a little black dress", "silk pyjamas",
  "a red velvet dress", "make her dress navy", "back in her own clothes". Shannon and Lucia have a sundress, a little black
  dress, a maxi dress, a nightie, t-shirt and shorts, pyjamas, a bathrobe, gym clothes and swimwear; John and the player's
  figure have t-shirt and shorts, knit and trousers, pyjamas, a bathrobe, gym clothes and swimwear.
- Any of them can be another colour or pattern, and satin, velvet, linen, cotton, denim or leather.
- Each is a model of its own (about 1 MB, `scene3d/wardrobe/<who>/<outfit>.glb`), sewn on the person's body by the cloth
  solver in every pose, so skirts fall over the legs when someone sits. `people/outfits.py` in tools/world3d makes them.
- 125 things to add instead of 24: beds, armchairs, a lounge chair, desks, wardrobes, lamps and mirrors; a hairbrush, phone,
  laptop, handbag; towels, soap, scales; kettle, pizza, wine; a massage table, oils, hot stones, a singing bowl; sun loungers,
  parasols, a cooler box; yoga mat and dumbbells; hammock, tent, barbecue, bicycle; chess and cards. Seats and beds can be
  used, big things are walked round, lights and fires light the room.
- Small things find a free bit of the table you face; what floats (pool ring, flamingo, air mattress) goes on the water.
- Browse (key B, or the button beside Change it) shows all of it as pictures, by shelf, with colours and fabrics to pick.
- People are told what they and the others are wearing.
- Known: only 2.0 shows the outfits, and Movements shows people in their first clothes. Hats, coats, skirts and suits are not
  made. Not yet tried on a real graphics card.

## 2026-12-26 — Version 0.10.0 and a README with pictures

- README: what it is, both interfaces, asking for changes, the map, Movements, the editors, and a features list.
- `docs/images/` holds the pictures, all taken from a fresh copy of the shipped world, never from anyone's own.
- 0.10.0 marks asking, Browse, outfits, Movements and mouse look, which the 0.9.0 download doesn't have.
