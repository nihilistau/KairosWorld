// What the marks on a modelled place mean to the game (tools/world3d/areas/README.md lists them). Plain
// numbers and words in and out (no three.js), so it is tested in node. x is east, y up, z south.

const PI = Math.PI
export const angle = (a) => Math.atan2(Math.sin(a), Math.cos(a))
/** Compass degrees (0 north, 90 east) to the yaw a person facing that way has. */
export const facing = (deg) => angle(PI - deg * PI / 180)
/** The same for a camera, which looks the other way round. */
export const looking = (deg) => angle(-deg * PI / 180)

const say = (part) => part.split('-').filter((w, i) => !i || (w.length > 1 && !/\d/.test(w))).join(' ').replace(/\d+$/, '')

/** Seats of one thing as spots for people. */
export function seats(kw) {
  if (kw.use !== 'sit') return []
  const soft = /sofa|couch|armchair/.test(kw.part || '')
  return (kw.seats || []).map(([x, h, z]) => ({ kind: h > 0.58 ? 'stool' : 'sit', x, z, h, yaw: facing(kw.face || 0), does: soft ? ['read', 'phone', 'drink', 'tv'] : ['read', 'phone', 'drink'] }))
}

// use -> what things.js offers, and what it is called here
const USES = {
  lamp: { use: 'lamp', on: true }, coffee: { use: 'coffee' }, tap: { use: 'tap' }, music: { use: 'music' }, tv: { use: 'tv' }, candle: { use: 'candle', on: true }, fire: { use: 'fire' }, stove: { use: 'stove' },
  read: { use: 'book' }, drink: { use: 'glass', name: 'Have a sip', said: 'has a sip' },
  play: { use: 'music', off: 'Stop playing', saidOff: 'stops playing' },
  order: { use: 'look', name: 'Order something', said: 'orders something to eat', shot: 'clink' }, pay: { use: 'look', name: 'Pay', said: 'pays at the till', shot: 'click' },
  write: { use: 'look', name: 'Write something down', said: 'writes something down', shot: 'book' }, ring: { use: 'look', name: 'Ring the bell', said: 'rings the bell', shot: 'clink' },
  bin: { use: 'look', name: 'Throw something away', said: 'throws something away', shot: 'fabric' }, turn: { use: 'open', name: 'Turn it', off: 'Turn it back' },
}
const NAMES = {
  book: (w) => (/book|shelves|stack|record|catalogue|ledger/.test(w) ? null : { name: `Read the ${w}`, said: `reads the ${w}` }),
  music: (w, u) => (u === 'play' ? { name: `Play the ${w}`, said: `plays the ${w}` } : null),
  look: (w, u) => (USES[u] ? null : w === 'rail' ? { name: 'Look at the clothes', said: 'looks through the clothes' } : { name: `Look at the ${w}`, said: `looks at the ${w}` }),
}
/** What one mark lets you do, as a spec for makeThing (without `at`), or null for things with nothing to do. */
export function thingOf(kw) {
  if (kw.light) return null
  const w = say(kw.part || 'it')
  if (kw.use === 'sit' || kw.use === 'table') return null
  if (kw.use) { const s = USES[kw.use] || { use: 'look' }; return { id: kw.part, ...s, ...NAMES[s.use]?.(w, kw.use) } }
  if (!kw.motion) return null
  if (/curtain|blind/.test(w)) return { id: kw.part, use: 'open', name: 'Draw the curtain', off: 'Open the curtain' }
  if (/^door|door$/.test(w)) return { id: kw.part, use: 'open', name: 'Open the door', off: 'Close the door' }
  return { id: kw.part, use: 'open', name: kw.motion === 'hinge' ? `Open the ${w}` : `Move the ${w}`, off: kw.motion === 'hinge' ? `Close the ${w}` : 'Move it back' }
}

