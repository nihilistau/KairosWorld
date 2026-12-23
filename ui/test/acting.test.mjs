import assert from 'node:assert/strict'
import test from 'node:test'
import { activity, cue, spoken, split, takeSentences } from '../src/play/acting.js'
import { babblePlan, mouthAt, voiceFor } from '../src/play/audio.js'

test('actions and words are told apart', () => {
  assert.deepEqual(split('Hey. *waves* You ok?').map((p) => p.kind), ['say', 'do', 'say'])
  assert.equal(spoken('*laughs* No way! (shrugs)'), 'No way!')
})
test('gestures follow the words', () => {
  assert.equal(cue('*laughs*'), 'laugh'); assert.equal(cue('*shrugs*'), 'shrug'); assert.equal(cue('The bus was late.'), null)
})
test('a streamed reply is cut into the same sentences as the whole', () => {
  const text = 'Hey you! *smiles and waves* Dinner costs 3.50 today... Want some?'
  const whole = takeSentences(text, true).ready
  let rest = '', got = []
  for (let i = 0; i < text.length; i += 5) { const r = takeSentences(rest + text.slice(i, i + 5)); got.push(...r.ready); rest = r.rest }
  got.push(...takeSentences(rest, true).ready)
  assert.deepEqual(got, whole); assert.equal(whole.length, 4)
})
test('voices are stable per person, and the mouth moves only while they talk', () => {
  assert.deepEqual(voiceFor('shannon'), voiceFor('shannon')); assert.ok(voiceFor('john', 'male').pitch < voiceFor('lucia').pitch)
  const plan = babblePlan('Are you coming to the pool?', voiceFor('shannon'), 'bright'), last = plan.at(-1)
  assert.ok(plan.length >= 7); assert.equal(mouthAt(plan, last.t + last.len + 0.1), 0)
  assert.ok(plan.some((s) => mouthAt(plan, s.t + s.len / 2) > 0.3))
  assert.equal(babblePlan('*nods*', voiceFor('x')).length, 0)
})
test('what someone is doing picks an activity', () => { assert.equal(activity('making dinner'), 'cook'); assert.equal(activity('swimming laps'), 'swim'); assert.equal(activity(''), '') })
