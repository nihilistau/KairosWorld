import * as THREE from 'three'
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { TransformControls } from 'three/examples/jsm/controls/TransformControls.js'
import { loadGLB } from '../world3d/place.js'
import { Body, JOINTS, pose } from '../play/body.js'
import { mannequin } from '../play/mannequin.js'
import { PROPS } from '../play/props.js'
import { HEIGHT, isFinger, pulls } from './edit.js'

// The editor's own little studio: one person, dots on the joints, and rings or arrows on the one that
// is picked. It shows the pose it is given; when something is dragged it says which numbers changed.

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion()
const clamp = (v, a, b) => Math.max(a, Math.min(b, v))
const VIEWS = { front: [0, 0.05, 1], side: [1, 0.05, 0], back: [0, 0.05, -1], top: [0, 1, 0.02], corner: [0.62, 0.22, 0.78] }

function dotPicture() {
  const c = document.createElement('canvas'); c.width = c.height = 64
  const g = c.getContext('2d')
  g.beginPath(); g.arc(32, 32, 24, 0, 7); g.fillStyle = '#fff'; g.fill(); g.lineWidth = 7; g.strokeStyle = 'rgba(15,14,22,.85)'; g.stroke()
  return new THREE.CanvasTexture(c)
}

export class Stage {
  constructor(canvas, on = {}) {
    this.canvas = canvas; this.on = on
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true })
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping
    this.renderer.shadowMap.enabled = true; this.renderer.shadowMap.type = THREE.PCFShadowMap
    this.scene = new THREE.Scene()
    this.camera = new THREE.PerspectiveCamera(32, 1, 0.02, 60)
    this.scene.add(new THREE.HemisphereLight(0xfff4ea, 0x4a4658, 2.1))
    const key = new THREE.DirectionalLight(0xfff0e0, 2.6); key.position.set(1.6, 3.4, 2.8); key.castShadow = true
    key.shadow.mapSize.set(1024, 1024); Object.assign(key.shadow.camera, { left: -1.6, right: 1.6, top: 2.4, bottom: -1.6 }); key.shadow.bias = -0.0006; key.shadow.normalBias = 0.02
    const rim = new THREE.DirectionalLight(0xa9b8ff, 1.3); rim.position.set(-2.5, 2.5, -2.5)
    this.scene.add(key, rim)
    const floor = new THREE.Mesh(new THREE.CircleGeometry(2.6, 64).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ opacity: 0.35 })); floor.receiveShadow = true
    const grid = new THREE.GridHelper(5, 20, 0x8a84a0, 0x8a84a0); grid.material.transparent = true; grid.material.opacity = 0.22; grid.position.y = -0.001
    this.seat = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: 0x5b566c, roughness: 0.9 })); this.seat.receiveShadow = true; this.seat.visible = false
    this.scene.add(floor, grid, this.seat)
    this.swing = new THREE.Group(); this.scene.add(this.swing)
    this.orbit = new OrbitControls(this.camera, canvas)
    Object.assign(this.orbit, { minDistance: 0.25, maxDistance: 9, enableDamping: false })
    this.orbit.addEventListener('change', () => this.dirty())
    this.proxy = new THREE.Object3D(); this.scene.add(this.proxy)
    this.gizmo = new TransformControls(this.camera, canvas); this.gizmo.setSize(0.75); this.gizmo.attach(this.proxy)
    this.scene.add(this.gizmo.getHelper())
    this.gizmo.addEventListener('change', () => this.dirty())
    this.gizmo.addEventListener('dragging-changed', (e) => { this.orbit.enabled = !e.value; this.dragging = e.value; if (!e.value) { this.place(); this.on.end?.() } })
    this.gizmo.addEventListener('objectChange', () => this.dragged())
    this.dotMap = dotPicture(); this.dots = new Map()
    this.pose = pose(); this.picked = null; this.mode = 'turn'; this.fingers = false; this.showDots = true
    this.down = null
    this.listeners = [['pointerdown', (e) => { this.down = [e.clientX, e.clientY] }], ['pointerup', (e) => this.up(e)], ['pointermove', (e) => this.move(e)]]
    for (const [n, f] of this.listeners) canvas.addEventListener(n, f)
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(canvas.parentElement); this.resize()
    this.look('corner'); this.pick(null)
  }

  resize() {
    const r = this.canvas.parentElement.getBoundingClientRect(), w = Math.max(2, r.width), h = Math.max(2, r.height)
    this.size = { w, h }
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2)); this.renderer.setSize(w, h, false)
    this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); this.dirty()
  }
  dirty() { if (!this.raf && !this.gone) this.raf = requestAnimationFrame(() => { this.raf = 0; this.draw() }) }
  draw() {
    // Dots keep their size on screen whatever the distance.
    for (const d of this.dots.values()) d.scale.setScalar((d === this.dots.get(this.picked) ? 0.03 : d.userData.small ? 0.013 : 0.021) * (this.hot === d.userData.joint ? 1.35 : 1))
    this.renderer.render(this.scene, this.camera)
  }

  /** Who is in the studio. `url` is their own model; without one it is a plain figure. */
  async person(id, url, build) {
    const job = (this.job = Symbol('person'))
    const gltf = url ? await loadGLB(url).catch(() => null) : null
    if (this.gone || this.job !== job) return
    const m = gltf ? cloneSkinned(gltf.scene) : mannequin(id, build)
    m.traverse((o) => { if (o.isMesh) { o.frustumCulled = false; o.castShadow = o.receiveShadow = true } })
    if (this.model) this.model.removeFromParent()
    this.model = m; this.prop = null
    for (const c of [...this.swing.children]) c.removeFromParent()
    this.swing.add(m)
    this.body = new Body(m)
    for (const d of this.dots.values()) { d.removeFromParent(); d.material.dispose() }
    this.dots.clear()
    for (const j of ['body', 'hips', ...JOINTS]) {
      if (j !== 'body' && j !== 'hips' && !this.body.joints[j]) continue
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: this.dotMap, sizeAttenuation: false, depthTest: false, depthWrite: false, transparent: true, toneMapped: false }))
      s.renderOrder = 10; s.userData = { joint: j, small: isFinger(j) }
      this.dots.set(j, s); this.scene.add(s)
    }
    this.show(this.pose, this.info)
    this.pick(this.dots.has(this.picked) ? this.picked : null)
  }
  has(j) { return j === 'face' || this.dots.has(j) }

  /** Show a pose. `info` is what else to show: {posture, prop}. */
  show(p, info = {}) {
    this.pose = p; this.info = info
    if (!this.body) return
    const posture = info.posture || 'stand'
    for (const n of ['sit', 'lie', 'recline', 'lean', 'swim']) this.body.fit(n, n === (posture === 'float' ? 'swim' : posture) ? 1 : 0)
    this.body.apply(p)
    this.swing.position.set(p.goX || 0, p.up || 0, p.goZ || 0); this.swing.rotation.y = p.spin || 0
    const h = HEIGHT[posture]
    this.seat.visible = !!h && posture !== 'float'
    if (this.seat.visible) { const long = posture !== 'sit'; this.seat.scale.set(long ? 0.9 : 0.5, h, long ? 2 : 0.45); this.seat.position.set(0, h / 2, posture === 'lie' ? -0.1 : posture === 'recline' ? 0.55 : -0.08) }
    this.hold(info.prop)
    this.scene.updateMatrixWorld(true)
    for (const [j, d] of this.dots) this.at(j, d.position)
    if (!this.dragging) this.place()
    this.dirty()
  }
  hold(name) {
    const hand = this.body.R.hand
    if (this.prop?.userData.name !== name) { this.prop?.removeFromParent(); this.prop = null; if (name && PROPS[name] && hand) { this.prop = new THREE.Group(); this.prop.add(PROPS[name]()); this.prop.userData.name = name; this.swing.add(this.prop) } }
    if (!this.prop) return
    const b = this.body, s = this.model.scale.x, grip = (side, d) => { const r = b.real(b[side].hand); return r.p.addScaledVector(b[side].palm.clone().applyQuaternion(r.q), d * b.k).multiplyScalar(s) }
    this.prop.position.copy(grip('R', 0.075)); this.prop.rotation.set({ book: -0.75, phone: -0.7, spoon: 0.5 }[name] || 0, 0, 0)
    if (name === 'book') this.prop.position.lerp(grip('L', 0.07), 0.5)
  }
  bone(j) { return j === 'hips' ? this.body.hips : this.body.joints[j] }
  at(j, out = V()) { return j === 'body' ? out.set(this.pose.goX || 0, (this.pose.up || 0) + 0.02, this.pose.goZ || 0) : out.setFromMatrixPosition(this.bone(j).matrixWorld) }

  // -- picking ---------------------------------------------------------------------------------------

  pick(j, mode = this.mode) {
    this.picked = j; this.mode = mode
    const on = !!j && j !== 'face' && this.dots.has(j) && !this.locked, pull = on && pulls(j) && mode === 'pull'
    this.gizmo.enabled = on; this.gizmo.getHelper().visible = on
    this.gizmo.setMode(pull ? 'translate' : 'rotate'); this.gizmo.setSpace(pull ? 'world' : 'local')
    const spin = on && !pull && j === 'body'
    this.gizmo.showX = !spin; this.gizmo.showZ = !spin; this.gizmo.showY = true
    this.dress(); this.place(); this.dirty()
  }
  /** Which dots there are: all but the fingers, unless they are asked for. */
  dress() {
    for (const [j, d] of this.dots) {
      d.visible = this.showDots && !this.locked && (!isFinger(j) || this.fingers || j === this.picked)
      d.material.color.set(j === this.picked ? '#ffb25c' : /L$/.test(j) ? '#8fd0ff' : /R$/.test(j) ? '#ff9fb4' : '#f3ecff')
    }
  }
  set({ fingers = this.fingers, dots = this.showDots, locked = this.locked }) { this.fingers = fingers; this.showDots = dots; this.locked = locked; this.pick(this.picked) }
  place() {
    const j = this.picked
    if (!j || j === 'face' || !this.body || !this.dots.has(j)) return
    this.at(j, this.proxy.position); this.proxy.quaternion.identity()
    if (this.mode === 'pull' && pulls(j)) return
    if (j === 'body') this.proxy.quaternion.setFromEuler(new THREE.Euler(0, this.pose.spin || 0, 0))
    else if (j === 'hips') this.proxy.quaternion.copy(this.whole()).multiply(Q().setFromEuler(this.hipTurn()))
    else this.proxy.quaternion.copy(this.turned(j))
  }
  whole() { return this.model.getWorldQuaternion(Q()).multiply(this.body.whole) }
  hipTurn() { const p = this.pose; return new THREE.Euler(p.hipPitch, p.hipYaw, p.hipRoll, 'YXZ') }
  /** A joint's own axes as they lie now, its own turn included. */
  turned(j) { return this.bone(j).getWorldQuaternion(Q()).multiply(this.body.frame(j)) }
  own(j) { const p = this.pose; return new THREE.Euler(p[`${j}.x`] || 0, p[`${j}.y`] || 0, p[`${j}.z`] || 0) }

  near(e) {
    const r = this.canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, v = V()
    let best = null
    for (const [j, d] of this.dots) {
      if (!d.visible) continue
      v.copy(d.position).project(this.camera)
      const l = Math.hypot((v.x + 1) / 2 * this.size.w - x, (1 - v.y) / 2 * this.size.h - y) + v.z * 0.01
      if (l < 15 && (!best || l < best.l)) best = { l, j }
    }
    return best?.j || null
  }
  move(e) {
    if (this.dragging || e.buttons) return
    const j = this.locked ? null : this.near(e)
    if (j === this.hot) return
    this.hot = j; this.canvas.style.cursor = j ? 'pointer' : ''; this.dirty()
    const r = this.canvas.getBoundingClientRect()
    this.on.hover?.(j, e.clientX - r.left, e.clientY - r.top)
  }
  up(e) {
    if (!this.down || Math.hypot(e.clientX - this.down[0], e.clientY - this.down[1]) > 4 || this.gizmo.axis) return
    const j = this.locked ? null : this.near(e)
    if (j) this.on.pick?.(j)
  }

  // -- dragging ---------------------------------------------------------------------------------------

  dragged() {
    const j = this.picked
    if (!j || !this.dragging) return
    if (this.mode === 'pull' && pulls(j)) this.on.change?.(this.pulled(j, this.proxy.position))
    else {
      const near = (v, was) => v + Math.round((was - v) / (2 * Math.PI)) * 2 * Math.PI      // carry on round instead of jumping back
      const q = this.proxy.quaternion
      if (j === 'body') { const e = new THREE.Euler().setFromQuaternion(q, 'YXZ'); this.on.change?.({ spin: near(e.y, this.pose.spin || 0) }); return }
      if (j === 'hips') { const e = new THREE.Euler().setFromQuaternion(this.whole().invert().multiply(q), 'YXZ'); this.on.change?.({ hipPitch: near(e.x, this.pose.hipPitch), hipYaw: near(e.y, this.pose.hipYaw), hipRoll: near(e.z, this.pose.hipRoll) }); return }
      const was = this.own(j), rest = this.turned(j).multiply(Q().setFromEuler(was).invert()), e = new THREE.Euler().setFromQuaternion(rest.invert().multiply(q))
      // The same turn can be written two ways; take the one nearer to what it was.
      const a = [e.x, e.y, e.z].map((v, i) => near(v, [was.x, was.y, was.z][i])), b = [e.x + Math.PI, Math.PI - e.y, e.z + Math.PI].map((v, i) => near(v, [was.x, was.y, was.z][i]))
      const far = (w) => Math.abs(w[0] - was.x) + Math.abs(w[1] - was.y) + Math.abs(w[2] - was.z), t = far(a) <= far(b) ? a : b
      this.on.change?.({ [`${j}.x`]: t[0], [`${j}.y`]: t[1], [`${j}.z`]: t[2] })
    }
  }

  /** The numbers that bring a part to a point in the room. */
  pulled(j, to) {
    const b = this.body, p = { ...this.pose }
    if (j === 'body') return { goX: clamp(to.x, -3, 3), up: clamp(to.y - 0.02, -1, 3), goZ: clamp(to.z, -3, 3) }
    const target = this.model.worldToLocal(to.clone())
    if (j === 'hips') {
      const now = b.real(b.hips).p, d = target.sub(now).divideScalar(b.k)
      return { hipX: clamp(p.hipX + d.x, -0.8, 0.8), hipY: clamp(p.hipY + d.y, -0.85, 0.6), hipZ: clamp(p.hipZ + d.z, -0.8, 0.8) }
    }
    const s = j.at(-1), arm = j.startsWith('wrist'), l = b[s], names = ['x', 'y', 'z'].map((a) => `${arm ? 'h' : 'f'}${s}${a}`)
    const from = b.real(arm ? l.upperArm : l.thigh).p, reach = (arm ? l.a1 + l.a2 : l.l1 + l.l2) - 0.003
    if (target.distanceTo(from) > reach) target.sub(from).setLength(reach).add(from)
    // Joints turned by hand shift where the hand ends up, so close in on the point step by step.
    for (let i = 0; i < 7; i++) {
      b.apply(p)
      const off = target.clone().sub(b.real(arm ? l.hand : l.foot).p)
      if (off.length() < 0.001) break
      off.applyQuaternion((arm ? b.inherit(b.back[b.back.length - 1] || b.hips) : b.whole).clone().invert()).divideScalar(b.k)
      names.forEach((n, a) => { p[n] = clamp(p[n] + off.getComponent(a), a === 1 && !arm && !p.pitch ? 0 : -1.4, 2.4) })
    }
    return Object.fromEntries(names.map((n) => [n, p[n]]))
  }

  // -- the camera --------------------------------------------------------------------------------------

  look(view, part) {
    const box = { whole: [V(0, 0.98, 0), 4.3], top: [V(0, 1.3, 0), 2.0], face: [null, 0.95, 'head'], left: [null, 0.75, 'wristL'], right: [null, 0.75, 'wristR'], feet: [V(0, 0.2, 0), 1.6] }
    const [c, d, j] = box[part || 'whole'], at = c ? c.clone() : this.body && this.bone(j) ? this.at(j) : V(0, 1.4, 0)
    if (part === 'face') at.y += 0.05
    const dir = view ? V(...VIEWS[view]) : this.camera.position.clone().sub(this.orbit.target)
    this.camera.position.copy(at).addScaledVector(dir.normalize(), d * Math.max(1, 0.62 / this.camera.aspect))
    this.orbit.target.copy(at); this.orbit.update(); this.dirty()
  }

  dispose() {
    this.gone = true; cancelAnimationFrame(this.raf); this.ro.disconnect()
    for (const [n, f] of this.listeners) this.canvas.removeEventListener(n, f)
    this.gizmo.dispose(); this.orbit.dispose(); this.renderer.dispose()
  }
}
