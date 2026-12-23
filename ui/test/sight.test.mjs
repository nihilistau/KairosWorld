import assert from 'node:assert/strict'
import test from 'node:test'
import { Sight } from '../src/play/sight.js'

const down = { x: 0, y: -1, z: 0 }

test('a line of sight stops at the first surface', () => {
  const flat = (y) => [-1, y, -1, 1, y, -1, 0, y, 1]
  const s = new Sight(new Float32Array([...flat(0), ...flat(1)]))
  assert.equal(s.distance({ x: 0, y: 3, z: 0 }, down), 2)
  assert.equal(s.distance({ x: 0, y: 0.5, z: 0 }, down), 0.5)
  assert.equal(s.distance({ x: 5, y: 3, z: 0 }, down), Infinity)
  assert.equal(s.distance({ x: 0, y: 3, z: 0 }, down, 0, 1.5), Infinity)   // not that far
  assert.equal(new Sight(new Float32Array(0)).distance({ x: 0, y: 0, z: 0 }, down), Infinity)
})

test('the search tree finds what looking at every triangle finds', () => {
  let seed = 7
  const r = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const n = 3000, t = new Float32Array(n * 9)
  for (let i = 0; i < n; i++) { const c = [r() * 10, r() * 3, r() * 10]; for (let k = 0; k < 9; k++) t[i * 9 + k] = c[k % 3] + (r() - 0.5) * 0.5 }
  const s = new Sight(t), o = { x: 5, y: 1.5, z: 5 }
  let met = 0
  for (let i = 0; i < 200; i++) {
    const v = [r() - 0.5, r() - 0.5, r() - 0.5], l = Math.hypot(...v), d = { x: v[0] / l, y: v[1] / l, z: v[2] / l }
    let best = Infinity
    for (let k = 0; k < n; k++) { const q = s.touch(k * 9, [o.x, o.y, o.z], [d.x, d.y, d.z]); if (q > 0 && q < best) best = q }
    assert.equal(s.distance(o, d), best)
    if (best < Infinity) met++
  }
  assert.ok(met > 50)
})
