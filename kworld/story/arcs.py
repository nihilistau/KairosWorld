"""Arcs: the shapes a story can take, and moving through them.

The seven templates are the archetypes the Remember Me paper uses (after Tian et al. 2024):
Rags to Riches, Riches to Rags, Man in a Hole, Double Man in a Hole, Icarus, Cinderella and
Oedipus. Each is a fortune line (rise or fall) broken into beats. A beat says what should
happen, not how: the characters are nudged toward the current beat and find their own way.

The engine owns progress. After a scene the background reader is asked whether the current
beat happened; the engine accepts at most one beat per scene, only from a scene with enough in
it, and only the current one. A person can mark beats done or not done by hand.
"""

from __future__ import annotations

from typing import Any, Optional

from kworld.world.schema import Arc

#: id -> (name, shape, [(title, goal)]). {hero} is the protagonist's name.
TEMPLATES: dict[str, tuple[str, str, list[tuple[str, str]]]] = {
    "rags-to-riches": ("Rags to Riches", "rise", [
        ("Low start", "Show {hero} held back: little to their name, and a want they can't reach yet."),
        ("A chance", "An opening appears for {hero}, small and risky."),
        ("Climbing", "{hero} takes the chance and gains ground, at some cost."),
        ("Proof", "{hero} is tested and shows they deserve what they've gained."),
        ("Arrived", "{hero} reaches a better life, changed by getting there."),
    ]),
    "riches-to-rags": ("Riches to Rags", "fall", [
        ("Comfort", "Show what {hero} has and takes for granted."),
        ("A crack", "Something {hero} relies on starts to give way."),
        ("Slipping", "{hero}'s choices make it worse; losses pile up."),
        ("The bottom", "{hero} loses what mattered most."),
        ("After", "{hero} faces what is left, and what it taught them."),
    ]),
    "man-in-a-hole": ("Man in a Hole", "fall then rise", [
        ("Ordinary", "Show {hero}'s ordinary life and what they care about."),
        ("The fall", "Trouble hits {hero}: something goes badly wrong."),
        ("In the hole", "{hero} struggles; the obvious ways out fail."),
        ("The turn", "{hero} finds what they need: help, a clue, or courage."),
        ("Out", "{hero} climbs out and is better for it."),
    ]),
    "double-man-in-a-hole": ("Double Man in a Hole", "fall, rise, fall, rise", [
        ("Ordinary", "Show {hero}'s ordinary life."),
        ("First fall", "Trouble hits {hero}."),
        ("First climb", "{hero} gets out, or thinks they have."),
        ("Second fall", "A worse trouble, often caused by the first fix."),
        ("Lowest", "{hero} is at their lowest point."),
        ("Second climb", "{hero} rises for real, using what both falls taught them."),
    ]),
    "icarus": ("Icarus", "rise then fall", [
        ("Ambition", "Show what {hero} wants and why it matters to them."),
        ("Soaring", "{hero} succeeds, more than expected."),
        ("Too far", "{hero} ignores a warning and pushes further."),
        ("Falling", "It costs {hero}: the thing they built turns on them."),
        ("Landing", "{hero} lives with the fall."),
    ]),
    "cinderella": ("Cinderella", "rise, fall, rise", [
        ("Overlooked", "Show {hero} unseen or kept down."),
        ("Lifted", "Something lifts {hero} up: help, luck or a night to shine."),
        ("Glimpse", "{hero} gets a taste of the life they want."),
        ("Lost again", "It's taken away; {hero} falls back."),
        ("Found", "{hero} is recognised for who they are and rises for good."),
    ]),
    "oedipus": ("Oedipus", "fall, rise, fall", [
        ("Blind spot", "Show {hero} sure of themselves, missing something important."),
        ("First blow", "Trouble finds {hero}."),
        ("Recovery", "{hero} seems to put it right."),
        ("The truth", "A hidden truth comes out, often about {hero}'s own part in it."),
        ("Undone", "{hero} faces the consequences."),
    ]),
}


class ArcError(Exception):
    pass


def templates() -> list[dict[str, Any]]:
    return [{"id": k, "name": n, "shape": s, "beats": [t for t, _ in beats]} for k, (n, s, beats) in TEMPLATES.items()]


def new_arc(arc_id: str, template: str, premise: str = "", protagonist: Optional[str] = None,
            hero_name: str = "the protagonist", name: Optional[str] = None, cast: Optional[list[str]] = None) -> dict[str, Any]:
    if template not in TEMPLATES:
        raise ArcError(f"no template {template!r}; one of {', '.join(TEMPLATES)}")
    tname, _shape, beats = TEMPLATES[template]
    return {"id": arc_id, "name": name or tname, "template": template, "premise": premise, "protagonist": protagonist,
            "cast": cast or [], "status": "running",
            "beats": [{"title": t, "goal": g.format(hero=hero_name)} for t, g in beats]}


def current(arc: Arc) -> Optional[int]:
    """Index of the first beat not done, or None when every beat is."""
    for i, b in enumerate(arc.beats):
        if not b.done:
            return i
    return None


def running(arcs: dict[str, Arc]) -> list[Arc]:
    return [a for a in arcs.values() if a.status == "running" and current(a) is not None]


def steering(arcs: dict[str, Arc], speaker_id: str) -> str:
    """The prompt block that nudges a character toward the current beats they're part of."""
    parts = []
    for a in running(arcs):
        if a.cast and speaker_id not in a.cast and speaker_id != a.protagonist:
            continue
        i = current(a)
        done = [b.title for b in a.beats[:i]]
        line = f"- {a.name}" + (f" ({a.premise})" if a.premise else "") + "."
        if done:
            line += f" So far: {', '.join(done)}."
        line += f" Next: {a.beats[i].goal}"
        parts.append(line)
    if not parts:
        return ""
    return ("# Where the story is heading\n" + "\n".join(parts) +
            "\nLet it happen through what you say and do, when it fits. Don't rush it, don't announce it, "
            "and never mention stories, arcs or beats.")


def mark(arc_data: dict[str, Any], index: int, done: bool, at: str, scene: Optional[str] = None) -> dict[str, Any]:
    """Mark beat `index` done (or not). Returns new arc data; status follows the beats."""
    beats = [dict(b) for b in arc_data.get("beats", [])]
    if not 0 <= index < len(beats):
        raise ArcError(f"no beat {index}")
    if done:
        beats[index]["done"] = at
        if scene:
            beats[index]["scene"] = scene
    else:
        for b in beats[index:]:            # undoing a beat undoes the ones after it
            b.pop("done", None)
            b.pop("scene", None)
    out = {**arc_data, "beats": beats}
    out["status"] = "done" if all(b.get("done") for b in beats) else ("running" if out.get("status") == "done" else out.get("status", "running"))
    return out
