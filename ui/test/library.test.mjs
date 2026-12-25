import assert from 'node:assert/strict'
import test from 'node:test'
import { Library, compile, sample, valueAt } from '../src/play/library.js'

const bow = { id: 'move-bow', name: 'Bow', length: 2, posture: 'stand', keywords: ['bows', 'takes a bow'], who: ['ann'], keys: [
  { t: 0, pose: { spP: 0, hipZ: 0, hRy: 0.8 } }, { t: 1, pose: { spP: 0.8, hipZ: -0.1, hRy: 1 } }, { t: 2, pose: { spP: 0, hipZ: 0, hRy: 0.8 } }] }

test('a path goes through its poses and never past them', () => {
  const tr = [[0, 0, 'smooth'], [1, 1, 'smooth'], [2, 1, 'smooth'], [3, 0, 'linear'], [4, 2, 'hold'], [5, 3, 'smooth']]
  for (const [t, v] of tr) assert.equal(valueAt(tr, t), v)
  for (let t = 0; t < 3; t += 0.05) assert.ok(valueAt(tr, t) >= 0 && valueAt(tr, t) <= 1)
  assert.equal(valueAt(tr, 3.5), 1); assert.equal(valueAt(tr, 4.9), 2); assert.equal(valueAt(tr, 9), 3); assert.equal(valueAt(tr, -1), 0)
})
test('a loop comes round without a jump', () => {
  const m = { loop: true, length: 2, keys: [{ t: 0.5, pose: { spP: 1 } }, { t: 1.5, pose: { spP: -1 } }] }
  assert.ok(Math.abs(sample(m, 1.9999).spP - sample(m, 0).spP) < 1e-3); assert.equal(sample(m, 2.5).spP, 1)
})
test('someone sitting keeps their own legs and hips', () => {
  const c = compile(bow)
  assert.deepEqual(Object.keys(c.on(1, true)).sort(), ['hipZ', 'spP']); assert.deepEqual(Object.keys(c.on(1, false)), ['spP']); assert.deepEqual(c.to(1, false), { hRy: 1 })
})
test('words, people, places, moods and situations decide who does what', () => {
  const lib = new Library([bow, { id: 'move-hi', name: 'Hi', builtin: 'wave', who: ['ann'], keywords: ['howdy'] }, { ...bow, id: 'move-sigh', replaces: 'sigh', who: [], keywords: [] },
    { ...bow, id: 'move-spin', who: [], keywords: [], heard: ['spin'], when: ['idle'], places: ['house'], moods: ['bright'], doing: ['dancing'], menu: true }], (p) => (p === 'kitchen' ? ['kitchen', 'house'] : [p]))
  assert.equal(lib.said('ann', '*takes a bow*'), 'move-bow'); assert.equal(lib.said('bob', '*takes a bow*'), null); assert.equal(lib.said('ann', 'elbows out'), null)
  assert.equal(lib.said('ann', 'Howdy!'), 'wave'); assert.equal(lib.get('bob', 'wave'), null); assert.ok(lib.get('ann', 'wave').len)
  assert.equal(lib.get('bob', 'sigh').id, 'move-sigh'); assert.ok(!lib.get('bob', 'nod').saved)
  const at = { place: 'kitchen', mood: 'bright' }
  assert.equal(lib.heard('bob', 'spin for me', at), 'move-spin'); assert.equal(lib.when('bob', 'idle', at), 'move-spin'); assert.equal(lib.doing('bob', 'dancing alone', at), 'move-spin')
  assert.equal(lib.when('bob', 'idle', { ...at, mood: 'down' }), null); assert.equal(lib.when('bob', 'idle', { ...at, place: 'street' }), null)
  assert.deepEqual(lib.menu('bob'), [{ id: 'move-spin', name: 'Spin' }].map((m) => ({ ...m, name: 'Bow' })))
})
