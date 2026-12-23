// The movements people make, as numbers over time (see body.js for what each number means).
// A gesture is laid over whatever someone is doing: `to` channels are gone to and come back,
// `on` channels are added. t is seconds since it began.

const { sin, cos, PI, max, min } = Math
const wob = (t, hz, a = 1, ph = 0) => sin(t * hz * 2 * PI + ph) * a

export const GESTURES = {
  talkOpen: { len: 2.2, to: (t) => ({ hLx: 0.24 + wob(t, 0.9, 0.05), hLy: 1.06 + wob(t, 1.6, 0.03), hLz: 0.27, hRx: -0.24 - wob(t, 0.9, 0.05), hRy: 1.06 + wob(t, 1.6, 0.03, 0.4), hRz: 0.27, tL: 1.1, tR: 1.1, cL: 0.15, cR: 0.15, eL: 0.4, eR: 0.4 }), on: (t) => ({ hdP: wob(t, 1.4, 0.05), spP: 0.03 }) },
  talkSmall: { len: 1.8, to: (t) => ({ hRx: -0.2 + wob(t, 1.1, 0.03), hRy: 1.08 + wob(t, 1.9, 0.045), hRz: 0.27, tR: 0.8, cR: 0.3, eR: 0.35 }), on: (t) => ({ hdP: wob(t, 1.7, 0.05), hdR: 0.05 }) },
  talkCount: { len: 2.4, to: (t) => ({ hLx: 0.07, hLy: 1.1, hLz: 0.26, hRx: -0.06, hRy: 1.13 + max(0, wob(t, 1.25, 0.05)), hRz: 0.29, tL: 1.2, cL: 0.4, cR: 0.7, eL: 0.4, eR: 0.45 }), on: (t) => ({ hdP: 0.08 + wob(t, 1.25, 0.04) }) },
  talkOut: { len: 2.1, to: (t) => ({ hLx: 0.3 + sin(min(1, t / 0.8) * PI / 2) * 0.14, hLy: 1.12 + wob(t, 0.8, 0.03), hLz: 0.24, tL: 1.3, cL: 0.12, eL: 0.6 }), on: (t) => ({ hdY: 0.12, spY: 0.07, hdP: wob(t, 1.2, 0.04) }) },
  talkHeart: { len: 2.0, to: (t) => ({ hRx: -0.02, hRy: 1.24 + wob(t, 1, 0.012), hRz: 0.15, tR: 0.2, cR: 0.15, eR: 0.5 }), on: () => ({ hdR: -0.08, hdP: 0.05, spP: -0.02 }) },
  wave: { len: 1.9, to: (t) => ({ hRx: -0.34 + wob(t, 2.4, 0.07), hRy: 1.6, hRz: 0.12, tR: 1.5, cR: 0.05, eR: 0.7 }), on: (t) => ({ hdR: 0.08, smile: 0.7, spR: wob(t, 2.4, 0.015) }) },
  nod: { len: 1.1, on: (t) => ({ hdP: max(0, sin(t * 2.1 * 2 * PI)) * 0.2 }) },
  shake: { len: 1.2, on: (t) => ({ hdY: sin(t * 1.9 * 2 * PI) * 0.24 }) },
  shrug: { len: 1.5, to: () => ({ hLx: 0.34, hLy: 1.1, hLz: 0.2, hRx: -0.34, hRy: 1.1, hRz: 0.2, tL: 1.5, tR: 1.5, cL: 0.1, cR: 0.1, eL: 0.55, eR: 0.55 }), on: () => ({ shL: 0.75, shR: 0.75, hdR: 0.14, hdP: -0.04, brow: 0.7 }) },
  point: { len: 1.7, to: () => ({ hRx: -0.24, hRy: 1.3, hRz: 0.5, tR: 0.2, cR: 0.75, eR: 0.3 }), on: () => ({ spY: 0.1 }) },
  think: { len: 2.8, to: () => ({ hRx: -0.03, hRy: 1.37, hRz: 0.19, tR: 0.9, cR: 0.65, eR: 0.35, hLx: -0.08, hLy: 1.06, hLz: 0.2, eL: 0.5 }), on: (t) => ({ hdP: -0.07, hdY: 0.16 + wob(t, 0.3, 0.06), hdR: 0.08, brow: 0.3 }) },
  laugh: { len: 2.0, to: (t) => ({ hRx: -0.04, hRy: 1.06, hRz: 0.17 + wob(t, 4, 0.008), eR: 0.5 }), on: (t) => ({ spP: 0.1 + wob(t, 4.2, 0.03), hdP: -0.12 + wob(t, 4.2, 0.03), shL: 0.2 + wob(t, 4.2, 0.15), shR: 0.2 + wob(t, 4.2, 0.15), smile: 1, mouth: 0.4 + wob(t, 4.2, 0.25) }) },
  sigh: { len: 2.2, on: (t) => { const a = t < 0.8 ? sin(t / 0.8 * PI / 2) : cos(min(1, (t - 0.8) / 1.1) * PI / 2); return { shL: a * 0.4 - 0.08, shR: a * 0.4 - 0.08, spP: 0.05 - a * 0.09, hdP: 0.1 - a * 0.14 } } },
  stretch: { len: 3.0, to: (t) => ({ hLx: 0.09, hLy: 1.86, hLz: -0.02, hRx: -0.09, hRy: 1.86, hRz: -0.02, cL: 0.6, cR: 0.6, eL: 0.8, eR: 0.8, tL: wob(t, 0.3, 0.2) }), on: (t) => ({ spP: -0.12, hdP: -0.16, spR: wob(t, 0.33, 0.1), mouth: 0.4, blink: 0.9 }) },
  hair: { len: 2.0, to: (t) => ({ hRx: -0.12 - min(1, t / 1.2) * 0.04, hRy: 1.56 - min(1, t / 1.6) * 0.1, hRz: 0.07 - min(1, t / 1.2) * 0.06, tR: 0.5, cR: 0.35, eR: 0.75 }), on: () => ({ hdR: -0.12, hdY: 0.12 }) },
  lean: { len: 2.6, on: () => ({ spP: 0.2, hdP: -0.1, hipZ: 0.03 }) },
  armsCrossed: { len: 5.0, to: () => ({ hRx: 0.12, hRy: 1.13, hRz: 0.2, hLx: -0.12, hLy: 1.09, hLz: 0.23, eL: 0.5, eR: 0.5, cL: 0.5, cR: 0.5, tL: 0.3, tR: 0.3 }), on: () => ({ hdR: 0.06, spP: -0.03 }) },
  handsHips: { len: 4.0, to: () => ({ hLx: 0.19, hLy: 0.99, hLz: 0.03, hRx: -0.19, hRy: 0.99, hRz: 0.03, eL: 1.2, eR: 1.2, cL: 0.5, cR: 0.5, bL: 0.5, bR: 0.5 }), on: () => ({ hipRoll: 0.05, spR: -0.05, hdR: 0.07 }) },
  clap: { len: 1.8, to: (t) => { const g = 0.04 + max(0, sin(t * 3.2 * 2 * PI)) * 0.09; return { hLx: g, hLy: 1.16, hLz: 0.28, hRx: -g, hRy: 1.16, hRz: 0.28, eL: 0.5, eR: 0.5, cL: 0.1, cR: 0.1 } }, on: () => ({ smile: 0.9 }) },
  hug: { len: 3.4, to: () => ({ hLx: 0.02, hLy: 1.24, hLz: 0.36, hRx: -0.04, hRy: 1.14, hRz: 0.36, eL: 0.75, eR: 0.75, cL: 0.25, cR: 0.25, tL: -0.4, tR: -0.4 }), on: (t) => ({ spP: 0.1, hdR: 0.24, hdY: 0.12, blink: 0.9, smile: 0.5, hipX: wob(t, 0.4, 0.012) }) },
  kiss: { len: 2.2, to: () => ({ hRx: -0.1, hRy: 1.34, hRz: 0.36, eR: 0.5, cR: 0.2 }), on: () => ({ spP: 0.13, hdR: 0.2, hdP: -0.05, blink: 1 }) },
  use: { len: 1.0, to: () => ({ hRx: -0.14, hRy: 1.08, hRz: 0.46, cR: 0.5, eR: 0.3 }), on: () => ({ spP: 0.06, hdP: 0.14 }) },
}

