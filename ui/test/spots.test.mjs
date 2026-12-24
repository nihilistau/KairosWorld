import test from 'node:test'
import assert from 'node:assert/strict'
import { inPicture } from '../src/world3d/people.js'

const hero = { at: [0, 1.5, 3], look: [0, 1, 0], fov: 40, shift: [0, 0] }

test('a spot ahead of the painter is in the picture', () => {
  assert.ok(inPicture({ at: [0, 0, 0] }, hero))
  assert.ok(inPicture({ at: [1.5, 0, 0] }, hero))
})
test('one behind the painter or past the frame is not', () => {
  assert.ok(!inPicture({ at: [0, 0, 4] }, hero))
  assert.ok(!inPicture({ at: [3, 0, 0] }, hero))
})
test('a picture shifted sideways shows more of that side', () => {
  assert.ok(inPicture({ at: [3, 0, 0] }, { ...hero, shift: [0.35, 0] }))
  assert.ok(!inPicture({ at: [-1.5, 0, 0] }, { ...hero, shift: [0.35, 0] }))
})
