import { JOINTS, REST, pose } from '../play/body.js'
import { PLACED, compile, sample, tracks, valueAt } from '../play/library.js'
import { DOINGS, GESTURES, POSTURES } from '../play/moves.js'

// Changing a movement, as plain functions: each takes a movement and gives back a new one. Every pose
// of a movement being edited holds the same set of numbers, so a change to one pose stays in that pose.

export const HEIGHT = { sit: 0.45, lie: 0.5, recline: 0.5, float: 1.2 }
export const base = (posture) => pose(POSTURES[posture]?.(HEIGHT[posture] || 0, 0) || {})
const round = (v) => Math.round(v * 1e4) / 1e4
const NEAR = 0.02
export const SNAP = 0.05
export const snap = (t) => round(Math.round(t / SNAP) * SNAP)

export const blank = (name = 'New movement') => ({ id: null, name, length: 1.5, loop: false, rounds: 1, posture: 'stand', keys: [{ t: 0, pose: {} }, { t: 1.5, pose: {} }] })

/** The whole body at a time: the posture it was made in, with the movement on top. */
export function poseAt(move, t, clip = compile(move)) {
  const p = base(move.posture), to = clip.to(t, true), on = clip.on(t, true)
  // A hand that is put somewhere leaves the turn it had at rest (as people.js does).
  for (const s of ['L', 'R']) if (`h${s}x` in to) for (const k of [`t${s}`, `b${s}`]) if (!(k in to)) p[k] = 0
  Object.assign(p, to)
  for (const k in on) p[k] = (p[k] || 0) + on[k]
  return p
}

/** The value a number has when the movement leaves it alone, in the movement's own terms. */
export const still = (posture, c) => (PLACED.has(c) ? base(posture)[c] : 0)
/** From numbers read off the body to the movement's own: what is added counts from the posture. */
export function asMove(posture, changes) {
  const b = base(posture), out = {}
  for (const c in changes) out[c] = PLACED.has(c) ? changes[c] : changes[c] - (b[c] || 0)
  return out
}
export const channels = (move) => Object.keys(tracks(move.keys))
export const keyAt = (move, t) => move.keys.findIndex((k) => Math.abs(k.t - t) < NEAR)

/** Every pose holding every number the movement uses. */
export function level(move) {
  const tr = tracks(move.keys), all = Object.keys(tr), loop = move.loop ? move.length : 0
  return { ...move, keys: move.keys.map((k) => ({ ease: 'smooth', ...k, pose: Object.fromEntries(all.map((c) => [c, k.pose[c] ?? round(valueAt(tr[c], k.t, loop))])) })) }
}

/** A pose at this time: the one there already, or a new one of how the body is then. */
export function addKey(move, t) {
  if (keyAt(move, t) >= 0) return move
  const p = sample(move, t), before = move.keys.filter((k) => k.t < t).at(-1)
  const key = { t: round(t), pose: Object.fromEntries(Object.entries(p).map(([c, v]) => [c, round(v)])), ease: before?.ease || 'smooth' }
  return { ...move, keys: [...move.keys, key].sort((a, b) => a.t - b.t) }
}

/** Set numbers at a time. Something the movement did not use yet starts from rest in the other poses. */
export function setAt(move, t, changes) {
  const m = addKey(move, t), i = keyAt(m, t), had = new Set(channels(m)), fresh = Object.keys(changes).filter((c) => !had.has(c))
  const start = Object.fromEntries(fresh.map((c) => [c, round(still(m.posture, c))]))
  const set = Object.fromEntries(Object.entries(changes).map(([c, v]) => [c, round(v)]))
  return { ...m, keys: m.keys.map((k, n) => ({ ...k, pose: { ...start, ...k.pose, ...(n === i ? set : {}) } })) }
}

export function removeKey(move, i) { return move.keys.length < 2 ? move : { ...move, keys: move.keys.filter((_, n) => n !== i) } }
/** Slide one pose along the line. It never lands on another or leaves the movement. */
export function moveKey(move, i, t) {
  const to = snap(Math.max(0, Math.min(move.length, t)))
  if (move.keys.some((k, n) => n !== i && Math.abs(k.t - to) < NEAR)) return { move, i }
  const key = { ...move.keys[i], t: to }, keys = move.keys.map((k, n) => (n === i ? key : k)).sort((a, b) => a.t - b.t)
  return { move: { ...move, keys }, i: keys.indexOf(key) }
}
export function setKey(move, i, more) { return { ...move, keys: move.keys.map((k, n) => (n === i ? { ...k, ...more } : k)) } }
/** A new length: stretched with its poses, or only the end moved (poses past it are dropped). */
export function setLength(move, length, stretch = true) {
  const len = round(Math.max(0.1, Math.min(60, length)))
  if (!stretch) return { ...addKey(move, Math.min(len, move.length)), length: len, keys: addKey(move, Math.min(len, move.length)).keys.filter((k) => k.t <= len) }
  const keys = []
  for (const k of move.keys) { const t = Math.min(len, round(k.t * len / move.length)); if (!keys.length || t - keys.at(-1).t > 1e-3) keys.push({ ...k, t }) }
  return { ...move, length: len, keys }
}
/** Let go of some of the body: it goes back to doing what it would do anyway. */
export function release(move, list) {
  const gone = new Set(list)
  return { ...move, keys: move.keys.map((k) => ({ ...k, pose: Object.fromEntries(Object.entries(k.pose).filter(([c]) => !gone.has(c))) })) }
}
/** Put a copied pose down at a time. What the copy has nothing for goes back to rest. */
export function paste(move, t, copy) {
  const all = Object.fromEntries(channels(move).map((c) => [c, still(move.posture, c)]))
  return setAt(move, t, { ...all, ...copy })
}

