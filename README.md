# Kairos-World

**A living world that runs on your own PC.** The people in it have a home, a day of their own, opinions, and a
memory of what happened between you. Talk to them in a room with pictures, or walk in and join them in 3D.

![The lounge room in 2.0: Shannon and Lucia on the sofa, John at the bookshelf, and the patio outside](docs/images/lounge.webp)

You are a character too, so everyone treats you and each other the same way. The first world is **Shannon**: Shannon
and you at home, with John and Lucia nearby, a shopping mall and a university. You start as Alex, a placeholder.
Rename yourself and anyone else, and make the people, rooms, things, pictures, events and stories your own.

[Install](#install) · [Features](#features) · [Making it yours](#making-it-yours) · [For developers](#run-it-by-hand)

## Two ways in

**The original** keeps the room, the people and the chat side by side, with a window for everything you can edit.

![The original interface: the lounge room in 3D, portraits of who is here, and the chat](docs/images/original.webp)

**2.0** puts you inside. Walk about in first person or fly a free camera, open doors, sit down, use what's there, and
talk to whoever is in the room. Switch between the two whenever you like; it is the same world.

| | |
| --- | --- |
| ![The kitchen on a sunny afternoon](docs/images/kitchen.webp) | ![The pool in the backyard](docs/images/pool.webp) |
| ![Inside the shopping mall](docs/images/mall.webp) | ![The university courtyard in bloom](docs/images/university.webp) |

## Change the world by asking

"Add a Christmas tree." "Put Lucia in a red velvet dress." "Make it snow." Press **C** in 2.0 and say it in plain words,
or press **B** to pick from pictures. Undo takes it back.

![The same lounge after asking for a Christmas tree, a red velvet dress and snow](docs/images/asking.webp)

![Browse: furniture, clothes and other things to add, in any colour](docs/images/browse.webp)

## The map

The neighbourhood is a model you can turn and zoom, from the street blocks down to the rooms of the house. It shows
who is where. Pick a place to go there.

![The map: the neighbourhood as street blocks, with everyone at home](docs/images/map.webp)

## Make them move your way

**Movements** shows every gesture and action on the person's own figure. Pose them by pulling a hand or a foot, line the
poses up in time, and say when it happens: on a word, in a mood, when you come in, or when you ask.

![The Movements editor, with Shannon waving](docs/images/movements.webp)

## Edit everything

People, relationships, places, objects, events, stories, memories and pictures each have an editor. Every change is
logged and can be undone, and it all lives in plain files you can read.

| | |
| --- | --- |
| ![The Characters editor](docs/images/characters.webp) | ![The Relationships editor](docs/images/relationships.webp) |

## Features

**The people**
- They remember. Each person has their own memory of what happened, which fades, settles and can be read or corrected.
- They hold their ground. Everyone has wants, opinions and lines they won't cross, and can say no.
- Relationships run both ways and move with what you do: warmth, trust and familiarity, and what is still sore.
- They have lives. Schedules, needs, moods, their own thoughts, and conversations when you aren't there.
- They talk to each other. Up to three answer in a turn, and news travels by gossip.

**The world**
- A clock that follows yours, pauses or skips ahead, with day, night and weather in 2.0.
- A house with 16 modelled places, eight more around the neighbourhood, and a furnished room for any place you add.
- Events, and stories with a beginning, a middle and an end, that play out in the world.
- More than one world, and more than one player on the same PC. You can play as anyone.

**2.0**
- First person or free camera, with doors, taps, lamps, seats and beds that work.
- 125 things to add, and outfits to change into, in any colour, pattern or fabric.
- Your own gestures and actions, made in the Movements editor.
- Its own renderer, with picture levels from low to ultra. It runs in a browser with WebGL 2.

**Yours**
- It runs on your PC with a local model. Nothing you say leaves it, unless you choose a model on a server.
- Setup looks at your computer, suggests a model that suits it, and fetches it for you.
- Export and import worlds, people and places, undo your edits, and pick from two skins or make your own.
- Free and open source under the MIT licence.

Good to know: clothes, movements and weather you ask for show in 2.0, not in the original's 3D views. Voices in 2.0 are
made-up sounds rather than speech.

## Install

**Windows.** Download the zip from [Releases](https://github.com/nihilistau/KairosWorld/releases), unpack it somewhere with room to spare, and double-click
`install.bat`. It offers to install Python if you don't have it, keeps everything else inside the
folder, and opens Kairos-World in your browser. After that, open it with the desktop shortcut or
`kworld.bat`. Closing its window closes the world.

**Linux and Mac.** `./install.sh`, then `./kworld.sh`. It needs Python 3.11 or newer. It hasn't been tried on a Mac yet.

**From git.** The same scripts work. They also build the interface once, which needs Node.js.

Asking for changes, Browse, the outfits, Movements and mouse look came with version 0.10.0. If the newest download is
older than that, install from git to have them.

The first time it opens, it walks you through:

1. **You.** Your name, and what the people here know about you.
2. **Their voice.** It looks at your graphics card, memory and disk, suggests an engine and a model
   that suit them, and downloads both once you agree. Every file is checked against the hash its
   publisher lists, and a download that stops carries on where it was. You can instead use a model
   server you run (LM Studio, Ollama, llama.cpp, vLLM), one that needs a key, or leave this for later.
3. **The people.** Their names, how they know you, what they are like and what they won't do. All of it
   can be left as it is.
4. **The look.** The original interface or the walkable 3D one, and the colours.

Every step can be skipped. Short lessons then turn up beside whatever you open for the first time;
skip one, or turn them off for good. **Setup and help** has all of it again later: the lessons, the
check of your computer, starting and stopping the engine, and changing the model.

| Your computer | What it suggests |
| --- | --- |
| 24 GB card, 32 GB of memory | Gemma 4 31B |
| 8 to 16 GB card, 24 GB of memory | Gemma 4 26B-A4B, the one Kairos-World is tuned on |
| 8 GB card, less memory | Gemma 4 12B |
| No useful card | Gemma 4 E4B, or E2B with under 12 GB of memory |

NVIDIA cards get llama.cpp's CUDA build and others its Vulkan build. The
[Kairos engine](https://github.com/nihilistau/kairos-engine) is offered too, for the 26B on an NVIDIA
card; it needs about 28 GB free while it converts the model.

**Your things live in `data/`**: your worlds, profiles, engine, models and `data/kworld.toml`, which wins
over the shipped `kworld.toml`. The shipped worlds are starters that setup copies, so they stay clean.
To move to a new version, unpack it beside the old one, move `data/` across, and run `install.bat`
there. To begin again, delete `data/`. To uninstall, delete the folder and the shortcut.

## Run it by hand

```
pip install -e ".[dev]"
python -m kworld serve --engine --open   # the gateway, the model engine, and your browser
python -m kworld serve                   # only the gateway, on http://127.0.0.1:8830
python -m kworld validate shannon        # check a world
python -m kworld ping local              # is LM Studio answering?
```

The room is at http://127.0.0.1:8830, and the API's own page at http://127.0.0.1:8830/docs. A Kairos
companion's memories can be imported with
`python -m kworld import-kairos shannon shannon <her memory folder> --location master-bedroom`.

The room is a React app in `ui/`. Build it with `cd ui && npm install && npm run build`; the gateway
serves `ui/dist`. `npm run dev` runs it on :5183 against a running gateway.

`python tests/fake_hub.py <a fresh copy> 8899` runs the first-time setup against a pretend internet and
a pretend engine, for working on it without downloading anything.

**Skins.** A skin is one CSS file in `ui/public/skins/` plus a line in `skins.json`. Pick one
in the top bar, or open the room with `?skin=atlas`. Two ship: Kairos (night) and Atlas
(world map).

Tests: `python -m pytest`. A release: push a tag like `v0.9.0`, and `.github/workflows/release.yml` puts
the zip on a draft release (`tools/make_release.py` makes the same zip here).

## Where things are

| Path | What |
| --- | --- |
| `worlds/<id>/` | A world: `world.yaml`, then `characters/`, `locations/`, `items/`, `events/`, `groups/`, `graph/facts.jsonl`. These files are the truth; edit them by hand or through the app |
| `worlds/<id>/log/changes.jsonl` | Every edit with the text before and after, so any edit can be undone |
| `worlds/<id>/index.sqlite` | Derived search index. Delete it any time; it is rebuilt |
| `worlds/<id>/story/scenes/` | Every scene, one JSONL file each, kept forever |
| `worlds/<id>/state.json` | Moment-to-moment state: moods, outfits |
| `worlds/<id>/characters/<id>/memory/memories.jsonl` | Their memories, append-only |
| `worlds/<id>/characters/<id>/persona.local.md` | A persona kept on this PC only; wins over `persona.md` |
| `worlds/<id>/characters/<id>/portraits/<mood>/<outfit>.png` | Portraits; the room picks by mood |
| `profiles/models/` | How to reach a model: `local` (LM Studio :1234), `llama-server` (:8080), `runpod` |
| `profiles/users/` | A person: which world and which character they play |
| `data/` | Everything of yours, made by setup: worlds, profiles, engine, models, settings. Never committed |
| `kworld.toml` | Settings, such as the gateway's port (8830) |
| `kworld/` | The code: `world/` (schema, files, loader, store, index, clock), `llm.py`, `server.py`, `cli.py` |

## Characters that hold their ground

A character has a `stance` in `character.yaml` (what she wants, thinks, won't do, and what's
bothering her) and each relationship can have a `tension`. Before she answers, the engine decides
whether she goes along with what was just put to her, from her stance and how she feels about the
people involved, and tells the model (see `kworld/chat/stance.py`). Add `appraise = "model"` under
`[engine]` in a model profile to have the model read the line (one short call) instead of rules.

Relationships move with what happens: a refused betrayal or a pushed no costs the asker trust
straight away, fades over days to a lasting residue, and that residue is written into
`character.yaml` (see `kworld/life/bonds.py`). `python -m kworld bonds shannon` shows how everyone
sees everyone right now, and why.

`python -m kworld probe shannon <model-profile>` runs the probes in `probes/shannon.yaml`: does
each character hold her ground, and still say yes when she should? Results go to `var/probes/`.

## Making it yours

Everyone who ships is a starting point. A character's persona is plain text in
`characters/<id>/persona.md`, under the same headings for each person, and the Characters app edits it.
The starting content flirts and leaves the rest to the imagination. That is a choice in the writing,
not a limit in the app: how far a character goes is whatever you write in their persona.

## Keeping a personal copy

This repo stays generic. If you keep your own world in a separate copy, update that copy from here:

```
cd ui && npm install && npm run build && cd ..
python tools/update_copy.py "path/to/your/copy" --dry-run    # see what would change
python tools/update_copy.py "path/to/your/copy"
```

It moves code only. Your worlds, profiles, settings and secrets are never touched, and the files it
replaces are kept in that copy's `var/sync-backup-<date>-<time>/`.

To bring a world's 3D models as well, add `--models shannon --player <id>`, where the id is your own
character's in that copy. Only that world's `scene3d/` folder changes.

## Rules of the world format

- Every id is a lowercase slug and is unique across the whole world.
- A file's name must match its id: `locations/kitchen.yaml` holds `id: kitchen`.
- Unknown keys are refused, so a typo fails loudly. Put anything else in `notes`.
- Relationships are stored on each character, one per direction. John's view of Lucia and
  Lucia's view of John are separate and can differ.
- A character with `controlled_by` set is played by that user profile and never voiced by the model.
- Secrets (API tokens) live in `data/secrets/` or `var/secrets/`, which are never committed.

A world's live data (scenes, state, edit log, portraits, memories) is in `.gitignore`, so the
repo holds the world's starting files and your chats stay on your PC.

## Credits

The 3D avatars are sculpted from [MakeHuman](https://static.makehumancommunity.org)'s base mesh, shape targets, face
units and skeleton, which its makers released under CC0. Their faces, hair, clothes and movements, and the 3D places, were
made for this project (`tools/world3d`).

## Licence

[MIT](LICENSE).
