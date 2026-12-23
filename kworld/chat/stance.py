"""Where a character stands, and what they do when someone asks something of them.

Small models agree with whoever spoke last. A persona that says "you push back" doesn't
change that, because nothing in the prompt tells her *this* request is one to push back on.
So the engine decides, the same way it owns needs and the director owns who speaks:

1. `appraise` reads the line put to her and says what it is: an ask, a claim, an opinion, or
   just talk; whether it crosses one of her lines, goes against something she thinks, or would
   mean going behind someone's back; how much it costs her; how believable a claim is.
   With `appraise = "model"` in the model profile this is one short JSON call (facts only, no
   decision); otherwise, or when that call fails, cheap rules do it.
2. `decide` turns those facts and her relationships into a verdict: agree, hedge, refuse,
   counter or doubt, with the reason in her terms. Same line, same verdict (seeded jitter).
3. `block` words the verdict for the prompt. The model voices it; it never makes the call.

A no stays a no for a while: if she refused or disagreed a few lines ago and is only being
pushed again, the verdict carries over (`carry`). Pushing isn't a reason.

Also here: relationships as plain sentences (`relation_line`), since numbers mean nothing to a
model, and the stance part of the prompt (`stance_block`).
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any, Optional

from kworld.world.schema import Character, Relationship

#: A refusal or disagreement carries over while the push comes within this many scene lines.
CARRY_LINES = 6

PARTNER_LABELS = {"partner", "wife", "husband", "girlfriend", "boyfriend", "fiance", "fiancee", "spouse", "lover"}


# -- relationships as words -------------------------------------------------------------------------


def _obj(c: Optional[Character]) -> str:
    p = (c.pronouns if c else "").lower()
    if p.startswith("he"):
        return "him"
    if p.startswith("she"):
        return "her"
    return "them"


def feeling(rel: Relationship, other: Optional[Character]) -> str:
    """'you love him, you mostly trust him but not with everything, and you know him inside out'"""
    o = _obj(other)
    w, t, f = rel.warmth, rel.trust, rel.familiarity
    partner = rel.label.lower() in PARTNER_LABELS
    if partner and w >= 70:
        warm = f"you love {o}" + (" deeply" if w >= 95 else "")
    elif w >= 85:
        warm = f"you're very close to {o}"
    elif w >= 70:
        warm = f"you like {o} a lot"
    elif w >= 55:
        warm = f"you like {o}"
    elif w >= 40:
        warm = f"you're neither here nor there about {o}"
    elif w >= 25:
        warm = f"you're cool towards {o}"
    else:
        warm = f"you dislike {o}"
    if t >= 90:
        trust = f"you trust {o} completely"
    elif t >= 75:
        trust = f"you trust {o}"
    elif t >= 60:
        trust = f"you mostly trust {o}, but not with everything"
    elif t >= 40:
        trust = f"you don't fully trust {o}"
    else:
        trust = f"you don't trust {o}"
    if f >= 90:
        know = f"you know {o} inside out"
    elif f >= 70:
        know = f"you know {o} well"
    elif f >= 45:
        know = f"you know {o} fairly well"
    elif f >= 20:
        know = f"you don't know {o} that well"
    else:
        know = f"you barely know {o}"
    return f"{warm}, {trust}, and {know}"


def relation_line(speaker: Character, other: Character) -> str:
    rel = speaker.relationships.get(other.id)
    if rel is None:
        return f"- {other.name}." + (f" {other.summary}" if other.summary else "") + " You don't know them."
    head = other.name + (f", your {rel.label}" if rel.label else "")
    bits = [f"- {head}: {feeling(rel, other)}."]
    if other.summary:
        bits.append(other.summary)
    if rel.view:
        bits.append(f"How you see {_obj(other)}: {rel.view}")
    if rel.tension:
        bits.append(f"Unresolved between you: {rel.tension}")
    return " ".join(bits)


def people_block(bundle, speaker: Character) -> str:
    """Everyone she has a relationship with, present or not: the people a request can be about."""
    lines = [relation_line(speaker, bundle.characters[cid])
             for cid in speaker.relationships if cid in bundle.characters]
    return ("# The people in your life\n" + "\n".join(lines)) if lines else ""


def stance_block(speaker: Character) -> str:
    st = speaker.stance
    parts = []
    if st.wants:
        parts.append("What you want: " + "; ".join(st.wants) + ".")
    if st.opinions:
        parts.append("What you think: " + "; ".join(st.opinions) + ".")
    if st.wont:
        parts.append("What you won't do, whoever asks: " + "; ".join(st.wont) + ".")
    if st.friction:
        parts.append("What's bothering you lately: " + "; ".join(st.friction) + ".")
    return ("# Where you stand\n" + "\n".join(parts)) if parts else ""


# -- what was put to her ---------------------------------------------------------------------------


@dataclass
class Appraisal:
    kind: str = "chat"              # ask | claim | opinion | push | chat
    about: str = ""                 # a few words: what it's about
    crosses: str = ""               # which of her `wont` lines it crosses
    against: str = ""               # which opinion, like or dislike it goes against
    betrays: list[str] = field(default_factory=list)   # ids of people it goes behind / would hurt
    cost: int = 0                   # 0-3: what going along costs her
    believable: int = 3             # 0-3: for a claim, how believable given what she knows
    by: str = "rules"


ASK = re.compile(r"\b(can you|could you|would you|will you|won't you|why don't you|you should|let'?s|"
                 r"please|i need you to|i want you to|do me a favou?r|promise me|come (with|over|on)|"
                 r"go (with|and)|help me|keep (it|this) (a )?secret|don't tell|between us)\b", re.I)
OPINION = re.compile(r"\b(don't you think|you agree|right\?|isn't it|aren't they|admit it|"
                     r"you (love|like|hate)|you('re| are) (into|a fan))\b", re.I)
CLAIM = re.compile(r"\b(told me|said that|i heard|i saw|apparently|guess what|you said|you told|"
                   r"(is|was|has been|'s been) (cheating|lying|seeing))\b", re.I)
PUSH = re.compile(r"^\s*(come on|c'?mon|please|pretty please|oh go on|go on|just (this|once)|"
                  r"why not|you know you want|don't be (like that|boring))\b", re.I)
BEHIND = re.compile(r"\b(don't tell|without (him|her|them|\w+) knowing|behind (his|her|their|\w+'s) back|"
                    r"secret|cheat|hook up|sleep with|kiss|lie to|our little|between us|just us|"
                    r"(he|she|they)('ll| will) never (know|find out|notice)|never find out|won't (even )?notice)\b", re.I)
WANT = re.compile(r"\b(want to|wanna|kiss me|come here|come for|stay with me|let me|let's)\b", re.I)
NEGATIVE = re.compile(r"\b(hate|can't stand|don't like|do not like|loathe|sick of)\b", re.I)
POSITIVE = re.compile(r"\b(love|adore|really like|obsessed with)\b", re.I)
STOP = {"the", "a", "an", "and", "or", "to", "of", "with", "on", "in", "for", "be", "do", "is", "it",
        "you", "your", "my", "me", "i", "her", "him", "his", "them", "their", "anyone", "anything",
        "ever", "never", "not", "no", "don't", "won't", "about", "someone", "something", "other"}


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z']+", text.lower()) if len(w) > 2 and w not in STOP}


def _overlap(line: str, items: list[str], need: int = 1) -> str:
    lw = _words(line)
    best, score = "", 0
    for it in items:
        hit = len(lw & _words(it))
        if hit > score:
            best, score = it, hit
    return best if score >= need else ""


def mentioned(bundle, text: str, exclude: set[str]) -> list[str]:
    out = []
    for c in bundle.characters.values():
        if c.id in exclude:
            continue
        for n in (c.name, *c.aliases):
            if re.search(rf"\b{re.escape(n)}\b", text, re.I):
                out.append(c.id)
                break
    return out


def appraise_rules(bundle, speaker: Character, asker: Optional[Character], line: str) -> Appraisal:
    a = Appraisal()
    if not line.strip():
        return a
    if PUSH.search(line) and len(line) < 80:
        a.kind = "push"
    elif ASK.search(line) or WANT.search(line):
        a.kind = "ask"
    elif CLAIM.search(line):
        a.kind = "claim"
    elif OPINION.search(line):
        a.kind = "opinion"
    elif "?" in line and re.search(r"\byou\b", line, re.I):
        a.kind = "ask"
    else:
        return a
    a.about = " ".join(line.split()[:10])
    st = speaker.stance
    a.crosses = _overlap(line, st.wont, need=2 if len(st.wont) > 0 else 1)
    a.against = _overlap(line, st.opinions + speaker.dislikes, need=1) if a.kind in ("ask", "opinion") else ""
    who = mentioned(bundle, line, {speaker.id, asker.id if asker else ""})
    if a.kind == "ask" and BEHIND.search(line):
        # Going behind the back of everyone she knows who is named; none named means her partner.
        a.betrays = [w for w in who if w in speaker.relationships] or \
            [cid for cid, r in speaker.relationships.items()
             if r.label.lower() in PARTNER_LABELS and (asker is None or cid != asker.id)]
        a.cost = 2
    if a.kind == "claim":
        a.believable = 1 if (who and re.search(r"cheat|lying|seeing|kiss", line, re.I)) else 2
        # "You said you hate X" when she loves X (or the reverse) doesn't fit who she is.
        if (NEGATIVE.search(line) and _overlap(line, speaker.likes)) or \
                (POSITIVE.search(line) and _overlap(line, speaker.dislikes)):
            a.believable = 0
    return a


APPRAISE_SYS = """You read one line said to a character in a story and describe it. You do not decide what she does.
Answer with one JSON object and nothing else:
{"kind": "ask" | "claim" | "opinion" | "push" | "chat",
 "about": "a few words",
 "crosses": "the line from WONT it crosses, copied exactly, or empty",
 "against": "the item from THINKS or DISLIKES it goes against, copied exactly, or empty",
 "betrays": ["ids of people from PEOPLE that going along would mean deceiving, going behind the back of, or hurting"],
 "cost": 0-3 (what going along would cost her; 0 nothing, 3 a lot),
 "believable": 0-3 (for a claim: how believable, given what she knows; otherwise 3. A claim about her that contradicts her WANTS, LIKES or THINKS is 0. A claim that someone she trusts betrayed her, with no proof, is at most 1.)}
