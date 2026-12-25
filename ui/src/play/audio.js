// Every sound in the walkable world, made in the browser: no audio files. A place has a bed
// (rain, room tone, pool, garden), things have loops (tap, stove, washer), doors and feet have
// one-shots, and people babble in made-up syllables while their words show as text.
//
// Positions are in the world the listener is in; call listen() every frame.

let noiseCache = new WeakMap()
function noise(ctx, seconds = 3) {
  let b = noiseCache.get(ctx)
  if (b) return b
  b = ctx.createBuffer(1, ctx.sampleRate * seconds, ctx.sampleRate)
  const d = b.getChannelData(0)
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1
  noiseCache.set(ctx, b)
  return b
}

function noiseNode(ctx, loop = true) {
  const n = ctx.createBufferSource()
  n.buffer = noise(ctx)
  n.loop = loop
  return n
}

function filter(ctx, type, freq, q = 0.7, gain = 0) {
  const f = ctx.createBiquadFilter()
  f.type = type; f.frequency.value = freq; f.Q.value = q; f.gain.value = gain
  return f
}

function gain(ctx, v) { const g = ctx.createGain(); g.gain.value = v; return g }
function chain(...nodes) { for (let i = 1; i < nodes.length; i++) nodes[i - 1].connect(nodes[i]); return nodes[nodes.length - 1] }

// Slow random movement on a parameter, so loops never sound like loops.
function drift(ctx, param, depth, rate) {
  const o = ctx.createOscillator(), g = gain(ctx, depth)
  o.frequency.value = rate * (0.8 + Math.random() * 0.4)
  o.connect(g).connect(param)
  o.start()
  return o
}

// -- loops: each returns {out, stop} and is started by the caller ----------------------------------

