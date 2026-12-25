import * as THREE from 'three'
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { rainGlass } from './render/sky.js'
import { made, metric } from './render/surfaces.js'
import { glow, makeThing } from './things.js'

// Furniture for places without a model: simple shapes, but everything that would work in life
// works here. The far wall (z = -D/2) and the side walls are furnished; doors are on the near wall.
// Each room in ROOMS gets a Kit and puts in furniture, things to use and spots for people.

const PI = Math.PI
const INK = 0x17161b, WOOD = 0x46352d, DARKWOOD = 0x261e1d, STONE = 0x6b666c, WHITE = 0xa8a3a8, STEEL = 0x8d9098, CLOTH = 0x35323c, WARM = 0xffdcba, LEAF = 0x2c4a26, SEAT = 0x3a2a25
// What each colour is made of, unless it says otherwise.
const OF = { [WOOD]: 'wood', [DARKWOOD]: 'wood', [STONE]: 'stone', [STEEL]: 'steel', [CLOTH]: 'fabric', [LEAF]: 'leaf', [SEAT]: 'leather' }
// The same colour, roughness and stuff is the same material, so pieces can be drawn together.
let shelf = new Map()
const M = (color, roughness = 0.85, metalness = 0, of, name = '') => {
  const c = color?.isColor ? color.getHex() : color, what = of || OF[c] || (metalness > 0.25 ? 'steel' : roughness >= 0.95 ? 'fabric' : 'smooth'), key = [c, roughness, metalness, what, name].join()
  if (!shelf.has(key)) shelf.set(key, Object.assign(made(c, roughness, metalness, what), { name }))
  return shelf.get(key)
}

