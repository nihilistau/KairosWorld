import * as THREE from 'three'

// Ways out of a place. Where a model marks its own door part, that part moves; anywhere else a
// door is built here against the wall. An open doorway shows the next room through it: the next
// room is drawn to a picture from where you would be standing in it, and the picture is put in
// the doorway. So rooms never need to line up, and walking through is one step, not a cut.

const HALF = new THREE.Matrix4().makeRotationY(Math.PI)

const SIZE = { hinge: [0.86, 2.06], slide: [1.7, 2.2], lift: [2.6, 2.25], open: [1.5, 2.2], path: [2.4, 2.4], bi: [1.6, 2.1] }
const TIME = { hinge: 0.75, slide: 0.85, lift: 2.5, bi: 0.9, open: 0.35, path: 0.5 }

const PORTAL_V = 'varying vec4 vP; void main(){ vP = projectionMatrix * modelViewMatrix * vec4(position,1.); gl_Position = vP; }'
const PORTAL_F = `uniform sampler2D map; uniform float show; varying vec4 vP;
void main(){ vec2 uv = vP.xy/vP.w*.5+.5; vec4 c = texture2D(map, uv); gl_FragColor = vec4(c.rgb*show, 1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}`

export class Exit {
  /** at: {x, y, z, yaw} on the floor in the doorway, yaw facing into the room (+z local). */
  constructor(place, { to, kind = 'hinge', at, size, part = null, label, travel = 0, look = {}, raw = false }) {
    this.place = place; this.to = to; this.kind = kind; this.label = label; this.travel = travel
    const [w, h] = size || SIZE[kind] || SIZE.hinge
    this.w = w; this.h = h
    this.at = at
    this.open = 0; this.want = 0; this.hold = 0
    this.frame = new THREE.Matrix4().makeRotationY(at.yaw).setPosition(at.x, at.y || 0, at.z)
    this.inv = this.frame.clone().invert()
    this.group = new THREE.Group()
    this.group.name = `exit:${to}`
    this.group.applyMatrix4(this.frame)
    this.part = part
    this.leaves = []
    if (!part && kind !== 'open' && kind !== 'path') this.build(look)
    // The picture of the next room, just in front of the wall.
    this.portalMat = new THREE.ShaderMaterial({ vertexShader: PORTAL_V, fragmentShader: PORTAL_F, uniforms: { map: { value: null }, show: { value: 0 } }, toneMapped: raw !== true })
    this.portal = new THREE.Mesh(new THREE.PlaneGeometry(w, h), this.portalMat)
    this.portal.position.set(0, h / 2 + 0.005, part ? 0.0 : 0.012)
    this.portal.visible = false
    this.portal.userData.portal = true
    this.group.add(this.portal)
    // An unseen face to click on.
    this.hit = new THREE.Mesh(new THREE.BoxGeometry(w + 0.1, h, 0.25), new THREE.MeshBasicMaterial({ visible: false }))
    this.hit.position.set(0, h / 2, 0.02)
    this.hit.userData.exit = this
    this.group.add(this.hit)
    place.root.add(this.group)
    this.inside = this.local(0, 1.05); this.near = this.local(0, 0.5)
    this.centre = new THREE.Vector3(0, h * 0.62, 0.1).applyMatrix4(this.frame)
  }
  local(x, z) { const v = new THREE.Vector3(x, 0, z).applyMatrix4(this.frame); return [v.x, v.z] }

