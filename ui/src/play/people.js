import * as THREE from 'three'
import { Body, REST, pose } from './body.js'
import { DOINGS, GESTURES, MOODS, POSTURES, stride, walk } from './moves.js'
import { isLower, postureOf } from './library.js'
import { findPath, heightAt, isOpen, nearest, slide } from './nav.js'
import { PROPS } from './props.js'

// Someone in the scene: where they are, what they are up to, and the movement that shows it.
// Every frame a target pose is made from posture, activity, walking, gesture, mood, talking and
// where they look; the body eases toward it, so changes always flow into each other.

const WHOLE = ['up', 'spin', 'goX', 'goZ']      // moves the person, not the body: done in update()
const KEYS = Object.keys(REST).filter((k) => !WHOLE.includes(k))
const angle = (a) => Math.atan2(Math.sin(a), Math.cos(a))
const clamp = (v, a, b) => Math.max(a, Math.min(b, v))
const smooth = (u) => u * u * (3 - 2 * u)
const FIT = { sit: 'sit', stool: 'sit', lie: 'lie', recline: 'recline', lean: 'lean', float: 'swim' }
const IDLES = ['hair', 'stretch', 'armsCrossed', 'handsHips', 'think', 'sigh']

export class Person {
  constructor(id, model, { name = id, build = 'female', height } = {}) {
    this.id = id; this.name = name; this.build = build
    this.root = new THREE.Group(); this.root.name = `person:${id}`
    this.model = model
    this.swing = new THREE.Group(); this.root.add(this.swing)      // what a movement does with the whole person
    this.swing.add(model)
    this.lib = null            // the world's own movements (library.js), once they are known
    this.body = new Body(model)
    this.height = height || this.body.height || 1.7
    this.x = 0; this.z = 0; this.y = 0; this.yaw = 0
    this.speed = 0; this.phase = Math.random()
    this.cur = pose(); this.t = Math.random() * 100
    this.posture = { name: 'stand', h: 0, v: 0 }
    this.path = null; this.after = null
    this.gestures = []; this.doing = null; this.mood = 'calm'
    this.look = null           // a THREE.Vector3 to look at, or null
    this.weight = 1; this.nextShift = 3; this.nextIdle = 8 + Math.random() * 12
    this.nextBlink = 2; this.blinkT = -1
    this.mouth = 0; this.round = 0; this.fits = {}
    this.pace = build === 'male' ? 1.3 : 1.22
    this.prop = null; this.seat = null
    this.eyes = this.body.bones?.filter((b) => /^eye[._]?(l|r)$/i.test(b.name)) || []
  }

  put(x, z, yaw = this.yaw) { this.x = x; this.z = z; this.yaw = yaw; this.path = null; this.sync() }
  sync() { this.root.position.set(this.x, this.y, this.z); this.root.rotation.y = this.yaw }
  headAt(out = new THREE.Vector3()) {
    const h = this.body.head
    if (h) return h.getWorldPosition(out).add(new THREE.Vector3(0, 0.06, 0))
    return out.set(0, this.height * 0.92, 0).applyMatrix4(this.root.matrixWorld)
  }
  get walking() { return !!this.path }
  get seated() { return this.posture.name !== 'stand' && this.posture.name !== 'lean' }

  /** Walk to a point, then do `then`. Gets up first. Returns false when there is no way. */
  goTo(grid, x, z, { yaw = null, then = null, fast = false } = {}) {
    if (this.seat) this.rise(grid)
    const way = grid && findPath(grid, this.x, this.z, x, z)
    if (!way) { then?.(false); return false }
    this.path = way.slice(1)
    this.endYaw = yaw; this.after = then; this.fast = fast
    this.setDoing(null)
    return true
  }
  stop() { this.path = null; this.after = null }