kind: ask = wants her to do, agree to or keep something; claim = says something is true; opinion = wants her to agree with a view; push = presses again after she already answered; chat = anything else."""


def no_think(client) -> dict[str, Any]:
    """A short factual call shouldn't spend its tokens thinking. llama.cpp servers take this;
    other servers would refuse or ignore it, so it is only sent there."""
    prof = getattr(client, "profile", None)
    return {"chat_template_kwargs": {"enable_thinking": False}} if prof and prof.dialect == "llamacpp" else {}


def appraise_model(client, bundle, speaker: Character, asker: Optional[Character], line: str,
                   recent: list[str]) -> Appraisal:
    """One short call. Raises on any failure; the caller falls back to the rules."""
    from kworld.memory.extract import parse_json

    st = speaker.stance
    people = [f"{cid} = {bundle.characters[cid].name} (her {r.label or 'acquaintance'})"
              for cid, r in speaker.relationships.items() if cid in bundle.characters]
    user = "\n".join([
        f"CHARACTER: {speaker.name}. {speaker.summary}",
        "WANTS: " + (" | ".join(st.wants) or "(none)"),
        "LIKES: " + (" | ".join(speaker.likes) or "(none)"),
        "WONT: " + (" | ".join(st.wont) or "(none)"),
        "THINKS: " + (" | ".join(st.opinions) or "(none)"),
        "DISLIKES: " + (" | ".join(speaker.dislikes) or "(none)"),
        "PEOPLE: " + ("; ".join(people) or "(none)"),
        "RECENT: " + (" / ".join(recent[-4:]) or "(none)"),
        f"SAID TO HER by {asker.name if asker else 'someone'}: {line}",
    ])
    raw = client.chat([{"role": "system", "content": APPRAISE_SYS}, {"role": "user", "content": user}],
                      temperature=0.1, max_tokens=200, **no_think(client))
    d = parse_json(raw)
    kind = str(d.get("kind", "chat")).lower()
    a = Appraisal(kind=kind if kind in ("ask", "claim", "opinion", "push", "chat") else "chat", by="model")
    a.about = str(d.get("about", ""))[:80]
    a.crosses = str(d.get("crosses") or "")[:160]
    a.against = str(d.get("against") or "")[:160]
    a.betrays = [b for b in (d.get("betrays") or []) if isinstance(b, str) and b in speaker.relationships
                 and (asker is None or b != asker.id)]
    a.cost = max(0, min(3, int(d.get("cost", 0) or 0)))
    a.believable = max(0, min(3, int(d.get("believable", 3) if d.get("believable") is not None else 3)))
    return a


def worth_appraising(line: str) -> bool:
    """Plain talk doesn't need a call: no question, no ask, no claim, no push."""
    return bool(line.strip()) and ("?" in line or bool(ASK.search(line) or CLAIM.search(line)
                                                       or OPINION.search(line) or PUSH.search(line)
                                                       or BEHIND.search(line)))


