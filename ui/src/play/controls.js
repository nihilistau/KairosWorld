import * as THREE from 'three'
import { findPath, heightAt, nearest, slide } from './nav.js'

// The camera as the player's character: walk with the keys or by clicking, drag to look (or capture the mouse), sit
// down, and a free camera that leaves them standing where they are and flies.

const EYE = 1.62, clamp = (v, a, b) => Math.max(a, Math.min(b, v))
const angle = (a) => Math.atan2(Math.sin(a), Math.cos(a))
const TYPING = (e) => /^(INPUT|TEXTAREA|SELECT)$/.test(e.target?.tagName) || e.target?.isContentEditable

export class Controls {
  constructor(el, camera, on = {}) {
    this.el = el; this.camera = camera; this.on = on
    this.x = 0; this.z = 0; this.y = 0              // feet
    this.yaw = 0; this.pitch = -0.05                // yaw 0 looks down -z
    this.eye = EYE; this.eyeWant = EYE
    this.vx = 0; this.vz = 0
    this.keys = new Set()
    this.free = false; this.cam = new THREE.Vector3(); this.flySpeed = 2.4
    this.path = null; this.after = null; this.aimAt = null
    this.bob = 0; this.stepAt = 0; this.enabled = true; this.seat = null
    this.stick = { x: 0, y: 0 }                     // touch
    this.lent = new Set(); this.back = false        // what needs the pointer just now, and whether to capture it again after
    this.fov = 62
    const add = (t, ev, f, o) => { t.addEventListener(ev, f, o); this.offs.push(() => t.removeEventListener(ev, f, o)) }
    this.offs = []; this.told = new Set()
    add(window, 'keydown', (e) => this.key(e, true))
    add(window, 'keyup', (e) => this.key(e, false))
    add(window, 'blur', () => this.keys.clear())
    add(el, 'pointerdown', (e) => this.down(e))
    add(window, 'pointermove', (e) => this.move(e))
    add(window, 'pointerup', (e) => this.up(e))
    add(window, 'pointercancel', () => { this.drag = null })
    add(el, 'wheel', (e) => { e.preventDefault(); if (this.free) this.flySpeed = clamp(this.flySpeed * (e.deltaY > 0 ? 0.85 : 1.18), 0.4, 12); else this.fov = clamp(this.fov + Math.sign(e.deltaY) * 3, 28, 75) }, { passive: false })
    // Anything on screen that takes the focus gets the mouse, until it is done with.
    add(document, 'focusin', () => { if (this.locked && this.focused) this.release() })
    add(document, 'focusout', () => setTimeout(() => this.settle()))
    add(document, 'pointerlockchange', () => {
      if (this.locked && (this.lent.size || this.focused)) this.release()   // something asked for the pointer meanwhile
      this.on.lock?.(this.locked)
    })
  }
  dispose() { this.offs.forEach((f) => f()); if (document.pointerLockElement === this.el) document.exitPointerLock() }
  /** The first time each thing is done, say so (tutorial cards listen for `kw-did`). */
  tell(what) { if (this.told.has(what)) return; this.told.add(what); window.dispatchEvent(new CustomEvent('kw-did', { detail: what })) }
  get locked() { return document.pointerLockElement === this.el }
  get focused() { const a = document.activeElement; return !!a && a !== document.body && a !== this.el }
  /** Capture the mouse, so that moving it looks around, or let it go. The browser lets it go on Esc by itself. */
  capture(v) {
    this.back = false
    if (!v) { document.exitPointerLock?.(); return }
    if (this.focused) document.activeElement.blur()   // Space and Enter are for the game now
    this.drag = null; this.back = false             // a blur above may have asked for it already
    this.lock()
  }
  /** Browsers refuse for about a second after Esc, so a refusal is asked about once more. */
  lock(last) { this.el.requestPointerLock?.()?.catch?.(() => { if (!last) setTimeout(() => { if (!this.locked && !this.lent.size && !this.focused) this.lock(true) }, 1300) }) }
  /** Let go for now: `settle` captures it again when nothing needs the pointer any more. */
  release() { if (this.locked) { this.back = true; document.exitPointerLock() } }
  lend(what, on) { if (on) { this.lent.add(what); this.release() } else { this.lent.delete(what); this.settle() } }
  settle() { if (this.back && !this.lent.size && !this.focused) { this.back = false; this.lock() } }