export class Kit {
  constructor(root, W, D, sky = null) { this.root = root; this.sky = sky; this.H = 2.6; this.lamps = []; this.ticks = []; shelf = new Map(); this.W = W; this.D = D; this.back = -D / 2; this.things = []; this.spots = []; this.blocks = []; this.panes = [] }
  add(mesh, x, y, z, yaw = 0) { mesh.position.set(x, y, z); mesh.rotation.y = yaw; mesh.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true }); this.root.add(mesh); return mesh }
  /** A box standing on y. */
  box(w, h, d, m, x, y, z, { yaw = 0, r = 0.02 } = {}) {
    const g = r ? new RoundedBoxGeometry(w, h, d, 2, Math.min(r, w / 2.01, h / 2.01, d / 2.01)) : new THREE.BoxGeometry(w, h, d)
    return this.add(new THREE.Mesh(metric(g, { seed: rnd() * 9 }), m), x, y + h / 2, z, yaw)
  }
  tube(r, h, m, x, y, z, r2 = r) { return this.add(new THREE.Mesh(metric(new THREE.CylinderGeometry(r2, r, h, 28), { seed: rnd() * 9 }), m), x, y + h / 2, z) }
  ball(r, m, x, y, z, sy = 1) { const b = this.add(new THREE.Mesh(metric(new THREE.SphereGeometry(r, 22, 16).scale(1, sy, 1)), m), x, y, z); return b }
  legs(w, d, h, m, x, z) { for (const a of [-1, 1]) for (const b of [-1, 1]) this.box(0.05, h, 0.05, m, x + a * (w / 2 - 0.06), 0, z + b * (d / 2 - 0.06), { r: 0 }) }
  thing(spec) { const t = makeThing(this.root, spec, this.things.length); this.things.push(t); return t }
  spot(kind, x, z, yaw, does = [], more = {}) { this.spots.push({ kind, x, z, yaw, does, ...more }) }

  light(l, x, y, z, shadow = false) { l.position.set(x, y, z); this.root.add(l); this.lamps.push(l); l.castShadow = shadow; if (shadow) { l.shadow.mapSize.set(512, 512); l.shadow.camera.near = 0.05; l.shadow.bias = -0.004; l.shadow.normalBias = 0.03; l.shadow.radius = 3.5 } return l }
  /** A light with a switch: a table lamp, a pendant, a street lamp. The shade is open below, so the
   *  light falls in a pool and only a little gets through the top. */
  lamp(x, y, z, { id = `lamp-${this.things.length}`, power = 2.2, reach = 6, on = true, shade = 0.12, color = WARM, stand = 0, hang = 0, at, name, off, use = 'lamp', cover = 0x16151a, aim = [0, 0], arm = 0 } = {}) {
    const lit = new THREE.MeshStandardMaterial({ color: 0x2a2018, roughness: 0.9, emissive: color, emissiveIntensity: 0 }), metal = M(cover, 0.38, 0.55, 'smooth'), g = new THREE.Group(); g.position.set(x, y, z); this.root.add(g)
    const inner = new THREE.MeshStandardMaterial({ color: 0xd8c8ae, roughness: 0.7, side: THREE.BackSide, emissive: color, emissiveIntensity: 0 }), pts = [[0.24, 0.62], [0.34, 0.5], [0.42, 0.3], [0.72, -0.1], [1, -0.55]].map(([a, b]) => new THREE.Vector2(a * shade, b * shade))
    const cone = new THREE.Mesh(metric(new THREE.LatheGeometry(pts.slice().reverse(), 40)), metal), lining = new THREE.Mesh(new THREE.LatheGeometry(pts.slice().reverse(), 40), inner), cap = new THREE.Mesh(metric(new THREE.CylinderGeometry(shade * 0.2, shade * 0.24, shade * 0.3, 20).translate(0, shade * 0.72, 0)), metal), bulb = new THREE.Mesh(new THREE.SphereGeometry(Math.min(0.045, shade * 0.34), 20, 14), lit)
    cone.material.side = THREE.DoubleSide; bulb.position.y = -shade * 0.12; cone.castShadow = cap.castShadow = true; g.add(cone, lining, cap, bulb); g.rotation.set(aim[0] * 0.5, 0, -aim[1] * 0.5)
    if (stand) { this.tube(0.011, stand + shade * 0.5, metal, x - arm, y - stand, z); this.tube(Math.min(0.13, 0.06 + stand * 0.05), 0.018, metal, x - arm, y - stand, z); if (arm) { const a = this.tube(0.009, Math.abs(arm), metal, x - arm / 2, y + shade * 0.5 - Math.abs(arm) / 2, z); a.rotation.z = PI / 2 } }
    if (hang) this.tube(0.005, hang, M(INK, 0.6, 0, 'smooth'), x, y + shade * 0.7, z)
    const l = this.light(new THREE.SpotLight(color, 0, reach * 1.25, 1.22, 0.55, 1.75), x, y - shade * 0.1, z, true); l.target.position.set(x + aim[1] * 1.2, y - 2, z + aim[0] * 1.2); this.root.add(l.target)
    // What glows through and off the shade: a little light all round.
    const fill = this.light(new THREE.PointLight(color, 0, reach, 1.9), x, y - shade * 0.75, z)
    const halo = glow(color, shade * 3); halo.position.set(x, y - shade * 0.35, z); this.root.add(halo)
    let k = on ? 1 : 0
    const show = () => { l.intensity = power * 10 * k; fill.intensity = power * 1.1 * k; lit.emissiveIntensity = 30 * k; inner.emissiveIntensity = 2.4 * k; halo.material.opacity = 0.1 * k }
    show()
    return this.thing({ id, use, at: at || [x, y, z], on, name, off, tick: (t, dt) => { k += ((t.on ? 1 : 0) - k) * (1 - Math.exp(-dt * 12)); show() } })
  }
  /** A line of light, as under a shelf. It is always on and quiet. */
  strip(w, x, y, z, { yaw = 0, color = WARM, power = 1, down = 0.35 } = {}) {
    const m = new THREE.MeshStandardMaterial({ color: 0x111111, emissive: color, emissiveIntensity: 7 }), b = this.box(w, 0.012, 0.012, m, x, y, z, { yaw, r: 0 }); b.castShadow = false
    const n = Math.max(1, Math.round(w / 1.1)); for (let i = 0; i < n; i++) { const o = ((i + 0.5) / n - 0.5) * w; this.light(new THREE.PointLight(color, power * 1.4 / n, 2.8, 1.8), x + Math.cos(yaw) * o, y - down * 0.4, z - Math.sin(yaw) * o + 0.2) }
  }
  /** Small lights set in the ceiling. */
  downlights(list, { power = 1.6, color = 0xffdcb8 } = {}) {
    const m = new THREE.MeshStandardMaterial({ color: 0x111111, emissive: color, emissiveIntensity: 14 })
    for (const [x, z] of list) { const d = this.tube(0.035, 0.008, m, x, this.H - 0.012, z); d.castShadow = false; const l = this.light(new THREE.SpotLight(color, power * 5, 5, 0.75, 0.9, 1.7), x, this.H - 0.03, z); l.target.position.set(x, 0, z); this.root.add(l.target) }
  }
  /** A big window onto the rainy city. (x, z) is on the wall, yaw faces into the room. */
  window(x, z, yaw, w = 2.2, h = 2.1, { sill = 0.12, bars = 2, curtain = true, cross = 0 } = {}) {
    if (!this.sky) return
    const s = Math.sin(yaw), c = Math.cos(yaw), put = (o, a, y, d) => { o.position.set(x + c * a + s * d, y, z - s * a + c * d); o.rotation.y = yaw; this.root.add(o); return o }, metal = M(0x121116, 0.45, 0.4, 'smooth')
    const g = rainGlass(this.sky, w, h); put(g.mesh, 0, sill + h / 2, 0.014); this.ticks.push(g.tick)
    this.panes.push({ c: g.mesh.position.clone(), u: new THREE.Vector3(c, 0, -s).multiplyScalar(w / 2), v: new THREE.Vector3(0, h / 2, 0), n: new THREE.Vector3(s, 0, c), area: w * h })
    const bar = (bw, bh, a, y, bd = 0.07) => this.add(new THREE.Mesh(metric(new RoundedBoxGeometry(bw, bh, bd, 1, 0.006)), metal), x + c * a + s * bd / 2, y, z - s * a + c * bd / 2, yaw)
    for (const e of [-1, 1]) { bar(0.06, h + 0.12, e * (w / 2 + 0.02), sill + h / 2); bar(w + 0.1, 0.06, 0, sill + h / 2 + e * (h / 2 + 0.02)) }
    for (let i = 1; i < bars; i++) bar(0.05, h, (i / bars - 0.5) * w, sill + h / 2, 0.055); if (cross) bar(w, 0.04, 0, sill + h * cross, 0.05)
    if (sill > 0.5) this.add(new THREE.Mesh(metric(new RoundedBoxGeometry(w + 0.2, 0.035, 0.16, 1, 0.008)), M(DARKWOOD, 0.6)), x + s * 0.08, sill - 0.05, z + c * 0.08, yaw)
    const l = this.light(new THREE.PointLight(0x9a94c4, 1.5 * Math.min(2, w * h / 3), 7, 1.6), x + s * 0.55, sill + h * 0.55, z + c * 0.55); l.userData.window = true
    if (curtain) for (const e of [-1, 1]) this.curtain(x + c * e * (w / 2 + 0.24) + s * 0.13, z - s * e * (w / 2 + 0.24) + c * 0.13, yaw, 0.5, Math.min(this.H - 0.06, sill + h + 0.22), sill > 0.5 ? sill - 0.25 : 0.02)
  }
  curtain(x, z, yaw, w, top, low = 0.02) {
    const g = new THREE.PlaneGeometry(w, top - low, 64, 6), p = g.attributes.position, o = rnd() * 9
    for (let i = 0; i < p.count; i++) { const u = p.getX(i) / w, v = p.getY(i) / (top - low) + 0.5; p.setZ(i, Math.sin(u * 40 + o + Math.sin(v * 2 + o) * 0.5) * 0.035 * (1.1 - v * 0.35) + Math.sin(u * 17 + o) * 0.018) }
    g.computeVertexNormals(); const m = M(0x3b3743, 0.95, 0, 'fabric', 'curtain').clone(); m.userData = { of: 'fabric', scale: 1.4 }; m.side = THREE.DoubleSide
    const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w * 1.6, uv.getY(i) * (top - low))
    this.add(new THREE.Mesh(g, m), x, (top + low) / 2, z, yaw)
  }
  /** A framed picture: ink and mist. */
  art(x, y, z, yaw = 0, w = 0.7, h = 0.9) {
    const c = document.createElement('canvas'), n = 160; c.width = n; c.height = Math.round(n * h / w); const q = c.getContext('2d'), H = c.height
    q.fillStyle = '#86828a'; q.fillRect(0, 0, n, H)
    for (let i = 0; i < 90; i++) { const a = rnd() * n, b = H * (0.25 + rnd() * 0.7), r = 8 + rnd() * 34, k = Math.round(20 + rnd() * rnd() * 150), d = q.createRadialGradient(a, b, 0, a, b, r); d.addColorStop(0, `rgba(${k},${k - 2},${k + 5},.3)`); d.addColorStop(1, `rgba(${k},${k},${k + 5},0)`); q.fillStyle = d; q.fillRect(a - r, b - r, r * 2, r * 2) }
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; const g = new THREE.Group(), pic = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.72, h * 0.76), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.35 })), mat = new THREE.Mesh(new THREE.PlaneGeometry(w - 0.05, h - 0.05), M(0x8f8b90, 0.9)), f = M(0x141317, 0.4, 0, 'wood')
    pic.position.z = 0.014; mat.position.z = 0.011; g.add(pic, mat); for (const e of [-1, 1]) { const a = new THREE.Mesh(metric(new RoundedBoxGeometry(0.035, h, 0.03, 1, 0.004)), f), b = new THREE.Mesh(metric(new RoundedBoxGeometry(w, 0.035, 0.03, 1, 0.004)), f); a.position.set(e * (w / 2 - 0.017), 0, 0.015); b.position.set(0, e * (h / 2 - 0.017), 0.015); g.add(a, b) }
    this.add(g, x, y, z, yaw)
  }
  /** A cushion: full in the middle, pinched at the corners, with creases running in from them. */
  cushion(w, h, d, m, x, y, z, { yaw = 0, tilt = 0, lean = 0 } = {}) {
    const g = new THREE.BoxGeometry(2, 2, 2, 26, 3, 26), p = g.attributes.position, o = rnd() * 20
    for (let i = 0; i < p.count; i++) { const a = p.getX(i), b = p.getY(i), e = p.getZ(i), full = Math.pow(Math.max(0, (1 - a ** 4) * (1 - e ** 4)), 0.42), pinch = 1 - 0.07 * (1 - Math.min(a * a, e * e)), cr = Math.sin(a * e * 13 + o) * 0.05 * (1 - full) + Math.sin(a * 5 + e * 7 + o) * 0.025; p.setXYZ(i, a * w / 2 * (e * e > a * a ? 1 : pinch), b * h / 2 * (full * (1 + cr) + 0.05), e * d / 2 * (a * a > e * e ? 1 : pinch)) }
    g.computeVertexNormals(); const b = this.add(new THREE.Mesh(metric(g, { seed: o }), m), x, y, z, yaw); b.rotation.set(tilt, yaw, lean, 'YXZ'); return b
  }
  /** Cloth lying over something `w` by `d` and hanging down `drop` at the sides and front. */
  drape(w, d, drop, m, x, y, z, { yaw = 0, folds = 1, back = false } = {}) {
    const W = w + drop * 2, D = d + drop * (back ? 2 : 1), g = new THREE.PlaneGeometry(W, D, 90, 90).rotateX(-PI / 2), p = g.attributes.position, uv = g.attributes.uv, o = rnd() * 30
    for (let i = 0; i < p.count; i++) {
      const a = p.getX(i), b = p.getZ(i) + (back ? 0 : drop / 2), ox = Math.max(0, Math.abs(a) - w / 2), oz = Math.max(0, b - d / 2) + (back ? Math.max(0, -b - d / 2) : 0), out = Math.min(1, Math.max(ox, oz) / drop)
      const f = Math.sin(a * 5.1 + Math.sin(b * 2.3 + o) * 2.1 + o) * Math.sin(b * 3.7 + Math.sin(a * 2.9 + o) * 1.7) * 0.02 + Math.pow(Math.abs(Math.sin(a * 2.2 + b * 3.4 + o + Math.sin(b * 4.1) * 0.9)), 8) * 0.032 + Math.pow(Math.abs(Math.sin(a * 4.3 - b * 1.9 + o * 1.7)), 10) * 0.02, hang = Math.sin((ox > oz ? b : a) * 15 + o + Math.sin((ox > oz ? b : a) * 5) * 1.4) * 0.035 * out
      const nx = Math.sign(a) * Math.min(Math.abs(a), w / 2 + 0.03 + ox * 0.1 + (ox >= oz ? hang : 0)), nz = (b < 0 ? -1 : 1) * Math.min(Math.abs(b), d / 2 + 0.03 + oz * 0.1 + (oz > ox ? hang : 0))
      p.setXYZ(i, nx, f * folds * (1 - out) - Math.max(0, Math.hypot(ox, oz) - 0.02) * 0.96, nz); uv.setXY(i, a, b)
    }
    g.computeVertexNormals(); const q = m.clone(); q.userData = { ...m.userData }; delete q.userData.kw; q.side = THREE.DoubleSide; return this.add(new THREE.Mesh(g, q), x, y, z, yaw)
  }
  /** Real leaves, many of them: `n` in and around an ellipsoid. */
  leaves(n, x, y, z, rx, ry, rz, { size = 0.09, color = LEAF, shell = 0.55, box = false, long = 1.9 } = {}) {
    const g = new THREE.PlaneGeometry(size, size * long, 2, 3), p = g.attributes.position
    for (let i = 0; i < p.count; i++) { const v = p.getY(i) / (size * long) + 0.5, u = p.getX(i) / size; p.setX(i, u * size * Math.sin(Math.min(1, v * 1.08 + 0.04) * PI) ** 0.7); p.setY(i, v * size * long); p.setZ(i, -v * v * size * 0.6 + Math.abs(u) * size * 0.35) }
    g.computeVertexNormals(); const m = made(0xffffff, 0.42, 0, 'smooth'); m.side = THREE.DoubleSide
    const im = new THREE.InstancedMesh(g, m, n), M4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), c = new THREE.Color(), base = new THREE.Color(color), hsl = base.getHSL({})
    for (let i = 0; i < n; i++) { let a, b, f; if (box) { a = rnd() * 2 - 1; b = rnd() * 2 - 1; f = rnd() * 2 - 1; const k = rnd(); if (k < 0.34) b = 1; else if (k < 0.8) f = Math.sign(f); else a = Math.sign(a) } else { const t = rnd() * PI * 2, h = rnd() * 2 - 1, r = shell + (1 - shell) * Math.cbrt(rnd()), k = Math.sqrt(1 - h * h); a = Math.cos(t) * k * r; b = h * r; f = Math.sin(t) * k * r }
      e.set(rnd() * 1.6 - 0.2 + (b < 0 ? 1.2 : 0.3), Math.atan2(a, f) + (rnd() - 0.5) * 1.6, (rnd() - 0.5) * 1.2, 'YXZ'); const s = 0.6 + rnd() * 0.75; im.setMatrixAt(i, M4.compose(new THREE.Vector3(a * rx, b * ry, f * rz), q.setFromEuler(e), new THREE.Vector3(s, s, s))); im.setColorAt(i, c.setHSL(hsl.h + (rnd() - 0.5) * 0.05, hsl.s * (0.75 + rnd() * 0.4), hsl.l * (0.45 + rnd() * 1.1))) }
    im.computeBoundingSphere(); im.userData.soft = true; return this.add(im, x, y, z)
  }
  /** Draw what never moves in as few pieces as possible: one for each material. */
  merge() {
    const by = new Map(), gone = []
    this.root.updateMatrixWorld(true)
    const walk = (o, still) => {
      still &&= !o.userData.ghost && !o.userData.moves
      if (o.isMesh && still && o.visible && !o.isInstancedMesh && !o.isSkinnedMesh && o.material.isMeshStandardMaterial && !o.material.transparent && !o.children.length) { const k = `${o.material.uuid}|${o.castShadow}`; (by.get(k) || by.set(k, []).get(k)).push(o) }
      o.children.forEach((c) => walk(c, still))
    }
    walk(this.root, true)
    for (const list of by.values()) {
      if (list.length < 2) continue
      const geos = list.map((o) => { let g = o.geometry.clone(); if (g.index) g = g.toNonIndexed(); for (const k of Object.keys(g.attributes)) if (!/^(position|normal|uv)$/.test(k)) g.deleteAttribute(k); g.clearGroups(); if (o.matrixWorld.determinant() < 0) return null; return g.applyMatrix4(o.matrixWorld) })
      if (geos.includes(null)) continue
      const m = new THREE.Mesh(mergeGeometries(geos), list[0].material); m.castShadow = list[0].castShadow; m.receiveShadow = list[0].receiveShadow; this.root.add(m); gone.push(...list); geos.forEach((g) => g.dispose())
    }
    for (const o of gone) { o.removeFromParent(); o.geometry.dispose() }
  }
  /** Doors that swing: fridge, wardrobe, cupboard. `hinge` is -1 for left, 1 for right. */
  door(w, h, m, x, y, z, hinge, angle = 1.75) {
    const g = new THREE.Group(); g.position.set(x + hinge * w / 2, y, z); this.root.add(g)
    const d = new THREE.Mesh(metric(new RoundedBoxGeometry(w - 0.01, h, 0.03, 2, 0.01)), m); d.position.set(-hinge * w / 2, h / 2, 0); d.castShadow = d.receiveShadow = true
    const p = new THREE.Mesh(new THREE.BoxGeometry(0.015, Math.min(0.35, h * 0.4), 0.025), M(STEEL, 0.35, 0.7)); p.position.set(-hinge * (w - 0.07), h * 0.52, 0.03)
    g.userData.moves = true; g.add(d, p); g.traverse((o) => { o.userData.ghost = true; o.layers.enable(1) })
    return { set: (u) => { g.rotation.y = hinge * u * angle } }
  }
  counter(x0, x1, z = this.back + 0.31, { d = 0.62, h = 0.9, front = 0x2b2930, top = STONE } = {}) {
    const w = x1 - x0, x = (x0 + x1) / 2, n = Math.max(1, Math.round(w / 0.55))
    this.box(w, h - 0.14, d - 0.05, M(front, 0.62, 0, 'wood', 'cupboard'), x, 0.1, z); this.box(w - 0.04, 0.1, d - 0.12, M(INK), x, 0, z, { r: 0 }); this.box(w + 0.02, 0.04, d, M(top, 0.3, 0, undefined, 'bench'), x, h - 0.04, z)
    for (let i = 0; i < n; i++) this.box(0.14, 0.012, 0.02, M(STEEL, 0.35, 0.7), x0 + (i + 0.5) * w / n, h - 0.24, z + d / 2 - 0.01, { r: 0 })
  }
  tap(x, y, z, { id = `tap-${this.things.length}`, use = 'tap', basin = true, h = 0.26, len = 0.24, reach = 0.17, ...more } = {}) {
    const m = M(0xaeb1b8, 0.2, 0.9)
    if (basin) this.box(0.46, 0.012, 0.36, M(0x4c4e55, 0.25, 0.7), x, y - 0.002, z + 0.13)
    this.tube(0.013, h, m, x, y, z); const a = this.tube(0.011, reach, m, x, y + h - reach / 2, z + reach / 2); a.rotation.x = PI / 2
    this.tube(0.013, 0.03, m, x, y + h - 0.03, z + reach); this.box(0.05, 0.012, 0.014, m, x + 0.03, y + h * 0.55, z)
    return this.thing({ id, use, at: [x, y + h * 0.7, z + 0.06], from: [x, y + h - 0.03, z + reach], len, ...more })
  }
  table(w, d, h, x, z, m = M(WOOD, 0.6, 0, 'wood', 'table')) { this.box(w, 0.04, d, m, x, h - 0.04, z); this.legs(w, d, h - 0.04, m, x, z) }
  chair(x, z, yaw, does, m = M(DARKWOOD, 0.85, 0, 'wood', 'chair')) {
    const s = Math.sin(yaw), c = Math.cos(yaw)
    this.box(0.42, 0.05, 0.42, m, x, 0.42, z, { yaw }); this.box(0.42, 0.45, 0.04, m, x - s * 0.2, 0.47, z - c * 0.2, { yaw })
    for (const a of [-0.17, 0.17]) for (const b of [-0.17, 0.17]) this.box(0.035, 0.42, 0.035, m, x + a * c + b * s, 0, z - a * s + b * c, { yaw, r: 0 })
    this.spot('sit', x, z, yaw, does, { h: 0.47 })
  }
  stool(x, z, yaw, does) { this.tube(0.185, 0.07, M(SEAT, 0.5, 0, 'leather', 'stool'), x, 0.6, z, 0.175); this.tube(0.02, 0.62, M(INK, 0.4, 0.6), x, 0, z); this.tube(0.16, 0.02, M(INK, 0.4, 0.6), x, 0, z); this.spot('stool', x, z, yaw, does, { h: 0.67 }) }
  sofa(x, z, yaw, w = 2.1, m = M(CLOTH, 0.95, 0, 'fabric', 'sofa'), does = ['tv', 'read', 'phone', 'drink'], { cushions = [0x57525c, 0x2b2931, 0x6a6065], rug = 0x5d5553 } = {}) {
    const g = new THREE.Group(), put = (a, b, c, px, py, pz, r = 0.05) => { const q = new THREE.Mesh(metric(new RoundedBoxGeometry(a, b, c, 4, r), { grain: false }), m); q.position.set(px, py, pz); g.add(q) }
    put(w, 0.26, 0.85, 0, 0.2, 0); put(w - 0.1, 0.5, 0.18, 0, 0.56, -0.34, 0.07); for (const s of [-1, 1]) put(0.17, 0.46, 0.85, s * (w / 2 - 0.085), 0.36, 0, 0.06)
    const n = w > 1.6 ? 2 : 1, cw = (w - 0.36) / n, c = Math.cos(yaw), s = Math.sin(yaw), at = (a, y, b) => [x + c * a + s * b, y, z - s * a + c * b]
    for (let i = 0; i < n; i++) { put(cw - 0.008, 0.16, 0.62, (i - (n - 1) / 2) * cw, 0.39, 0.09, 0.06); put(cw - 0.012, 0.42, 0.18, (i - (n - 1) / 2) * cw, 0.64, -0.2, 0.075) }
    this.add(g, x, 0, z, yaw); for (const a of [-1, 1]) for (const b of [-1, 1]) this.tube(0.018, 0.08, M(INK, 0.4, 0.5), ...at(a * (w / 2 - 0.12), 0, b * 0.34))
    cushions.forEach((k, i) => this.cushion(0.44, 0.17, 0.42, M(k, 0.95, 0, 'fabric', 'cushion'), ...at([-w / 2 + 0.36, w / 2 - 0.36, -w / 2 + 0.72][i], 0.66, [-0.02, -0.02, 0.05][i]), { yaw: yaw + [0.35, -0.35, -0.12][i], tilt: PI / 2 - 0.42 }))
    if (rug != null) this.drape(0.42, 0.62, 0.3, M(rug, 1, 0, 'fabric', 'throw'), ...at(w / 2 - 0.42, 0.485, 0.12), { yaw, folds: 0.7 })
    for (let i = 0; i < n; i++) { const o = (i - (n - 1) / 2) * cw; this.spot('sit', x + c * o + s * 0.14, z - s * o + c * 0.14, yaw, does, { h: 0.47 }) }
  }
  shelf(x, z, w = 1.2, h = 2, { yaw = 0, use = true } = {}) {
    const g = new THREE.Group(), m = M(DARKWOOD, 0.85, 0, 'wood', 'shelf'), put = (a, b, c, px, py, pz) => { const q = new THREE.Mesh(metric(new THREE.BoxGeometry(a, b, c)), m); q.position.set(px, py, pz); g.add(q) }
    put(w, h, 0.02, 0, h / 2, -0.14); for (const s of [-1, 1]) put(0.03, h, 0.3, s * w / 2, h / 2, 0)
    const rows = Math.round(h / 0.36), books = []
    for (let r = 0; r <= rows; r++) { const y = Math.min(h - 0.015, r * h / rows + 0.015); put(w, 0.03, 0.3, 0, y, 0); if (r < rows) for (let bx = -w / 2 + 0.04; bx < w / 2 - 0.06;) { const t = 0.022 + rnd() * 0.03, bh = 0.18 + rnd() * 0.1; if (rnd() < 0.88) books.push([bx + t / 2, y + 0.015 + bh / 2, t, bh]); bx += t + 0.002 } }
    const im = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 0.17), M(0xffffff, 0.9), books.length), q = new THREE.Matrix4(), c = new THREE.Color()
    books.forEach(([bx, by, t, bh], i) => { im.setMatrixAt(i, q.makeScale(t, bh, 1).setPosition(bx, by, -0.02)); im.setColorAt(i, c.setHSL(rnd() < 0.7 ? 0.02 + rnd() * 0.09 : rnd(), 0.1 + rnd() * 0.22, 0.05 + rnd() * rnd() * 0.22)) })
    g.add(im); this.add(g, x, 0, z, yaw)
    if (use) this.thing({ use: 'book', at: [x + Math.sin(yaw) * 0.15, 1.35, z + Math.cos(yaw) * 0.15], hit: 0.45 })
  }
  plant(x, z, s = 1, y = 0) {
    this.tube(0.12 * s, 0.27 * s, M(0x2f2c33, 0.6, 0, 'concrete'), x, y, z, 0.17 * s); this.tube(0.15 * s, 0.01, M(0x1c1512, 1, 0, 'soil'), x, y + 0.262 * s, z)
    // Long arching blades from the middle of the pot.
    const n = 46, g = new THREE.PlaneGeometry(0.05, 1, 2, 9).translate(0, 0.5, 0), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const v = p.getY(i), u = p.getX(i) / 0.05; p.setXYZ(i, u * 0.05 * Math.sin(Math.min(1, v * 0.9 + 0.12) * PI) ** 0.6, v - v * v * v * 0.42, v * v * 0.55 + Math.abs(u) * 0.014) } g.computeVertexNormals()
    const m = made(0xffffff, 0.4, 0, 'smooth'); m.side = THREE.DoubleSide; const im = new THREE.InstancedMesh(g, m, n), q = new THREE.Matrix4(), t = new THREE.Quaternion(), c = new THREE.Color()
    for (let i = 0; i < n; i++) { const u = i / n, k = (0.42 + rnd() * 0.3) * (1.15 - u * 0.3) * s; t.setFromEuler(new THREE.Euler(0.08 + u * 0.62 + rnd() * 0.12, i * 2.4 + rnd() * 0.5, 0, 'YXZ')); im.setMatrixAt(i, q.compose(new THREE.Vector3(Math.sin(i * 2.4) * 0.03 * s, 0, Math.cos(i * 2.4) * 0.03 * s), t, new THREE.Vector3(s * (0.8 + rnd() * 0.5), k, k))); im.setColorAt(i, c.setHSL(0.29 + rnd() * 0.05, 0.3 + rnd() * 0.14, 0.07 + rnd() * 0.12)) }
    im.computeBoundingSphere(); im.userData.soft = true; this.add(im, x, y + 0.25 * s, z)
  }
  tree(x, z, s = 1) {
    const b = M(0x3a2b22, 0.95, 0, 'bark'); this.tube(0.1 * s, 1.5 * s, b, x, 0, z, 0.065 * s)
    for (const [a, e, l] of [[0.55, 0, 0.9], [-0.5, 1.2, 0.85], [0.42, 2.5, 0.9], [-0.35, 4, 0.8]]) { const q = new THREE.Mesh(metric(new THREE.CylinderGeometry(0.02 * s, 0.05 * s, l * s, 10).translate(0, l * s / 2, 0)), b); this.add(q, x, 1.38 * s, z); q.rotation.set(a * Math.cos(e), e, a * Math.sin(e) + a * 0.6) }
    for (const [a, h, c, r] of [[0, 2.15, 0, 0.85], [0.55, 1.85, 0.2, 0.6], [-0.5, 1.9, -0.25, 0.62], [0.05, 2.7, -0.1, 0.55]]) { this.leaves(Math.round(520 * r), x + a * s, h * s, z + c * s, r * s, r * 0.8 * s, r * s, { size: 0.085 * s }); this.ball(r * 0.62 * s, M(0x0f170d, 1, 0, 'leaf'), x + a * s, h * s, z + c * s, 0.75) }
  }
  /** A light in a flower bed, throwing warm light up a plant or a fence. */
  uplight(x, z, { power = 3, lean = -0.5 } = {}) { const m = new THREE.MeshStandardMaterial({ color: 0x111111, emissive: WARM, emissiveIntensity: 16 }); this.tube(0.035, 0.07, M(INK, 0.5, 0.4), x, 0, z); const d = this.tube(0.026, 0.006, m, x, 0.07, z); d.castShadow = false; const l = this.light(new THREE.SpotLight(0xffa760, power, 5, 0.85, 1, 1.5), x, 0.09, z); l.target.position.set(x, 2, z + lean); this.root.add(l.target) }
  rug(w, d, x, z, color = 0x4d3a45) { this.box(w, 0.012, d, M(color, 1, 0, 'carpet', 'rug'), x, 0, z, { r: 0.005 }) }
  mug(x, y, z) { this.tube(0.036, 0.085, M(0x9a918b, 0.5), x, y, z, 0.04) }
  music(x, y, z) {
    this.box(0.24, 0.16, 0.13, M(INK, 0.6), x, y, z); const c = this.tube(0.05, 0.012, M(0x55525f, 0.5), x, y + 0.074, z + 0.066); c.rotation.x = PI / 2
    return this.thing({ id: 'music', use: 'music', at: [x, y + 0.1, z] })
  }
  coffee(x, y, z) {
    const s = M(STEEL, 0.3, 0.7)
    this.box(0.28, 0.34, 0.16, s, x, y, z - 0.1); this.box(0.28, 0.1, 0.32, s, x, y + 0.26, z); this.box(0.28, 0.03, 0.32, M(INK), x, y, z); this.tube(0.022, 0.05, M(INK, 0.4, 0.6), x, y + 0.21, z + 0.07); this.mug(x, y + 0.03, z + 0.07)
    return this.thing({ id: 'coffee', use: 'coffee', at: [x, y + 0.2, z + 0.12], from: [x, y + 0.21, z + 0.07], len: 0.1 })
  }
  tv(x, z, yaw, w = 1.3) {
    const g = new THREE.Group(), h = w * 0.56
    const screen = new THREE.ShaderMaterial({ uniforms: { t: { value: 0 }, k: { value: 0 } }, vertexShader: 'varying vec2 u; varying vec3 N; void main(){ u=uv; N=normalize(normalMatrix*normal); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `layout(location = 1) out highp vec4 kwG; uniform float t,k; varying vec2 u; varying vec3 N; float h(float n){ return fract(sin(n*91.7)*4375.5); }
        void main(){ float s=floor(t/3.7), g=.25+.4*h(s+2.); vec3 a=vec3(h(s),h(s+.3),h(s+.7))*.55+.12, b=a.zxy*.5; vec3 c=mix(b,a,smoothstep(g-.02,g+.02,u.y));
        float x=.3+.4*h(s+5.)+sin(t*.7)*.05; c=mix(c,vec3(.05,.045,.07),smoothstep(.085,.075,length((u-vec2(x,g+.17))*vec2(1.7,1.)))+smoothstep(.13,.12,abs(u.x-x))*step(u.y,g+.1)); gl_FragColor=vec4(mix(vec3(.0015),c*1.6,k),1.); vec3 n=N/(abs(N.x)+abs(N.y)+abs(N.z)); kwG=vec4((n.z>=0.?n.xy:(1.-abs(n.yx))*sign(n.xy))*.5+.5,.12,1.05); }` })
    const frame = new THREE.Mesh(new RoundedBoxGeometry(w, h, 0.04, 2, 0.01), M(0x101014, 0.4)), s = new THREE.Mesh(new THREE.PlaneGeometry(w - 0.04, h - 0.04), screen)
    frame.position.y = s.position.y = 0.58 + h / 2; s.position.z = 0.023
    const low = new THREE.Mesh(new RoundedBoxGeometry(w + 0.3, 0.42, 0.4, 2, 0.015), M(DARKWOOD)); low.position.y = 0.22; const neck = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.18, 0.05), M(INK)); neck.position.y = 0.5
    g.add(low, neck, frame, s); this.add(g, x, 0, z, yaw); s.castShadow = false
    const l = new THREE.PointLight(0x9db4ff, 0, 5, 1.6); l.position.set(x + Math.sin(yaw) * 0.5, 0.95, z + Math.cos(yaw) * 0.5); this.root.add(l); this.lamps.push(l)
    let k = 0
    this.thing({ id: 'tv', use: 'tv', at: [x + Math.sin(yaw) * 0.05, 0.95, z + Math.cos(yaw) * 0.05], hit: 0.5, tick: (t, dt, c) => { k += ((t.on ? 1 : 0) - k) * (1 - Math.exp(-dt * 9)); screen.uniforms.k.value = k; screen.uniforms.t.value = c; l.intensity = k * (1.5 + Math.sin(c * 7) * 0.12 + Math.sin(Math.floor(c / 3.7) * 9) * 0.5) } })
  }
  candles(x, y, z) {
    const wax = M(0xd8cbb8, 0.6)
    for (const [a, b, h] of [[0, 0, 0.12], [0.07, 0.03, 0.08], [-0.05, 0.05, 0.06]]) { this.tube(0.022, h, wax, x + a, y, z + b); const f = glow(0xffb060, 0.09); f.position.set(x + a, y + h + 0.02, z + b); f.material.color.multiplyScalar(5); f.userData.flame = 1; this.root.add(f); (this.flames ||= []).push(f) }
    const mine = this.flames.splice(0), l = new THREE.PointLight(0xffa95c, 0, 3.5, 1.7); l.position.set(x, y + 0.25, z + 0.05); this.root.add(l); this.lamps.push(l)
    let k = 0
    this.thing({ use: 'candle', at: [x, y + 0.1, z], tick: (t, dt, c) => { k += ((t.on ? 1 : 0) - k) * (1 - Math.exp(-dt * 6)); mine.forEach((f, i) => { f.material.opacity = k * (0.85 + Math.sin(c * 11 + i * 2) * 0.12); f.scale.set(0.07, 0.12 + Math.sin(c * 9 + i) * 0.01, 1) }); l.intensity = k * (0.9 + Math.sin(c * 13) * 0.06) } })
  }
  /** Water seen from above: its own light, a moving net of brightness, and ripples the lamps sit in. */
  water(w, d, x, y, z, color = 0x1f8f98, { glow: lit = 1 } = {}) {
    const m = new THREE.ShaderMaterial({ uniforms: { t: { value: 0 }, c: { value: new THREE.Color(color) }, k: { value: lit } }, vertexShader: 'varying vec3 W; void main(){ vec4 p=modelMatrix*vec4(position,1.); W=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }',
      fragmentShader: `layout(location = 1) out highp vec4 kwG; uniform float t, k; uniform vec3 c; varying vec3 W;
        vec2 oct(vec3 n){ n/=abs(n.x)+abs(n.y)+abs(n.z); return n.z>=0.?n.xy:(1.-abs(n.yx))*vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.); }
        float net(vec2 p){ float o=1.; vec2 i=p; for(int n=0;n<4;n++){ float s=t*.55*(1.-3.2/float(n+1)); i=p+vec2(cos(s-i.x)+sin(s+i.y),sin(s-i.y)+cos(s+i.x)); o+=1./length(vec2(p.x/(sin(i.x+s)/.006),p.y/(cos(i.y+s)/.006))); } o/=4.; o=1.17-pow(o,1.4); return min(pow(abs(o),8.),1.6); }
        vec2 hill(vec2 p){ vec2 g=vec2(0.); float a=1.; for(int i=0;i<5;i++){ float an=float(i)*2.1+.4; vec2 d=vec2(cos(an),sin(an)); g+=d*cos(dot(p,d)*(2.3+float(i)*2.1)+t*(1.1+float(i)*.5))*a; a*=.72; } return g; }
        void main(){ vec2 g=hill(W.xz)*.035; vec3 n=normalize(vec3(-g.x,1.,-g.y)), v=normalize(cameraPosition-W); vec2 q=W.xz+v.xz/max(v.y,.25)*-.35+g*1.5; float l=net(mod(q*2.6,6.2831853)-250.)+.5*net(mod(q*1.3+2.,6.2831853)-250.); vec3 r=reflect(-v,n); float F=.02+.98*pow(1.-max(dot(n,v),0.),5.);
          vec3 body=c*k*(.34+.30*l+.10*sin(q.x*.7+q.y*.9)); gl_FragColor=vec4(body*(1.-F)+F*vec3(.05,.045,.075)*(1.+r.y),1.); kwG=vec4(oct(normalize((viewMatrix*vec4(n,0.)).xyz))*.5+.5,.05,1.3); }` })
    const p = new THREE.Mesh(new THREE.PlaneGeometry(w, d), m); p.rotation.x = -PI / 2; p.position.set(x, y, z); p.userData.ghost = true; this.root.add(p)
    return { mesh: p, tick: (c) => { m.uniforms.t.value = c }, dim: (v) => { m.uniforms.k.value = lit * v } }
  }
}

let seed = 1
const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 }
export const reseed = (id) => { seed = 7; for (const c of id) seed = (seed * 31 + c.charCodeAt(0)) % 2147483646 + 1 }

/** kind -> {W, D, wall, floor, surface, bed, wet, make(kit)}. Sizes are the least a room gets. */
export const ROOMS = {
  kitchen: { W: 5.6, D: 5, wall: 0x57535a, floor: 0x443330, of: 'planks', surface: 'tile', bed: { loops: { room: 0.7, fridge: 0.6 } }, make(k) {
    const z = k.back + 0.31, w = k.W / 2
    k.counter(-w + 0.1, w - 1.05); k.box(k.W - 2.4, 0.62, 0.34, M(0x2b2930, 0.6, 0, 'wood'), -0.55, 1.5, k.back + 0.18); k.box(k.W - 1.2, 0.6, 0.015, M(0x6a666b, 0.35, 0, 'stone'), -0.5, 0.9, k.back + 0.008, { r: 0 })
    k.strip(k.W - 2.6, -0.55, 1.485, k.back + 0.24, { power: 2.6 }); k.window(-w, 0.45, PI / 2, 2.3, 1.35, { sill: 0.98, curtain: false }); k.plant(-w + 0.32, 1.35, 0.62); k.plant(w - 1.95, z - 0.1, 0.55, 0.9); k.downlights([[-1.6, -1.2], [0.6, -1.2], [1.9, 1.2]])
    k.tap(-w + 0.75, 0.9, z - 0.16, { id: 'sink' })
    const x = -w + 2.35; k.box(0.58, 0.012, 0.5, M(0x17171b, 0.2), x, 0.9, z)
    for (const [a, b] of [[-0.14, -0.11], [0.14, -0.11], [0.14, 0.12]]) k.tube(0.07, 0.008, M(INK, 0.5, 0.4), x + a, 0.912, z + b)
    k.thing({ id: 'stove', use: 'stove', at: [x, 0.95, z + 0.1], from: [x - 0.14, 0.915, z + 0.1], handle: -1.2 })
    k.coffee(w - 1.45, 0.9, z)
    k.box(0.72, 1.85, 0.62, M(0x4d4d54, 0.4, 0.6), w - 0.55, 0, z); k.thing({ id: 'fridge', use: 'open', name: 'Open the fridge', off: 'Close the fridge', said: 'looks in the fridge', at: [w - 0.8, 1.15, z + 0.36], hit: 0.3, part: k.door(0.72, 1.8, M(0x5a5a62, 0.34, 0.65), w - 0.55, 0.03, z + 0.335, 1, 1.5) })
    k.box(1.8, 0.06, 0.8, M(0x7a7476, 0.28, 0, 'stone'), 0, 0.86, 0.1); k.box(1.6, 0.86, 0.46, M(0x2b2930, 0.6, 0, 'wood'), 0, 0, -0.02); k.mug(-0.4, 0.92, 0); k.mug(-0.26, 0.92, 0.12); k.ball(0.17, M(0x6e5a4b, 0.5), 0.45, 0.96, 0.05, 0.35)
    for (const [i, c] of [0x9a3b2a, 0x7f8a3a, 0xb5823a].entries()) k.ball(0.042, M(c, 0.5), 0.4 + i * 0.06, 1.03, 0.04 + (i % 2) * 0.05)
    for (const a of [-0.55, 0.55]) k.stool(a, 0.72, PI, ['drink', 'phone', 'eat'])
    k.lamp(-0.45, 1.8, 0.1, { id: 'lamp', hang: 0.72, shade: 0.19, power: 1.7, reach: 7 }); k.lamp(0.45, 1.8, 0.1, { id: 'lamp-2', hang: 0.72, shade: 0.19, power: 1.7, reach: 7 })
    k.spot('stand', x - 0.1, z + 0.62, PI, ['cook'], { starts: 'stove' }); k.spot('stand', -w + 0.75, z + 0.62, PI, ['wash', 'clean'], { starts: 'sink' })
    k.spot('stand', w - 1.45, z + 0.62, PI, ['coffee'], { starts: 'coffee' }); k.spot('stand', -w + 1.5, z + 0.62, PI, ['chop', 'clean'])
  } },
  bathroom: { W: 4.6, D: 4.2, wall: 0x5b595d, floor: 0x55515a, of: 'tile', surface: 'tile', wet: true, bed: { loops: { room: 0.6 }, echo: 0.34 }, make(k) {
    const z = k.back + 0.27, w = k.W / 2
    k.counter(-0.75, 0.75, z, { d: 0.54, h: 0.86 }); k.tap(0, 0.86, z - 0.14, { id: 'basin' }); k.box(1.3, 0.85, 0.02, M(0xc9ccd4, 0.05, 1, 'smooth'), 0, 1.15, k.back + 0.02)
    // Bath along the left wall: a rim round an open tub whose water rises while it runs.
    const m = M(WHITE, 0.25), bx = -w + 0.42, bz = 0.05
    k.box(0.8, 0.12, 1.7, m, bx, 0, bz); for (const s of [-1, 1]) { k.box(0.07, 0.56, 1.7, m, bx + s * 0.37, 0, bz, { r: 0.03 }); k.box(0.8, 0.56, 0.07, m, bx, 0, bz + s * 0.82, { r: 0.03 }) }
    k.window(-w, bz, PI / 2, 1.3, 0.8, { sill: 1.3, curtain: false }); k.downlights([[0, z + 0.25], [w - 0.5, k.back + 0.55], [bx + 0.2, 0.4]], { power: 2.4 }); k.strip(1.2, 0, 1.12, k.back + 0.05, { power: 1.6 })
    const water = k.water(0.68, 1.58, bx, 0.13, bz, 0x6f94a6, { glow: 0.35 }); let level = 0; water.mesh.visible = false
    k.tap(bx, 0.56, bz - 0.82, { id: 'bath', use: 'bath', basin: false, h: 0.2, len: 0.55, reach: 0.2, steam: [bx, 0.5, bz], tick: (t, dt, c) => { level = Math.max(0, Math.min(1, level + dt * (t.on ? 1 / 40 : -1 / 60))); water.mesh.visible = level > 0.01; water.mesh.position.y = 0.13 + level * 0.32; water.tick(c) } })
    const glass = new THREE.MeshStandardMaterial({ color: 0xaebccb, roughness: 0.05, transparent: true, opacity: 0.16 }), sx = w - 0.5, sz = k.back + 0.5
    k.box(0.96, 0.05, 0.96, m, sx, 0, sz); const pane = k.box(0.02, 1.95, 0.96, glass, sx - 0.48, 0.05, sz, { r: 0 }); pane.castShadow = false
    k.tube(0.012, 0.3, M(STEEL, 0.2, 0.9), sx, 2.06, sz - 0.28).rotation.x = PI / 2; k.tube(0.1, 0.015, M(STEEL, 0.2, 0.9), sx, 2.03, sz - 0.1)
    k.thing({ id: 'shower', use: 'shower', at: [sx, 1.15, sz - 0.4], from: [sx, 2.02, sz - 0.1], r: 0.15, len: 1.95, hit: 0.35 })
    k.box(0.38, 0.4, 0.5, m, w - 0.45, 0, 0.75, { r: 0.08 }); k.box(0.18, 0.42, 0.42, m, w - 0.14, 0.4, 0.75, { r: 0.04 })
    k.candles(-0.6, 0.86, z); k.box(0.3, 0.09, 0.24, M(0x8a7f86, 1), 0.55, 0.86, z, { r: 0.04 }); k.rug(0.9, 0.55, 0, z + 0.65, 0x5b5662)
    k.spot('stand', 0, z + 0.6, PI, ['wash', 'clean'], { starts: 'basin' }); k.spot('stand', 0.7, 0.3, -2.4, ['phone'])
  } },
  bedroom: { W: 5.6, D: 5, wall: 0x534f56, floor: 0x3d2f2c, of: 'planks', surface: 'carpet', bed: { loops: { room: 0.8 } }, make(k) {
    const z = k.back + 1.08, w = k.W / 2
    const bed = M(0x57535c, 0.95, 0, 'fabric', 'duvet'), pale = M(0x8f8a90, 0.95, 0, 'fabric', 'sheet')
    k.rug(3.2, 2.2, 0, z + 0.45, 0x423b45); k.box(1.78, 0.24, 2.1, M(DARKWOOD), 0, 0.05, z); k.box(1.7, 0.2, 2.02, pale, 0, 0.29, z, { r: 0.07 }); k.drape(1.7, 1.42, 0.3, bed, 0, 0.51, z + 0.31, { folds: 1.25 }); k.drape(1.72, 0.3, 0.16, pale, 0, 0.525, z - 0.38, { folds: 0.5 })
    k.box(1.9, 1.12, 0.1, M(0x46424b, 0.95, 0, 'fabric', 'headboard'), 0, 0.05, k.back + 0.07, { r: 0.045 }); k.art(0, 1.72, k.back + 0.01, 0, 1.0, 0.72)
    for (const s of [-1, 1]) {
      k.cushion(0.68, 0.24, 0.46, M(s < 0 ? 0x9a959b : 0x8a858c, 0.95, 0, 'fabric', 'pillow'), s * 0.42, 0.68, k.back + 0.32, { tilt: 0.95, yaw: s * 0.06 }); k.cushion(0.6, 0.2, 0.42, M(s < 0 ? 0x4b4750 : 0x75707a, 0.95, 0, 'fabric', 'pillow-front'), s * 0.4, 0.64, k.back + 0.52, { tilt: 0.75, yaw: s * -0.1 })
      k.box(0.5, 0.48, 0.42, M(0x2b2930, 0.6, 0, 'wood'), s * 1.27, 0, k.back + 0.25); k.lamp(s * 1.24, 0.96, k.back + 0.26, { id: s < 0 ? 'lamp-left' : 'lamp-right', stand: 0.48, shade: 0.115, power: 2, aim: [0.25, -s * 0.7], arm: s * -0.07 })
    }
    for (const [i, c] of [0x1d1c22, 0x2c2a33, 0x1d1c22].entries()) k.box(0.24, 0.035, 0.17, M(c, 0.55), -1.32, 0.48 + i * 0.036, k.back + 0.36, { yaw: i * 0.13 - 0.1, r: 0.004 })
    k.window(w, 0.75, -PI / 2, 2.5, 2.2, { sill: 0.1 }); k.downlights([[-1.9, 1.3], [1.4, 1.5]], { power: 1 })
    k.box(1.2, 2.05, 0.55, M(DARKWOOD), w - 0.7, 0, k.back + 0.29); const a = k.door(0.58, 1.95, M(0x40302a), w - 0.99, 0.05, k.back + 0.58, -1), b = k.door(0.58, 1.95, M(0x40302a), w - 0.41, 0.05, k.back + 0.58, 1)
    k.thing({ id: 'wardrobe', use: 'open', name: 'Open the wardrobe', off: 'Close the wardrobe', said: 'opens the wardrobe', at: [w - 0.7, 1.15, k.back + 0.65], hit: 0.35, part: { set: (u) => { a.set(u * 0.85); b.set(u * 0.85) } } })
    k.box(1.1, 0.75, 0.42, M(DARKWOOD), -w + 0.24, 0, 0.5, { yaw: PI / 2 }); k.music(-w + 0.26, 0.75, 0.3); k.plant(-w + 0.35, k.back + 0.35, 1.2)
    for (const s of [-0.42, 0.42]) k.spot('lie', s, k.back + 1.42, 0, ['sleep'], { h: 0.5, weight: -1.2, from: [Math.sign(s) * 1.3, z + 0.3] })
    k.spot('sit', 0.4, z + 0.82, 0, ['phone', 'read', 'drink'], { h: 0.5 }); k.spot('sit', -0.4, z + 0.82, 0, ['read', 'phone'], { h: 0.5 })
    k.spot('stand', w - 0.7, k.back + 1.15, PI, ['fold', 'laundry'], { starts: 'wardrobe', weight: -0.5 }); k.spot('stand', -w + 1.25, 0.9, 0.9, ['dance'], { starts: 'music', weight: -0.9 })
  } },
  lounge: { W: 6, D: 5, wall: 0x534f54, floor: 0x3d2f2c, of: 'planks', surface: 'wood', bed: { loops: { room: 1 } }, make(k) {
    const w = k.W / 2
    k.rug(2.7, 2.5, -0.5, -0.3, 0x4a4349); k.sofa(-w + 0.6, -0.3, PI / 2, 2.3); k.art(-w + 0.01, 1.6, -0.3, PI / 2, 1.15, 0.8); k.window(2.05, k.back, 0, 1.55, 2.2, { sill: 0.1 }); k.downlights([[-1.9, -1.4], [0, -1.5], [0.6, 1.4]], { power: 1.3 }); k.tv(w - 0.26, -0.3, -PI / 2, 1.5)
    k.table(0.6, 1.1, 0.38, -w + 1.75, -0.3, M(DARKWOOD, 0.5)); k.mug(-w + 1.7, 0.38, -0.05)
    // The fireplace on the far wall.
    k.box(1.5, 1.15, 0.32, M(0x3c393f, 0.8, 0, 'stone'), 0, 0, k.back + 0.16); k.box(0.86, 0.66, 0.02, M(0x0c0a0b, 1), 0, 0.1, k.back + 0.33, { r: 0 }); k.box(1.7, 0.07, 0.42, M(DARKWOOD, 0.6), 0, 1.15, k.back + 0.21)
    for (const [a, r] of [[-0.1, 0.15], [0.12, -0.2]]) { const l = k.tube(0.045, 0.5, M(0x3a261c), a, 0.13 - 0.25 + 0.05, k.back + 0.4); l.rotation.set(0, r, PI / 2) }
    const l = new THREE.PointLight(0xff8a45, 0, 6, 1.6); l.position.set(0, 0.5, k.back + 0.65); k.root.add(l); k.lamps.push(l); let f = 0
    k.thing({ id: 'fire', use: 'fire', at: [0, 0.4, k.back + 0.42], from: [0, 0.14, k.back + 0.42], hit: 0.4, tick: (t, dt, c) => { f += ((t.on ? 1 : 0) - f) * (1 - Math.exp(-dt * 1.6)); l.intensity = f * (3 + Math.sin(c * 9) * 0.3 + Math.sin(c * 23) * 0.2) } })
    k.candles(-0.55, 1.22, k.back + 0.2); k.shelf(-1.75, k.back + 0.17, 1.1); k.music(0.55, 1.22, k.back + 0.2)
    k.lamp(-w + 0.55, 1.5, 1.25, { id: 'lamp', stand: 1.48, shade: 0.16, power: 3, reach: 7, aim: [-0.5, 0.2] }); k.plant(-w + 0.4, k.back + 0.4, 1.3)
    k.spot('stand', -1.75, k.back + 0.85, PI, ['read', 'browse']); k.spot('stand', 0.75, 0.75, 2.4, ['dance'], { starts: 'music', weight: -0.8 }); k.spot('stand', 0.5, k.back + 1.05, 0.4, ['drink', 'phone'])
  } },
  laundry: { W: 4.6, D: 4.2, wall: 0x5d5a5f, floor: 0x443330, of: 'planks', surface: 'tile', bed: { loops: { room: 0.7 }, echo: 0.24 }, make(k) {
    const z = k.back + 0.31, w = k.W / 2, white = M(0x5d5c63, 0.35, 0.3, 'smooth')
    k.counter(-w + 0.1, 0.2); k.tap(-w + 0.75, 0.9, z - 0.16, { id: 'sink' })
    for (const [i, x] of [0.55, 1.2].entries()) {
      k.box(0.6, 0.88, 0.6, white, x, 0, z); const ring = k.add(new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.025, 12, 36), M(STEEL, 0.3, 0.7)), x, 0.46, z + 0.305)
      const drum = k.add(new THREE.Mesh(new THREE.CircleGeometry(0.16, 36), M(0x14151a, 0.15)), x, 0.46, z + 0.304), load = new THREE.Group(); void ring
      for (let j = 0; j < 7; j++) { const s = new THREE.Mesh(new THREE.CircleGeometry(0.045, 10), M([0x7a4a55, 0x55668a, 0xb3aaa6][j % 3], 1)); s.position.set(Math.cos(j) * 0.09, Math.sin(j * 1.7) * 0.08, 0.002 + j * 0.0004); load.add(s) }
      drum.userData.moves = true; drum.add(load); let v = 0
      k.thing({ id: i ? 'dryer' : 'washer', use: 'washer', name: i ? 'Start the dryer' : undefined, off: i ? 'Stop the dryer' : undefined, said: i ? 'puts the dryer on' : undefined, level: i ? 0.6 : 1, at: [x, 0.62, z + 0.32], hit: 0.3, tick: (t, dt) => { v += ((t.on ? 1 : 0) - v) * (1 - Math.exp(-dt)); load.rotation.z += v * dt * 5 } })
    }
    k.box(1.3, 0.04, 0.6, M(STONE, 0.4), 0.88, 0.89, z); k.box(0.45, 0.26, 0.34, M(0x7d6a55, 1), -0.35, 0.9, z, { r: 0.05 }); k.box(0.4, 0.1, 0.28, M(0x8a8390, 1), 0.9, 0.93, z, { r: 0.04 })
    k.lamp(-0.62, 1.34, k.back + 0.3, { id: 'lamp', shade: 0.11, power: 2.2, stand: 0.44, aim: [0.5, 0.4] }); k.window(w, 0.35, -PI / 2, 1.7, 2.1, { sill: 0.06 }); k.downlights([[0.9, -1.1], [-0.6, 0.8]], { power: 1.8 }); k.art(1.0, 1.62, k.back + 0.01, 0, 0.9, 0.6)
    k.spot('stand', 0.88, z + 0.65, PI, ['fold', 'laundry'], { starts: 'washer' }); k.spot('stand', -0.35, z + 0.65, PI, ['fold', 'laundry']); k.spot('stand', -w + 0.75, z + 0.62, PI, ['wash', 'clean'], { starts: 'sink', weight: -0.5 })
  } },
  garage: { W: 6.6, D: 6.2, wall: 0x4b494f, floor: 0x5a585e, of: 'concrete', surface: 'concrete', bed: { loops: { room: 0.7 }, echo: 0.3 }, make(k) {
    const paint = M(0x20252e, 0.22, 0.6, 'smooth'), dark = M(0x0b0c0f, 0.06), x = -1.35, z = -0.55
    k.box(1.75, 0.5, 4.1, paint, x, 0.3, z, { r: 0.16 }); k.box(1.5, 0.5, 2.1, dark, x, 0.75, z - 0.2, { r: 0.18 }); k.box(1.42, 0.05, 1.7, paint, x, 1.23, z - 0.2, { r: 0.02 })
    for (const a of [-1, 1]) for (const b of [-1.3, 1.3]) { const t = k.tube(0.32, 0.2, M(0x18181b), x + a * 0.8, 0.22, z + b); t.rotation.z = PI / 2 }
    const lit = new THREE.MeshStandardMaterial({ color: 0xcfd4de, emissive: 0xfff1d8, emissiveIntensity: 0 }); for (const a of [-0.6, 0.6]) k.box(0.3, 0.12, 0.05, lit, x + a, 0.55, z + 2.04)
    const beam = new THREE.PointLight(0xfff1d8, 0, 6, 1.6); beam.position.set(x, 0.6, z + 2.5); k.root.add(beam); k.lamps.push(beam)
    k.thing({ id: 'car', use: 'lamp', name: 'Turn the headlights on', off: 'Turn the headlights off', said: 'flicks the headlights on', saidOff: 'turns the headlights off', at: [x, 0.7, z + 2.05], hit: 0.45, tick: (t) => { lit.emissiveIntensity = t.on ? 2.5 : 0; beam.intensity = t.on ? 5 : 0 } })
    k.table(1.9, 0.6, 0.92, 1.9, k.back + 0.33, M(WOOD)); k.box(1.8, 0.7, 0.03, M(0x3f3d44), 1.9, 1.2, k.back + 0.03)
    for (let i = 0; i < 6; i++) k.box(0.035, 0.22 + (i % 3) * 0.06, 0.03, M(i % 2 ? STEEL : 0x8c3b30, 0.4, 0.4), 1.25 + i * 0.26, 1.4, k.back + 0.06)
    k.box(0.45, 0.2, 0.24, M(0x8c3b30, 0.4, 0.3), 2.4, 0.92, k.back + 0.33); k.thing({ id: 'toolbox', use: 'open', name: 'Open the toolbox', off: 'Close the toolbox', said: 'digs through the toolbox', at: [2.4, 1.1, k.back + 0.4] })
    k.lamp(1.15, 1.36, k.back + 0.3, { id: 'lamp', shade: 0.11, stand: 0.44, power: 2.2, aim: [0.4, 0.6] }); k.strip(1.7, 0.9, 2.57, 0.3, { color: 0xfff0dc, power: 7, down: 0.4 }); k.window(k.W / 2, -0.9, -PI / 2, 1.6, 0.75, { sill: 1.45, curtain: false })
    for (const y of [0, 0.36, 0.7]) k.box(0.5, 0.33, 0.42, M(0x7a6247, 1), k.W / 2 - 0.3, y, 0.2, { yaw: PI / 2, r: 0.01 })
    k.spot('stand', 1.7, k.back + 0.98, PI, ['fix', 'clean']); k.spot('stand', 0.3, -0.6, -PI / 2, ['clean', 'phone'])
  } },
  hall: { W: 5.4, D: 4.8, wall: 0x575358, floor: 0x4a3631, of: 'planks', surface: 'wood', bed: { loops: { room: 0.8 }, echo: 0.24 }, make(k) {
    const z = k.back + 0.2
    k.rug(Math.min(k.W - 1.6, 5), 1.3, 0, 0.3, 0x4f3540); k.table(1.3, 0.34, 0.8, 0, z, M(DARKWOOD)); k.lamp(-0.42, 1.24, z, { id: 'lamp', stand: 0.44, shade: 0.115, power: 2.4, aim: [0.4, 0.5] }); const n = Math.max(2, Math.floor(k.W / 2.4)); k.downlights(Array.from({ length: n }, (_, i) => [(i + 0.5) / n * k.W - k.W / 2, 0.4]), { power: 2.2 }); k.art(1.75, 1.55, k.back + 0.01, 0, 0.62, 0.85); k.art(-2.35, 1.6, k.back + 0.01, 0, 0.5, 0.7); k.box(0.22, 0.05, 0.16, M(0x6a5a4c), 0.25, 0.8, z); k.plant(1.15, k.back + 0.3, 1.4)
    k.box(0.75, 1.1, 0.03, M(0xc9ccd4, 0.05, 1, 'smooth'), 0, 1.05, k.back + 0.03)
    k.box(1.1, 0.42, 0.4, M(WOOD), -1.55, 0, k.back + 0.24); k.spot('sit', -1.55, k.back + 0.26, 0, ['phone', 'read'], { h: 0.42 })
    for (const [i, c] of [0x2a3039, 0x3b2a2e, 0x33322f].entries()) k.box(0.3, 0.85, 0.12, M(c, 1), -1.95 + i * 0.36, 0.95, k.back + 0.08, { r: 0.06 })
    k.spot('stand', 0, z + 0.65, PI, ['phone', '']); k.spot('stand', k.W / 2 - 1, 0.6, -PI / 2, ['phone'])
  } },
  spa: { W: 5, D: 4.8, wall: 0x555155, floor: 0x403330, of: 'planks', surface: 'wood', bed: { loops: { room: 0.6 } }, make(k) {
    k.box(0.78, 0.13, 1.98, M(0x29262d, 0.42, 0, 'leather'), 0, 0.62, -0.5, { r: 0.05 }); k.drape(0.8, 0.7, 0.3, M(0x7d777c, 1, 0, 'fabric'), 0, 0.76, 0.05, { folds: 0.8 }); k.window(k.W / 2, 0.2, -PI / 2, 2.4, 1.95, { sill: 0.35 }); k.art(0.6, 1.6, k.back + 0.01, 0, 0.75, 0.95); k.downlights([[-1.5, 1.2]], { power: 1 }); k.legs(0.7, 1.7, 0.62, M(WOOD), 0, -0.5); k.box(0.45, 0.09, 0.3, M(0xb8b0b6, 1), 0, 0.74, -1.3, { r: 0.04 })
    k.box(1.7, 0.8, 0.42, M(DARKWOOD), -1, 0, k.back + 0.23); k.candles(-1.3, 0.8, k.back + 0.23); k.candles(-0.4, 0.8, k.back + 0.23); k.music(-0.95, 0.8, k.back + 0.23)
    for (let i = 0; i < 3; i++) k.box(0.34, 0.08, 0.24, M([0x9a8f94, 0x7d7079, 0x9a8f94][i], 1), 1.5, 0.45 + i * 0.08, k.back + 0.3, { r: 0.035 }); k.box(0.6, 0.45, 0.42, M(DARKWOOD), 1.5, 0, k.back + 0.25)
    k.lamp(-1.75, 1.24, k.back + 0.25, { id: 'lamp', stand: 0.44, shade: 0.115, power: 2.2, aim: [0.4, 0.5] }); k.plant(k.back > -9 ? -k.W / 2 + 0.35 : 0, 0.3, 1.3)
    k.spot('lie', 0, -0.35, 0, ['sleep'], { h: 0.74, weight: -1.5, from: [0.75, -0.3] }); k.spot('stand', 1.5, k.back + 0.9, PI, ['fold', 'laundry']); k.spot('stand', -0.95, k.back + 0.85, PI, ['clean'], { starts: 'music' })
  } },
  cafe: { W: 8, D: 6.6, wall: 0x474145, floor: 0x43322a, of: 'planks', surface: 'wood', bed: { loops: { room: 0.8, crowd: 0.8, fridge: 0.3 }, echo: 0.2 }, make(k) {
    const z = k.back + 1.65
    k.counter(-1.9, 1.9, z, { d: 0.6, h: 1.05, front: DARKWOOD, top: WOOD }); k.counter(-2.4, 2.4, k.back + 0.25, { d: 0.5 }); k.coffee(-0.7, 0.9, k.back + 0.25); k.tap(0.6, 0.9, k.back + 0.14, { id: 'sink' })
    for (const y of [1.45, 1.8]) { k.box(3.6, 0.03, 0.22, M(WOOD), 0, y, k.back + 0.13); for (let i = 0; i < 16; i++) k.tube(0.03, 0.12 + (i % 4) * 0.03, M([0x6c7a5a, 0x7a4f3c, 0x9aa0ac, 0x4b5a72][i % 4], 0.25), -1.6 + i * 0.21, y + 0.03, k.back + 0.13, 0.022) }
    for (const [i, c] of [0xa9743c, 0x7a4a2c, 0xc79a5a, 0x8a5a34].entries()) k.ball(0.065, M(c, 0.8), 1 + i * 0.17, 1.09, z, 0.6)
    for (const x of [-1.2, 0, 1.2]) { k.lamp(x, 2, z, { id: `lamp${x}`, shade: 0.13, hang: 0.5, power: 2.4 }); k.stool(x, z + 0.62, PI, ['drink', 'phone', 'eat']) }
    for (const [x, tz] of [[-2.7, 0.9], [0, 1.2], [2.7, 0.9]]) { k.tube(0.03, 0.72, M(INK), x, 0, tz); k.tube(0.36, 0.03, M(WOOD, 0.5), x, 0.72, tz); k.mug(x + 0.12, 0.75, tz); k.chair(x - 0.62, tz, PI / 2, ['drink', 'read', 'phone', 'eat']); k.chair(x + 0.62, tz, -PI / 2, ['phone', 'drink', 'eat']) }
    k.window(k.W / 2, 0.5, -PI / 2, 4.4, 1.9, { sill: 0.5, bars: 3, curtain: false }); k.window(-k.W / 2, 0.8, PI / 2, 2.6, 1.9, { sill: 0.5, curtain: false }); k.strip(3.5, 0, 1.44, k.back + 0.22, { power: 3 }); k.downlights([[-2.7, 0.9], [0, 1.2], [2.7, 0.9]], { power: 2.6 })
    k.music(2.2, 0.9, k.back + 0.25); k.plant(-k.W / 2 + 0.45, k.back + 0.5, 1.6); k.plant(k.W / 2 - 0.45, k.back + 0.5, 1.6)
    k.spot('stand', -0.7, k.back + 0.92, PI, ['serve', 'coffee'], { starts: 'coffee', weight: -3 }); k.spot('stand', 0.3, k.back + 0.92, 0, ['serve'], { weight: -3 })
  } },
  library: { W: 8, D: 6.6, wallOf: 'wood', wall: 0x2e211c, floor: 0x3a2a24, of: 'planks', surface: 'carpet', bed: { loops: { room: 1 }, echo: 0.22 }, make(k) {
    for (let x = -k.W / 2 + 0.75; x < k.W / 2 - 0.5; x += 1.36) k.shelf(x, k.back + 0.17, 1.3, 2.2, { use: Math.abs(x) < 2.4 })
    k.window(k.W / 2, 0.5, -PI / 2, 4.2, 2.1, { sill: 0.42, bars: 3, curtain: false, cross: 0.55 }); for (const x of [-2.7, 0, 2.7]) k.lamp(x, 1.95, k.back + 0.42, { id: `wall${x}`, shade: 0.07, power: 1.6, reach: 5, cover: 0x6d5023 })
    for (const x of [-1.8, 1.8]) {
      k.table(1.9, 0.9, 0.75, x, 0.1); k.lamp(x, 1.06, 0.1, { id: `lamp${x}`, stand: 0.31, cover: 0x1d6b35, shade: 0.13, power: 2.4 }); k.box(0.2, 0.03, 0.26, M(0x6b3d3a), x - 0.5, 0.75, 0.2, { yaw: 0.3 }); k.box(0.22, 0.05, 0.28, M(0x3c4f63), x + 0.45, 0.75, -0.05, { yaw: -0.2 })
      for (const a of [-0.45, 0.45]) { k.chair(x + a, 0.85, PI, ['read', 'phone']); k.chair(x + a, -0.65, 0, ['read']) }
    }
    k.spot('stand', -0.6, k.back + 0.85, PI, ['browse', 'read']); k.spot('stand', 1.9, k.back + 0.85, PI, ['browse', 'read'])
  } },
  shop: { W: 9, D: 7, wall: 0x4f4b52, floor: 0x55515c, of: 'tile', surface: 'tile', bed: { loops: { room: 0.6, crowd: 1 }, echo: 0.36 }, make(k) {
    k.counter(1.8, 3.6, k.back + 1.3, { d: 0.6, h: 1, front: 0x4a4550 }); k.box(0.3, 0.24, 0.05, M(INK), 2.4, 1.02, k.back + 1.3)
    for (const x of [-3, -1, 1]) { k.tube(0.02, 1.4, M(STEEL, 0.3, 0.8), x - 0.6, 0, -0.4); k.tube(0.02, 1.4, M(STEEL, 0.3, 0.8), x + 0.6, 0, -0.4); k.box(1.2, 0.03, 0.03, M(STEEL, 0.3, 0.8), x, 1.4, -0.4); for (let i = 0; i < 8; i++) k.box(0.05, 0.75, 0.36, M(new THREE.Color().setHSL(rnd(), 0.12, 0.06 + rnd() * rnd() * 0.3), 1), x - 0.5 + i * 0.14, 0.62, -0.4, { r: 0.02 }); k.spot('stand', x, 0.35, PI, ['browse']) }
    for (const x of [-3.2, -1.7, -0.2]) { k.box(1.3, 0.04, 0.35, M(WOOD), x, 1.1, k.back + 0.2); k.box(1.3, 0.04, 0.35, M(WOOD), x, 1.6, k.back + 0.2); for (let i = 0; i < 4; i++) k.box(0.2, 0.18, 0.14, M(new THREE.Color().setHSL(rnd(), 0.15, 0.16), 0.8), x - 0.45 + i * 0.3, i % 2 ? 1.14 : 1.64, k.back + 0.2, { r: 0.03 }) }
    k.box(1.6, 0.42, 0.5, M(CLOTH), 0, 0, 1.6, { r: 0.06 }); k.spot('sit', -0.4, 1.6, 0, ['phone', 'drink'], { h: 0.42 }); k.spot('sit', 0.4, 1.6, 0, ['phone'], { h: 0.42 })
    k.lamp(2.7, 1.95, k.back + 1.3, { id: 'lamp', shade: 0.15, hang: 0.58, power: 3.4, reach: 8 }); k.strip(k.W - 0.4, 0, 2.52, k.back + 0.06, { color: 0xb58cff, power: 3.2 }); k.strip(5, -k.W / 2 + 0.06, 2.52, -0.6, { yaw: PI / 2, color: 0xb58cff, power: 2 }); k.strip(4.6, -1.7, 1.59, k.back + 0.3, { power: 2.4 }); k.window(k.W / 2, 0.4, -PI / 2, 4.6, 2.1, { sill: 0.1, bars: 3, curtain: false }); k.downlights([[-3, 0.2], [-1, 0.2], [1, 0.2], [0, 1.9]], { power: 3 }); k.plant(k.W / 2 - 0.5, 0.4, 1.8); k.plant(-k.W / 2 + 0.5, 1, 1.8)
    k.spot('stand', 2.9, k.back + 0.75, 0, ['serve'], { weight: -3 }); k.spot('stand', -1.7, k.back + 0.9, PI, ['browse'])
  } },
  // -- outside --
  patio: { W: 12, D: 10, floor: 0x4c3a34, of: 'deck', surface: 'deck', bed: { loops: { city: 0.8, crickets: 0.8 } }, make(k) {
    k.table(1.9, 0.95, 0.74, 0, -1.2); for (const x of [-0.5, 0.5]) { k.chair(x, -0.42, PI, ['drink', 'eat', 'phone']); k.chair(x, -1.98, 0, ['drink', 'eat', 'read']) }
    k.candles(0, 0.74, -1.2); k.sofa(-3.6, -2.2, PI / 2, 2, M(0x807a7c, 0.95, 0, 'fabric'), ['drink', 'phone', 'read'], { rug: null }); k.lamp(-4.75, 1.75, -3.1, { id: 'lamp', stand: 1.75, shade: 0.16, power: 4, reach: 9, aim: [0.4, 0.6] }); for (const [x, z] of [[-4.6, -4], [4.6, -4], [4.8, 1], [-4.8, 1.4]]) k.plant(x, z, 2)
    const bulbs = new THREE.MeshStandardMaterial({ color: 0xffe2b8, emissive: 0xffc27a, emissiveIntensity: 18 }), l = new THREE.PointLight(WARM, 7, 11, 1.5); l.position.set(0, 2.4, -1.4); k.root.add(l); k.lamps.push(l)
    for (const x of [-4, 4]) for (const z of [-4, 1.4]) k.box(0.09, 2.7, 0.09, M(DARKWOOD), x, 0, z); for (const z of [-4, -1.3, 1.4]) for (let i = 0; i <= 16; i++) { const u = i / 16 * 2 - 1; const b = k.ball(0.035, bulbs, u * 4, 2.3 + u * u * 0.35, z); b.castShadow = false }
    k.thing({ id: 'lights', use: 'lamp', name: 'Turn the string lights on', off: 'Turn the string lights off', said: 'turns the string lights on', saidOff: 'turns the string lights off', on: true, at: [4, 1.3, 1.4], tick: (t) => { bulbs.emissiveIntensity = t.on ? 18 : 0; l.intensity = t.on ? 7 : 0 } })
    k.music(3.4, 0.45, -3.6); k.box(0.5, 0.45, 0.4, M(DARKWOOD), 3.4, 0, -3.6); k.spot('stand', 2.4, -2.6, -2.4, ['dance', 'drink'], { weight: -0.6 }); k.spot('stand', -1.8, 1, 2.6, ['drink', 'phone'])
  } },
  bbq: { W: 12, D: 10, floor: 0x514d56, of: 'tile', surface: 'concrete', bed: { loops: { city: 0.7, crickets: 1 } }, make(k) {
    const z = -3.2
    k.counter(-2, 0.1, z, { d: 0.7, front: 0x4b4750 }); k.counter(1.1, 2.4, z, { d: 0.7, front: 0x4b4750 }); k.box(1, 0.86, 0.66, M(STEEL, 0.35, 0.7), 0.6, 0, z); for (let i = 0; i < 12; i++) k.box(0.015, 0.012, 0.5, M(INK, 0.4, 0.7), 0.2 + i * 0.072, 0.87, z, { r: 0 })
    for (const [i, a] of [0.32, 0.55, 0.8].entries()) k.box(0.13, 0.03, 0.09, M([0x6a3423, 0x7a3f28, 0x5a2d1f][i], 0.7), a, 0.884, z + 0.06, { r: 0.012, yaw: i })
    k.thing({ id: 'grill', use: 'bbq', at: [0.6, 0.98, z + 0.2], from: [0.6, 0.86, z], r: 0.4, hit: 0.35 }); k.tap(1.7, 0.9, z - 0.2, { id: 'sink' })
    k.table(2, 0.8, 0.74, -0.2, 0.2, M(WOOD)); for (const [bz, yaw] of [[-0.55, 0], [0.95, PI]]) { k.box(1.9, 0.05, 0.32, M(WOOD), -0.2, 0.42, bz); k.legs(1.8, 0.3, 0.42, M(WOOD), -0.2, bz); for (const x of [-0.5, 0.5]) k.spot('sit', -0.2 + x, bz, yaw, ['drink', 'eat', 'phone'], { h: 0.47 }) }
    k.lamp(-1.4, 2.1, z - 0.1, { id: 'lamp', stand: 1.2, shade: 0.14, power: 4.5, reach: 9 }); k.candles(-0.2, 0.74, 0.2); for (const x of [-4.4, 4.4]) k.tree(x, -3.4, 1.1)
    k.spot('stand', 0.5, z + 0.75, PI, ['cook'], { starts: 'grill' }); k.spot('stand', -1.2, z + 0.75, PI, ['chop']); k.spot('stand', 2.6, -1, -1.6, ['drink', 'phone'])
  } },
  pool: { W: 14, D: 12, floor: 0x4c3a34, of: 'deck', surface: 'tile', wet: true, hole: { x: 0, z: -1.6, w: 7, d: 4 }, bed: { loops: { pool: 1, crickets: 0.6, city: 0.5 } }, make(k) {
    const h = { x: 0, z: -1.6, w: 7, d: 4 }, tile = M(0x4f8f9f, 0.4)
    k.box(h.w, 0.1, h.d, tile, h.x, -1.5, h.z, { r: 0 }); for (const s of [-1, 1]) { k.box(h.w, 1.45, 0.1, tile, h.x, -1.46, h.z + s * (h.d / 2 + 0.04), { r: 0 }); k.box(0.1, 1.45, h.d, tile, h.x + s * (h.w / 2 + 0.04), -1.46, h.z, { r: 0 }) }
    const w = k.water(h.w, h.d, h.x, -0.14, h.z, 0x1fa3ab), l = new THREE.PointLight(0x5fd8e0, 4, 7, 1.5); l.position.set(0, 0.35, h.z); k.root.add(l); k.lamps.push(l)
    k.blocks.push({ minX: h.x - h.w / 2, maxX: h.x + h.w / 2, minZ: h.z - h.d / 2, maxZ: h.z + h.d / 2 })
    k.thing({ id: 'water', use: 'splash', at: [0, 0, h.z + h.d / 2 - 0.15], hit: 0.4, tick: (t, dt, c) => w.tick(c) })
    k.thing({ id: 'pool-lights', use: 'lamp', name: 'Turn the pool lights on', off: 'Turn the pool lights off', said: 'turns the pool lights on', saidOff: 'turns the pool lights off', on: true, at: [4.3, 0.75, 1.3], tick: (t) => { l.intensity = t.on ? 4 : 0; w.dim(t.on ? 1 : 0.16) } }); k.box(0.16, 0.8, 0.16, M(INK), 4.3, 0, 1.3)
    for (const x of [-4.9, 4.9]) for (const z of [-2.6, -0.8]) { const yaw = x < 0 ? PI / 2 : -PI / 2; k.box(0.66, 0.1, 1.9, M(0x7f797e, 1), x, 0.26, z, { yaw, r: 0.04 }); k.cushion(0.5, 0.14, 0.34, M(0x8f898d, 1), x + Math.sign(x) * 0.72, 0.42, z, { yaw }); for (const a of [-0.7, 0.7]) k.box(0.05, 0.26, 0.6, M(WOOD), x + a, 0, z); k.spot('lie', x + Math.sign(x) * -0.12, z, yaw, ['sleep'], { h: 0.36, weight: -0.4 }) }
    for (const [x, yaw] of [[-1.5, 0.4], [1.4, -0.6]]) k.spot('float', x, h.z + 0.4, yaw, ['swim'], { h: -0.14, weight: -1.4, from: [x, h.z + h.d / 2 + 0.45] })
    for (const x of [-6, 6]) k.plant(x, -4.6, 2.4); k.lamp(-4.9, 1.9, 0.9, { id: 'lamp', stand: 1.9, shade: 0.13, power: 3.5, reach: 8 }); k.spot('stand', 1.6, 2.2, PI, ['drink', 'phone'])
  } },
  garden: { W: 14, D: 12, floor: 0x4a5a34, of: 'grass', surface: 'grass', bed: { loops: { city: 0.6, crickets: 1.2 } }, make(k) {
    k.tree(-4.6, -3.6, 1.3); k.tree(4.4, -4.2, 1.5); k.tree(5.4, -0.8, 1); k.leaves(340, -0.8, 0.34, -4.4, 1.6, 0.16, 0.38, { size: 0.05 }); k.leaves(5200, 0, 0.012, 0, k.W / 2, 0.02, k.D / 2, { size: 0.022, long: 3.4, color: 0x3a5426, box: true }); k.uplight(-3.7, -3); k.uplight(3.6, -3.6); k.box(3.4, 0.22, 0.9, M(0x33251e, 1), -0.8, 0, -4.4, { r: 0.05 })
    for (let i = 0; i < 26; i++) { const x = -2.35 + rnd() * 3.1, z = -4.7 + rnd() * 0.6, h = 0.2 + rnd() * 0.25; k.tube(0.008, h, M(LEAF), x, 0.2, z); k.ball(0.05, M([0xb4566a, 0xc9a24d, 0x8a6fb0, 0xd0c8cc][i % 4], 0.8), x, 0.22 + h, z, 0.7) }
    k.box(1.7, 0.05, 0.42, M(WOOD), 2.2, 0.42, -2.2); k.box(1.7, 0.4, 0.05, M(WOOD), 2.2, 0.5, -2.42); k.legs(1.6, 0.4, 0.42, M(INK), 2.2, -2.2); for (const x of [1.8, 2.6]) k.spot('sit', x, -2.2, 0, ['read', 'phone', 'drink'], { h: 0.47 })
    for (let i = 0; i < 7; i++) k.tube(0.32, 0.03, M(STONE), Math.sin(i) * 0.25, 0, 4.6 - i * 1.15)
    k.tap(-3.4, 0.5, -4.2, { id: 'garden-tap', basin: false, h: 0.18, len: 0.62, reach: 0.12 }); k.box(0.12, 0.52, 0.12, M(DARKWOOD), -3.4, 0, -4.24); k.lamp(0.4, 1.6, -1.1, { id: 'lamp', stand: 1.6, shade: 0.12, power: 4, reach: 9 })
    k.spot('stand', -1.4, -3.55, PI, ['garden']); k.spot('stand', -0.2, -3.55, PI, ['garden']); k.spot('stand', -2.6, 0.6, 1, ['phone', 'drink'])
  } },
  street: { W: 16, D: 14, floor: 0x57545c, of: 'tile', surface: 'concrete', bed: { loops: { city: 1.2, crickets: 0.3 } }, make(k) {
    for (const x of [-5.5, 0, 5.5]) { k.box(1.6, 0.35, 1.6, M(0x5a565e), x, 0, -5); k.tree(x, -5, 1.25) }
    for (const x of [-2.8, 2.8]) { k.lamp(x, 2.9, -3.6, { id: `lamp${x}`, stand: 2.9, shade: 0.18, power: 9, reach: 12, at: [x, 1.4, -3.6] }); k.box(1.7, 0.05, 0.45, M(WOOD), x, 0.42, -2.6); k.box(1.7, 0.4, 0.05, M(WOOD), x, 0.5, -2.84); k.legs(1.6, 0.42, 0.42, M(INK), x, -2.6); for (const a of [-0.4, 0.4]) k.spot('sit', x + a, -2.6, 0, ['phone', 'read', 'drink'], { h: 0.47 }) }
    k.spot('stand', -1, 0.4, 0.7, ['phone', 'drink']); k.spot('stand', 1.2, 1, -1.2, ['phone'])
  } },
}