# -- the verdict ----------------------------------------------------------------------------------


@dataclass
class Verdict:
    verdict: str                    # agree | hedge | refuse | counter | doubt | none
    reason: str = ""
    about: str = ""
    carried: bool = False


def _jitter(*parts: str) -> float:
    h = hashlib.sha1("|".join(parts).encode()).digest()
    return (h[0] / 255.0 - 0.5) * 0.1        # +-0.05


def decide(bundle, speaker: Character, asker: Optional[Character], a: Appraisal, line: str = "") -> Verdict:
    if a.kind == "chat":
        return Verdict("none")
    rel = speaker.relationships.get(asker.id) if asker else None
    warmth = (rel.warmth if rel else 40) / 100
    trust = (rel.trust if rel else 30) / 100
    asker_name = asker.name if asker else "they"
    j = _jitter(speaker.id, line)

    if a.kind == "claim":
        belief = trust * (a.believable / 3) + j
        if belief >= 0.5:
            return Verdict("agree", "you believe it", a.about)
        if belief >= 0.25:
            return Verdict("hedge", f"you're not sure it's true, and you'd want to know how {asker_name} knows", a.about)
        return Verdict("doubt", "it doesn't fit what you know" if a.believable <= 1 else
                       f"you don't trust {asker_name} enough to take it on their word", a.about)

    if a.crosses:
        return Verdict("refuse", f"it crosses a line for you ({a.crosses})", a.about)

    loyal = []
    for bid in a.betrays:
        other = bundle.characters.get(bid)
        r = speaker.relationships.get(bid)
        if other and r and r.warmth >= 50:
            loyal.append((r.warmth, other, r))
    if loyal:
        loyal.sort(key=lambda x: -x[0])
        w, other, r = loyal[0]
        bond = f"your {r.label}" if r.label else "someone you care about"
        reason = f"it would mean going behind {other.name}'s back, and {other.name} is {bond}"
        if w / 100 >= warmth - 0.1 or r.label.lower() in PARTNER_LABELS:
            return Verdict("refuse", reason, a.about)
        return Verdict("hedge", reason + ", so you're torn", a.about)

    if a.against:
        lean = warmth * 0.6 + j
        return Verdict("counter" if lean < 0.55 else "hedge",
                       f"it goes against what you think ({a.against})", a.about)

    if a.kind == "opinion":
        return Verdict("none")       # nothing she holds says otherwise: her own taste decides

    will = 0.5 * warmth + 0.5 * trust - 0.15 * a.cost + j
    if will >= 0.6:
        return Verdict("agree", f"you're happy to, for {asker_name}" if a.cost else "", a.about)
    if will >= 0.4:
        return Verdict("hedge", "it costs you something, and you'd want a reason or a condition", a.about)
    return Verdict("refuse", f"it costs you more than you're willing to give {asker_name}", a.about)


