import { DOINGS, GESTURES } from './moves.js'

// The movements a world has: the ones the app comes with (moves.js) and the ones made in the
// Movements editor, saved as poses at moments in time (kworld/world/schema.py, Move). This turns a
// saved one into something people.js can play, and decides who does what and when. No three.js here.

// Numbers that say where something goes. The rest are added to whatever the body is doing.
export const PLACED = new Set(['L', 'R'].flatMap((s) => [`h${s}x`, `h${s}y`, `h${s}z`, `e${s}`, `t${s}`, `b${s}`, `c${s}`, `f${s}x`, `f${s}y`, `f${s}z`, `p${s}`, `y${s}`, `k${s}`]))
/** Numbers for the hips, legs and the body as a whole: someone sitting keeps their own. */
export const isLower = (c) => /^(hip(X|Y|Z|Yaw|Pitch|Roll)|f[LR][xyz]|[pyk][LR]|roll|pitch|lift|up|spin|goX|goZ|(hip|knee|ankle|toes)[LR]\.[xyz])$/.test(c)
/** Each posture in terms of what a movement was made in. */
export const postureOf = (name) => (name === 'stool' ? 'sit' : name || 'stand')

const clamp = (v, a, b) => Math.max(a, Math.min(b, v))

/** One number's path through the poses: [[t, value, ease]...], in order. */
export function tracks(keys) {
  const out = {}
  for (const k of keys) for (const c in k.pose) (out[c] ||= []).push([k.t, k.pose[c], k.ease || 'smooth'])
  return out
}

/** The value of a path at a time. Smooth stretches pass every pose without overshooting it. */
export function valueAt(track, t, loop = 0) {
  const n = track.length
  if (n === 1) return track[0][1]
  const get = (i) => (loop ? [track[((i % n) + n) % n][0] + Math.floor(i / n) * loop, track[((i % n) + n) % n][1], track[((i % n) + n) % n][2]] : track[clamp(i, 0, n - 1)])
  let i = n - 1
  while (i >= 0 && track[i][0] > t) i--
  if (!loop && i < 0) return track[0][1]
  if (!loop && i >= n - 1) return track[n - 1][1]
  const a = get(i), b = get(i + 1), len = b[0] - a[0]
  if (len <= 0 || a[2] === 'hold') return a[1]
  const u = (t - a[0]) / len
  if (a[2] === 'linear') return a[1] + (b[1] - a[1]) * u
  // Slopes at both ends: none at a peak, else the gentle mean of what is on either side.
  const slope = (p, q, r) => {
    const h0 = q[0] - p[0], h1 = r[0] - q[0]
    if (h0 <= 0 || h1 <= 0) return 0
    const d0 = (q[1] - p[1]) / h0, d1 = (r[1] - q[1]) / h1
    if (d0 * d1 <= 0) return 0
    const w0 = 2 * h1 + h0, w1 = h1 + 2 * h0
    return (w0 + w1) / (w0 / d0 + w1 / d1)
  }
  const m0 = slope(get(i - 1), a, b) * len, m1 = slope(a, b, get(i + 2)) * len
  const u2 = u * u, u3 = u2 * u
  return (2 * u3 - 3 * u2 + 1) * a[1] + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * b[1] + (u3 - u2) * m1
}

/** Every number a movement sets, at a time. */
export function sample(move, t, tr = tracks(move.keys)) {
  const out = {}, loop = move.loop ? move.length : 0, at = loop ? ((t % loop) + loop) % loop : t
  for (const c in tr) out[c] = valueAt(tr[c], at, loop)
  return out
}