  /** Sit, lie or lean at a spot: {x, z, yaw, h, kind, from: [x, z]}. */
  settle(spot, v = 0) {
    this.seat = spot
    this.path = null
    const at = { sit: 'sit', stool: 'stool', lie: 'lie', recline: 'recline', lean: 'lean', float: 'float' }[spot.kind] || 'stand'
    this.posture = { name: at, h: spot.h ?? 0.45, v }
    this.slideTo = { x: spot.x, z: spot.z, yaw: spot.yaw ?? this.yaw, y: spot.y || 0 }
  }
  rise(grid) {
    const s = this.seat
    this.seat = null
    this.posture = { name: 'stand', h: 0, v: 0 }
    let p = s?.from || null
    if (grid) p = nearest(grid, ...(p || [this.x + Math.sin(this.yaw) * 0.55, this.z + Math.cos(this.yaw) * 0.55]), 3) || p
    this.y = 0
    if (p) { this.x = p[0]; this.z = p[1] }
    this.slideTo = null
  }

  gesture(name, delay = 0) {
    const g = this.clip(name)
    if (!g || !g.len) return false
    if (g.saved && !g.upper && !this.whole(g)) return false
    if (this.gestures.length > 3) this.gestures.shift()
    this.gestures.push({ ...g, name, t: -delay })
    return true
  }
  /** A movement as this person does it: theirs, the world's, or the app's own. Null if they don't. */
  clip(name) { return !name ? null : this.lib ? this.lib.get(this.id, name) : GESTURES[name] || DOINGS[name] || null }
  /** Whether a saved movement may have the legs and hips too, or only what is above them. */
  whole(g) { return postureOf(this.posture.name) === g.posture && !this.path && !(this.speed > 0.06) }
  setDoing(name) {
    const clip = this.clip(name), d = clip ? name : null
    if (d === this.doing && clip === this.busyWith) return
    this.doing = d; this.busyWith = clip; this.doingT = 0
    this.hold(clip?.prop)
  }
  hold(name) {
    if (this.prop) { this.prop.removeFromParent(); this.prop = null }
    const hand = this.body.R?.hand
    if (!name || !PROPS[name] || !hand) return
    // The prop hangs off the hand but is sized and turned in the person's own space.
    this.prop = new THREE.Group()
    this.prop.add(PROPS[name]())
    this.prop.userData.name = name
    this.swing.add(this.prop)
  }

  update(dt, { grid, others = [], camera = null } = {}) {
    this.t += dt; this.doingT = (this.doingT || 0) + dt
    this.move(dt, grid, others)
    const p = this.target()
    this.lookAt(p, camera)
    // Ease every number: quick when walking, soft otherwise.
    const slow = 1 - Math.exp(-dt * (this.speed > 0.1 ? 14 : 7)), quick = 1 - Math.exp(-dt * 26)
    // A made movement is played as it was made; it comes and goes gently by itself.
    const firm = 1 - Math.exp(-dt * 40)
    for (const k of KEYS) this.cur[k] += (p[k] - this.cur[k]) * (this.firm.has(k) ? firm : k === 'mouth' || k === 'round' || k === 'blink' ? quick : slow)
    for (const k of new Set([...Object.keys(p), ...Object.keys(this.cur)])) {
      if (!k.includes('.')) continue
      const to = p[k] || 0, v = (this.cur[k] || 0) + (to - (this.cur[k] || 0)) * (this.firm.has(k) ? firm : slow)
      if (!to && Math.abs(v) < 1e-3) delete this.cur[k]; else this.cur[k] = v
    }
    for (const k of WHOLE) { const off = p[k] - (this.cur[k] || 0); this.cur[k] = (this.cur[k] || 0) + (k === 'spin' ? angle(off) : off) * firm }
    this.swing.position.set(this.cur.goX, this.cur.up, this.cur.goZ); this.swing.rotation.y = this.cur.spin
    const wear = FIT[this.posture.name]
    for (const n of new Set(Object.values(FIT))) { const to = n === wear ? 1 : 0, w = this.fits[n] || 0; if (w !== to) this.body.fit(n, this.fits[n] = Math.abs(to - w) < 0.01 ? to : w + (to - w) * slow) }
    this.body.apply(this.cur)
    this.sync()
    if (this.prop) this.carry()
  }