const LOOPS = {
  // Rain heard from inside, on glass and roof.
  rainInside(ctx, out) {
    const a = noiseNode(ctx), b = noiseNode(ctx)
    const ga = gain(ctx, 0.16), gb = gain(ctx, 0.03)
    chain(a, filter(ctx, 'lowpass', 620, 0.4), filter(ctx, 'highpass', 90), ga, out)
    chain(b, filter(ctx, 'bandpass', 3300, 0.6), gb, out)
    const d = drift(ctx, ga.gain, 0.04, 0.07)
    const drops = pops(ctx, out, { every: 0.09, freq: [900, 2600], len: 0.012, level: 0.035 })
    a.start(); b.start(0, 1)
    return [a, b, d, drops]
  },
  rainOutside(ctx, out) {
    const a = noiseNode(ctx), b = noiseNode(ctx)
    const ga = gain(ctx, 0.12), gb = gain(ctx, 0.1)
    chain(a, filter(ctx, 'lowpass', 900, 0.3), ga, out)
    chain(b, filter(ctx, 'highpass', 2200, 0.3), filter(ctx, 'lowpass', 9000), gb, out)
    const d = drift(ctx, gb.gain, 0.025, 0.09)
    const drops = pops(ctx, out, { every: 0.045, freq: [1200, 5200], len: 0.01, level: 0.05 })
    a.start(); b.start(0, 1.3)
    return [a, b, d, drops]
  },
  // Wind round corners: two bands that swell and fall out of step.
  wind(ctx, out) {
    const a = noiseNode(ctx), b = noiseNode(ctx), fa = filter(ctx, 'bandpass', 300, 1.1), fb = filter(ctx, 'bandpass', 720, 5), ga = gain(ctx, 0.2), gb = gain(ctx, 0.05)
    chain(a, fa, ga, out); chain(b, fb, gb, out)
    const moves = [drift(ctx, fa.frequency, 130, 0.11), drift(ctx, ga.gain, 0.11, 0.17), drift(ctx, fb.frequency, 230, 0.13), drift(ctx, gb.gain, 0.045, 0.23)]
    a.start(); b.start(0, 1.7)
    return [a, b, ...moves]
  },
  // The low sound of a house with its lights on.
  room(ctx, out) {
    const a = noiseNode(ctx)
    chain(a, filter(ctx, 'lowpass', 180, 0.4), gain(ctx, 0.09), out)
    const h = ctx.createOscillator(); h.frequency.value = 100
    chain(h, gain(ctx, 0.0035), out)
    a.start(); h.start()
    return [a, h]
  },
  fridge(ctx, out) {
    const o = ctx.createOscillator(), o2 = ctx.createOscillator()
    o.type = 'triangle'; o.frequency.value = 50; o2.frequency.value = 151
    chain(o, gain(ctx, 0.05), out); chain(o2, gain(ctx, 0.012), out)
    o.start(); o2.start()
    return [o, o2]
  },
  city(ctx, out) {
    const a = noiseNode(ctx), g = gain(ctx, 0.05)
    chain(a, filter(ctx, 'lowpass', 260, 0.3), g, out)
    const d = drift(ctx, g.gain, 0.025, 0.05)
    a.start()
    return [a, d]
  },
  crickets(ctx, out) {
    const o = ctx.createOscillator(), am = gain(ctx, 0), trem = ctx.createOscillator(), tg = gain(ctx, 0.006)
    o.frequency.value = 4300; trem.type = 'square'; trem.frequency.value = 17
    trem.connect(tg).connect(am.gain)
    const slow = drift(ctx, tg.gain, 0.005, 0.35)
    chain(o, am, out)
    o.start(); trem.start()
    return [o, trem, slow]
  },
  pool(ctx, out) {
    const a = noiseNode(ctx), f = filter(ctx, 'bandpass', 420, 1.6), g = gain(ctx, 0.07)
    chain(a, f, g, out)
    const d = drift(ctx, f.frequency, 190, 0.6), e = drift(ctx, g.gain, 0.05, 0.43)
    const drops = pops(ctx, out, { every: 0.5, freq: [300, 760], len: 0.09, level: 0.05, bend: 1.7 })
    a.start()
    return [a, d, e, drops]
  },
  crowd(ctx, out) {
    const a = noiseNode(ctx), g = gain(ctx, 0.08)
    chain(a, filter(ctx, 'bandpass', 480, 0.8), g, out)
    const d = drift(ctx, g.gain, 0.035, 0.9), e = drift(ctx, g.gain, 0.02, 2.3)
    a.start()
    return [a, d, e]
  },

  // Things.
  tap(ctx, out) {
    const a = noiseNode(ctx), b = noiseNode(ctx), f = filter(ctx, 'bandpass', 1500, 0.7)
    chain(a, f, gain(ctx, 0.2), out)
    chain(b, filter(ctx, 'highpass', 4200), gain(ctx, 0.05), out)
    const d = drift(ctx, f.frequency, 260, 3.1)
    const drops = pops(ctx, out, { every: 0.05, freq: [500, 1300], len: 0.025, level: 0.05, bend: 1.5 })
    a.start(); b.start(0, 0.7)
    return [a, b, d, drops]
  },
  shower(ctx, out) {
    const a = noiseNode(ctx), b = noiseNode(ctx)
    chain(a, filter(ctx, 'bandpass', 2300, 0.35), gain(ctx, 0.24), out)
    chain(b, filter(ctx, 'lowpass', 500), gain(ctx, 0.1), out)
    const drops = pops(ctx, out, { every: 0.03, freq: [700, 2400], len: 0.014, level: 0.05 })
    a.start(); b.start(0, 1.1)
    return [a, b, drops]
  },
  fill(ctx, out) {   // a bath filling: deeper than a tap
    const a = noiseNode(ctx), f = filter(ctx, 'bandpass', 620, 0.8)
    chain(a, f, gain(ctx, 0.28), out)
    const d = drift(ctx, f.frequency, 160, 1.7)
    const drops = pops(ctx, out, { every: 0.06, freq: [240, 700], len: 0.05, level: 0.08, bend: 1.8 })
    a.start()
    return [a, d, drops]
  },
  stove(ctx, out) {  // gas flame and something in the pan
    const a = noiseNode(ctx), b = noiseNode(ctx), g = gain(ctx, 0.05)
    chain(a, filter(ctx, 'lowpass', 380), gain(ctx, 0.1), out)
    chain(b, filter(ctx, 'highpass', 3600), g, out)
    const d = drift(ctx, g.gain, 0.025, 1.3)
    const drops = pops(ctx, out, { every: 0.07, freq: [2500, 6500], len: 0.006, level: 0.08 })
    a.start(); b.start(0, 0.4)
    return [a, b, d, drops]
  },
  washer(ctx, out) {
    const a = noiseNode(ctx), g = gain(ctx, 0.03), o = ctx.createOscillator()
    chain(a, filter(ctx, 'bandpass', 210, 1.2), g, out)
    o.type = 'triangle'; o.frequency.value = 62
    chain(o, gain(ctx, 0.05), out)
    const d = drift(ctx, g.gain, 0.06, 0.85)
    a.start(); o.start()
    return [a, o, d]
  },
  bbq(ctx, out) { return LOOPS.stove(ctx, out) },
  fire(ctx, out) {
    const a = noiseNode(ctx)
    chain(a, filter(ctx, 'lowpass', 300), gain(ctx, 0.07), out)
    const drops = pops(ctx, out, { every: 0.16, freq: [800, 3000], len: 0.01, level: 0.12 })
    a.start()
    return [a, drops]
  },
  fan(ctx, out) {
    const a = noiseNode(ctx)
    chain(a, filter(ctx, 'bandpass', 700, 0.5), gain(ctx, 0.07), out)
    a.start()
    return [a]
  },
  // A slow record playing: soft chords that wander around one key.
  music(ctx, out) {
    const bus = gain(ctx, 0.5)
    chain(bus, filter(ctx, 'lowpass', 1500, 0.3), out)
    const CHORDS = [[45, 57, 60, 64, 67], [41, 53, 57, 60, 64], [48, 55, 59, 64, 67], [43, 55, 58, 62, 65]]
    let i = 0, alive = true, timer = 0
    const hz = (m) => 440 * 2 ** ((m - 69) / 12)
    const play = () => {
      if (!alive) return
      const t = ctx.currentTime + 0.05, c = CHORDS[i++ % CHORDS.length]
      c.forEach((m, k) => {
        const o = ctx.createOscillator(), g = gain(ctx, 0)
        o.type = k ? 'triangle' : 'sine'; o.frequency.value = hz(m) * (1 + (Math.random() - 0.5) * 0.003)
        const t0 = t + (k ? 0.12 * k : 0), v = k ? 0.05 : 0.12
        g.gain.setValueAtTime(0, t0)
        g.gain.linearRampToValueAtTime(v, t0 + 0.04)
        g.gain.exponentialRampToValueAtTime(0.0008, t0 + 3.6)
        o.connect(g).connect(bus); o.start(t0); o.stop(t0 + 3.8)
      })
      const n = hz([72, 74, 76, 79, 81][Math.floor(Math.random() * 5)])
      ;[1.5, 2.4].forEach((dt) => {
        if (Math.random() < 0.45) return
        const o = ctx.createOscillator(), g = gain(ctx, 0)
        o.frequency.value = n
        g.gain.setValueAtTime(0, t + dt); g.gain.linearRampToValueAtTime(0.05, t + dt + 0.02)
        g.gain.exponentialRampToValueAtTime(0.0006, t + dt + 1.4)
        o.connect(g).connect(bus); o.start(t + dt); o.stop(t + dt + 1.5)
      })
      timer = setTimeout(play, 3200)
    }
    play()
    return [{ stop() { alive = false; clearTimeout(timer) } }]
  },
}