  key(e, down) {
    if (TYPING(e) || (e.target?.tagName === 'BUTTON' && /^(Space|Enter)$/.test(e.code)) || e.ctrlKey || e.metaKey || e.altKey) { if (!down) this.keys.delete(e.code); return }
    const go = /^(Key[WASDQE]|Arrow(Up|Down|Left|Right)|Space|Shift(Left|Right))$/.test(e.code)
    if (go && down && this.enabled) {
      if (/^Arrow|Space/.test(e.code)) e.preventDefault()
      this.keys.add(e.code)
      if (/^(Key[WASD]|Arrow(Up|Down))$/.test(e.code)) this.cancel()
    } else if (!down) this.keys.delete(e.code)
    if (down && !e.repeat && this.enabled) this.on.key?.(e)
  }
  down(e) {
    if (!this.enabled) return
    this.on.wake?.()
    if (this.focused) document.activeElement.blur()
    if (this.locked) { if (e.button === 0) this.on.click?.(null, e); return }
    this.drag = { id: e.pointerId, x: e.clientX, y: e.clientY, far: 0, button: e.button }
  }
  move(e) {
    if (this.locked) {
      // Some browsers report one wild jump just after the capture.
      const dx = clamp(e.movementX, -250, 250), dy = clamp(e.movementY, -250, 250)
      if (Math.abs(dx) + Math.abs(dy) > 1) { this.aimAt = null; this.looked = performance.now() }
      this.tell('look'); this.turn(dx * 0.0021, dy * 0.0021); return
    }
    if (this.drag?.id === e.pointerId) {
      const dx = e.clientX - this.drag.x, dy = e.clientY - this.drag.y
      this.drag.x = e.clientX; this.drag.y = e.clientY; this.drag.far += Math.abs(dx) + Math.abs(dy)
      if (this.drag.far > 5) { this.aimAt = null; const k = this.camera.fov / this.el.clientHeight * Math.PI / 180 * 1.25; this.turn(-dx * k, -dy * k); this.on.drag?.(true); this.tell('look') }
    } else if (e.target === this.el) this.on.hover?.(e)
  }
  up(e) {
    if (this.drag?.id !== e.pointerId) return
    if (this.drag.far <= 5) this.on.click?.(e, e)
    this.on.drag?.(false)
    this.drag = null
  }
  turn(dy, dp) { this.yaw = angle(this.yaw - dy); this.pitch = clamp(this.pitch - dp, -1.35, 1.35) }

  cancel() { this.path = null; this.after = null; if (this.seat) this.stand() }
  put(x, z, yaw) { this.x = x; this.z = z; if (yaw != null) this.yaw = yaw; this.vx = this.vz = 0; this.path = null; this.seat = null; this.eyeWant = EYE }
  goTo(grid, x, z, { then = null, look = null, watch = null } = {}) {
    if (this.seat) this.stand(grid)
    const way = findPath(grid, this.x, this.z, x, z)
    if (!way) { then?.(false); return false }
    this.path = way.slice(1); this.after = then; this.endLook = look; this.watch = watch
    return true
  }
  /** Turn the head to a point, gently. */
  lookTo(p, hold = 0.9) { this.aimAt = { p: p.clone ? p.clone() : p, t: hold } }

  sit(spot) { this.path = null; this.seat = spot; this.eyeWant = spot.kind === 'lie' ? (spot.h ?? 0.5) + 0.3 : (spot.h ?? 0.45) + 0.72; this.on.seat?.(spot) }
  stand(grid) {
    const s = this.seat
    this.seat = null; this.eyeWant = EYE
    if (s?.from) { this.x = s.from[0]; this.z = s.from[1] } else if (grid || this.grid) { const p = nearest(grid || this.grid, this.x, this.z, 3); if (p) [this.x, this.z] = p }
    this.on.seat?.(null)
  }

  setFree(v) {
    this.free = v; this.path = null
    if (v) this.cam.copy(this.camera.position)
    this.vy = 0
  }