  move(dt, grid, others) {
    let want = 0
    if (this.path?.length) {
      const [tx, tz] = this.path[0]
      const dx = tx - this.x, dz = tz - this.z, d = Math.hypot(dx, dz)
      const lastOne = this.path.length === 1
      const face = Math.atan2(dx, dz), off = angle(face - this.yaw)
      this.yaw += clamp(off, -dt * 5.5, dt * 5.5)
      const pace = this.pace * (this.fast ? 1.9 : 1)
      want = Math.abs(off) > 1.3 ? 0.12 : pace * (lastOne ? clamp(d / 0.55, 0.3, 1) : 1)
      // Give way to people standing in the path instead of walking through them.
      for (const o of others) {
        if (o === this) continue
        const ox = o.x - this.x, oz = o.z - this.z, od = Math.hypot(ox, oz)
        if (od < 0.7 && od > 0.01) {
          const ahead = (ox * Math.sin(this.yaw) + oz * Math.cos(this.yaw)) / od
          if (ahead > 0.3) {
            want *= 0.6
            const sx = Math.cos(this.yaw) * dt * 0.7, sz = -Math.sin(this.yaw) * dt * 0.7
            if (grid) [this.x, this.z] = slide(grid, this.x, this.z, sx, sz)
          }
        }
      }
      if (d < (lastOne ? 0.05 : 0.16)) {
        this.path.shift()
        if (!this.path.length) {
          this.path = null
          const f = this.after; this.after = null
          if (this.endYaw != null) this.turnTo = this.endYaw
          f?.(true)
        }
      }
    }
    this.speed += (want - this.speed) * (1 - Math.exp(-dt * 7))
    if (this.path) {
      const step = Math.min(this.speed * dt, Math.hypot(this.path[0][0] - this.x, this.path[0][1] - this.z))
      const [tx, tz] = this.path[0], d = Math.hypot(tx - this.x, tz - this.z) || 1
      this.x += (tx - this.x) / d * step; this.z += (tz - this.z) / d * step
      this.turnTo = null
    } else if (this.slideTo) {
      const k = 1 - Math.exp(-dt * 4.5), s = this.slideTo
      this.x += (s.x - this.x) * k; this.z += (s.z - this.z) * k; this.y += (s.y - this.y) * k
      this.yaw += angle(s.yaw - this.yaw) * k
    } else if (this.turnTo != null) {
      const off = angle(this.turnTo - this.yaw)
      this.yaw += clamp(off, -dt * 3.2, dt * 3.2)
      this.turning = Math.abs(off) > 0.12
      if (Math.abs(off) < 0.02) this.turnTo = null
    } else this.turning = false
    if (!this.slideTo && grid) this.y += (heightAt(grid, this.x, this.z) - this.y) * (1 - Math.exp(-dt * 12))
    this.phase = (this.phase + (Math.max(this.speed, this.turning ? 0.5 : 0) * dt) / stride(Math.max(0.3, this.speed))) % 1
  }

  /** Face a point (used when talking to someone). Turns the feet only when it is far round. */
  face(x, z) {
    if (this.path || this.seat) return
    const a = Math.atan2(x - this.x, z - this.z)
    if (Math.abs(angle(a - this.yaw)) > 0.7) this.turnTo = a
  }