// Longer things people do in a room, as loops. `hands` go over the posture; `prop` is put in a hand.
export const DOINGS = {
  cook: { stand: 1, to: (t) => ({ hRx: -0.1 + cos(t * 4.4) * 0.05, hRy: 1.1, hRz: 0.37 + sin(t * 4.4) * 0.05, hLx: 0.17, hLy: 1.02, hLz: 0.33, cR: 0.85, cL: 0.7 }), on: () => ({ spP: 0.07, hdP: 0.32 }), prop: 'spoon', sound: 'stove' },
  chop: { stand: 1, to: (t) => ({ hRx: -0.1, hRy: 1.04 + max(0, sin(t * 11)) * 0.05, hRz: 0.35, hLx: 0.1, hLy: 1.02, hLz: 0.35, cR: 0.8, cL: 0.6 }), on: () => ({ spP: 0.08, hdP: 0.35 }) },
  wash: { stand: 1, to: (t) => ({ hRx: -0.05 + sin(t * 6) * 0.03, hRy: 0.98, hRz: 0.38 + cos(t * 6) * 0.03, hLx: 0.05 - sin(t * 6) * 0.03, hLy: 0.98, hLz: 0.38, cR: 0.5, cL: 0.5 }), on: () => ({ spP: 0.14, hdP: 0.3 }) },
  coffee: { stand: 1, to: () => ({ hRx: -0.15, hRy: 1.1, hRz: 0.38, hLx: 0.16, hLy: 1.0, hLz: 0.3, cR: 0.8 }), on: () => ({ hdP: 0.25, spP: 0.05 }) },
  drink: { to: (t) => { const u = t % 7, k = u < 2.4 ? sin(min(1, max(0, u / 2.4)) * PI) : 0; return { hRx: -0.16 + k * 0.1, hRy: 1.12 + k * 0.27, hRz: 0.28 - k * 0.07, cR: 0.85, eR: 0.3 + k * 0.3 } }, on: (t) => { const u = t % 7; return { hdP: u < 2.4 ? -sin(u / 2.4 * PI) * 0.14 : 0 } }, prop: 'mug' },
  read: { to: (t) => ({ hLx: 0.1, hLy: 1.07 + wob(t, 0.12, 0.005), hLz: 0.3, hRx: -0.1, hRy: 1.07, hRz: 0.3 - (t % 9 < 0.6 ? sin(t % 9 / 0.6 * PI) * 0.06 : 0), tL: 0.9, tR: 0.9, cL: 0.55, cR: 0.55, eL: 0.35, eR: 0.35 }), on: (t) => ({ hdP: 0.36, hdY: wob(t, 0.22, 0.05) }), prop: 'book' },
  phone: { to: () => ({ hRx: -0.08, hRy: 1.12, hRz: 0.28, tR: 0.9, cR: 0.75, eR: 0.3 }), on: (t) => ({ hdP: 0.36, hdY: -0.05 + wob(t, 0.1, 0.03) }), prop: 'phone' },
  fold: { stand: 1, to: (t) => { const u = (sin(t * 1.5) + 1) / 2; return { hLx: 0.06 + u * 0.2, hLy: 1.0 + u * 0.08, hLz: 0.36, hRx: -0.06 - u * 0.2, hRy: 1.0 + u * 0.08, hRz: 0.36, cL: 0.7, cR: 0.7 } }, on: () => ({ hdP: 0.32, spP: 0.08 }) },
  dance: { stand: 1, to: (t) => ({ hLx: 0.27 + wob(t, 0.95, 0.06), hLy: 1.16 + wob(t, 1.9, 0.09), hLz: 0.2, hRx: -0.27 + wob(t, 0.95, 0.06), hRy: 1.16 - wob(t, 1.9, 0.09), hRz: 0.2, eL: 0.6, eR: 0.6 }), on: (t) => ({ hipX: wob(t, 0.95, 0.05), hipRoll: wob(t, 0.95, 0.09), hipY: -0.03 - Math.abs(wob(t, 0.95, 0.03)), spR: -wob(t, 0.95, 0.11), hdR: wob(t, 0.95, 0.07), hipYaw: wob(t, 0.475, 0.12), smile: 0.5, fLy: max(0, wob(t, 0.95, 0.035)), fRy: max(0, -wob(t, 0.95, 0.035)) }) },
  laundry: { alias: 'fold' }, fix: { alias: 'chop' },
  clean: { stand: 1, to: (t) => ({ hRx: -0.08 + sin(t * 2.6) * 0.16, hRy: 0.98, hRz: 0.42 + cos(t * 2.6) * 0.05, hLx: 0.22, hLy: 1.0, hLz: 0.3, cL: 0.5, cR: 0.2 }), on: () => ({ spP: 0.17, hdP: 0.26 }) },
  serve: { stand: 1, to: (t) => { const u = (sin(t * 0.8) + 1) / 2; return { hRx: -0.2 + u * 0.12, hRy: 1.08, hRz: 0.36, hLx: 0.2 - u * 0.06, hLy: 1.08, hLz: 0.35, cL: 0.5, cR: 0.5 } }, on: (t) => ({ hdP: 0.1, hdY: wob(t, 0.13, 0.22), spY: wob(t, 0.13, 0.12), smile: 0.4 }) },
  browse: { stand: 1, to: (t) => { const u = t % 6, k = u < 2.6 ? sin(u / 2.6 * PI) : 0; return { hRx: -0.18 + k * 0.05, hRy: 0.95 + k * 0.32, hRz: 0.16 + k * 0.28, cR: 0.3, eR: 0.3 } }, on: (t) => ({ hdP: 0.12, hdY: wob(t, 0.17, 0.3) }) },
  eat: { to: (t) => { const u = t % 4.2, k = u < 1.8 ? sin(u / 1.8 * PI) : 0; return { hRx: -0.14 + k * 0.1, hRy: 1.05 + k * 0.33, hRz: 0.33 - k * 0.11, hLx: 0.14, hLy: 1.0, hLz: 0.32, cR: 0.7, cL: 0.4 } }, on: (t) => ({ hdP: 0.2, mouth: t % 4.2 > 1.3 && t % 4.2 < 3.4 ? 0.08 + Math.abs(wob(t, 1.6, 0.1)) : 0 }) },
  tv: { on: () => ({ hdP: -0.02 }) },
  garden: { stand: 1, to: (t) => ({ hRx: -0.15 + wob(t, 0.5, 0.05), hRy: 0.95, hRz: 0.42, cR: 0.7 }), on: () => ({ spP: 0.25, hdP: 0.3 }) },
}