  update(dt, grid) {
    this.grid = grid
    const K = this.keys, fwd = [-Math.sin(this.yaw), -Math.cos(this.yaw)], right = [Math.cos(this.yaw), -Math.sin(this.yaw)]
    let f = (K.has('KeyW') || K.has('ArrowUp') ? 1 : 0) - (K.has('KeyS') || K.has('ArrowDown') ? 1 : 0) - this.stick.y
    let r = (K.has('KeyD') ? 1 : 0) - (K.has('KeyA') ? 1 : 0) + this.stick.x
    const spin = (K.has('ArrowRight') ? 1 : 0) - (K.has('ArrowLeft') ? 1 : 0)
    if (spin) { this.aimAt = null; this.turn(spin * dt * 1.9, 0) }
    const fast = K.has('ShiftLeft') || K.has('ShiftRight')
    const l = Math.hypot(f, r)
    if (l > 1) { f /= l; r /= l }
    if (this.aimAt) this.easeLook(dt)

    if (this.free) {
      const v = this.flySpeed * (fast ? 2.4 : 1), cp = Math.cos(this.pitch), sp = Math.sin(this.pitch)
      const up = (K.has('KeyE') || K.has('Space') ? 1 : 0) - (K.has('KeyQ') ? 1 : 0)
      const want = new THREE.Vector3(fwd[0] * cp * f + right[0] * r, sp * f + up * 0.8, fwd[1] * cp * f + right[1] * r).multiplyScalar(v)
      this.fly = (this.fly || new THREE.Vector3()).lerp(want, 1 - Math.exp(-dt * 6))
      this.cam.addScaledVector(this.fly, dt)
      this.vx = this.vz = 0
      this.place(this.cam.x, this.cam.y, this.cam.z)
      return
    }

    let wx = fwd[0] * f + right[0] * r, wz = fwd[1] * f + right[1] * r
    const v = fast ? 3.1 : 1.65
    wx *= v; wz *= v
    if (this.path?.length) {
      const [tx, tz] = this.path[0], dx = tx - this.x, dz = tz - this.z, d = Math.hypot(dx, dz)
      const lastOne = this.path.length === 1
      if (d < (lastOne ? 0.06 : 0.22)) {
        this.path.shift()
        if (!this.path.length) { this.path = null; const g = this.after; this.after = null; if (this.endLook) this.lookTo(this.endLook, 1.2); g?.(true) }
      } else {
        const s = 1.9 * (lastOne ? clamp(d / 0.5, 0.25, 1) : 1)
        wx = dx / d * s; wz = dz / d * s
        // Look where you are going, unless the mouse is held.
        const at = this.watch && Math.hypot(this.watch.x - this.x, this.watch.z - this.z) < 2.6 ? [this.watch.x - this.x, this.watch.z - this.z] : [dx, dz]
        if (!this.drag && !this.aimAt && !(this.locked && performance.now() - (this.looked || 0) < 1500) && (d > 0.3 || this.watch)) { const o = angle(Math.atan2(-at[0], -at[1]) - this.yaw); this.yaw += clamp(o * 2.6, -2.4, 2.4) * dt; this.pitch += (-0.06 - this.pitch) * dt * 1.2 }
      }
    }
    if (this.seat) {
      const k = 1 - Math.exp(-dt * 5)
      this.x += (this.seat.x - this.x) * k; this.z += (this.seat.z - this.z) * k
      this.vx = this.vz = 0
    } else {
      const k = 1 - Math.exp(-dt * 11)
      this.vx += (wx - this.vx) * k; this.vz += (wz - this.vz) * k
      if (grid) {
        const [nx, nz] = slide(grid, this.x, this.z, this.vx * dt, this.vz * dt)
        const moved = Math.hypot(nx - this.x, nz - this.z)
        this.x = nx; this.z = nz
        this.bob += moved
        if (this.bob - this.stepAt > 0.72) { this.stepAt = this.bob; this.on.step?.(); this.tell('walk') }
        if (this.path && moved < dt * 0.05) { this.stuck = (this.stuck || 0) + dt; if (this.stuck > 0.8) { this.path = null; this.stuck = 0; const g = this.after; this.after = null; g?.(false) } } else this.stuck = 0
      } else { this.x += this.vx * dt; this.z += this.vz * dt }
    }
    if (grid) this.y += (heightAt(grid, this.x, this.z) - this.y) * (1 - Math.exp(-dt * 10))
    this.eye += (this.eyeWant - this.eye) * (1 - Math.exp(-dt * 5))
    const sp = Math.min(1, Math.hypot(this.vx, this.vz) / 1.6)
    this.sway = (this.sway || 0) + (sp - (this.sway || 0)) * (1 - Math.exp(-dt * 8))
    const ph = this.bob / 0.72 * Math.PI, calm = this.steady ? 0 : 1
    const by = -Math.abs(Math.sin(ph)) * 0.026 * this.sway * calm, bx = Math.sin(ph) * 0.012 * this.sway * calm
    this.place(this.x + right[0] * bx, this.y + this.eye + by, this.z + right[1] * bx)
  }

  easeLook(dt) {
    const a = this.aimAt, c = this.camera.position
    const dx = a.p.x - c.x, dy = a.p.y - c.y, dz = a.p.z - c.z
    const k = 1 - Math.exp(-dt * 5)
    this.yaw = angle(this.yaw + angle(Math.atan2(-dx, -dz) - this.yaw) * k)
    this.pitch += (Math.atan2(dy, Math.hypot(dx, dz)) - this.pitch) * k
    a.t -= dt
    if (a.t <= 0) this.aimAt = null
  }

  place(x, y, z) {
    const c = this.camera
    c.position.set(x, y, z)
    c.rotation.set(this.pitch, this.yaw, 0, 'YXZ')
    if (Math.abs(c.fov - this.fov) > 0.05) { c.fov += (this.fov - c.fov) * 0.2; c.updateProjectionMatrix() }
    c.updateMatrixWorld(true)
  }
}
