// What the hour and the weather are, as numbers the picture and the sound can follow, and how they
// change: when you ask for night the sun goes down in a few seconds rather than in one frame.
// No three.js here, so it is tested in node.

import { daylightAt, hourOf } from './kinds.js'

/** What each weather is made of. `null`, a world nobody has asked anything of, is the rain it was painted in. */
const MADE = {
  clear: { clear: 1 }, cloudy: {}, fog: { fog: 1 }, drizzle: { rain: 0.35 }, rain: { rain: 1 }, storm: { rain: 1.7, storm: 1 }, snow: { snow: 1 },
}
const NONE = { rain: 0, snow: 0, fog: 0, clear: 0, storm: 0 }
export const madeOf = (weather) => ({ ...NONE, ...(MADE[weather] || MADE.rain) })

const TURN = 4          // seconds a change of the hour takes
const EASE = 0.42       // how much of a weather comes or goes in a second

export class Atmosphere {
  constructor() { this.hour = null; this.turn = null; this.air = { ...NONE }; this.goal = { ...NONE }; this.flash = 0; this.next = 3; this.beats = [] }

  /** The world's clock (ISO) and weather. The first time, and with `now`, it is so at once. */
  set(iso, weather, { at = false } = {}) {
    const to = hourOf(iso), first = this.hour === null || at
    this.goal = madeOf(weather)
    if (first) { this.hour = to; this.turn = null; this.air = { ...this.goal }; return }
    const ahead = (to - (this.turn ? this.turn.to : this.hour) + 48) % 24
    // Minutes going by are not a change to watch, and neither is a clock a moment behind.
    if (ahead < 0.05 || ahead > 23.9) { if (!this.turn) this.hour = to; return }
    this.turn = { from: this.hour, to: this.hour + ((to - this.hour + 48) % 24), t: 0 }
  }

  get moving() { return !!this.turn || Object.keys(NONE).some((k) => this.air[k] !== this.goal[k]) }

  /** One step on. True while anything outside is changing (a flash too). `strike(seconds)` is thunder, that much later. */
  tick(dt, strike = null, rnd = Math.random) {
    const was = this.moving || this.flash > 0
    if (this.turn) {
      const q = this.turn; q.t = Math.min(1, q.t + dt / TURN)
      this.hour = (q.from + (q.to - q.from) * q.t * q.t * (3 - 2 * q.t)) % 24
      if (q.t === 1) { this.hour = q.to % 24; this.turn = null }
    }
    for (const k in NONE) { const d = this.goal[k] - this.air[k]; this.air[k] = Math.abs(d) <= EASE * dt ? this.goal[k] : this.air[k] + Math.sign(d) * EASE * dt }
    // Lightning: two or three quick blinks, then a while of nothing.
    if (this.air.storm > 0.5) {
      this.next -= dt
      if (this.next <= 0) {
        this.next = 5 + rnd() * 13
        this.beats = [[0, 1], [0.13, 0.5], [0.2 + rnd() * 0.12, 0.85]].slice(0, 2 + (rnd() > 0.4)).map(([t, k]) => ({ t, k: k * (0.5 + rnd() * 0.5) }))
        strike?.(0.5 + rnd() * 2.6)
      }
    }
    this.flash *= Math.exp(-dt * 13)
    for (const b of this.beats) { b.t -= dt; if (b.t <= 0 && b.k) { this.flash = Math.max(this.flash, b.k); b.k = 0 } }
    this.beats = this.beats.filter((b) => b.k)
    if (this.flash < 0.01) this.flash = 0
    return was || this.flash > 0
  }

  /** What there is to see now. */
  get now() {
    const { day, gold } = daylightAt(this.hour ?? 22)
    return { hour: this.hour ?? 22, day, gold, ...this.air, flash: this.flash, sun: sunAt(this.hour ?? 22) }
  }
}

/** Where the sun is: how far round (radians) and how high (radians, below nothing at night). */
export function sunAt(hour) {
  const u = (hour - 6) / 13.2
  return { round: 0.35 + u * 1.5, high: Math.max(0, Math.sin(Math.PI * Math.max(0, Math.min(1, u)))) * 0.95 + 0.1 }
}

/** A place's sounds in this weather: its own, with the rain that is really falling. */
export function heard(loops = {}, air, outside, asked = false) {
  const out = { ...loops }, had = Math.max(loops.rainInside || 0, loops.rainOutside || 0), k = outside ? 'rainOutside' : 'rainInside'
  delete out.rainInside; delete out.rainOutside
  // Asked for, rain is heard in rooms too that say nothing of it.
  const rain = (asked ? Math.max(had, outside ? 0.6 : 0.45) : had) * Math.min(1.5, air.rain) || (air.storm ? (outside ? 0.6 : 0.35) * air.storm : 0)
  if (rain > 0.02) out[k] = rain
  const wind = Math.max(air.snow * 0.45, air.storm) * (outside ? 0.8 : 0.35)
  if (wind > 0.02) out.wind = wind
  if (out.crickets && (air.snow > 0.3 || air.rain > 1.2)) delete out.crickets
  return out
}