// Random little pops: drops, crackles, spits. Scheduled in batches on a timer.
function pops(ctx, out, { every, freq, len, level, bend = 0.6 }) {
  let alive = true, timer = 0, next = ctx.currentTime
  const batch = () => {
    if (!alive) return
    if (next < ctx.currentTime) next = ctx.currentTime
    const until = ctx.currentTime + 0.7
    while (next < until) {
      next += -Math.log(1 - Math.random()) * every
      const f = freq[0] + Math.random() ** 1.6 * (freq[1] - freq[0])
      const o = ctx.createOscillator(), g = gain(ctx, 0)
      o.frequency.setValueAtTime(f, next)
      o.frequency.exponentialRampToValueAtTime(f * bend, next + len)
      g.gain.setValueAtTime(level * (0.2 + Math.random() * 0.8), next)
      g.gain.exponentialRampToValueAtTime(0.0005, next + len)
      o.connect(g).connect(out)
      o.start(next); o.stop(next + len + 0.01)
    }
    timer = setTimeout(batch, 400)
  }
  batch()
  return { stop() { alive = false; clearTimeout(timer) } }
}

// -- one-shots --------------------------------------------------------------------------------------

function thump(ctx, out, t, { f = 90, to = 45, len = 0.12, level = 0.5 }) {
  const o = ctx.createOscillator(), g = gain(ctx, 0)
  o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(to, t + len)
  g.gain.setValueAtTime(level, t); g.gain.exponentialRampToValueAtTime(0.001, t + len)
  o.connect(g).connect(out); o.start(t); o.stop(t + len + 0.02)
}

function burst(ctx, out, t, { type = 'bandpass', f = 1000, q = 0.8, len = 0.05, level = 0.3, attack = 0.002, to }) {
  const n = noiseNode(ctx, false), fl = filter(ctx, type, f, q), g = gain(ctx, 0)
  if (to) { fl.frequency.setValueAtTime(f, t); fl.frequency.exponentialRampToValueAtTime(to, t + len) }
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(level, t + attack)
  g.gain.exponentialRampToValueAtTime(0.0006, t + len)
  chain(n, fl, g, out)
  n.start(t, Math.random() * 2, len + 0.05)
}

const STEP = {
  wood: { f: 105, noise: 900, level: 0.3, hiss: 0.06 },
  carpet: { f: 70, noise: 340, level: 0.18, hiss: 0.05 },
  tile: { f: 150, noise: 2100, level: 0.2, hiss: 0.11 },
  concrete: { f: 95, noise: 1300, level: 0.22, hiss: 0.09 },
  deck: { f: 125, noise: 700, level: 0.36, hiss: 0.07 },
  grass: { f: 60, noise: 2600, level: 0.08, hiss: 0.12 },
  water: { f: 180, noise: 900, level: 0.1, hiss: 0.3 },
  snow: { f: 62, noise: 1900, level: 0.12, hiss: 0.2 },
}