  target() {
    const t = this.t, p = pose()
    const name = this.posture.name
    Object.assign(p, POSTURES[name]?.(this.posture.h, this.posture.v) || {})
    const moving = this.speed > 0.06 || this.turning
    if (moving && !this.seated) {
      const w = walk(this.phase, Math.max(this.speed, 0.28))
      Object.assign(p, w)
    } else if (name === 'stand') {
      // Weight goes from one leg to the other now and then.
      if (t > this.nextShift) { this.weight = -this.weight * (0.6 + Math.random() * 0.4) || 1; this.nextShift = t + 5 + Math.random() * 7 }
      const w = this.weight
      p.hipX += w * 0.028; p.hipRoll -= w * 0.035; p.spR += w * 0.05; p.hdR -= w * 0.02
      if (w > 0) { p.fRz += 0.05; p.kR += 0.15; p.yR -= 0.15 } else { p.fLz += 0.05; p.kL += 0.15; p.yL += 0.15 }
    }
    // Breath and small drift: nobody is ever quite still.
    const br = Math.sin(t * 1.5)
    p.spP += br * 0.009; p.shL += br * 0.03; p.shR += br * 0.03
    p.hdY += Math.sin(t * 0.37) * 0.05 + Math.sin(t * 0.91) * 0.025; p.hdP += Math.sin(t * 0.53) * 0.02
    if (this.posture.name !== 'lie') { p.hLy += br * 0.004; p.hRy += br * 0.004 }
    if (name === 'float') { p.lift += Math.sin(t * 0.9) * 0.03; p.hLx += Math.sin(t * 1.7) * 0.07; p.hRx -= Math.sin(t * 1.7) * 0.07; p.fLz += Math.sin(t * 2.1) * 0.14; p.fRz -= Math.sin(t * 2.1) * 0.14 }

    const mood = MOODS[this.mood] || MOODS.calm
    for (const k in mood) if (name !== 'lie' || k === 'smile') p[k] += mood[k]

    const d = this.doing && !moving ? this.busyWith : null
    this.firm = new Set(); this.ownHead = 0
    if (d?.saved) this.play(p, d, this.doingT, smooth(clamp(this.doingT / 0.5, 0, 1)))
    else if (d) {
      if (d.to) this.over(p, d.to(t), 1)
      if (d.on) { const o = d.on(t); for (const k in o) p[k] += o[k] }
    }
    // Idle fidgets, when nothing else is going on.
    if (!moving && !d && !this.talking && !this.gestures.length && t > this.nextIdle) {
      this.nextIdle = t + 14 + Math.random() * 22
      const own = this.lib?.when(this.id, 'idle', { place: this.at, mood: this.mood })
      if (own && this.gesture(own)) { /* one of their own */ }
      else if (name === 'stand') this.gesture(IDLES[Math.floor(Math.random() * IDLES.length)])
      else if (name === 'sit' && Math.random() < 0.5) this.gesture('hair')
      else if (name === 'sit') this.posture = { ...this.posture, v: (this.posture.v + 1) % 3 }
    }
    for (const g of this.gestures) {
      const w = g.t < 0 ? 0 : smooth(clamp(Math.min(g.t / 0.32, (g.len - g.t) / 0.4), 0, 1))
      if (w > 0 && g.saved) this.play(p, g, g.t, w)
      else if (w > 0) {
        if (g.to) this.over(p, g.to(g.t), w)
        if (g.on) { const o = g.on(g.t); for (const k in o) p[k] += o[k] * w }
      }
    }
    if (this.talking || this.mouth > 0.01) { p.mouth = Math.max(p.mouth, this.mouth); p.round = this.round; p.hdP += Math.sin(t * 5.1) * 0.018 * (this.talking ? 1 : 0) }
    if (t > this.nextBlink) { this.blinkT = t; this.nextBlink = t + 2 + Math.random() * 4 }
    if (t - this.blinkT < 0.13) p.blink = 1
    return p
  }

