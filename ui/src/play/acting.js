// Turning words into acting. A reply arrives as text, with what the character does between
// asterisks or as plain narration; this picks the movements that fit it. No three.js here.

// The first rule that matches a piece of text names a gesture (see people.js for the clips).
const CUES = [
  ['kiss', /\bkiss(es|ing)?\b/i],
  ['hug', /\b(hug(s|ging)?|wraps? (my|her|his) arms?|pulls? you (in|close)|embrac\w+)\b/i],
  ['laugh', /\b(laugh(s|ing)?|giggl\w+|chuckl\w+|cracks? up|haha+|snort\w*)\b/i],
  ['wave', /\b(waves?|waving|hi there|hello|hey you|bye|see you|goodbye)\b/i],
  ['nod', /\b(nods?|nodding|yes|yeah|yep|sure|of course|okay|exactly|agreed)\b/i],
  ['shake', /\b(shakes? (my|her|his) head|no way|nope|never|absolutely not)\b/i],
  ['shrug', /\b(shrugs?|shrugging|no idea|i don'?t know|dunno|maybe|who knows|whatever)\b/i],
  ['point', /\b(points?|pointing|look at|over there|that one|come here)\b/i],
  ['think', /\b(thinks?|thinking|wonder\w*|hmm+|let me see|ponder\w*)\b/i],
  ['sigh', /\b(sighs?|sighing|exhal\w+|breathes? out|tired|exhausted)\b/i],
  ['stretch', /\b(stretch\w*|yawn\w*)\b/i],
  ['hair', /\b(hair|tucks?|curls?)\b/i],
  ['lean', /\b(leans?|leaning|closer|whisper\w*)\b/i],
  ['armsCrossed', /\b(crosses? (my|her|his) arms|folds? (my|her|his) arms|glar\w+|frown\w*|pout\w*)\b/i],
  ['handsHips', /\b(hands? on (my|her|his) hips?|seriously\?|excuse me)\b/i],
  ['clap', /\b(claps?|clapping|yay|amazing|brilliant)\b/i],
]
const TALK = ['talkOpen', 'talkSmall', 'talkCount', 'talkOut', 'talkHeart']

/** Split a reply into what is said and what is done, in order. */
export function split(text) {
  const out = []
  const re = /\*([^*]+)\*|\(([^)]+)\)/g
  let at = 0, m
  const add = (kind, t) => { const x = t.replace(/\s+/g, ' ').trim(); if (x) out.push({ kind, text: x }) }
  while ((m = re.exec(text))) { add('say', text.slice(at, m.index)); add('do', m[1] || m[2]); at = re.lastIndex }
  add('say', text.slice(at))
  return out
}

/** The spoken words only: what goes to the voice. */
export function spoken(text) { return split(text).filter((p) => p.kind === 'say').map((p) => p.text).join(' ') }

export function cue(text) {
  for (const [name, re] of CUES) if (re.test(text)) return name
  return null
}

let last = -1
/** A gesture for one sentence: what it asks for, or one of the talking hands. */
export function gestureFor(text, rnd = Math.random) {
  const c = cue(text)
  if (c) return c
  let i = Math.floor(rnd() * TALK.length)
  if (i === last) i = (i + 1) % TALK.length
  last = i
  return TALK[i]
}

/** Whole sentences ready to be said, and the rest still being written. Asterisks stay whole. */
export function takeSentences(buf, final = false) {
  const out = []
  let start = 0, star = false
  for (let i = 0; i < buf.length; i++) {
    const c = buf[i]
    if (c === '*') { star = !star; if (!star) { out.push(buf.slice(start, i + 1)); start = i + 1 } else if (buf.slice(start, i).trim()) { out.push(buf.slice(start, i)); start = i } }
    else if (!star && /[.!?…\n]/.test(c) && (i + 1 < buf.length ? /[\s"')\]*]/.test(buf[i + 1]) : final)) { out.push(buf.slice(start, i + 1)); start = i + 1 }
  }
  let rest = buf.slice(start)
  if (final && rest.trim()) { out.push(rest); rest = '' }
  return { ready: out.map((s) => s.trim()).filter(Boolean), rest }
}

// What someone is up to, from the engine's "doing" text, as a posture and a kind of spot.
const DOING = [
  ['serve', /\bshift\b|behind the (counter|bar)|serving|\bat work\b/i], ['eat', /getting (lunch|dinner|breakfast)|eating|having (lunch|dinner|breakfast|a snack)/i],
  ['cook', /cook|dinner|lunch|breakfast|bak(e|ing)|kitchen|stove/i], ['coffee', /coffee|tea\b/i],
  ['swim', /swim|pool|laps/i], ['read', /read|book|stud(y|ying)|homework/i], ['sleep', /sleep|nap|in bed/i],
  ['tv', /watch|tv|movie|film/i], ['wash', /shower|bath|washing up|dishes/i], ['laundry', /laundry|clothes/i],
  ['phone', /phone|scroll|text(ing)?\b/i], ['dance', /danc/i], ['garden', /garden|weeding|planting|watering/i], ['fix', /fixing|repair|tinker/i], ['browse', /shopping|browsing/i], ['clean', /clean|tid(y|ying)/i],
]
export function activity(doing) {
  for (const [name, re] of DOING) if (re.test(doing || '')) return name
  return ''
}
