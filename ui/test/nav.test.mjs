import assert from 'node:assert/strict'
import test from 'node:test'
import { buildGrid, findPath, isOpen, keepReachable, nearest, slide } from '../src/play/nav.js'

// A 6 x 5 m floor with a wall behind and a counter nearly cutting it in half.
function room() {
  const T = [], quad = (a, b, c, d) => T.push(...a, ...b, ...c, ...a, ...c, ...d)
  quad([0, 0, 0], [6, 0, 0], [6, 0, 5], [0, 0, 5])
  quad([0, 0, 0], [6, 0, 0], [6, 2.6, 0], [0, 2.6, 0])
  for (const x of [2, 3]) quad([x, 0, 0], [x, 0, 4], [x, 0.8, 4], [x, 0.8, 0])
  quad([2, 0.8, 0], [3, 0.8, 0], [3, 0.8, 4], [2, 0.8, 4])
  quad([4, 2.2, 2], [5, 2.2, 2], [5, 2.2, 3], [4, 2.2, 3])   // a lamp overhead: no obstacle
  return keepReachable(buildGrid(new Float32Array(T), { minX: -0.5, maxX: 6.5, minZ: -0.5, maxZ: 5.5 }), [[1, 1]])
}

test('floors are open, furniture and walls are not, things overhead do not matter', () => {
  const g = room()
  assert.ok(isOpen(g, 1, 1)); assert.ok(isOpen(g, 4.5, 2.5))
  assert.ok(!isOpen(g, 2.5, 2)); assert.ok(!isOpen(g, 1.95, 2), 'too close to the counter'); assert.ok(!isOpen(g, -0.3, 1))
})
test('a path goes round the counter and never through it', () => {
  const g = room(), way = findPath(g, 1, 1, 5, 1)
  assert.ok(way.length > 2)
  for (let i = 1; i < way.length; i++) for (let u = 0; u <= 1; u += 0.02) assert.ok(isOpen(g, way[i - 1][0] + (way[i][0] - way[i - 1][0]) * u, way[i - 1][1] + (way[i][1] - way[i - 1][1]) * u))
})
test('walking into something slides along it', () => {
  const g = room(), [x, z] = slide(g, 1, 1, 2, 1)
  assert.ok(x < 2 && z > 1.9 && isOpen(g, x, z))
  assert.deepEqual(nearest(g, 1, 1), [1, 1]); assert.ok(isOpen(g, ...nearest(g, 2.5, 2)))
})