  /** A movement made in the editor, laid over the pose `p` with weight w. */
  play(p, g, t, w) {
    const all = this.whole(g)
    this.over(p, g.to(t, all), w)
    const o = g.on(t, all)
    for (const k in o) p[k] = (p[k] || 0) + (k === 'spin' ? angle(o[k]) : o[k]) * w
    for (const k of g.driven) if (all || !isLower(k)) this.firm.add(k)
    if (g.head) this.ownHead = Math.max(this.ownHead, w)
    if (g.prop && g.t !== undefined && this.prop?.userData.name !== g.prop) this.hold(g.prop)
  }

  // Hand targets in moves.js are for someone standing. Seated, they come down with the shoulders.
  over(p, o, w) {
    // A hand that goes somewhere leaves the turn it had at rest, unless it is given one.
    for (const s of ['L', 'R']) if (`h${s}x` in o) for (const k of [`t${s}`, `b${s}`]) if (!(k in o)) p[k] *= 1 - w
    for (const k in o) p[k] += (o[k] - p[k]) * w
  }

  tick(dt) {
    const had = this.gestures.some((g) => g.prop)
    this.gestures = this.gestures.filter((g) => { g.t += dt; return g.t < g.len })
    if (had && !this.gestures.some((g) => g.prop)) this.hold(this.busyWith?.prop)
  }

  lookAt(p) {
    if (!this.look || this.posture.name === 'lie') return
    const h = this.headAt(new THREE.Vector3())
    const dx = this.look.x - h.x, dy = this.look.y - h.y, dz = this.look.z - h.z
    const flat = Math.hypot(dx, dz) || 0.01
    let y = angle(Math.atan2(dx, dz) - this.root.rotation.y)
    if (Math.abs(y) > 2.1) return          // behind them: let it be
    y = clamp(y, -1.35, 1.35)
    const w = (this.speed > 0.3 ? 0.55 : 1) * (1 - 0.85 * this.ownHead)
    const busy = this.doing && this.busyWith.on && this.lookSoft ? 0.25 : 1
    p.spY += y * 0.28 * w * busy; p.hdY = p.hdY * (0.3 + 0.7 * this.ownHead) + y * 0.66 * w * busy
    p.hdP = p.hdP * (busy < 1 ? 1 : 0.45 + 0.55 * this.ownHead) - clamp(Math.atan2(dy, flat), -0.6, 0.6) * 0.75 * w * busy
  }

  carry() {
    const b = this.body, at = (x) => (b.bent ? b.real(x) : { p: b.now(x), q: b.d.get(x) }), R = at(b.R.hand)
    const s = this.model.scale.x
    this.prop.position.copy(R.p).addScaledVector(b.R.palm.clone().applyQuaternion(R.q), 0.075 * b.k).multiplyScalar(s)
    const n = this.prop.userData.name, left = n === 'book' ? at(b.L.hand) : null, L = left?.p.multiplyScalar(s)
    if (n === 'book') {
      this.prop.position.lerp(L.addScaledVector(b.L.palm.clone().applyQuaternion(left.q), 0.07 * b.k * s), 0.5)
      this.prop.rotation.set(-0.75, 0, 0)
    } else if (n === 'phone') this.prop.rotation.set(-0.7, 0, 0)
    else this.prop.rotation.set(n === 'spoon' ? 0.5 : 0, 0, 0)
  }

  dispose() { this.root.removeFromParent() }
}

/** A place to stand near (x, z), at arm's length, not inside anything or anyone. */
export function standNear(grid, x, z, from, others = [], gap = 1.15) {
  const base = Math.atan2(from[0] - x, from[1] - z)
  for (const r of [gap, gap + 0.3, gap + 0.7]) for (const da of [0, 0.5, -0.5, 1, -1, 1.6, -1.6, 2.4, -2.4, Math.PI]) {
    const px = x + Math.sin(base + da) * r, pz = z + Math.cos(base + da) * r
    if (isOpen(grid, px, pz) && others.every((o) => Math.hypot(o.x - px, o.z - pz) > 0.65)) return [px, pz]
  }
  return nearest(grid, x, z)
}