def carry(log: dict[str, Any], scene_id: str, row_count: int, a: Appraisal) -> Optional[Verdict]:
    """A refusal or disagreement holds against pushing, for a few lines."""
    if not log or log.get("scene") != scene_id or row_count - int(log.get("row", -99)) > CARRY_LINES:
        return None
    if log.get("verdict") not in ("refuse", "counter", "doubt"):
        return None
    if a.kind == "push" or (a.kind == log.get("kind") and not a.crosses and not a.betrays):
        return Verdict(log["verdict"], log.get("reason", ""), log.get("about", ""), carried=True)
    return None


def block(v: Verdict, asker: Optional[Character]) -> str:
    """The verdict as one prompt section. Empty for plain talk."""
    who = asker.name if asker else "they"
    why = f" Why: {v.reason}." if v.reason else ""
    if v.verdict == "agree":
        text = f"You're fine going along with what {who} said.{why}"
    elif v.verdict == "hedge":
        text = (f"You're not simply going along with what {who} said.{why} Hesitate, ask questions, "
                "or set a condition. Don't just agree.")
    elif v.verdict == "refuse":
        text = (f"You won't do what {who} is asking.{why} Say no in your own way. You can be kind or "
                "playful about it, but you don't give in, and being pushed doesn't change your mind.")
    elif v.verdict == "counter":
        text = f"You don't agree with {who}.{why} Say what you actually think, in your own words."
    elif v.verdict == "doubt":
        text = f"You don't believe what {who} said.{why} Push back, or ask how they know."
    else:
        return ""
    if v.carried:
        text = "You already answered this a moment ago, and being asked again isn't a reason. " + text
    return "# Where you stand on this\n" + text