// -- left and right ----------------------------------------------------------------------------------

const TURNED = new Set(['hipX', 'hipYaw', 'hipRoll', 'spY', 'spR', 'hdY', 'hdR', 'roll', 'spin', 'goX'])
/** The same number on the other side: [name, sign]. */
export function other(c) {
  const dot = c.indexOf('.')
  if (dot > 0) { const j = c.slice(0, dot), a = c[dot + 1], side = j.at(-1); return [`${side === 'L' ? `${j.slice(0, -1)}R` : side === 'R' ? `${j.slice(0, -1)}L` : j}.${a}`, a === 'x' ? 1 : -1] }
  const m = /^(h|f)([LR])([xyz])$/.exec(c)
  if (m) return [`${m[1]}${m[2] === 'L' ? 'R' : 'L'}${m[3]}`, m[3] === 'x' ? -1 : 1]
  const n = /^(e|t|b|c|p|y|k|sh)([LR])$/.exec(c)
  if (n) return [`${n[1]}${n[2] === 'L' ? 'R' : 'L'}`, n[1] === 'y' ? -1 : 1]
  return [c, TURNED.has(c) ? -1 : 1]
}
export const flipPose = (p) => Object.fromEntries(Object.entries(p).map(([c, v]) => { const [o, s] = other(c); return [o, v * s || 0] }))
/** The numbers of one side given to the other as well. Those of the middle stay. */
export function bothSides(p) {
  const out = { ...p }
  for (const c in p) { const [o, s] = other(c); if (o !== c) out[o] = p[c] * s || 0 }
  return out
}
export const flip = (move) => level({ ...move, keys: move.keys.map((k) => ({ ...k, pose: flipPose(k.pose) })) })

// -- the app's own movements as poses ----------------------------------------------------------------

const ROUND = { cook: 1.43, chop: 0.57, wash: 1.05, coffee: 2, drink: 7, eat: 4.2, read: 9, phone: 10, fold: 4.19, laundry: 4.19, fix: 0.57, dance: 2.1, clean: 2.42, serve: 7.85, browse: 6, tv: 2, garden: 2 }

/** One of the app's movements, turned into poses that can be edited. As few as keep it true. */
export function fromBuiltin(id, name) {
  const g = GESTURES[id] || DOINGS[id], loop = !GESTURES[id], length = loop ? ROUND[id] || 2 : g.len
  const at = (t) => {
    const to = g.to?.(t) || {}, on = g.on?.(t) || {}, out = {}
    for (const c of new Set([...Object.keys(to), ...Object.keys(on)])) out[c] = (c in to ? to[c] : PLACED.has(c) ? REST[c] : 0) + (on[c] || 0)
    return out
  }
  const n = Math.max(2, Math.round(length / 0.05)), all = Array.from({ length: n + 1 }, (_, i) => ({ t: round(i / n * length), pose: at(i / n * length) }))
  if (loop) all.pop()
  // Take away, one by one, the pose that is missed least, for as long as nobody would see the difference.
  const names = Object.keys(all[0].pose), kept = all.map((_, i) => i)
  const missed = (k) => {      // how far off things get without kept[k]: only the stretch around it can change
    const m = kept.length, near = []
    for (let d = -3; d <= 3; d++) { const i = k + d; if (d && (loop || (i >= 0 && i < m))) near.push([kept[((i % m) + m) % m], Math.floor(i / m) * length]) }
    const tr = names.map((c) => near.map(([i, by]) => [all[i].t + by, all[i].pose[c], 'smooth']))
    const lo = near.findLast(([i, by]) => all[i].t + by < all[kept[k]].t), hi = near.find(([i, by]) => all[i].t + by > all[kept[k]].t)
    let worst = 0
    for (let i = Math.max(0, kept[k] - 60); i <= Math.min(all.length - 1, kept[k] + 60); i++) if (all[i].t > all[lo[0]].t + lo[1] && all[i].t < all[hi[0]].t + hi[1]) names.forEach((c, n) => { worst = Math.max(worst, Math.abs(valueAt(tr[n], all[i].t) - all[i].pose[c])) })
    return worst
  }
  while (kept.length > 5) {
    const to = kept.length - (loop ? 0 : 1)
    let least = 0.03, at_ = -1
    for (let k = 1; k < to; k++) { const e = missed(k); if (e < least) { least = e; at_ = k } }
    if (at_ < 0) break
    kept.splice(at_, 1)
  }
  if (kept.length <= 5 && names.every((c) => all.every((k) => Math.abs(k.pose[c] - all[0].pose[c]) < 1e-3))) kept.splice(1, kept.length - (loop ? 1 : 2))
  return level({ ...blank(name), length: round(length), loop, prop: g.prop || null, keys: kept.map((i) => all[i]).map((k) => ({ t: k.t, ease: 'smooth', pose: Object.fromEntries(Object.entries(k.pose).map(([c, v]) => [c, round(v)])) })) })
}