// The house's own words (tools/world3d/README.md): what each one offers.
const look = (name, said, shot) => ({ use: 'look', name, said, shot })
const HOUSE = {
  bath: look('Feel the water', 'trails a hand in the bath', 'splash'), shower: { use: 'shower' }, washer: { use: 'washer' }, bbq: { use: 'bbq' }, books: { use: 'book' },
  wine: { use: 'glass', name: 'Have a sip of wine' }, mirror: look('Look in the mirror', 'looks in the mirror'), window: look('Look out of the window', 'looks out of the window'),
  toilet: look('Flush the toilet', 'flushes the toilet', 'flush'), towel: look('Take a towel', 'takes a towel', 'fabric'), towels: look('Straighten the towels', 'straightens the towels', 'fabric'),
  clothes: look('Look through the clothes', 'looks through the clothes', 'fabric'), coats: look('Look through the coats', 'looks through the coats', 'fabric'), hamper: look('Look in the hamper', 'looks in the hamper', 'fabric'), iron: look('Iron something', 'irons something', 'fabric'),
  flower: look('Smell the flowers', 'smells the flowers'), plant: look('Look at the plant', 'looks at the plant'), oil: look('Smell the oils', 'smells the oils', 'clink'), picture: look('Look at the picture', 'looks at the picture'),
  puddle: look('Splash in the puddle', 'splashes in the puddle', 'splash'), box: look('Look in the boxes', 'looks in the boxes', 'fabric'), boxes: look('Look in the boxes', 'looks in the boxes', 'fabric'), mail: look('Check the mailbox', 'checks the mailbox', 'click'),
  easel: look('Paint a little', 'paints a little', 'fabric'), workbench: look('Tinker at the workbench', 'tinkers at the workbench', 'clink'), tools: look('Look through the tools', 'looks through the tools', 'clink'), car: look('Look at the car', 'looks at the car'),
}
const PARTS = [
  [/curtain/, 'the curtain', 'fabric', ['Draw', 'draws', 'Open', 'opens']], [/^slider-shower/, 'the shower door', 'slide'], [/^door-linen/, 'the linen cupboard', 'hinge'], [/^shutter/, 'the garage door', 'lift'], [/^gate/, 'the gate', 'hinge'], [/^drawer/, 'the drawer', 'drawer'],
  [/^fridge/, 'the fridge', 'seal'], [/^freezer/, 'the freezer', 'seal'], [/^oven-lower/, 'the lower oven', 'seal'], [/^oven/, 'the oven', 'seal'], [/^cooler/, 'the cooler', 'seal'], [/^slider/, 'the glass door', 'slide'], [/^door/, 'the door', 'hinge'],
]
/** What a mark in the house offers: {use, name, part} with a word to use it by, or a moving part alone ({part}). Null for places to be. */
export function homely({ use, name = '', part = '' }) {
  if (/^(sit|lie|swim)$/.test(use || '')) return null
  const id = part || name || use
  if (use === 'lamp') return { id, use: 'lamp', on: true, ...(/light|bulb/.test(name) ? { name: 'Turn the light on', off: 'Turn the light off', said: 'turns the light on', saidOff: 'turns the light off' } : {}) }
  if (use === 'light') return { id: 'lights', use: 'lamp', on: true, name: 'Turn the lights up', off: 'Turn the lights down', said: 'turns the lights up', saidOff: 'turns the lights down' }
  if (/^tap-bath/.test(part)) return { id, use: 'bath' }
  if (HOUSE[use]) return { id, ...HOUSE[use] }
  if (USES[use]) return { id, ...USES[use], ...(use === 'read' && name ? { name: `Read the ${name}`, said: `reads the ${name}` } : {}) }
  const p = PARTS.find(([re]) => re.test(part))
  if (p) { const [, what, shot, [open, opens, shut, shuts] = ['Open', 'opens', 'Close', 'closes']] = p; return { id, use: 'open', name: `${open} ${what}`, off: `${shut} ${what}`, said: `${opens} ${what}`, saidOff: `${shuts} ${what}`, shot } }
  return use === 'drawer' ? { id, ...look('Look in the drawers', 'looks through the drawers', 'drawer') } : null
}

/** Two leaves of one doorway: door-street-w and door-street-e, or doors that share one name. */
export const leaves = (part, all) => all.filter((p) => p === part || (/-[a-z]$/.test(part) && /-[a-z]$/.test(p) && p.slice(0, -2) === part.slice(0, -2)))

/** The world's ways out beside the model's: [{...way, mark}] (mark null: the model has none), and marks left over. */
export function pair(ways, marks) {
  const left = marks.slice()
  const list = ways.map((w) => { const i = left.findIndex((m) => m.exit === w.to); return { ...w, mark: i < 0 ? null : left.splice(i, 1)[0] } })
  return { list, shut: left }
}

/** Where a moved part is at `u` (0 shut, 1 open): an offset along or a turn about one of its own axes. */
export function moved(kw, u) {
  const v = (kw.amount ?? (kw.motion === 'spin' ? PI * 2 : 1)) * u, i = 'xyz'.indexOf(kw.axis || 'y'), out = { at: [0, 0, 0], turn: [0, 0, 0] }
  out[kw.motion === 'hinge' || kw.motion === 'spin' ? 'turn' : 'at'][i] = v
  return out
}