const SHOTS = {
  step(ctx, out, t, { surface = 'wood', wet = false } = {}) {
    const s = STEP[surface] || STEP.wood, v = 0.8 + Math.random() * 0.4
    thump(ctx, out, t, { f: s.f * v, to: s.f * 0.5, len: 0.09, level: s.level })
    burst(ctx, out, t, { f: s.noise * v, len: surface === 'grass' ? 0.12 : 0.04, level: s.hiss })
    burst(ctx, out, t + 0.07, { f: s.noise * 1.2, len: 0.05, level: s.hiss * 0.5 })
    if (wet) burst(ctx, out, t + 0.02, { type: 'highpass', f: 3000, len: 0.09, level: 0.07 })
  },
  // Near thunder cracks first; far thunder only rolls.
  thunder(ctx, out, t, { far = 0.5 } = {}) {
    if (far < 0.4) for (let i = 0; i < 4; i++) burst(ctx, out, t + i * 0.05 + Math.random() * 0.03, { f: 1500 - i * 260, q: 0.5, len: 0.16, level: 0.5 * (1 - far) })
    for (let i = 0, at = t; i < 6; i++) { burst(ctx, out, at, { type: 'lowpass', f: 210 - far * 90, to: 45, q: 0.5, len: 1.1 + Math.random() * 1.2, level: (1.5 - far * 0.8) * (1 - i * 0.13), attack: 0.05 + far * 0.25 }); at += 0.25 + Math.random() * 0.55 }
  },
  hinge(ctx, out, t, { closing = false } = {}) {
    if (!closing) { burst(ctx, out, t, { f: 2400, q: 3, len: 0.03, level: 0.3 }); thump(ctx, out, t + 0.03, { f: 210, to: 120, len: 0.05, level: 0.25 }) }
    const o = ctx.createOscillator(), f = filter(ctx, 'bandpass', 900, 6), g = gain(ctx, 0)
    o.type = 'sawtooth'
    const t0 = t + 0.08
    o.frequency.setValueAtTime(72, t0); o.frequency.linearRampToValueAtTime(118, t0 + 0.35); o.frequency.linearRampToValueAtTime(88, t0 + 0.7)
    g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(0.035, t0 + 0.15); g.gain.linearRampToValueAtTime(0, t0 + 0.72)
    chain(o, f, g, out); o.start(t0); o.stop(t0 + 0.75)
    if (closing) { thump(ctx, out, t + 0.72, { f: 140, to: 50, len: 0.16, level: 0.6 }); burst(ctx, out, t + 0.74, { f: 2000, q: 2, len: 0.03, level: 0.3 }) }
  },
  slide(ctx, out, t, { closing = false } = {}) {
    burst(ctx, out, t, { f: 1900, q: 2, len: 0.04, level: 0.2 })
    burst(ctx, out, t + 0.05, { f: 380, to: 620, q: 1.2, len: 0.75, level: 0.3, attack: 0.2 })
    thump(ctx, out, t + 0.78, { f: closing ? 160 : 120, to: 60, len: 0.1, level: closing ? 0.45 : 0.25 })
  },
  lift(ctx, out, t) {   // the garage door: a motor and rattling panels
    const o = ctx.createOscillator(), g = gain(ctx, 0)
    o.type = 'sawtooth'; o.frequency.setValueAtTime(58, t); o.frequency.linearRampToValueAtTime(84, t + 0.4)
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.09, t + 0.2); g.gain.setValueAtTime(0.09, t + 2.3); g.gain.linearRampToValueAtTime(0, t + 2.6)
    chain(o, filter(ctx, 'lowpass', 620), g, out); o.start(t); o.stop(t + 2.7)
    for (let i = 0; i < 16; i++) burst(ctx, out, t + 0.2 + i * 0.145 + Math.random() * 0.04, { f: 1100 + Math.random() * 900, q: 3, len: 0.05, level: 0.12 })
    thump(ctx, out, t + 2.55, { f: 80, to: 35, len: 0.25, level: 0.6 })
  },
  drawer(ctx, out, t, { closing = false } = {}) {
    burst(ctx, out, t, { f: 520, to: 820, q: 1.3, len: 0.3, level: 0.2, attack: 0.08 })
    thump(ctx, out, t + 0.3, { f: closing ? 190 : 130, to: 70, len: 0.08, level: closing ? 0.45 : 0.18 })
  },
  seal(ctx, out, t, { closing = false } = {}) {   // a fridge or oven door: the seal lets go, or takes
    if (closing) { thump(ctx, out, t + 0.28, { f: 120, to: 55, len: 0.12, level: 0.55 }); burst(ctx, out, t + 0.29, { type: 'lowpass', f: 700, len: 0.05, level: 0.2 }) } else { burst(ctx, out, t, { type: 'lowpass', f: 500, to: 1500, len: 0.09, level: 0.3 }); thump(ctx, out, t + 0.02, { f: 95, to: 60, len: 0.09, level: 0.35 }) }
  },
  flush(ctx, out, t) {
    burst(ctx, out, t, { f: 1500, q: 3, len: 0.03, level: 0.25 })
    burst(ctx, out, t + 0.08, { type: 'lowpass', f: 1700, to: 380, len: 2.6, level: 0.34, attack: 0.25 }); burst(ctx, out, t + 0.2, { f: 620, to: 240, q: 1.5, len: 2.1, level: 0.3, attack: 0.3 })
  },
  click(ctx, out, t) { burst(ctx, out, t, { f: 2700, q: 4, len: 0.018, level: 0.35 }); burst(ctx, out, t + 0.03, { f: 1700, q: 4, len: 0.018, level: 0.2 }) },
  knob(ctx, out, t) { for (let i = 0; i < 3; i++) burst(ctx, out, t + i * 0.05, { f: 3300, q: 5, len: 0.012, level: 0.16 }) },
  ignite(ctx, out, t) {
    for (let i = 0; i < 4; i++) burst(ctx, out, t + i * 0.11, { f: 4200, q: 3, len: 0.012, level: 0.3 })
    burst(ctx, out, t + 0.46, { type: 'lowpass', f: 700, to: 240, len: 0.35, level: 0.5, attack: 0.03 })
  },
  coffee(ctx, out, t) {  // grind, then the pump, then the pour
    const o = ctx.createOscillator(), g = gain(ctx, 0)
    o.type = 'sawtooth'; o.frequency.value = 142
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.09, t + 0.1); g.gain.setValueAtTime(0.09, t + 1.3); g.gain.linearRampToValueAtTime(0, t + 1.45)
    chain(o, filter(ctx, 'bandpass', 700, 0.8), g, out); o.start(t); o.stop(t + 1.5)
    burst(ctx, out, t, { f: 2300, q: 0.7, len: 1.4, level: 0.13, attack: 0.1 })
    const p = ctx.createOscillator(), pg = gain(ctx, 0)
    p.type = 'square'; p.frequency.value = 50
    pg.gain.setValueAtTime(0, t + 1.9); pg.gain.linearRampToValueAtTime(0.045, t + 2.1); pg.gain.setValueAtTime(0.045, t + 4.6); pg.gain.linearRampToValueAtTime(0, t + 4.8)
    chain(p, filter(ctx, 'lowpass', 300), pg, out); p.start(t + 1.9); p.stop(t + 4.9)
    burst(ctx, out, t + 2.6, { f: 1300, to: 2100, q: 1.4, len: 2.4, level: 0.16, attack: 0.5 })
  },
  fabric(ctx, out, t) { burst(ctx, out, t, { type: 'lowpass', f: 900, to: 300, len: 0.3, level: 0.22, attack: 0.06 }) },
  splash(ctx, out, t) {
    burst(ctx, out, t, { f: 700, to: 2300, q: 0.5, len: 0.6, level: 0.5, attack: 0.02 })
    for (let i = 0; i < 8; i++) thump(ctx, out, t + 0.1 + Math.random() * 0.5, { f: 300 + Math.random() * 500, to: 900, len: 0.06, level: 0.08 })
  },
  clink(ctx, out, t) {
    for (const f of [2100, 3370, 5210]) {
      const o = ctx.createOscillator(), g = gain(ctx, 0)
      o.frequency.value = f; g.gain.setValueAtTime(0.06, t); g.gain.exponentialRampToValueAtTime(0.0005, t + 0.5)
      o.connect(g).connect(out); o.start(t); o.stop(t + 0.55)
    }
  },
  book(ctx, out, t) { burst(ctx, out, t, { f: 3000, len: 0.16, level: 0.14, attack: 0.05 }); thump(ctx, out, t + 0.16, { f: 110, len: 0.07, level: 0.22 }) },
  open(ctx, out, t) { tone(ctx, out, t, 520, 780) },
  close(ctx, out, t) { tone(ctx, out, t, 720, 460) },
}