// -- what the editor calls things ---------------------------------------------------------------------

const NAMES = { waist: 'Waist', back: 'Back', chest: 'Chest', neck: 'Neck', head: 'Head', collar: 'collar', shoulder: 'shoulder', elbow: 'elbow', wrist: 'hand', hip: 'hip', knee: 'knee', ankle: 'foot', toes: 'toes', hips: 'Hips', body: 'Whole body' }
const KNUCKLE = ['', ' base', ' middle', ' tip']
export function label(j) {
  if (NAMES[j]) return NAMES[j]
  const side = j.at(-1) === 'L' ? 'Left' : 'Right', k = j.slice(0, -1), m = /^([a-z]+)([123])$/.exec(k)
  return m ? `${side} ${m[1]}${m[1] === 'thumb' ? '' : ' finger'}${KNUCKLE[m[2]]}` : `${side} ${NAMES[k]}`
}
export const isFinger = (j) => /[123][LR]$/.test(j)
export const PARTS = ['body', 'hips', ...JOINTS]
const TORSO = ['Forward and back', 'Turn', 'Tilt'], LIMB = ['Swing forward', 'Twist', 'Lift sideways'], HINGE = ['Bend', 'Twist', 'Sideways']
const AXES = { collar: ['Roll', 'Forward and back', 'Raise'], shoulder: LIMB, hip: LIMB, elbow: HINGE, knee: HINGE, wrist: ['Bend', 'Twist', 'Sideways'], ankle: ['Up and down', 'Turn', 'Tilt'], toes: ['Up and down', 'Turn', 'Tilt'] }

// kind: 'angle' (radians, shown in degrees), 'length' (metres, shown in cm) or 'share' (0 to 1).
const n = (c, name, kind = 'angle', min = -Math.PI, max = Math.PI, sign = 1) => ({ c, name, kind, min, max, sign })
/** The sliders of a part of the body. The same direction means the same thing on both sides. */
export function dials(j) {
  if (j === 'face') return [n('smile', 'Smile', 'share', 0, 1), n('brow', 'Brows', 'share', -1, 1), n('mouth', 'Open mouth', 'share', 0, 1), n('round', 'Round the lips', 'share', 0, 1), n('blink', 'Close eyes', 'share', 0, 1)]
  if (j === 'body') return [n('up', 'Off the floor', 'length', -0.5, 2), n('goX', 'Step sideways', 'length', -2, 2), n('goZ', 'Step forward', 'length', -2, 2), n('spin', 'Turn round', 'angle', -4 * Math.PI, 4 * Math.PI), n('pitch', 'Tip over', 'angle'), n('roll', 'Roll sideways', 'angle')]
  if (j === 'hips') return [n('hipY', 'Up and down', 'length', -0.8, 0.3), n('hipX', 'Sideways', 'length', -0.4, 0.4), n('hipZ', 'Forward and back', 'length', -0.5, 0.5), n('hipPitch', 'Tip forward', 'angle', -2, 2), n('hipYaw', 'Turn', 'angle', -2, 2), n('hipRoll', 'Tilt', 'angle', -1.2, 1.2)]
  const s = j.at(-1), side = s === 'L' || s === 'R', k = side ? j.slice(0, -1).replace(/\d$/, '') : j, sg = s === 'R' ? -1 : 1
  const names = !side ? TORSO : AXES[k] || ['Curl', 'Twist', 'Spread']
  const out = ['x', 'y', 'z'].map((a, i) => n(`${j}.${a}`, names[i], 'angle', -Math.PI, Math.PI, a === 'x' ? 1 : side ? sg : 1))
  if (k === 'wrist') out.push(n(`h${s}x`, 'Hand: out to the side', 'length', -1, 1, sg), n(`h${s}y`, 'Hand: height', 'length', -0.2, 2.2), n(`h${s}z`, 'Hand: forward', 'length', -0.8, 0.9), n(`e${s}`, 'Elbow out', 'share', 0, 1.5), n(`c${s}`, 'Close the hand', 'share', 0, 1.6))
  if (k === 'collar') out.push(n(`sh${s}`, 'Shrug', 'share', -1, 1.2))
  if (k === 'ankle') out.push(n(`f${s}x`, 'Foot: out to the side', 'length', -1, 1, sg), n(`f${s}y`, 'Foot: height', 'length', 0, 1.6), n(`f${s}z`, 'Foot: forward', 'length', -0.9, 0.95), n(`y${s}`, 'Toes out', 'angle', -1.2, 1.2, sg), n(`k${s}`, 'Knee out', 'share', -1, 2))
  return out
}
/** Can be pulled about as well as turned. */
export const pulls = (j) => j === 'body' || j === 'hips' || /^(wrist|ankle)[LR]$/.test(j)
