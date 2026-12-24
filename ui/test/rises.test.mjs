import test from 'node:test'
import assert from 'node:assert/strict'
import { rises } from '../src/play/areas.js'
import { heightAt } from '../src/play/nav.js'

const flat = (x0, z0, x1, z1, y) => [x0, y, z0, x1, y, z0, x1, y, z1, x0, y, z0, x1, y, z1, x0, y, z1]
const at = (tris, x, z, walked) => heightAt({ steps: rises(new Float32Array(tris), { minX: 0, minZ: 0, maxX: 4, maxZ: 4 }, walked) }, x, z)

test('a footpath beside a road is stood on, the road is not raised', () => {
  const tris = [...flat(0, 0, 4, 4, 0), ...flat(0, 0, 2, 4, 0.12)]
  assert.equal(at(tris, 1, 2).toFixed(2), '0.12')
  assert.equal(at(tris, 3, 2), 0)
})

test('tables, pebbles and places nobody can walk are left alone', () => {
  const tris = [...flat(0, 0, 4, 4, 0), ...flat(0, 0, 1, 1, 0.7), ...flat(2, 2, 2.1, 2.1, 0.15), ...flat(3, 3, 4, 4, 0.12)]
  assert.equal(at(tris, 0.5, 0.5), 0)
  assert.equal(at(tris, 2.05, 2.05), 0)
  assert.equal(at(tris, 3.5, 3.5, (x) => x < 2), 0)
})