for (const k in DOINGS) if (DOINGS[k].alias) DOINGS[k] = DOINGS[DOINGS[k].alias]

// Postures. `h` is the height of the seat or bed.
export const POSTURES = {
  stand: () => ({}),
  sit: (h, v = 0) => ({
    hipY: h + 0.085 - 0.93, spP: v === 1 ? -0.1 : 0.03, hipPitch: v === 1 ? -0.2 : -0.06,
    fLx: 0.12, fLz: 0.43, fRx: -0.12, fRz: v === 2 ? 0.52 : 0.43, kL: 0.12, kR: 0.12, yL: 0.1, yR: -0.1,
    hLx: 0.15, hLy: 1.015, hLz: 0.31, hRx: -0.14, hRy: 1.015, hRz: 0.29, eL: 0.5, eR: 0.5, cL: 0.2, cR: 0.2, tL: 1.1, tR: 1.1, bL: 0.1, bR: 0.1,
  }),
  stool: (h) => ({
    hipY: h + 0.085 - 0.93, spP: 0.06, fLx: 0.12, fLy: h - 0.5, fLz: 0.27, fRx: -0.12, fRy: h - 0.44, fRz: 0.24, kL: 0.2, kR: 0.2, pL: 0.15, pR: 0.15,
    hLx: 0.14, hLy: 1.0, hLz: 0.28, hRx: -0.14, hRy: 1.0, hRz: 0.28, eL: 0.45, eR: 0.45, cL: 0.2, cR: 0.2, tL: 1.1, tR: 1.1, bL: 0.1, bR: 0.1,
  }),
  lie: (h, v = 0) => ({
    pitch: -PI / 2, hipY: h + 0.12 - 0.93, hdP: 0.22, hLx: 0.27, hLy: 0.86, hLz: 0.08, hRx: v ? -0.05 : -0.27, hRy: v ? 1.1 : 0.86, hRz: v ? 0.17 : 0.08,
    fLx: 0.13, fRx: -0.13, pL: 0.6, pR: 0.6, blink: 1, fRy: v ? 0.12 : 0, kR: 0.3,
  }),
  // Legs out in front, back against a raised rest.
  recline: (h, v = 0) => ({
    hipY: h + 0.1 - 0.93, hipPitch: -0.72, hdP: 0.3, fLx: 0.1, fLy: h, fLz: 0.86, fRx: -0.09, fRy: h + (v ? 0.02 : 0), fRz: v ? 0.6 : 0.88, kL: 0.1, kR: 0.1, pL: -0.5, pR: v ? 0 : -0.5,
    hLx: 0.12, hLy: 1.02, hLz: 0.2, hRx: -0.1, hRy: 1.0, hRz: 0.22, eL: 0.6, eR: 0.6,
  }),
  lean: () => ({ hipZ: -0.06, spP: 0.1, fRx: -0.02, fRz: 0.12, hLx: 0.24, hLy: 0.98, hLz: 0.16, eL: 0.8, hipRoll: 0.04 }),
  float: (h) => ({ hipY: h - 0.5 - 0.93 + 0.0, hLx: 0.42, hLy: 1.27, hLz: 0.28, hRx: -0.42, hRy: 1.27, hRz: 0.28, eL: 0.9, eR: 0.9, fLz: 0.15, fRz: -0.15 }),
}