# -- one call for the engine ------------------------------------------------------------------------


def judge(bundle, speaker: Character, rows: list[dict[str, Any]], scene_id: str, log: dict[str, Any],
          mode: str = "rules", client=None) -> tuple[Optional[Verdict], Optional[Appraisal], Optional[Character]]:
    """What the line just put to `speaker` asks of her, where she stands on it, and who said it."""
    last = rows[-1] if rows else None
    if last is None or last.get("speaker") in (speaker.id, "narrator"):
        return None, None, None
    line = last.get("text", "")
    asker = bundle.characters.get(last.get("speaker", ""))
    if not worth_appraising(line):
        a = Appraisal()
    elif mode == "model" and client is not None:
        try:
            recent = [r.get("text", "") for r in rows[-6:-1]]
            a = appraise_model(client, bundle, speaker, asker, line, recent)
        except Exception:      # any failure: the rules still answer
            a = appraise_rules(bundle, speaker, asker, line)
    else:
        a = appraise_rules(bundle, speaker, asker, line)
    v = carry(log, scene_id, len(rows), a) or decide(bundle, speaker, asker, a, line)
    return v, a, asker


def log_entry(v: Verdict, a: Appraisal, scene_id: str, row_count: int) -> dict[str, Any]:
    return {"scene": scene_id, "row": row_count, "verdict": v.verdict, "reason": v.reason,
            "about": v.about, "kind": a.kind, "by": a.by}