function tone(ctx, out, t, a, b) {
  const o = ctx.createOscillator(), g = gain(ctx, 0)
  o.type = 'triangle'; o.frequency.setValueAtTime(a, t); o.frequency.exponentialRampToValueAtTime(b, t + 0.09)
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.06, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0005, t + 0.18)
  o.connect(g).connect(out); o.start(t); o.stop(t + 0.2)
}

// -- voices -----------------------------------------------------------------------------------------

// Vowels as their first three formants (Hz), for an average voice; each voice scales them.
const VOWELS = {
  a: [760, 1200, 2550], e: [520, 1850, 2500], i: [310, 2150, 2900], o: [480, 860, 2450], u: [340, 960, 2300], y: [430, 1400, 2400],
}
const PITCH = { female: 208, male: 118 }

// A stable voice for each person: same id, same voice.
export function voiceFor(id, build = 'female') {
  let h = 2166136261
  for (const ch of id) h = Math.imul(h ^ ch.charCodeAt(0), 16777619) >>> 0
  const r = (n) => ((h >>> n) & 255) / 255
  return { pitch: PITCH[build] * (0.9 + r(0) * 0.22), size: (build === 'male' ? 0.87 : 1.03) * (0.96 + r(8) * 0.08),
           rate: 0.92 + r(16) * 0.2, breath: 0.03 + r(24) * 0.04 }
}