/** A saved movement in the form moves.js uses: `to` numbers are gone to, `on` numbers are added. */
export function compile(move) {
  const tr = tracks(move.keys), all = Object.keys(tr), up = {}, low = {}
  for (const c of all) (isLower(c) ? low : up)[c] = tr[c]
  let last = null
  const at = (t, whole) => {
    if (last && last.t === t && last.whole === whole) return last
    const v = { ...sample(move, t, up), ...(whole ? sample(move, t, low) : {}) }
    last = { t, whole, to: {}, on: {} }
    for (const c in v) (PLACED.has(c) ? last.to : last.on)[c] = v[c]
    return last
  }
  const rounds = Math.max(1, move.rounds || 1)
  return { saved: true, name: move.name, id: move.id, loop: !!move.loop, len: move.length * rounds, round: move.length, posture: move.posture || 'stand', lower: Object.keys(low).length > 0, upper: Object.keys(up).length > 0,
    driven: new Set(all), head: all.some((c) => /^(hd|head|neck)/.test(c)), prop: move.prop || null, to: (t, whole) => at(t, whole).to, on: (t, whole) => at(t, whole).on }
}

const plain = (s) => ` ${(s || '').toLowerCase().replace(/[^\p{L}\p{N}']+/gu, ' ').trim()} `
const says = (text, words) => (words || []).reduce((n, w) => { const p = plain(w); return p.trim() && text.includes(p) ? Math.max(n, p.length) : n }, 0)

export class Library {
  /** `saved` as the server lists them; `inside(place)` gives a place and everything it is in. */
  constructor(saved = [], inside = (p) => [p]) {
    this.saved = saved; this.inside = inside
    this.settings = {}
    for (const m of saved) if (m.builtin) this.settings[m.builtin] ||= m
    this.clips = new Map(saved.filter((m) => m.keys?.length).map((m) => [m.id, compile(m)]))
    this.own = saved.filter((m) => this.clips.has(m.id))
  }
  can(m, who) { return !m.off && (!m.who?.length || m.who.includes(who)) }
  /** Whether someone does this now: theirs to do, the right place and mood, and the dice. */
  fits(m, who, { place, mood, dice = Math.random } = {}) {
    return this.can(m, who) && (!m.places?.length || (place && this.inside(place).some((p) => m.places.includes(p))))
      && (!m.moods?.length || m.moods.includes(mood || 'calm')) && ((m.chance ?? 1) >= 1 || dice() < m.chance)
  }
  /** The movement called `name` (one of the app's, or a saved one's id) as this person does it; null if they don't. */
  get(who, name) {
    const clip = this.clips.get(name)
    if (clip) return this.can(this.own.find((m) => m.id === name), who) ? clip : null
    if (this.settings[name] && !this.can(this.settings[name], who)) return null
    // Their very own version comes before one for everybody.
    const mine = this.own.filter((m) => m.replaces === name && this.can(m, who)).sort((a, b) => (b.who?.length ? 1 : 0) - (a.who?.length ? 1 : 0))[0]
    return mine ? this.clips.get(mine.id) : GESTURES[name] || DOINGS[name] || null
  }
  name(m) { return m.builtin || m.id }
  best(who, text, field, ctx) {
    const t = plain(text)
    let best = null
    for (const m of this.saved) {
      const n = says(t, m[field])
      if (n && (!best || n > best.n) && this.fits(m, who, ctx) && this.get(who, this.name(m))) best = { n, name: this.name(m) }
    }
    return best?.name || null
  }
  /** What someone's own words bring up. The longest match wins. */
  said(who, text, ctx) { return this.best(who, text, 'keywords', ctx) }
  /** What your words to them bring up. */
  heard(who, text, ctx) { return this.best(who, text, 'heard', ctx) }
  /** Something for a situation: 'arrive', 'you-arrive', 'leave', 'idle', 'talking', 'listening', 'mood'. */
  when(who, what, ctx = {}) {
    const all = this.saved.filter((m) => m.when?.includes(what) && this.fits(m, who, ctx) && this.get(who, this.name(m)))
    return all.length ? this.name(all[Math.floor((ctx.dice || Math.random)() * all.length) % all.length]) : null
  }
  /** What they do for as long as they are up to something, or null for the app's own choice. */
  doing(who, text, ctx) { return text ? this.best(who, text, 'doing', ctx) : null }
  menu(who) { return this.saved.filter((m) => m.menu && this.can(m, who) && this.get(who, this.name(m))).map((m) => ({ id: this.name(m), name: m.name })) }
}
