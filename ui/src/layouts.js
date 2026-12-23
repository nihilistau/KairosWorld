// Where the room's panels sit: the world picture, the people, and the chat. Each panel is a
// box in percent of the stage ({x, y, w, h}) plus `c` when it is folded to its title bar.
// Built-in layouts can be changed and saved over; "Restore" brings a built-in back.

export const PANELS = ['world', 'people', 'chat']

export const BUILTIN = {
  'Side by side': {
    world: { x: 0, y: 0, w: 37, h: 38 },
    people: { x: 0, y: 39, w: 37, h: 61 },
    chat: { x: 38, y: 0, w: 62, h: 100 },
  },
  Theatre: {
    world: { x: 0, y: 0, w: 62, h: 58 },
    people: { x: 0, y: 59, w: 62, h: 41 },
    chat: { x: 63, y: 0, w: 37, h: 100 },
  },
  'People first': {
    people: { x: 0, y: 0, w: 46, h: 100 },
    world: { x: 47, y: 0, w: 53, h: 34 },
    chat: { x: 47, y: 35, w: 53, h: 65 },
  },
  'Chat only': {
    world: { x: 0, y: 0, w: 30, h: 6, c: true },
    people: { x: 31, y: 0, w: 30, h: 6, c: true },
    chat: { x: 0, y: 7, w: 100, h: 93 },
  },
}
const FIRST = 'Side by side'

const key = (user) => `kw-layout:${user || '-'}`

export function loadLayouts(user) {
  let s = {}
  try { s = JSON.parse(localStorage.getItem(key(user)) || '{}') } catch { s = {} }
  const saved = s.saved || {}
  const def = s.default && (saved[s.default] || BUILTIN[s.default]) ? s.default : FIRST
  const all = { ...BUILTIN, ...saved }
  return {
    saved,
    default: def,
    name: s.name || def,
    current: fill(s.current || all[def]),
    moments: s.moments ?? 'panels',      // story pictures and videos: 'panels' or 'popup'
    locked: !!s.locked,
  }
}

export function storeLayouts(user, st) {
  localStorage.setItem(key(user), JSON.stringify(st))
}

export function presets(st) {
  return { ...BUILTIN, ...st.saved }
}

// Any panel a layout leaves out gets the first layout's place for it.
export function fill(l) {
  const out = {}
  for (const p of PANELS) out[p] = { ...BUILTIN[FIRST][p], ...(l?.[p] || {}) }
  return out
}

export const clamp = (b) => {
  const w = Math.min(100, Math.max(12, b.w))
  const h = Math.min(100, Math.max(6, b.h))
  return { ...b, w, h, x: Math.min(100 - w, Math.max(0, b.x)), y: Math.min(100 - h, Math.max(0, b.y)) }
}

// The column count that makes n tiles of aspect `ratio` (w/h) as big as they can be in w x h.
export function bestColumns(n, w, h, ratio = 0.75) {
  if (n <= 1 || !w || !h) return 1
  let best = 1, size = 0
  for (let cols = 1; cols <= n; cols++) {
    const rows = Math.ceil(n / cols)
    const tw = w / cols, th = h / rows
    const s = Math.min(tw, th * ratio)
    if (s > size + 0.5) { size = s; best = cols }
  }
  return best
}
