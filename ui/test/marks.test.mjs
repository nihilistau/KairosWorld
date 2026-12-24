import assert from 'node:assert/strict'
import test from 'node:test'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { HOUSE } from '../src/play/house.js'
import { facing, homely, leaves, looking, moved, pair, seats, thingOf } from '../src/play/marks.js'

const near = (a, b) => assert.ok(Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b))) < 1e-9, `${a} is not ${b}`)

test('compass degrees turn people and cameras the right way', () => {
  // A person's yaw faces (sin, cos) in x and z; north is -z, east is +x.
  for (const [deg, x, z] of [[0, 0, -1], [90, 1, 0], [180, 0, 1], [270, -1, 0]]) { const y = facing(deg); assert.ok(Math.abs(Math.sin(y) - x) < 1e-9 && Math.abs(Math.cos(y) - z) < 1e-9, `${deg}`) }
  near(looking(0), 0); near(looking(90), -Math.PI / 2)
})
test('seats become spots, high ones stools', () => {
  const s = seats({ use: 'sit', part: 'sofa', seats: [[1, 0.46, 2], [2, 0.46, 2]], face: 180 })
  assert.equal(s.length, 2); assert.equal(s[0].kind, 'sit'); assert.equal(s[0].z, 2); assert.ok(s[0].does.includes('tv')); near(s[0].yaw, 0)
  assert.equal(seats({ use: 'sit', part: 'bar', seats: [[0, 0.7, 0]] })[0].kind, 'stool')
  assert.deepEqual(seats({ use: 'lamp', part: 'lamp' }), [])
})
test('uses become things the game has, unknown ones a look', () => {
  const t = (use, part = 'x') => thingOf({ use, part })
  assert.equal(t('lamp').use, 'lamp'); assert.equal(t('lamp').on, true); assert.equal(t('coffee').use, 'coffee'); assert.equal(t('tap').use, 'tap'); assert.equal(t('music').use, 'music')
  assert.equal(t('read', 'book-1').use, 'book'); assert.equal(t('read', 'chalkboard').name, 'Read the chalkboard')
  assert.equal(t('play', 'guitar').name, 'Play the guitar'); assert.equal(t('play', 'guitar').use, 'music')
  assert.deepEqual(t('juggle', 'wall-clock-2'), { id: 'wall-clock-2', use: 'look', name: 'Look at the wall clock', said: 'looks at the wall clock' })
  assert.equal(t('look', 'rail-l0-back1').name, 'Look at the clothes'); assert.equal(t('look', 'poster-a').name, 'Look at the poster')
  assert.equal(t('sit'), null); assert.equal(t('table'), null); assert.equal(thingOf({ light: { power: 3 }, part: ['a'] }), null)
  assert.equal(thingOf({ part: 'curtain', motion: 'slide' }).name, 'Draw the curtain'); assert.equal(thingOf({ part: 'door-l1', motion: 'slide' }).use, 'open')
})
test('both leaves of a doorway move together', () => {
  const all = ['door-street-w', 'door-street-e', 'door-food-w', 'curtain', 'door-hall']
  assert.deepEqual(leaves('door-street-w', all), ['door-street-w', 'door-street-e']); assert.deepEqual(leaves('door-hall', all), ['door-hall'])
})
test('the world decides which ways are open', () => {
  const { list, shut } = pair([{ to: 'street' }, { to: 'cellar' }], [{ exit: 'attic', part: 'hatch' }, { exit: 'street', part: 'door' }])
  assert.equal(list[0].mark.part, 'door'); assert.equal(list[1].mark, null); assert.deepEqual(shut.map((m) => m.exit), ['attic'])
})
test('parts slide along and turn about their own axes', () => {
  assert.deepEqual(moved({ motion: 'slide', axis: 'x', amount: 2 }, 0.5), { at: [1, 0, 0], turn: [0, 0, 0] })
  assert.deepEqual(moved({ motion: 'hinge', axis: 'y', amount: -1.6 }, 1), { at: [0, 0, 0], turn: [0, -1.6, 0] })
})

test('the house\'s marks get their own words', () => {
  assert.equal(homely({ use: 'fridge', part: 'fridge' }).name, 'Open the fridge')
  assert.equal(homely({ part: 'freezer' }).off, 'Close the freezer')
  const c = homely({ use: 'curtain', part: 'curtain-left' })
  assert.deepEqual([c.name, c.off, c.said, c.saidOff], ['Draw the curtain', 'Open the curtain', 'draws the curtain', 'opens the curtain'])
  assert.equal(homely({ use: 'tap', name: 'bath-tap', part: 'tap-bath' }).use, 'bath')
  assert.equal(homely({ use: 'sit', name: 'sofa' }), null); assert.equal(homely({ use: 'lie', name: 'bed' }), null)
})

// The models themselves: every mark means something, and what house.js says about them is still true.
const models = new URL('../../worlds/shannon/scene3d/', import.meta.url)
test('every mark in the modelled house can be used', { skip: !existsSync(models) }, () => {
  for (const f of readdirSync(models).filter((n) => n.endsWith('.glb') && !n.includes('.lite.'))) {
    const id = f.slice(0, -4), b = readFileSync(new URL(f, models)), kw = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12))).nodes.map((n) => n.extras?.kw).filter(Boolean), about = HOUSE[id]
    const parts = new Set(kw.filter((k) => k.motion).map((k) => k.part)), ids = new Set((about.things || []).map((t) => t.id)), keys = new Set()
    for (const k of kw) {
      if (k.part) assert.ok(parts.has(k.part), `${id}: nothing moves for ${k.part}`)
      if (k.exit || !(k.use || k.motion) || (!k.use && kw.some((o) => o.use && o.part === k.part))) continue
      const t = homely(k)
      assert.ok(t || /^(sit|lie|swim)$/.test(k.use), `${id}: ${JSON.stringify(k)}`)
      if (t) { keys.add(t.id); ids.add(about.uses?.[t.id]?.id || t.id) }
    }
    for (const k of Object.keys(about.uses || {})) assert.ok(keys.has(k), `${id}: house.js knows ${k}, the model does not`)
    for (const [k, s] of Object.entries(about.spots || {})) if (s?.starts) assert.ok(ids.has(s.starts), `${id}: ${k} starts ${s.starts}`)
  }
})
