# Decisions

**2026-12-10 — Start fresh, port ideas.** Kairos is ~124k lines and much of its memory is tied
to the custom engine's KV episodes. Kairos-World starts as a new, small codebase and takes
ideas and small pieces from Kairos, Shannon and clockwork-dark.

**2026-12-10 — Files are the truth, SQLite is an index.** One file per entity makes save,
export, import and hand-editing trivial and diffs readable. The index is rebuilt from the
files whenever they change, so it can never disagree with them for long.

**2026-12-10 — IDs unique across the whole world.** Any reference (a relationship, a place, an
event's people) resolves without knowing its kind, and the extractor in M2 can map a name to one
id.

**2026-12-10 — Relationships stored per direction.** Each character holds their own view of
each other character. Two records that can disagree are the point (from the plan and
clockwork's experience that a player-only relationship model can't express two NPCs' views).

**2026-12-10 — World clock is real time plus an offset.** Shannon's world should follow real
local time and still skip along. An offset gives both, and pause and resume are kept for
story worlds.

**2026-12-10 — Gateway port 8830.** Shannon's stack uses 8800, Kairos 8810 and the RunPod test
stack 8820, so Kairos-World runs beside all of them.

**2026-12-10 — Runtime state outside the change log.** Mood and outfit change every reply. They
live in `state.json` (atomic writes, defaults for everything) so the change log stays a list of
edits a person might want to undo.

**2026-12-10 — Live world data is not committed.** Scenes, state, the edit log, portraits and
memories are gitignored. The repo is code plus starting worlds; what happens in a world stays on
the person's PC, and moves between machines through world export (M5).

**2026-12-10 — Skins are CSS files.** The app should be skinnable, like a plugin. The layout
reads CSS variables only, and a skin is a CSS file plus a line in `skins.json`, so new looks need
no code. A world-map skin (Atlas) ships beside the Kairos look.

**2026-12-10 — Import by rule, not wholesale.** Shannon's Kairos registry is ~60% raw chat lines,
mood flips and running commentary. Importing it whole would fill her prompt with noise, so the
importer keeps reflections, curated rows, identity, preferences and her diary, skips the noise,
and lets the extractor re-read the transcripts for anything lasting. Everything left out is
listed in `import-review.md`.

**2026-12-10 — Importance 5 is set by a person.** Core memories are always in her prompt. Kairos
flagged 100+ rows core; they import as 4. The extractor caps at 4 too, so only a person (or identity)
makes something core.

**2026-12-10 — Personas can live outside git.** `persona.local.md` wins over `persona.md` and is
gitignored, so a personal persona stays on the PC while the repo keeps a neutral template.

**2026-12-10 — Where people are lives in state, not in character.yaml.** Moving around would
otherwise write a character file and a change-log entry on every step, burying real edits and
making undo useless. `location` in character.yaml is the default place; the engine's placements
sit in `state.json` with an expiry, and schedules fill the rest. All of it can be rebuilt from
the files, and deleting `state.json` just sends everyone back to their routine.

**2026-12-10 — Trips move the clock.** A twenty-minute drive to the university takes twenty
world minutes, so arriving at 9:20 finds people in their 9:00 lecture. Walking between rooms
doesn't move the clock. The clock may skip along, not only follow real time.

**2026-12-10 — You can only call people who could hear you.** Calling someone over works inside
the same building or area. Further away needs a trip (phones and messages can come later).

**2026-12-10 — The director is rules, not a model call.** On one local GPU every extra call is a
second or more before anyone speaks. Naming, talking to the room, who you were talking to and who
has been quiet cover almost every turn; a model call can be added for the unclear cases later.

**2026-12-10 — Gossip is chosen by the engine and worded by the model.** The engine decides who
can talk, what may be passed on (never private memories, never a surprise to the person it's
about) and how often. The model only picks from that list and rewrites it in the listener's
voice, naming the teller, so hearsay is always marked as hearsay.

**2026-12-10 — The server decides when she speaks first; the room only asks.** The policy is a
pure function with the clock passed in, so it is tested without a model, and the limits live in
one place. The room polls after five quiet minutes and nearly always hears "silent". Light
characters' days are written from their schedules without the model, so a cast costs nothing
while you're away.

**2026-12-10 — Story arcs steer, they don't script.** The arc only adds the current beat as a
direction to the characters' prompts, and only the engine moves a beat on (one per scene, only
the current one, only after a real scene). The model can suggest a beat happened, never jump the
story, so a story world still plays like the companion world with a gentle pull in a direction.

**2026-12-10 — Memory is layered and fades; the per-turn notes replace per-scene piles.** People
ended up clearing hundreds of memories by hand. Now each exchange leaves at most three short points per
person, the day is boiled down to a few long-term memories at night, and old trivia fades out of
recall on its own (nothing is deleted; put-away and faded memories can be brought back). The
prompt carries a fixed set of layers so it stays lean on the 26B model.

**2026-12-10 — Needs and autonomy are engine rules, not model calls.** Choosing what Shannon does
next is a scored rule over her needs, likes, the hour and what places afford, so it costs nothing
on one GPU and never wanders out mid-conversation. The model only hears how she feels and voices
the scenes that result.

**2026-12-10 — Shut down stops the engine only by a named command.** The engine is shared with
Shannon's own stack in this repo, and her launcher kills every `sp-daemon.exe` by name. So the
gateway never guesses: it runs `[shutdown] engine_stop` from `kworld.toml` when set, and only
stops itself otherwise. Kairos-World-Live sets it to a script that kills its own renamed daemon.

**2026-12-13 — The gateway trusts its own address, not a token.** It has no login and runs on
this PC. Instead of a per-run token the room would have to fetch, it refuses any Host that isn't
a local name (stops DNS rebinding) and any browser write whose Origin or Sec-Fetch-Site shows
another site (browsers always send these on cross-site writes and a page can't forge them).
Non-browser clients send neither and still work. Serving on the LAN would need a real login.

**2026-12-13 — Tests have their own world.** The Shannon world is played and edited for real,
so tests copy `tests/fixtures/worlds/shannon` (the world as of 4a54620) and read
`tests/fixtures/profiles`. A separate test checks that every real world still loads clean.

**2026-12-13 — kworld.bat starts the engine, but never owns it.** People launch with kworld.bat
and expect chat to work, so it now starts the model engine when nothing answers. For `kairos`
that is Shannon's own sp-daemon, started with her profile and environment through her
serve.py and engine.launch (run, never edited), but without serve.py's kill-and-restart: an
engine that is already up is left alone, and her own stack still takes it over when it starts.
Shut down does not stop it, because it is shared with her.

**2026-12-14 — Panel layouts live in the browser, not the world.** Where panels sit is a
viewer's preference, not world truth, and a user's profile toml already suffers CRLF churn when
the UI writes it. So layouts and hand-picked pictures are kept in localStorage per user (layouts)
and per world (picks). Moving to a new browser starts from the built-in default.

**2026-12-16 — The engine decides where a character stands; the model only says it.** Characters
agreed with whoever spoke last, whatever the persona said (Shannon's already says "you push back
instead of nodding along"). A persona line can't know *this* request is one to push back on, and
the relationship numbers never reached the prompt at all. So: relationships are rendered as
sentences for everyone in her life, present or not ("you love him, you mostly trust him, but not
with everything"); characters carry a `stance` (wants, opinions, won'ts, friction); and before
each reply `chat/stance.py` reads the line put to her (rules, or one short JSON call with
`appraise = "model"` in the model profile) and decides agree / hedge / refuse / counter / doubt
from those facts and her relationships. The verdict goes last in the prompt. A no carries over
against pushing for a few lines. `python -m kworld probe <world> <profile>` measures it on fixed
situations in `probes/<world>.yaml`, both holding ground and going along when she should.

**2026-12-16 — Relationships move in the moment, and settle slowly.** The extractor already nudged
warmth and trust by up to 3 a scene, after the fact, with its reason thrown away. Now a scene's
events also leave *moments* in `state.json` (`life/bonds.py`): a refused betrayal costs the asker
trust at once (-8), a pushed no costs more, a story she doesn't believe a little. A moment halves
every 5 world days down to a quarter of itself, and after 20 days that residue is written into
`character.yaml` (logged, so undoable) and the moment dropped. Recent reasons show beside the
relationship ("Lately, Alex asked you to go behind John's back (today)"), including the
extractor's. The user's own feelings are never moved. `python -m kworld bonds <world>` shows it.

**2026-12-23 — The repo is the clean source; a personal copy is somewhere else.** A world
that is played in fills up with one person's life, and that has no place in what others download.
So the repo ships starting points only: Shannon, Lucia and John as their base selves, and a player
called Alex (id `player`) whom everyone renames. Someone's own world lives in their own copy, and
updates go one way, from here to there, code only (`tools/update_copy.py`). A test
(`tests/test_shipped_content.py`) fails if play data or facts learned in play get committed.

**2026-12-23 — Shipped content is innuendo; the app sets no such limit.** The base personas, arcs and
pictures flirt and leave the rest unsaid, so anyone can open the app without a surprise. That is
only how the starting content is written. Nothing in the engine or prompts filters what people
write, so a persona can be made tamer or bolder by editing it.

**2026-12-23 — Shipped pictures are added with `git add -f`.** `media/` and `portraits/` stay ignored,
so the pictures of a starting world are committed on purpose, one time, and a person's own pictures
never show up as something to commit.

**2026-12-23 — Everything a person makes lives in data/.** Setup copies a starter world into `data/worlds/` and points `data/kworld.toml` at it, rather than letting
people play the shipped worlds in place. The shipped files stay as they are in git, an update can replace
the whole app without touching anyone's world, and starting again is deleting one folder. Setup only
appears when `kworld.toml` asks for it, `data/kworld.toml` doesn't exist and no world has been played, so
an older copy with someone's life in it is never interrupted.

**2026-12-23 — One agreement before the download, not one before each step.** The person agrees once, to the model's licence and to running a named release of a named publisher's
engine. The files are pinned by the hashes shown in that plan, so what runs later is what was agreed to,
and the download, unpacking, conversion and first start can finish while they are doing something else.
The page can only start the plan it was shown; it can't send an address to fetch.

**2026-12-23 — Lessons finish when you do the thing.** A lesson step watches for the real action (you spoke, you opened the map, you saved a character) instead
of taking over the screen. It never blocks a click, and only people who came through setup are offered
lessons, so nobody who already knows their way around is taught. The words are data, so they can be
edited without code.


**2026-12-23 — The block map has one layout file and one material.** `neighbourhood.json` holds the
blocks and where each place sits, and both Blender and the browser read it, so a building cannot
drift from its label. Each block is one mesh with baked light and a colour whose alpha names the
surface; tiles, bricks and lit windows are drawn in the shader. That keeps nine blocks to about
13 MB and nine draw calls (plus the same again for the wet-road reflection).


**2026-12-23 — 2.0 shows the engine's world and never keeps its own.** The 3D view reads who is where,
moods and replies from the same endpoints as the original interface, and only writes through them.
Walking into a room is told to the engine once you have stayed about a second and a half or speak
there, so passing through a hall does not fill the log with moves. Gestures and activities are
picked in the browser from the words and the presence line and are not saved: they are how a fact is
shown, not a new fact. That way both interfaces can be open on one world and agree.

**2026-12-23 — A place without a model is furnished from its name.** People will add their own places,
and most will never have a hand-made model, so a plain empty box would be what they see. The name
picks one of sixteen furnished kinds by simple word rules in the browser. No model call and nothing
saved: renaming "Study" to "Kitchen" changes the room at once, and a real model replaces it whole.

**2026-12-23 — Releases go to their own repo, KairosWorld, as snapshots.** Work happens in a
development repo, and KairosWorld gets the files of each release as one new commit. So the release
repo reads as a list of releases, and nothing half-finished is ever in it.

**2026-12-23 — 2.0 draws with its own WebGL2 pipeline and makes its light and surfaces itself.** The
newer WebGPU renderer has some of these steps ready, but the houses, the block map and the working
things use shaders it can't run, and it is less even across browsers. So the steps are ours, on the
renderer we had. The sky and the surfaces are painted on the graphics card at the start instead of
shipped as photos: nothing to download or license, and any place in any world gets them. The picture
gives way first: Automatic lowers it when the card is busy, because the chat model often shares it.

**2026-12-23 — The areas outside the house bake their light and carry their own marks.** Each place is
one Python file on a small Blender kit, and its light is computed once and saved as a picture, because
soft lamp light in a crowded room can't be worked out live on an ordinary card. Doors, exits, seats and
lamps are named in the model file itself, so the game needs no list per place and a model can be redone
without touching the app. They are found by place id, so another world's cafe or library with the same
id gets the model too, and any place without one still works. Only mirrors are worked out live: a wet
road or a polished floor has to follow the eye, so those surfaces show a second, small picture of the place.

**2026-12-23 — Avatar clothes are simulated once per pose, not live.** Each garment is cut from the body,
settled by a small C solver (`tools/world3d/people/cloth.c`, needs `cc` when baking) for every pose, and
stored as one mesh with a shape per pose; the fine folds go into its normal map and colour. That gives
real folds without the app running any cloth. The price: folds do not change within a clip, and a new
pose means a new bake (unless it borrows another's folds, as `perch` does from `sit`).

**2026-12-23 — What the house models don't say yet is written down beside the code, not in the models.**
The first round of models has no marks for doors, taps or switches, so `ui/src/play/house.js` lists them
per place id. A mark in a model always wins over the list, so each entry can be dropped once its model
carries the mark, and a world with its own models needs no list at all. (2026-12-24: the models now carry them,
and the list is down to details such as where water starts.)

**2026-12-23 — The house is modelled in code and its light is baked.** Every place is a Python file that
builds the room in Blender from the painter's own camera, found from points in the painting; no pixel of a
painting goes into a model. The lamplight is computed once and stored with the model, because a dozen soft
lamps in a room full of cloth cannot be worked out live next to a chat model on the same card. The price is
that light belongs to one hour, the painted evening, and that a moved thing needs a new bake. Finished models
are files of the world (`worlds/<id>/scene3d`), so another world can bring its own and a world without any keeps its pictures.

**2026-12-23 — The Map and the location view are two different things.** The Map shows a small house on a
plinth, cut open, with little figures for who is where, and is for finding your way. The location view is
the full model with the full avatars, and takes the place of the location's pictures. They share the models,
the Map through a light copy, so the two never disagree.

**2026-12-23 — Avatars start from MakeHuman's CC0 data.** Its base mesh, shape targets and skeleton give a
sound body and a rig other tools know, and CC0 leaves this repository free of conditions. What makes them
the people in the paintings (face shape, skin, hair, clothes, manner of moving) is our own.

**2026-12-24 — A movement is a file of the world, made of a few poses.** Each pose holds only the numbers that differ from
standing still: where the hands and feet are, and how far single joints turn. The same file fits every figure, a person or a
model can read and change it, and it comes with undo and export for free. Built-in movements stay in code because they answer
to what is around (a cup, a tap); a file can give one new settings or stand in for it, and deleting the file puts it back.
When a movement plays is decided by the engine and the 2.0 client from its words and moments; the model only writes the words.

**2026-12-24 — Asking changes the world through a short list of checked changes.** Words become a few known operations
(time, weather, lights, a colour, clothes, add, remove), by rules first and by the chat model only for the rest. The model
never writes to the world, so a small or absent model can't break anything, the common requests are instant, and
every change is logged and can be undone in one go.

**2026-12-24 — Daylight is added on top of the baked evening.** A baked room holds one hour's light. Instead of a second
bake for each hour and weather, windows are found in the model and lit from the live sky in the shader, and the painted
view behind them gives way to it. It is less exact than a bake, but works for any hour, any weather and any world's rooms.

**2026-12-24 — An outfit is a model of its own, hung on its wearer's bones.** It holds the garments, the shoes and only
the skin that shows outside them, and is cut for one person. Putting every outfit into the person's file would have made
each one ten times as big to load, and one garment stretched over everybody would fit nobody. The first clothes stay in the
person's own model, so a world without outfits, or a browser that can't fetch one, still shows everyone dressed. Who has
what is read from the files; what someone has on is in `look.yaml` beside the colours, apart from the `outfit` that picks
a portrait picture.

**2026-12-24 — Browse asks in words.** A click on a picture sends the same sentence someone could have typed, so there is one
way in, one check, one undo, and the list teaches what can be said. A test reads every sentence on the list back.
