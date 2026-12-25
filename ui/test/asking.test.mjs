import assert from 'node:assert/strict'
import test from 'node:test'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { WORN, partsOf } from '../src/play/parts.js'
import { Atmosphere, heard, madeOf, sunAt } from '../src/play/weather.js'

const at = (t) => `2026-01-05T${t}:00+11:00`
const run = (a, s, strike, rnd = Math.random) => { let n = 0; for (let t = 0; t < s; t += 0.05) n += a.tick(0.05, strike, rnd) ? 1 : 0; return n }

test('asked for night, the evening runs on for a few seconds instead of jumping', () => {
  const a = new Atmosphere(); a.set(at('18:00'), null); assert.equal(a.now.hour, 18); assert.equal(a.moving, false)
  a.set(at('21:30'), 'snow'); a.tick(1); assert.ok(a.now.hour > 18 && a.now.hour < 21.5); assert.ok(a.now.snow > 0 && a.now.snow < 1)
  run(a, 8); assert.equal(a.now.hour, 21.5); assert.equal(a.now.snow, 1); assert.equal(a.now.rain, 0); assert.equal(a.moving, false)
})
test('morning after a night comes round by midnight, never backwards', () => {
  const a = new Atmosphere(); a.set(at('22:00'), 'clear'); a.set(at('08:00'), 'clear')
  const seen = []; for (let i = 0; i < 100; i++) { a.tick(0.05); seen.push(a.now.hour) }
  assert.equal(seen.at(-1), 8); assert.ok(seen.some((h) => h > 23) && seen.some((h) => h < 4)); assert.ok(!seen.some((h) => h > 9 && h < 21))
})
test('minutes going by are not a change to watch', () => { const a = new Atmosphere(); a.set(at('18:00'), null); a.set(at('18:02'), null); assert.equal(a.moving, false) })
test('a storm flashes now and then, with thunder after', () => {
  const a = new Atmosphere(), late = []; a.set(at('22:00'), 'storm'); let bright = 0
  for (let t = 0; t < 60; t += 0.05) { a.tick(0.05, (s) => late.push(s)); bright = Math.max(bright, a.flash) }
  assert.ok(late.length >= 3 && late.length <= 13); assert.ok(late.every((s) => s >= 0.5 && s < 3.2)); assert.ok(bright > 0.4)
})
test('a world nobody has asked anything of keeps its rain', () => { assert.deepEqual(madeOf(null), madeOf('rain')); assert.equal(madeOf('clear').rain, 0); assert.ok(sunAt(12.6).high > sunAt(7).high) })
test('what is heard follows the weather, inside and out', () => {
  const bed = { room: 1, rainInside: 0.7, crickets: 1 }, air = (w) => madeOf(w)
  assert.equal(heard(bed, air('rain'), false).rainInside, 0.7); assert.equal(heard(bed, air('clear'), false).rainInside, undefined); assert.equal(heard(bed, air('clear'), false).room, 1)
  assert.equal(heard({ room: 1 }, air(null), false).rainInside, undefined, 'a silent room stays silent until rain is asked for')
  assert.ok(heard({ room: 1 }, air('rain'), false, true).rainInside > 0); assert.ok(heard({}, air('snow'), true, true).wind > 0); assert.equal(heard(bed, air('snow'), false).crickets, undefined)
})

const names = (file) => { const b = readFileSync(file), n = b.readUInt32LE(12); return JSON.parse(b.subarray(20, 20 + n).toString()).materials.map((m) => m.name) }
const ROOMS = new URL('../../worlds/shannon/scene3d/', import.meta.url), AREAS = new URL('../public/areas/', import.meta.url), PEOPLE = new URL('../../worlds/shannon/scene3d/people/', import.meta.url)
const models = (dir) => (existsSync(dir) ? readdirSync(dir).filter((f) => f.endsWith('.glb') && !/lite/.test(f)) : []).map((f) => [f.slice(0, -4), new URL(f, dir)])

test('rooms that ship have walls, floors and furniture that can be recoloured', () => {
  const has = Object.fromEntries([...models(ROOMS), ...models(AREAS)].map(([id, f]) => [id, partsOf(id, names(f))]))
  const want = { 'master-bedroom': ['walls', 'floor', 'bed', 'curtains', 'pillows', 'rug'], 'lounge-room': ['walls', 'sofa'], kitchen: ['walls', 'cupboards', 'bench', 'splashback', 'fridge'], library: ['chair', 'table'], 'john-lucia-lounge': ['sofa', 'cushions', 'rug'], 'campus-cafe': ['floor', 'chair'] }
  for (const [id, words] of Object.entries(want)) if (has[id]) for (const w of words) assert.ok(has[id][w]?.length, `${id}: ${w} (has ${Object.keys(has[id])})`)
})
test('outdoors nobody paints the ceiling', () => { const p = partsOf('backyard', ['wall', 'ceiling', 'grass', 'house', 'sofa'], true); assert.deepEqual(Object.keys(p).sort(), ['grass', 'house']) })
test('everyone who ships has a top, trousers, shoes and hair', () => {
  for (const [id, f] of models(PEOPLE)) { const n = names(f); for (const part of ['bottoms', 'shoes', 'hair']) assert.ok(n.some((x) => WORN[part].test(x)), `${id}: ${part} (has ${n})`); assert.ok(n.some((x) => WORN.top.test(x) || WORN.tee.test(x)), `${id}: top`) }
})