// The engine's moods (kworld/world/state.py) as [pitch, speed].
const MOOD_VOICE = {
  bright: [1.12, 1.08], calm: [1, 0.95], soft: [0.95, 0.85], smirk: [0.97, 0.92],
  sharp: [1.05, 1.16], wide: [1.2, 1.15], down: [0.88, 0.8],
}

/** Plan made-up speech for a text: [{t, len, vowel, pitch, stress, cons}], seconds from the start.
 *  It follows the words' own vowels and punctuation, so a question still lifts and a pause still falls. */
export function babblePlan(text, voice, mood) {
  const [mp, mr] = MOOD_VOICE[mood] || [1, 1]
  const clean = text.replace(/\*[^*]*\*|\([^)]*\)/g, ' ').replace(/\s+/g, ' ').trim()
  const out = []
  let t = 0
  for (const sentence of clean.match(/[^.!?…]+[.!?…]*/g) || []) {
    const words = sentence.trim().split(' ').filter(Boolean)
    const q = sentence.includes('?'), loud = sentence.includes('!')
    const syl = []
    words.forEach((w) => {
      const groups = w.toLowerCase().match(/[aeiouy]+/g) || (/[a-z]/i.test(w) ? ['e'] : [])
      groups.slice(0, 4).forEach((g, i) => syl.push({ v: g[g.length > 1 && i % 2 ? 1 : 0], first: i === 0, end: i === Math.min(groups.length, 4) - 1, comma: /[,;:]$/.test(w) }))
    })
    syl.forEach((s, i) => {
      const at = syl.length > 1 ? i / (syl.length - 1) : 1
      const line = q ? 0.96 + 0.34 * at ** 4 : 1.1 - 0.2 * at
      const stress = s.first ? 1 : 0.7
      const len = (0.105 + (s.first ? 0.035 : 0) + (i === syl.length - 1 ? 0.09 : 0) + Math.random() * 0.03) / (voice.rate * mr)
      out.push({ t, len, vowel: s.v, pitch: voice.pitch * mp * line * (1 + (Math.random() - 0.5) * 0.09 + (s.first ? 0.05 : 0)) * (loud ? 1.08 : 1),
                 stress: stress * (loud ? 1.15 : 1), cons: s.first ? Math.random() : 0 })
      t += len + (s.end ? 0.018 : 0) + (s.end && s.comma ? 0.2 : 0)
    })
    t += 0.32
  }
  return out
}

const OPEN = { a: 1, e: 0.6, i: 0.35, o: 0.8, u: 0.4, y: 0.5 }

function speak(ctx, out, plan, voice, t0) {
  if (!plan.length) return []
  const src = ctx.createOscillator(), vib = ctx.createOscillator(), vg = gain(ctx, voice.pitch * 0.012)
  src.type = 'sawtooth'; vib.frequency.value = 5.2; vib.connect(vg).connect(src.frequency)
  const air = noiseNode(ctx), airG = gain(ctx, voice.breath)
  const body = gain(ctx, 0), mix = gain(ctx, 1)
  src.connect(filterInto(ctx, 'lowpass', 2600, mix)); air.connect(airG).connect(mix)
  const forms = [1, 0.55, 0.22].map((lv, k) => {
    const f = filter(ctx, 'bandpass', 500, [7, 10, 12][k]), g = gain(ctx, lv * [1.5, 1.7, 1.6][k])
    chain(mix, f, g, body)
    return f
  })
  chain(mix, filter(ctx, 'lowpass', 260), gain(ctx, 0.35), body)
  body.connect(out)
  for (const s of plan) {
    const t = t0 + s.t, F = VOWELS[s.vowel] || VOWELS.e
    src.frequency.setTargetAtTime(s.pitch, t, 0.02)
    forms.forEach((f, k) => f.frequency.setTargetAtTime(F[k] * voice.size, t, 0.022))
    body.gain.setTargetAtTime(0.5 * s.stress, t + 0.008, 0.014)
    body.gain.setTargetAtTime(0.02, t + s.len * 0.72, 0.022)
    if (s.cons > 0.35) burst(ctx, out, t - 0.012, { f: s.cons > 0.7 ? 4800 : 1900, q: 1, len: 0.045, level: 0.06 })
  }
  const last = plan[plan.length - 1], end = t0 + last.t + last.len + 0.15
  body.gain.setTargetAtTime(0, end - 0.1, 0.03)
  for (const n of [src, vib, air]) { n.start(t0); n.stop(end + 0.2) }
  return [src, vib, air]
}
function filterInto(ctx, type, f, to) { const n = filter(ctx, type, f); n.connect(to); return n }

