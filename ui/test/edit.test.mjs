import assert from 'node:assert/strict'
import test from 'node:test'
import { DOINGS, GESTURES } from '../src/play/moves.js'
import { JOINTS, REST } from '../src/play/body.js'
import { sample } from '../src/play/library.js'
import * as E from '../src/moves/edit.js'

test('a change stays in its own pose, and starts from rest', () => {
  let m = E.setAt(E.blank(), 0.5, { 'elbowL.x': 1, hRy: 1.6 })
  assert.deepEqual(m.keys.map((k) => k.t), [0, 0.5, 1.5]); assert.deepEqual(m.keys.map((k) => k.pose['elbowL.x']), [0, 1, 0]); assert.deepEqual(m.keys.map((k) => k.pose.hRy), [REST.hRy, 1.6, REST.hRy])
  m = E.setAt(m, 0.5, { hRy: 1.2 }); assert.equal(m.keys.length, 3); assert.equal(E.poseAt(m, 0.5).hRy, 1.2)
  assert.deepEqual(E.channels(E.release(m, ['hRy'])), ['elbowL.x'])
})
test('poses slide, never landing on each other; a new length takes them along', () => {
  const m = E.setAt(E.blank(), 0.5, { spP: 1 }), r = E.moveKey(m, 1, 9)
  assert.equal(r.move, m); assert.equal(E.moveKey(m, 1, 1.01).move.keys[1].t, 1)
  assert.deepEqual(E.setLength(m, 3).keys.map((k) => k.t), [0, 1, 3]); assert.deepEqual(E.setLength(m, 1, false).keys.map((k) => k.t), [0, 0.5, 1])
  assert.deepEqual(E.setLength(m, 2, false).keys.map((k) => k.t), [0, 0.5, 1.5])
})
test('left and right: flipping twice changes nothing', () => {
  const p = { hLx: 0.3, yR: -0.1, 'shoulderR.z': 0.4, 'head.y': 0.2, spP: 0.1, tL: 0.5, goX: 1, shL: 0.2 }
  assert.deepEqual(E.flipPose(E.flipPose(p)), p); assert.equal(E.flipPose(p).hRx, -0.3); assert.equal(E.flipPose(p)['shoulderL.z'], -0.4); assert.equal(E.bothSides(p).hRx, -0.3); assert.equal(E.bothSides(p)['head.y'], 0.2)
})
test('the app\'s own movements turn into a few poses that look the same', () => {
  for (const id of [...Object.keys(GESTURES), ...Object.keys(DOINGS)]) {
    const g = GESTURES[id] || DOINGS[id], m = E.fromBuiltin(id, id)
    assert.ok(m.keys.length <= 40 && m.keys.length >= 1, `${id}: ${m.keys.length}`)
    for (let t = 0; t < m.length; t += 0.05) { const v = sample(m, t), to = g.to?.(t) || {}; for (const c in to) if (!g.on?.(t)?.[c]) assert.ok(Math.abs(v[c] - to[c]) < 0.05, `${id} ${c} at ${t}: ${v[c]} for ${to[c]}`) }
  }
})
test('every part of the body has a name and dials', () => { for (const j of ['body', 'hips', 'face', ...JOINTS]) { assert.ok(E.dials(j).length >= 3); if (j !== 'face') assert.ok(!/undefined/.test(E.label(j)), j) } })