export const MOODS = {
  bright: { smile: 0.8, brow: 0.35, hdP: -0.03, spP: -0.02 }, calm: { smile: 0.2 }, soft: { smile: 0.45, hdR: 0.08, blink: 0.12 },
  smirk: { smile: 0.5, hdR: -0.07, brow: 0.15 }, sharp: { smile: 0, brow: -0.7, spP: 0.03 }, wide: { brow: 1, mouth: 0.15, hdP: -0.04 },
  down: { smile: 0, brow: -0.2, hdP: 0.17, spP: 0.07, shL: -0.1, shR: -0.1, blink: 0.15 },
}

/** One step cycle; phase 0..1. Speed in metres a second. */
export function walk(phase, speed) {
  const run = min(1, max(0, (speed - 1.7) / 1.3)), amp = min(1, speed / 1.2)
  const duty = 0.62 - run * 0.22, reach = 0.37 * amp + run * 0.12
  const foot = (ph) => {
    ph = ((ph % 1) + 1) % 1
    if (ph < duty) {          // on the ground, going back
      const u = ph / duty, lift = max(0, (u - 0.68) / 0.32)
      return { z: reach * (1 - 2 * u), y: lift * lift * 0.1 * amp, p: u < 0.12 ? -0.28 * (1 - u / 0.12) * amp : lift * 0.75 * amp }
    }
    const u = (ph - duty) / (1 - duty), s = (1 - cos(u * PI)) / 2
    return { z: -reach + 2 * reach * s, y: (0.1 * (1 - u) + sin(u * PI) * (0.07 + run * 0.16)) * amp, p: (0.75 * (1 - u) - 0.28 * u) * amp }
  }
  const a = foot(phase), b = foot(phase + 0.5), c = cos(phase * 2 * PI) * amp
  return {
    fLz: a.z, fLy: a.y, pL: a.p, fRz: b.z, fRy: b.y, pR: b.p, fLx: 0.075, fRx: -0.075, yL: 0.08, yR: -0.08,
    hipY: -0.028 * amp - run * 0.03 - cos(phase * 4 * PI) * 0.016 * amp, hipYaw: -c * 0.13, spY: c * 0.2, hdY: -c * 0.06,
    hipRoll: sin(phase * 2 * PI) * 0.04 * amp, spP: 0.03 + run * 0.14, hipX: sin(phase * 2 * PI) * 0.018 * amp,
    hLz: 0.06 - c * (0.2 + run * 0.1), hRz: 0.06 + c * (0.2 + run * 0.1), hLy: 0.82 + max(0, -c) * 0.05 + run * 0.25, hRy: 0.82 + max(0, c) * 0.05 + run * 0.25,
    hLx: 0.23, hRx: -0.23,
  }
}
export const stride = (speed) => 1.2 * min(1, 0.45 + speed * 0.45) + max(0, speed - 1.7) * 0.5