/** How open the mouth is `t` seconds into a plan (0..1). */
export function mouthAt(plan, t) {
  let v = 0
  for (const s of plan) {
    if (s.t > t) break
    if (t < s.t + s.len) { const x = (t - s.t) / s.len; v = Math.sin(Math.min(1, x * 1.15) * Math.PI) * OPEN[s.vowel] * s.stress }
  }
  return v
}

// -- the mixer --------------------------------------------------------------------------------------

export class Sound {
  constructor(ctx) {
    this.ctx = ctx || null
    this.vol = { all: 0.8, world: 1, voices: 1 }
    this.bed = new Map()      // name -> {g, stop}
    this.things = new Map()   // key -> {g, pan, stop}
    this.talking = new Map()
    this.on = true
  }

  /** Browsers only start sound after a click or key: call this from one. */
  wake() {
    if (!this.ctx) this.ctx = new (window.AudioContext || window.webkitAudioContext)()
    if (!this.master) {
      const c = this.ctx
      this.master = gain(c, this.on ? this.vol.all : 0)
      const lim = c.createDynamicsCompressor()
      lim.threshold.value = -14; lim.ratio.value = 6; lim.release.value = 0.2
      chain(this.master, lim, c.destination)
      this.world = gain(c, this.vol.world); this.world.connect(this.master)
      this.voices = gain(c, this.vol.voices); this.voices.connect(this.master)
      // A short room echo, so indoor sounds sit in the room.
      this.echo = c.createConvolver(); this.echo.buffer = this.impulse(0.7)
      this.echoG = gain(c, 0.16); chain(this.echo, this.echoG, this.master)
      if (this.wanted) this.place(this.wanted)
    }
    if (this.ctx.state === 'suspended') this.ctx.resume?.()
  }