  build(look) {
    const { w, h, kind } = this
    const wood = new THREE.MeshStandardMaterial({ color: look.color ?? 0x2b2422, roughness: 0.62 })
    const trim = new THREE.MeshStandardMaterial({ color: look.trim ?? 0x191619, roughness: 0.6 })
    const steel = new THREE.MeshStandardMaterial({ color: 0x8b8a90, roughness: 0.35, metalness: 0.7 })
    const box = (sx, sy, sz, m, x, y, z, to = this.group) => { const b = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), m); b.position.set(x, y, z); to.add(b); return b }
    for (const s of [-1, 1]) box(0.075, h + 0.075, 0.09, trim, s * (w / 2 + 0.037), (h + 0.075) / 2, 0.03)
    box(w + 0.15, 0.075, 0.09, trim, 0, h + 0.037, 0.03)
    const leaf = (x, dir, width, glass) => {
      const pivot = new THREE.Group(); pivot.position.set(x, 0, 0.032)
      const mid = dir * width / 2
      if (glass) {
        const g = new THREE.MeshStandardMaterial({ color: 0x9fb0d0, transparent: true, opacity: 0.13, roughness: 0.03, metalness: 0.2, side: THREE.DoubleSide, depthWrite: false })
        for (const s of [-1, 1]) box(0.055, h, 0.035, trim, mid + s * (width / 2 - 0.027), h / 2, 0, pivot)
        for (const y of [0.045, h - 0.035]) box(width, 0.08, 0.035, trim, mid, y, 0, pivot)
        box(width - 0.1, h - 0.1, 0.008, g, mid, h / 2, 0, pivot)
        box(0.02, 0.34, 0.05, steel, mid + dir * (width / 2 - 0.05), 1.05, 0.025, pivot)
      } else {
        box(width - 0.008, h - 0.012, 0.04, wood, mid, h / 2 + 0.004, 0, pivot)
        // A lever handle on a plate, both sides.
        for (const s of [-1, 1]) {
          box(0.045, 0.19, 0.008, steel, mid + dir * (width / 2 - 0.07), 1.0, s * 0.024, pivot)
          box(0.12, 0.018, 0.018, steel, mid + dir * (width / 2 - 0.115), 1.03, s * 0.052, pivot)
        }
      }
      this.group.add(pivot)
      return pivot
    }
    if (kind === 'hinge') this.leaves.push({ o: leaf(-w / 2, 1, w, look.glass), hinge: -1.62 })
    else if (kind === 'bi') { this.leaves.push({ o: leaf(-w / 2, 1, w / 2, look.glass), hinge: -1.55 }, { o: leaf(w / 2, -1, w / 2, look.glass), hinge: 1.55 }) }
    else if (kind === 'slide') {
      const still = leaf(0, 1, w / 2, true); still.position.z = 0.022
      const moves = leaf(-w / 2, 1, w / 2 + 0.03, true); moves.position.z = 0.062
      this.leaves.push({ o: moves, slide: w / 2 - 0.02 })
      this.passX = -w / 4; this.passW = w / 2
    } else if (kind === 'lift') {
      const door = new THREE.Group(), n = 5
      for (let i = 0; i < n; i++) { const s = box(w, h / n - 0.012, 0.045, wood, 0, (i + 0.5) * h / n, 0.032, door); s.userData.i = i; s.userData.y = s.position.y }
      this.group.add(door)
      this.leaves.push({ o: door, lift: h })
    }
  }

  get passable() { return this.open > 0.6 }
  /** Ask the door to open; it closes by itself once nobody has asked for `hold` seconds. */
  push(hold = 1.4) { this.hold = Math.max(this.hold, hold); if (!this.want) { this.want = 1; return true } return false }

  update(dt) {
    this.hold -= dt
    let ev = null
    if (this.hold <= 0 && this.want) { this.want = 0; if (this.open > 0.3) ev = 'close' }
    const t = TIME[this.kind] || 0.8, was = this.open
    this.open = Math.max(0, Math.min(1, this.open + (this.want ? dt : -dt) / t))
    if (this.open !== was) this.show()
    return ev
  }
  show() {
    const u = this.open * this.open * (3 - 2 * this.open)
    for (const l of this.leaves) {
      if (l.hinge) l.o.rotation.y = l.hinge * u
      if (l.slide) l.o.position.x = -this.w / 2 + l.slide * u
      if (l.lift) l.o.children.forEach((s) => {
        // Panels roll up and back along the ceiling, like a real tilt track.
        const y = s.userData.y + l.lift * u * 0.96, over = y - (this.h - 0.12)
        s.position.y = Math.min(y, this.h - 0.12 + Math.min(over, 0.1) * 0.6)
        s.position.z = 0.032 + Math.max(0, over); s.rotation.x = Math.max(0, Math.min(1, over / 0.25)) * Math.PI / 2
      })
    }
    this.part?.set?.(u)
    this.portal.visible = this.open > 0.004
    this.portalMat.uniforms.show.value = this.kind === 'open' || this.kind === 'path' ? u : 1
  }
}

/** Takes a point or camera in `a`'s place to where it is in `b`'s, going through the doorway. */
export function through(a, b, out = new THREE.Matrix4()) { return out.copy(b.frame).multiply(HALF).multiply(a.inv) }

/** Make a camera draw only what is beyond a plane (point and normal in world space). */
export function clipNear(cam, point, normal) {
  const p = new THREE.Plane().setFromNormalAndCoplanarPoint(normal, point).applyMatrix4(cam.matrixWorldInverse)
  const c = new THREE.Vector4(p.normal.x, p.normal.y, p.normal.z, p.constant)
  const m = cam.projectionMatrix.elements, q = new THREE.Vector4()
  q.x = (Math.sign(c.x) + m[8]) / m[0]; q.y = (Math.sign(c.y) + m[9]) / m[5]; q.z = -1; q.w = (1 + m[10]) / m[14]
  c.multiplyScalar(2 / c.dot(q))
  m[2] = c.x; m[6] = c.y; m[10] = c.z + 1; m[14] = c.w
  cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert()
}
