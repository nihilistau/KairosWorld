import assert from 'node:assert/strict'
import test from 'node:test'
import { activity } from '../src/play/acting.js'
import { daylight, roomKind } from '../src/play/kinds.js'
import { DOINGS } from '../src/play/moves.js'

const kind = (name, kind = 'room') => roomKind({ name, id: name.toLowerCase().replace(/\W+/g, '-'), kind })

test('a place is furnished for what its name says it is', () => {
  assert.equal(kind('Main bathroom'), 'bathroom'); assert.equal(kind('Fourth bedroom'), 'bedroom'); assert.equal(kind('Lockup garage'), 'garage')
  assert.equal(kind("The Anchor's bar", ''), 'cafe'); assert.equal(kind('University library'), 'library'); assert.equal(kind('Barbecue area', 'outdoor'), 'bbq')
  assert.equal(kind('The lamp room'), 'lounge'); assert.equal(kind('Home', 'building'), 'hall'); assert.equal(kind('Shopping mall', 'building'), 'shop')
})
test('open ground never gets indoor furniture', () => {
  assert.equal(kind('The cliff path', 'outdoor'), 'street'); assert.equal(kind('Market square', 'outdoor'), 'street'); assert.equal(kind('Backyard', 'outdoor'), 'garden')
})
test('the sky follows the clock', () => {
  assert.equal(daylight('2026-12-23T13:00:00+11:00').day, 1); assert.equal(daylight('2026-12-23T23:30:00+11:00').day, 0); assert.ok(daylight('2026-12-23T19:15:00+11:00').gold > 0.5)
})
test('work, meals and jobs have a movement of their own', () => {
  assert.equal(activity('working a shift behind the counter'), 'serve'); assert.equal(activity('getting lunch'), 'eat'); assert.equal(activity('making lunch'), 'cook')
  for (const d of ['making coffee', 'doing laundry', 'cleaning up', 'fixing the car', 'shopping with a friend', 'gardening', 'reading', 'getting dinner']) assert.ok(DOINGS[activity(d)], d)
})