  impulse(seconds) {
    const c = this.ctx, n = Math.floor(c.sampleRate * seconds), b = c.createBuffer(2, n, c.sampleRate)
    for (let ch = 0; ch < 2; ch++) { const d = b.getChannelData(ch); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n) ** 3.2 }
    return b
  }

  set(kind, v) {
    this.vol[kind] = v
    if (!this.master) return
    const p = { all: this.master, world: this.world, voices: this.voices }[kind].gain
    p.setTargetAtTime(kind === 'all' && !this.on ? 0 : v, this.ctx.currentTime, 0.05)
  }
  mute(m) { this.on = !m; if (this.master) this.master.gain.setTargetAtTime(m ? 0 : this.vol.all, this.ctx.currentTime, 0.05) }

  /** Cross-fade to a place's bed: {loops: {rainInside: 1, room: 1}, echo: 0.16}. */
  place(bed) {
    this.wanted = bed
    if (!this.master) return
    const c = this.ctx, now = c.currentTime
    this.echoG.gain.setTargetAtTime(bed.echo ?? 0.12, now, 0.3)
    for (const [name, b] of this.bed) {
      if (!bed.loops[name]) {
        b.g.gain.setTargetAtTime(0, now, 0.35)
        setTimeout(() => { b.nodes.forEach((n) => n.stop()); b.g.disconnect() }, 2200)
        this.bed.delete(name)
      }
    }
    for (const [name, level] of Object.entries(bed.loops)) {
      let b = this.bed.get(name)
      if (!b) {
        const g = gain(c, 0); g.connect(this.world)
        b = { g, nodes: LOOPS[name](c, g) }
        this.bed.set(name, b)
      }
      b.g.gain.setTargetAtTime(level, now, 0.45)
    }
  }

  panner(pos, near = 1.2) {
    const p = this.ctx.createPanner()
    p.panningModel = 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = near; p.rolloffFactor = 1.3
    move(p, pos)
    return p
  }

  /** Start (or stop) a thing's loop at a position. */
  thing(key, name, pos, on = true, level = 1) {
    const cur = this.things.get(key)
    if (!on) {
      if (!cur) return
      cur.g.gain.setTargetAtTime(0, this.ctx.currentTime, 0.08)
      setTimeout(() => { cur.nodes.forEach((n) => n.stop()); cur.p.disconnect() }, 600)
      this.things.delete(key)
      return
    }
    if (!this.master || cur || !LOOPS[name]) return
    const g = gain(this.ctx, 0), p = this.panner(pos)
    g.connect(p); p.connect(this.world); p.connect(this.echo)
    g.gain.setTargetAtTime(level, this.ctx.currentTime, 0.12)
    this.things.set(key, { g, p, nodes: LOOPS[name](this.ctx, g) })
  }
  quietThings() { for (const k of [...this.things.keys()]) this.thing(k, '', null, false) }

  shot(name, pos, opts = {}) {
    if (!this.master || !SHOTS[name]) return
    const c = this.ctx, g = gain(c, opts.level ?? 1)
    let end = g
    if (pos) { end = this.panner(pos); g.connect(end) }
    end.connect(this.world); end.connect(this.echo)
    SHOTS[name](c, g, c.currentTime + 0.01 + (opts.delay || 0), opts)
    setTimeout(() => end.disconnect(), 6500 + (opts.delay || 0) * 1000)
  }

  /** Someone says a piece of text. Pieces queue, so streamed replies keep talking. */
  say(id, text, voice, mood, pos) {
    const plan = babblePlan(text, voice, mood)
    if (!plan.length) return
    const now = performance.now() / 1000
    let w = this.talking.get(id)
    if (!w || w.until < now) w = { parts: [], until: now + 0.05, pan: null }
    const start = w.until, last = plan[plan.length - 1]
    w.parts = w.parts.filter((p) => p.end > now - 1)
    const part = { start, plan, end: start + last.t + last.len, nodes: [] }
    w.parts.push(part)
    w.until = part.end + 0.12
    if (this.master) {
      if (!w.pan) { w.pan = this.panner(pos, 1.6); w.pan.connect(this.voices); w.pan.connect(this.echo) }
      part.nodes = speak(this.ctx, w.pan, plan, voice, this.ctx.currentTime + (start - now))
    }
    this.talking.set(id, w)
  }
  hush(id) {
    const w = this.talking.get(id)
    if (!w) return
    w.parts.forEach((p) => p.nodes.forEach((n) => { try { n.stop() } catch { /* already ended */ } }))
    this.talking.delete(id)
  }
  mouth(id) {
    const w = this.talking.get(id)
    if (!w) return 0
    const now = performance.now() / 1000
    const p = w.parts.find((x) => now >= x.start && now < x.end)
    return p ? mouthAt(p.plan, now - p.start) : 0
  }
  /** 1 while the vowel being said is one that rounds the lips. */
  round(id) {
    const now = performance.now() / 1000, p = this.talking.get(id)?.parts.find((x) => now >= x.start && now < x.end)
    return /[ou]/.test(p?.plan.findLast((s) => s.t <= now - p.start)?.vowel || '') ? 1 : 0
  }
  isTalking(id) { const w = this.talking.get(id); return !!w && performance.now() / 1000 < w.until }
  moveVoice(id, pos) { const w = this.talking.get(id); if (w?.pan) move(w.pan, pos) }

  listen(pos, fwd) {
    if (!this.master) return
    const l = this.ctx.listener, t = this.ctx.currentTime
    if (l.positionX) {
      l.positionX.setTargetAtTime(pos.x, t, 0.03); l.positionY.setTargetAtTime(pos.y, t, 0.03); l.positionZ.setTargetAtTime(pos.z, t, 0.03)
      l.forwardX.setTargetAtTime(fwd.x, t, 0.03); l.forwardY.setTargetAtTime(fwd.y, t, 0.03); l.forwardZ.setTargetAtTime(fwd.z, t, 0.03)
    } else { l.setPosition(pos.x, pos.y, pos.z); l.setOrientation(fwd.x, fwd.y, fwd.z, 0, 1, 0) }
  }

  dispose() {
    this.bed.forEach((b) => b.nodes.forEach((n) => n.stop()))
    this.things.forEach((b) => b.nodes.forEach((n) => n.stop()))
    ;[...this.talking.keys()].forEach((id) => this.hush(id))
    this.bed.clear(); this.things.clear()
    this.ctx?.close?.()
    this.ctx = null; this.master = null
  }
}

function move(p, pos) {
  if (p.positionX) { p.positionX.value = pos.x; p.positionY.value = pos.y; p.positionZ.value = pos.z } else p.setPosition(pos.x, pos.y, pos.z)
}

export { LOOPS, SHOTS, speak }
