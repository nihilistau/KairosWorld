import * as THREE from 'three'
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'
import { glow, makeThing } from './things.js'

// Furniture for places without a model: simple shapes, but everything that would work in life
// works here. The far wall (z = -D/2) and the side walls are furnished; doors are on the near wall.
// Each room in ROOMS gets a Kit and puts in furniture, things to use and spots for people.

const PI = Math.PI
const M = (color, roughness = 0.85, metalness = 0) => new THREE.MeshStandardMaterial({ color, roughness, metalness })
const INK = 0x23212a, WOOD = 0x5a3f30, DARKWOOD = 0x33241f, STONE = 0x77737d, WHITE = 0xb9b5b8, STEEL = 0x8d9098, CLOTH = 0x4a4657, WARM = 0xffc98f, LEAF = 0x35502f

export class Kit {
  constructor(root, W, D) { this.root = root; this.W = W; this.D = D; this.back = -D / 2; this.things = []; this.spots = []; this.blocks = [] }
  add(mesh, x, y, z, yaw = 0) { mesh.position.set(x, y, z); mesh.rotation.y = yaw; mesh.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true }); this.root.add(mesh); return mesh }
  /** A box standing on y. */
  box(w, h, d, m, x, y, z, { yaw = 0, r = 0.02 } = {}) {
    const g = r ? new RoundedBoxGeometry(w, h, d, 2, Math.min(r, w / 2.01, h / 2.01, d / 2.01)) : new THREE.BoxGeometry(w, h, d)
    return this.add(new THREE.Mesh(g, m), x, y + h / 2, z, yaw)
  }
  tube(r, h, m, x, y, z, r2 = r) { return this.add(new THREE.Mesh(new THREE.CylinderGeometry(r2, r, h, 28), m), x, y + h / 2, z) }
  ball(r, m, x, y, z, sy = 1) { const b = this.add(new THREE.Mesh(new THREE.SphereGeometry(r, 22, 16), m), x, y, z); b.scale.y = sy; return b }
  legs(w, d, h, m, x, z) { for (const a of [-1, 1]) for (const b of [-1, 1]) this.box(0.05, h, 0.05, m, x + a * (w / 2 - 0.06), 0, z + b * (d / 2 - 0.06), { r: 0 }) }
  thing(spec) { const t = makeThing(this.root, spec, this.things.length); this.things.push(t); return t }
  spot(kind, x, z, yaw, does = [], more = {}) { this.spots.push({ kind, x, z, yaw, does, ...more }) }

  /** A light with a switch: a table lamp, a pendant, a street lamp. */
  lamp(x, y, z, { id = `lamp-${this.things.length}`, power = 2.2, reach = 6, on = true, shade = 0.12, color = WARM, stand = 0, hang = 0, at, name, off, use = 'lamp' } = {}) {
    const lit = new THREE.MeshStandardMaterial({ color: 0xe9d9c2, roughness: 0.9, emissive: color, emissiveIntensity: 0 })
    if (shade) { const s = this.tube(shade, shade * 1.35, lit, x, y - shade * 0.6, z, shade * 0.68); s.castShadow = false }
    if (stand) { this.tube(0.012, stand, M(INK, 0.5, 0.4), x, y - stand, z); this.tube(0.075, 0.02, M(INK, 0.5, 0.4), x, y - stand, z) }
    if (hang) this.tube(0.006, hang, M(INK), x, y + shade * 0.7, z)
    const l = new THREE.PointLight(color, 0, reach, 1.7); l.position.set(x, y, z); this.root.add(l)
    const halo = glow(color, shade ? shade * 6 : 0.5); halo.position.set(x, y, z); this.root.add(halo)
    let k = on ? 1 : 0
    const show = () => { l.intensity = power * k; lit.emissiveIntensity = 0.9 * k; halo.material.opacity = 0.3 * k }
    show()
    return this.thing({ id, use, at: at || [x, y, z], on, name, off, tick: (t, dt) => { k += ((t.on ? 1 : 0) - k) * (1 - Math.exp(-dt * 12)); show() } })
  }
  /** Doors that swing: fridge, wardrobe, cupboard. `hinge` is -1 for left, 1 for right. */
  door(w, h, m, x, y, z, hinge, angle = 1.75) {
    const g = new THREE.Group(); g.position.set(x + hinge * w / 2, y, z); this.root.add(g)
    const d = new THREE.Mesh(new RoundedBoxGeometry(w - 0.01, h, 0.03, 2, 0.01), m); d.position.set(-hinge * w / 2, h / 2, 0); d.castShadow = d.receiveShadow = true
    const p = new THREE.Mesh(new THREE.BoxGeometry(0.015, Math.min(0.35, h * 0.4), 0.025), M(STEEL, 0.35, 0.7)); p.position.set(-hinge * (w - 0.07), h * 0.52, 0.03)
    g.add(d, p); g.traverse((o) => { o.userData.ghost = true })
    return { set: (u) => { g.rotation.y = hinge * u * angle } }
  }
  counter(x0, x1, z = this.back + 0.31, { d = 0.62, h = 0.9, front = 0x3d3a46, top = STONE } = {}) {
    const w = x1 - x0, x = (x0 + x1) / 2, n = Math.max(1, Math.round(w / 0.55))
    this.box(w, h - 0.14, d - 0.05, M(front, 0.7), x, 0.1, z); this.box(w - 0.04, 0.1, d - 0.12, M(INK), x, 0, z, { r: 0 }); this.box(w + 0.02, 0.04, d, M(top, 0.35), x, h - 0.04, z)
    for (let i = 0; i < n; i++) this.box(0.14, 0.012, 0.02, M(STEEL, 0.35, 0.7), x0 + (i + 0.5) * w / n, h - 0.24, z + d / 2 - 0.01, { r: 0 })
  }
  tap(x, y, z, { id = `tap-${this.things.length}`, use = 'tap', basin = true, h = 0.26, len = 0.24, reach = 0.17, ...more } = {}) {
    const m = M(0xaeb1b8, 0.2, 0.9)
    if (basin) this.box(0.46, 0.012, 0.36, M(0x4c4e55, 0.25, 0.7), x, y - 0.002, z + 0.13)
    this.tube(0.013, h, m, x, y, z); const a = this.tube(0.011, reach, m, x, y + h - reach / 2, z + reach / 2); a.rotation.x = PI / 2
    this.tube(0.013, 0.03, m, x, y + h - 0.03, z + reach); this.box(0.05, 0.012, 0.014, m, x + 0.03, y + h * 0.55, z)
    return this.thing({ id, use, at: [x, y + h * 0.7, z + 0.06], from: [x, y + h - 0.03, z + reach], len, ...more })
  }
  table(w, d, h, x, z, m = M(WOOD, 0.6)) { this.box(w, 0.04, d, m, x, h - 0.04, z); this.legs(w, d, h - 0.04, m, x, z) }
  chair(x, z, yaw, does, m = M(DARKWOOD)) {
    const s = Math.sin(yaw), c = Math.cos(yaw)
    this.box(0.42, 0.05, 0.42, m, x, 0.42, z, { yaw }); this.box(0.42, 0.45, 0.04, m, x - s * 0.2, 0.47, z - c * 0.2, { yaw })
    for (const a of [-0.17, 0.17]) for (const b of [-0.17, 0.17]) this.box(0.035, 0.42, 0.035, m, x + a * c + b * s, 0, z - a * s + b * c, { yaw, r: 0 })
    this.spot('sit', x, z, yaw, does, { h: 0.47 })
  }
  stool(x, z, yaw, does) { this.tube(0.17, 0.05, M(DARKWOOD), x, 0.62, z); this.tube(0.02, 0.62, M(INK, 0.4, 0.6), x, 0, z); this.tube(0.16, 0.02, M(INK, 0.4, 0.6), x, 0, z); this.spot('stool', x, z, yaw, does, { h: 0.67 }) }
  sofa(x, z, yaw, w = 2.1, m = M(CLOTH, 0.95), does = ['tv', 'read', 'phone', 'drink']) {
    const g = new THREE.Group(), put = (a, b, c, px, py, pz) => { const q = new THREE.Mesh(new RoundedBoxGeometry(a, b, c, 3, 0.05), m); q.position.set(px, py, pz); g.add(q) }
    put(w, 0.28, 0.85, 0, 0.2, 0); put(w, 0.5, 0.2, 0, 0.58, -0.34); for (const s of [-1, 1]) put(0.18, 0.5, 0.85, s * (w / 2 - 0.09), 0.33, 0)
    const n = w > 1.6 ? 2 : 1, cw = (w - 0.38) / n
    for (let i = 0; i < n; i++) put(cw - 0.01, 0.14, 0.62, (i - (n - 1) / 2) * cw, 0.39, 0.09)
    this.add(g, x, 0, z, yaw)
    for (let i = 0; i < n; i++) { const o = (i - (n - 1) / 2) * cw; this.spot('sit', x + Math.cos(yaw) * o + Math.sin(yaw) * 0.08, z - Math.sin(yaw) * o + Math.cos(yaw) * 0.08, yaw, does, { h: 0.46 }) }
  }
  shelf(x, z, w = 1.2, h = 2, { yaw = 0, use = true } = {}) {
    const g = new THREE.Group(), m = M(DARKWOOD), put = (a, b, c, px, py, pz) => { const q = new THREE.Mesh(new THREE.BoxGeometry(a, b, c), m); q.position.set(px, py, pz); g.add(q) }
    put(w, h, 0.02, 0, h / 2, -0.14); for (const s of [-1, 1]) put(0.03, h, 0.3, s * w / 2, h / 2, 0)
    const rows = Math.round(h / 0.36), books = []
    for (let r = 0; r <= rows; r++) { const y = Math.min(h - 0.015, r * h / rows + 0.015); put(w, 0.03, 0.3, 0, y, 0); if (r < rows) for (let bx = -w / 2 + 0.04; bx < w / 2 - 0.06;) { const t = 0.022 + rnd() * 0.03, bh = 0.18 + rnd() * 0.1; if (rnd() < 0.88) books.push([bx + t / 2, y + 0.015 + bh / 2, t, bh]); bx += t + 0.002 } }
    const im = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 0.17), M(0xffffff, 0.9), books.length), q = new THREE.Matrix4(), c = new THREE.Color()
    books.forEach(([bx, by, t, bh], i) => { im.setMatrixAt(i, q.makeScale(t, bh, 1).setPosition(bx, by, -0.02)); im.setColorAt(i, c.setHSL(rnd(), 0.25 + rnd() * 0.2, 0.14 + rnd() * 0.24)) })
    g.add(im); this.add(g, x, 0, z, yaw)
    if (use) this.thing({ use: 'book', at: [x + Math.sin(yaw) * 0.15, 1.35, z + Math.cos(yaw) * 0.15], hit: 0.45 })
  }
  plant(x, z, s = 1) {
    this.tube(0.13 * s, 0.26 * s, M(0x4b4148), x, 0, z, 0.17 * s)
    const m = M(LEAF, 0.8), g = new THREE.Group()
    for (let i = 0; i < 9; i++) { const l = new THREE.Mesh(new THREE.SphereGeometry(0.13 * s, 10, 8), m), a = i * 2.4, u = i / 9; l.scale.set(0.45, 1.7, 0.2); l.position.set(Math.cos(a) * 0.13 * s, (0.42 + u * 0.35) * s, Math.sin(a) * 0.13 * s); l.rotation.set(Math.sin(a) * 0.55, -a, -Math.cos(a) * 0.55); g.add(l) }
    this.add(g, x, 0, z)
  }
  tree(x, z, s = 1) { this.tube(0.11 * s, 1.5 * s, M(DARKWOOD), x, 0, z, 0.07 * s); const m = M(LEAF, 0.95); for (const [a, b, c, r] of [[0, 2.1, 0, 0.85], [0.5, 1.75, 0.2, 0.6], [-0.45, 1.85, -0.25, 0.62], [0.05, 2.65, -0.1, 0.55]]) this.ball(r * s, m, x + a * s, b * s, z + c * s, 0.85) }
  rug(w, d, x, z, color = 0x4d3a45) { this.box(w, 0.012, d, M(color, 1), x, 0, z, { r: 0.005 }) }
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
    const screen = new THREE.ShaderMaterial({ uniforms: { t: { value: 0 }, k: { value: 0 } }, vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `uniform float t,k; varying vec2 u; float h(float n){ return fract(sin(n*91.7)*4375.5); }
        void main(){ float s=floor(t/3.7), g=.25+.4*h(s+2.); vec3 a=vec3(h(s),h(s+.3),h(s+.7))*.55+.12, b=a.zxy*.5; vec3 c=mix(b,a,smoothstep(g-.02,g+.02,u.y));
        float x=.3+.4*h(s+5.)+sin(t*.7)*.05; c=mix(c,vec3(.05,.045,.07),smoothstep(.085,.075,length((u-vec2(x,g+.17))*vec2(1.7,1.)))+smoothstep(.13,.12,abs(u.x-x))*step(u.y,g+.1)); gl_FragColor=vec4(mix(vec3(.012),c,k),1.); }` })
    const frame = new THREE.Mesh(new RoundedBoxGeometry(w, h, 0.04, 2, 0.01), M(0x101014, 0.4)), s = new THREE.Mesh(new THREE.PlaneGeometry(w - 0.04, h - 0.04), screen)
    frame.position.y = s.position.y = 0.58 + h / 2; s.position.z = 0.023
    const low = new THREE.Mesh(new RoundedBoxGeometry(w + 0.3, 0.42, 0.4, 2, 0.015), M(DARKWOOD)); low.position.y = 0.22; const neck = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.18, 0.05), M(INK)); neck.position.y = 0.5
    g.add(low, neck, frame, s); this.add(g, x, 0, z, yaw); s.castShadow = false
    const l = new THREE.PointLight(0x9db4ff, 0, 5, 1.6); l.position.set(x + Math.sin(yaw) * 0.5, 0.95, z + Math.cos(yaw) * 0.5); this.root.add(l)
    let k = 0
    this.thing({ id: 'tv', use: 'tv', at: [x + Math.sin(yaw) * 0.05, 0.95, z + Math.cos(yaw) * 0.05], hit: 0.5, tick: (t, dt, c) => { k += ((t.on ? 1 : 0) - k) * (1 - Math.exp(-dt * 9)); screen.uniforms.k.value = k; screen.uniforms.t.value = c; l.intensity = k * (1.5 + Math.sin(c * 7) * 0.12 + Math.sin(Math.floor(c / 3.7) * 9) * 0.5) } })
  }
  candles(x, y, z) {
    const wax = M(0xd8cbb8, 0.6)
    for (const [a, b, h] of [[0, 0, 0.12], [0.07, 0.03, 0.08], [-0.05, 0.05, 0.06]]) { this.tube(0.022, h, wax, x + a, y, z + b); const f = glow(0xffb060, 0.09); f.position.set(x + a, y + h + 0.02, z + b); f.userData.flame = 1; this.root.add(f); (this.flames ||= []).push(f) }
    const mine = this.flames.splice(0), l = new THREE.PointLight(0xffa95c, 0, 3.5, 1.7); l.position.set(x, y + 0.25, z + 0.05); this.root.add(l)
    let k = 0
    this.thing({ use: 'candle', at: [x, y + 0.1, z], tick: (t, dt, c) => { k += ((t.on ? 1 : 0) - k) * (1 - Math.exp(-dt * 6)); mine.forEach((f, i) => { f.material.opacity = k * (0.85 + Math.sin(c * 11 + i * 2) * 0.12); f.scale.set(0.07, 0.12 + Math.sin(c * 9 + i) * 0.01, 1) }); l.intensity = k * (0.9 + Math.sin(c * 13) * 0.06) } })
  }
  water(w, d, x, y, z, color = 0x2c6f86) {
    const m = new THREE.ShaderMaterial({ transparent: true, uniforms: { t: { value: 0 }, c: { value: new THREE.Color(color) } }, vertexShader: 'varying vec3 w; void main(){ vec4 p=modelMatrix*vec4(position,1.); w=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }',
      fragmentShader: `uniform float t; uniform vec3 c; varying vec3 w; float n(vec2 p){ return sin(p.x*3.1+t*.9+sin(p.y*2.3+t*.6))*sin(p.y*3.7-t*.7+sin(p.x*1.9-t*.5)); }
        void main(){ float a=n(w.xz), b=n(w.zx*1.7+3.), l=pow(1.-abs(a+b)*.5,9.); vec3 v=normalize(cameraPosition-w); float f=pow(1.-max(v.y,0.),4.); gl_FragColor=vec4(c*(.55+.12*a)+vec3(.55,.75,.8)*l*.28+vec3(.35,.4,.5)*f*.5, .86); }` })
    const p = new THREE.Mesh(new THREE.PlaneGeometry(w, d), m); p.rotation.x = -PI / 2; p.position.set(x, y, z); p.userData.ghost = true; this.root.add(p)
    return { mesh: p, tick: (c) => { m.uniforms.t.value = c }, dim: (v) => { m.uniforms.c.value.set(color).multiplyScalar(v) } }
  }
}

let seed = 1
const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 }
export const reseed = (id) => { seed = 7; for (const c of id) seed = (seed * 31 + c.charCodeAt(0)) % 2147483646 + 1 }

/** kind -> {W, D, wall, floor, surface, bed, wet, make(kit)}. Sizes are the least a room gets. */
export const ROOMS = {
  kitchen: { W: 5.6, D: 5, wall: 0x6d6a74, floor: 0x3c2f2a, surface: 'tile', bed: { loops: { room: 0.7, fridge: 0.6 } }, make(k) {
    const z = k.back + 0.31, w = k.W / 2
    k.counter(-w + 0.1, w - 1.05); k.box(k.W - 2.4, 0.62, 0.34, M(0x3d3a46, 0.7), -0.55, 1.5, k.back + 0.18)
    k.tap(-w + 0.75, 0.9, z - 0.16, { id: 'sink' })
    const x = -w + 2.35; k.box(0.58, 0.012, 0.5, M(0x17171b, 0.2), x, 0.9, z)
    for (const [a, b] of [[-0.14, -0.11], [0.14, -0.11], [0.14, 0.12]]) k.tube(0.07, 0.008, M(INK, 0.5, 0.4), x + a, 0.912, z + b)
    k.thing({ id: 'stove', use: 'stove', at: [x, 0.95, z + 0.1], from: [x - 0.14, 0.915, z + 0.1], handle: -1.2 })
    k.coffee(w - 1.45, 0.9, z)
    k.box(0.72, 1.85, 0.62, M(0x8b8d95, 0.4, 0.4), w - 0.55, 0, z); k.thing({ id: 'fridge', use: 'open', name: 'Open the fridge', off: 'Close the fridge', said: 'looks in the fridge', at: [w - 0.8, 1.15, z + 0.36], hit: 0.3, part: k.door(0.72, 1.8, M(0x9a9ca4, 0.35, 0.45), w - 0.55, 0.03, z + 0.335, 1, 1.5) })
    k.table(1.7, 0.7, 0.92, 0, 0.1, M(STONE, 0.4)); k.mug(-0.4, 0.92, 0); k.ball(0.17, M(0x6e5a4b, 0.5), 0.45, 0.96, 0.05, 0.35)
    for (const [i, c] of [0x9a3b2a, 0x7f8a3a, 0xb5823a].entries()) k.ball(0.042, M(c, 0.5), 0.4 + i * 0.06, 1.03, 0.04 + (i % 2) * 0.05)
    for (const a of [-0.55, 0.55]) k.stool(a, 0.72, PI, ['drink', 'phone', 'eat'])
    k.lamp(0, 1.95, 0.1, { id: 'lamp', hang: 0.55, shade: 0.17, power: 5, reach: 8 })
    k.spot('stand', x - 0.1, z + 0.62, PI, ['cook'], { starts: 'stove' }); k.spot('stand', -w + 0.75, z + 0.62, PI, ['wash', 'clean'], { starts: 'sink' })
    k.spot('stand', w - 1.45, z + 0.62, PI, ['coffee'], { starts: 'coffee' }); k.spot('stand', -w + 1.5, z + 0.62, PI, ['chop', 'clean'])
  } },
  bathroom: { W: 4.6, D: 4.2, wall: 0x77767f, floor: 0x55525b, surface: 'tile', wet: true, bed: { loops: { room: 0.6 }, echo: 0.34 }, make(k) {
    const z = k.back + 0.27, w = k.W / 2
    k.counter(-0.75, 0.75, z, { d: 0.54, h: 0.86 }); k.tap(0, 0.86, z - 0.14, { id: 'basin' }); k.box(1.3, 0.85, 0.02, new THREE.MeshStandardMaterial({ color: 0x9aa3b5, roughness: 0.08, metalness: 0.95 }), 0, 1.15, k.back + 0.02)
    // Bath along the left wall: a rim round an open tub whose water rises while it runs.
    const m = M(WHITE, 0.25), bx = -w + 0.42, bz = 0.05
    k.box(0.8, 0.12, 1.7, m, bx, 0, bz); for (const s of [-1, 1]) { k.box(0.07, 0.56, 1.7, m, bx + s * 0.37, 0, bz, { r: 0.03 }); k.box(0.8, 0.56, 0.07, m, bx, 0, bz + s * 0.82, { r: 0.03 }) }
    const water = k.water(0.68, 1.58, bx, 0.13, bz, 0x6f94a6); let level = 0; water.mesh.visible = false
    k.tap(bx, 0.56, bz - 0.82, { id: 'bath', use: 'bath', basin: false, h: 0.2, len: 0.55, reach: 0.2, steam: [bx, 0.5, bz], tick: (t, dt, c) => { level = Math.max(0, Math.min(1, level + dt * (t.on ? 1 / 40 : -1 / 60))); water.mesh.visible = level > 0.01; water.mesh.position.y = 0.13 + level * 0.32; water.tick(c) } })
    const glass = new THREE.MeshStandardMaterial({ color: 0xaebccb, roughness: 0.05, transparent: true, opacity: 0.16 }), sx = w - 0.5, sz = k.back + 0.5
    k.box(0.96, 0.05, 0.96, m, sx, 0, sz); const pane = k.box(0.02, 1.95, 0.96, glass, sx - 0.48, 0.05, sz, { r: 0 }); pane.castShadow = false
    k.tube(0.012, 0.3, M(STEEL, 0.2, 0.9), sx, 2.06, sz - 0.28).rotation.x = PI / 2; k.tube(0.1, 0.015, M(STEEL, 0.2, 0.9), sx, 2.03, sz - 0.1)
    k.thing({ id: 'shower', use: 'shower', at: [sx, 1.15, sz - 0.4], from: [sx, 2.02, sz - 0.1], r: 0.15, len: 1.95, hit: 0.35 })
    k.box(0.38, 0.4, 0.5, m, w - 0.45, 0, 0.75, { r: 0.08 }); k.box(0.18, 0.42, 0.42, m, w - 0.14, 0.4, 0.75, { r: 0.04 })
    k.candles(-0.6, 0.86, z); k.box(0.3, 0.09, 0.24, M(0x8a7f86, 1), 0.55, 0.86, z, { r: 0.04 }); k.rug(0.9, 0.55, 0, z + 0.65, 0x5b5662)
    k.spot('stand', 0, z + 0.6, PI, ['wash', 'clean'], { starts: 'basin' }); k.spot('stand', 0.7, 0.3, -2.4, ['phone'])
  } },
  bedroom: { W: 5.6, D: 5, wall: 0x645f6e, floor: 0x3b2c28, surface: 'carpet', bed: { loops: { room: 0.8 } }, make(k) {
    const z = k.back + 1.08, w = k.W / 2
    k.rug(3.2, 2.2, 0, z + 0.45, 0x4a3b4d)
    k.box(1.72, 0.26, 2.08, M(DARKWOOD), 0, 0.04, z); k.box(1.64, 0.2, 2.0, M(0xa49da5, 1), 0, 0.3, z, { r: 0.07 }); k.box(1.7, 0.12, 1.35, M(0x54495f, 1), 0, 0.42, z + 0.35, { r: 0.05 }); k.box(1.8, 1.05, 0.09, M(CLOTH, 0.95), 0, 0.05, k.back + 0.06, { r: 0.04 })
    for (const s of [-1, 1]) { k.box(0.66, 0.15, 0.4, M(0xb8b0b6, 1), s * 0.4, 0.49, k.back + 0.35, { r: 0.07 }); k.box(0.45, 0.48, 0.4, M(DARKWOOD), s * 1.2, 0, k.back + 0.24); k.lamp(s * 1.2, 0.8, k.back + 0.24, { id: s < 0 ? 'lamp-left' : 'lamp-right', stand: 0.32, power: 1.8 }) }
    k.box(1.2, 2.05, 0.55, M(DARKWOOD), w - 0.7, 0, k.back + 0.29); const a = k.door(0.58, 1.95, M(0x40302a), w - 0.99, 0.05, k.back + 0.58, -1), b = k.door(0.58, 1.95, M(0x40302a), w - 0.41, 0.05, k.back + 0.58, 1)
    k.thing({ id: 'wardrobe', use: 'open', name: 'Open the wardrobe', off: 'Close the wardrobe', said: 'opens the wardrobe', at: [w - 0.7, 1.15, k.back + 0.65], hit: 0.35, part: { set: (u) => { a.set(u * 0.85); b.set(u * 0.85) } } })
    k.box(1.1, 0.75, 0.42, M(DARKWOOD), -w + 0.24, 0, 0.5, { yaw: PI / 2 }); k.music(-w + 0.26, 0.75, 0.3); k.plant(-w + 0.35, k.back + 0.35, 1.2)
    for (const s of [-0.42, 0.42]) k.spot('lie', s, k.back + 1.42, 0, ['sleep'], { h: 0.5, weight: -1.2, from: [Math.sign(s) * 1.3, z + 0.3] })
    k.spot('sit', 0.4, z + 0.82, 0, ['phone', 'read', 'drink'], { h: 0.5 }); k.spot('sit', -0.4, z + 0.82, 0, ['read', 'phone'], { h: 0.5 })
    k.spot('stand', w - 0.7, k.back + 1.15, PI, ['fold', 'laundry'], { starts: 'wardrobe', weight: -0.5 }); k.spot('stand', -w + 1.25, 0.9, 0.9, ['dance'], { starts: 'music', weight: -0.9 })
  } },
  lounge: { W: 6, D: 5, wall: 0x67626d, floor: 0x3d2d27, surface: 'wood', bed: { loops: { room: 1 } }, make(k) {
    const w = k.W / 2
    k.rug(2.6, 2.4, -0.4, -0.3); k.sofa(-w + 0.6, -0.3, PI / 2, 2.3); k.tv(w - 0.26, -0.3, -PI / 2, 1.5)
    k.table(0.6, 1.1, 0.38, -w + 1.75, -0.3, M(DARKWOOD, 0.5)); k.mug(-w + 1.7, 0.38, -0.05)
    // The fireplace on the far wall.
    k.box(1.5, 1.15, 0.32, M(0x57525a, 0.9), 0, 0, k.back + 0.16); k.box(0.86, 0.66, 0.02, M(0x0c0a0b, 1), 0, 0.1, k.back + 0.33, { r: 0 }); k.box(1.7, 0.07, 0.42, M(DARKWOOD, 0.6), 0, 1.15, k.back + 0.21)
    for (const [a, r] of [[-0.1, 0.15], [0.12, -0.2]]) { const l = k.tube(0.045, 0.5, M(0x3a261c), a, 0.13 - 0.25 + 0.05, k.back + 0.4); l.rotation.set(0, r, PI / 2) }
    const l = new THREE.PointLight(0xff8a45, 0, 6, 1.6); l.position.set(0, 0.5, k.back + 0.65); k.root.add(l); let f = 0
    k.thing({ id: 'fire', use: 'fire', at: [0, 0.4, k.back + 0.42], from: [0, 0.14, k.back + 0.42], hit: 0.4, tick: (t, dt, c) => { f += ((t.on ? 1 : 0) - f) * (1 - Math.exp(-dt * 1.6)); l.intensity = f * (3 + Math.sin(c * 9) * 0.3 + Math.sin(c * 23) * 0.2) } })
    k.candles(-0.55, 1.22, k.back + 0.2); k.shelf(-1.75, k.back + 0.17, 1.1); k.music(0.55, 1.22, k.back + 0.2)
    k.lamp(w - 0.4, 1.5, k.back + 0.4, { id: 'lamp', stand: 1.48, shade: 0.18, power: 3.2, reach: 7 }); k.plant(1.45, k.back + 0.35, 1.3)
    k.spot('stand', -1.75, k.back + 0.85, PI, ['read', 'browse']); k.spot('stand', 0.75, 0.75, 2.4, ['dance'], { starts: 'music', weight: -0.8 }); k.spot('stand', 0.5, k.back + 1.05, 0.4, ['drink', 'phone'])
  } },
  laundry: { W: 4.6, D: 4.2, wall: 0x73717a, floor: 0x4d4a52, surface: 'tile', bed: { loops: { room: 0.7 }, echo: 0.24 }, make(k) {
    const z = k.back + 0.31, w = k.W / 2, white = M(WHITE, 0.4)
    k.counter(-w + 0.1, 0.2); k.tap(-w + 0.75, 0.9, z - 0.16, { id: 'sink' })
    for (const [i, x] of [0.55, 1.2].entries()) {
      k.box(0.6, 0.88, 0.6, white, x, 0, z); const ring = k.add(new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.025, 12, 36), M(STEEL, 0.3, 0.7)), x, 0.46, z + 0.305)
      const drum = k.add(new THREE.Mesh(new THREE.CircleGeometry(0.16, 36), M(0x14151a, 0.15)), x, 0.46, z + 0.304), load = new THREE.Group(); void ring
      for (let j = 0; j < 7; j++) { const s = new THREE.Mesh(new THREE.CircleGeometry(0.045, 10), M([0x7a4a55, 0x55668a, 0xb3aaa6][j % 3], 1)); s.position.set(Math.cos(j) * 0.09, Math.sin(j * 1.7) * 0.08, 0.002 + j * 0.0004); load.add(s) }
      drum.add(load); let v = 0
      k.thing({ id: i ? 'dryer' : 'washer', use: 'washer', name: i ? 'Start the dryer' : undefined, off: i ? 'Stop the dryer' : undefined, said: i ? 'puts the dryer on' : undefined, level: i ? 0.6 : 1, at: [x, 0.62, z + 0.32], hit: 0.3, tick: (t, dt) => { v += ((t.on ? 1 : 0) - v) * (1 - Math.exp(-dt)); load.rotation.z += v * dt * 5 } })
    }
    k.box(1.3, 0.04, 0.6, M(STONE, 0.4), 0.88, 0.89, z); k.box(0.45, 0.26, 0.34, M(0x7d6a55, 1), -0.35, 0.9, z, { r: 0.05 }); k.box(0.4, 0.1, 0.28, M(0x8a8390, 1), 0.9, 0.93, z, { r: 0.04 })
    k.box(1.6, 0.5, 0.32, M(0x3d3a46), -0.3, 1.55, k.back + 0.17); k.lamp(w - 0.35, 1.7, k.back + 0.1, { id: 'lamp', shade: 0.1, power: 2.5 })
    k.spot('stand', 0.88, z + 0.65, PI, ['fold', 'laundry'], { starts: 'washer' }); k.spot('stand', -0.35, z + 0.65, PI, ['fold', 'laundry']); k.spot('stand', -w + 0.75, z + 0.62, PI, ['wash', 'clean'], { starts: 'sink', weight: -0.5 })
  } },
  garage: { W: 6.6, D: 6.2, wall: 0x5e5d64, floor: 0x4a494e, surface: 'concrete', bed: { loops: { room: 0.7 }, echo: 0.3 }, make(k) {
    const paint = M(0x39465c, 0.25, 0.5), dark = M(0x111216, 0.15), x = -1.35, z = -0.55
    k.box(1.75, 0.5, 4.1, paint, x, 0.3, z, { r: 0.16 }); k.box(1.5, 0.5, 2.1, dark, x, 0.75, z - 0.2, { r: 0.18 }); k.box(1.42, 0.05, 1.7, paint, x, 1.23, z - 0.2, { r: 0.02 })
    for (const a of [-1, 1]) for (const b of [-1.3, 1.3]) { const t = k.tube(0.32, 0.2, M(0x18181b), x + a * 0.8, 0.22, z + b); t.rotation.z = PI / 2 }
    const lit = new THREE.MeshStandardMaterial({ color: 0xcfd4de, emissive: 0xfff1d8, emissiveIntensity: 0 }); for (const a of [-0.6, 0.6]) k.box(0.3, 0.12, 0.05, lit, x + a, 0.55, z + 2.04)
    const beam = new THREE.PointLight(0xfff1d8, 0, 6, 1.6); beam.position.set(x, 0.6, z + 2.5); k.root.add(beam)
    k.thing({ id: 'car', use: 'lamp', name: 'Turn the headlights on', off: 'Turn the headlights off', said: 'flicks the headlights on', saidOff: 'turns the headlights off', at: [x, 0.7, z + 2.05], hit: 0.45, tick: (t) => { lit.emissiveIntensity = t.on ? 2.5 : 0; beam.intensity = t.on ? 5 : 0 } })
    k.table(1.9, 0.6, 0.92, 1.9, k.back + 0.33, M(WOOD)); k.box(1.8, 0.7, 0.03, M(0x3f3d44), 1.9, 1.2, k.back + 0.03)
    for (let i = 0; i < 6; i++) k.box(0.035, 0.22 + (i % 3) * 0.06, 0.03, M(i % 2 ? STEEL : 0x8c3b30, 0.4, 0.4), 1.25 + i * 0.26, 1.4, k.back + 0.06)
    k.box(0.45, 0.2, 0.24, M(0x8c3b30, 0.4, 0.3), 2.4, 0.92, k.back + 0.33); k.thing({ id: 'toolbox', use: 'open', name: 'Open the toolbox', off: 'Close the toolbox', said: 'digs through the toolbox', at: [2.4, 1.1, k.back + 0.4] })
    k.lamp(1.9, 2, k.back + 0.5, { id: 'lamp', shade: 0.16, hang: 0.5, power: 4.5, reach: 8 })
    for (const y of [0, 0.36, 0.7]) k.box(0.5, 0.33, 0.42, M(0x7a6247, 1), k.W / 2 - 0.3, y, 0.2, { yaw: PI / 2, r: 0.01 })
    k.spot('stand', 1.7, k.back + 0.98, PI, ['fix', 'clean']); k.spot('stand', 0.3, -0.6, -PI / 2, ['clean', 'phone'])
  } },
  hall: { W: 5.4, D: 4.8, wall: 0x67636d, floor: 0x3a2b26, surface: 'wood', bed: { loops: { room: 0.8 }, echo: 0.24 }, make(k) {
    const z = k.back + 0.2
    k.rug(Math.min(k.W - 1.6, 5), 1.3, 0, 0.3, 0x4f3540); k.table(1.3, 0.34, 0.8, 0, z, M(DARKWOOD)); k.lamp(-0.42, 1.12, z, { id: 'lamp', stand: 0.32 }); k.box(0.22, 0.05, 0.16, M(0x6a5a4c), 0.25, 0.8, z); k.plant(1.15, k.back + 0.3, 1.4)
    k.box(0.75, 1.1, 0.03, new THREE.MeshStandardMaterial({ color: 0x9aa3b5, roughness: 0.08, metalness: 0.95 }), 0, 1.05, k.back + 0.03)
    k.box(1.1, 0.42, 0.4, M(WOOD), -1.55, 0, k.back + 0.24); k.spot('sit', -1.55, k.back + 0.26, 0, ['phone', 'read'], { h: 0.42 })
    for (const [i, c] of [0x3e4a5e, 0x5e3e45, 0x4a4a42].entries()) k.box(0.3, 0.85, 0.12, M(c, 1), -1.95 + i * 0.36, 0.95, k.back + 0.08, { r: 0.06 })
    k.spot('stand', 0, z + 0.65, PI, ['phone', '']); k.spot('stand', k.W / 2 - 1, 0.6, -PI / 2, ['phone'])
  } },
  spa: { W: 5, D: 4.8, wall: 0x625a64, floor: 0x3a2d28, surface: 'wood', bed: { loops: { room: 0.6 } }, make(k) {
    k.box(0.75, 0.12, 1.95, M(0x7d7079, 0.9), 0, 0.62, -0.5, { r: 0.05 }); k.legs(0.7, 1.7, 0.62, M(WOOD), 0, -0.5); k.box(0.45, 0.09, 0.3, M(0xb8b0b6, 1), 0, 0.74, -1.3, { r: 0.04 })
    k.box(1.7, 0.8, 0.42, M(DARKWOOD), -1, 0, k.back + 0.23); k.candles(-1.5, 0.8, k.back + 0.23); k.candles(-0.4, 0.8, k.back + 0.23); k.music(-0.95, 0.8, k.back + 0.23)
    for (let i = 0; i < 3; i++) k.box(0.34, 0.08, 0.24, M([0x9a8f94, 0x7d7079, 0x9a8f94][i], 1), 1.5, 0.45 + i * 0.08, k.back + 0.3, { r: 0.035 }); k.box(0.6, 0.45, 0.42, M(DARKWOOD), 1.5, 0, k.back + 0.25)
    k.lamp(k.W / 2 - 0.35, 1.45, 0.2, { id: 'lamp', stand: 1.43, shade: 0.16, power: 1.6 }); k.plant(k.back > -9 ? -k.W / 2 + 0.35 : 0, 0.3, 1.3)
    k.spot('lie', 0, -0.35, 0, ['sleep'], { h: 0.74, weight: -1.5, from: [0.75, -0.3] }); k.spot('stand', 1.5, k.back + 0.9, PI, ['fold', 'laundry']); k.spot('stand', -0.95, k.back + 0.85, PI, ['clean'], { starts: 'music' })
  } },
  cafe: { W: 8, D: 6.6, wall: 0x625a60, floor: 0x40302a, surface: 'wood', bed: { loops: { room: 0.8, crowd: 0.8, fridge: 0.3 }, echo: 0.2 }, make(k) {
    const z = k.back + 1.65
    k.counter(-1.9, 1.9, z, { d: 0.6, h: 1.05, front: DARKWOOD, top: WOOD }); k.counter(-2.4, 2.4, k.back + 0.25, { d: 0.5 }); k.coffee(-0.7, 0.9, k.back + 0.25); k.tap(0.6, 0.9, k.back + 0.14, { id: 'sink' })
    for (const y of [1.45, 1.8]) { k.box(3.6, 0.03, 0.22, M(WOOD), 0, y, k.back + 0.13); for (let i = 0; i < 16; i++) k.tube(0.03, 0.12 + (i % 4) * 0.03, M([0x6c7a5a, 0x7a4f3c, 0x9aa0ac, 0x4b5a72][i % 4], 0.25), -1.6 + i * 0.21, y + 0.03, k.back + 0.13, 0.022) }
    for (const [i, c] of [0xa9743c, 0x7a4a2c, 0xc79a5a, 0x8a5a34].entries()) k.ball(0.065, M(c, 0.8), 1 + i * 0.17, 1.09, z, 0.6)
    for (const x of [-1.2, 0, 1.2]) { k.lamp(x, 2, z, { id: `lamp${x}`, shade: 0.13, hang: 0.5, power: 2.4 }); k.stool(x, z + 0.62, PI, ['drink', 'phone', 'eat']) }
    for (const [x, tz] of [[-2.7, 0.9], [0, 1.2], [2.7, 0.9]]) { k.tube(0.03, 0.72, M(INK), x, 0, tz); k.tube(0.36, 0.03, M(WOOD, 0.5), x, 0.72, tz); k.mug(x + 0.12, 0.75, tz); k.chair(x - 0.62, tz, PI / 2, ['drink', 'read', 'phone', 'eat']); k.chair(x + 0.62, tz, -PI / 2, ['phone', 'drink', 'eat']) }
    k.music(2.2, 0.9, k.back + 0.25); k.plant(-k.W / 2 + 0.45, k.back + 0.5, 1.6); k.plant(k.W / 2 - 0.45, k.back + 0.5, 1.6)
    k.spot('stand', -0.7, k.back + 0.92, PI, ['serve', 'coffee'], { starts: 'coffee', weight: -3 }); k.spot('stand', 0.3, k.back + 0.92, 0, ['serve'], { weight: -3 })
  } },
  library: { W: 8, D: 6.6, wall: 0x5f5960, floor: 0x3b2b25, surface: 'carpet', bed: { loops: { room: 1 }, echo: 0.22 }, make(k) {
    for (let x = -k.W / 2 + 0.75; x < k.W / 2 - 0.5; x += 1.36) k.shelf(x, k.back + 0.17, 1.3, 2.2, { use: Math.abs(x) < 2.4 })
    for (const x of [-1.8, 1.8]) {
      k.table(1.9, 0.9, 0.75, x, 0.1); k.lamp(x, 1.06, 0.1, { id: `lamp${x}`, stand: 0.31, color: 0xd6f0b0, power: 2 }); k.box(0.2, 0.03, 0.26, M(0x6b3d3a), x - 0.5, 0.75, 0.2, { yaw: 0.3 }); k.box(0.22, 0.05, 0.28, M(0x3c4f63), x + 0.45, 0.75, -0.05, { yaw: -0.2 })
      for (const a of [-0.45, 0.45]) { k.chair(x + a, 0.85, PI, ['read', 'phone']); k.chair(x + a, -0.65, 0, ['read']) }
    }
    k.spot('stand', -0.6, k.back + 0.85, PI, ['browse', 'read']); k.spot('stand', 1.9, k.back + 0.85, PI, ['browse', 'read'])
  } },
  shop: { W: 9, D: 7, wall: 0x6f6b74, floor: 0x5a565e, surface: 'tile', bed: { loops: { room: 0.6, crowd: 1 }, echo: 0.36 }, make(k) {
    k.counter(1.8, 3.6, k.back + 1.3, { d: 0.6, h: 1, front: 0x4a4550 }); k.box(0.3, 0.24, 0.05, M(INK), 2.4, 1.02, k.back + 1.3)
    for (const x of [-3, -1, 1]) { k.tube(0.02, 1.4, M(STEEL, 0.3, 0.8), x - 0.6, 0, -0.4); k.tube(0.02, 1.4, M(STEEL, 0.3, 0.8), x + 0.6, 0, -0.4); k.box(1.2, 0.03, 0.03, M(STEEL, 0.3, 0.8), x, 1.4, -0.4); for (let i = 0; i < 8; i++) k.box(0.05, 0.75, 0.36, M(new THREE.Color().setHSL(rnd(), 0.22, 0.2 + rnd() * 0.25), 1), x - 0.5 + i * 0.14, 0.62, -0.4, { r: 0.02 }); k.spot('stand', x, 0.35, PI, ['browse']) }
    for (const x of [-3.2, -1.7, -0.2]) { k.box(1.3, 0.04, 0.35, M(WOOD), x, 1.1, k.back + 0.2); k.box(1.3, 0.04, 0.35, M(WOOD), x, 1.6, k.back + 0.2); for (let i = 0; i < 4; i++) k.box(0.2, 0.18, 0.14, M(new THREE.Color().setHSL(rnd(), 0.25, 0.35), 0.8), x - 0.45 + i * 0.3, i % 2 ? 1.14 : 1.64, k.back + 0.2, { r: 0.03 }) }
    k.box(1.6, 0.42, 0.5, M(CLOTH), 0, 0, 1.6, { r: 0.06 }); k.spot('sit', -0.4, 1.6, 0, ['phone', 'drink'], { h: 0.42 }); k.spot('sit', 0.4, 1.6, 0, ['phone'], { h: 0.42 })
    k.lamp(2.7, 2.05, k.back + 1.3, { id: 'lamp', shade: 0.15, hang: 0.45, power: 4, reach: 8 }); k.plant(k.W / 2 - 0.5, 0.4, 1.8); k.plant(-k.W / 2 + 0.5, 1, 1.8)
    k.spot('stand', 2.9, k.back + 0.75, 0, ['serve'], { weight: -3 }); k.spot('stand', -1.7, k.back + 0.9, PI, ['browse'])
  } },
  // -- outside --
  patio: { W: 12, D: 10, floor: 0x4a3a31, surface: 'deck', bed: { loops: { city: 0.8, crickets: 0.8 } }, make(k) {
    for (let x = -k.W / 2 + 0.3; x < k.W / 2; x += 0.3) k.box(0.012, 0.004, k.D, M(0x2a201b), x, 0, 0, { r: 0 })
    k.table(1.9, 0.95, 0.74, 0, -1.2); for (const x of [-0.5, 0.5]) { k.chair(x, -0.42, PI, ['drink', 'eat', 'phone']); k.chair(x, -1.98, 0, ['drink', 'eat', 'read']) }
    k.candles(0, 0.74, -1.2); k.sofa(-3.6, -2.2, PI / 2, 2, M(0x5a5560), ['drink', 'phone', 'read']); for (const [x, z] of [[-4.6, -4], [4.6, -4], [4.8, 1], [-4.8, 1.4]]) k.plant(x, z, 2)
    const bulbs = new THREE.MeshStandardMaterial({ color: 0xffe2b8, emissive: 0xffc27a, emissiveIntensity: 1.6 }), l = new THREE.PointLight(WARM, 5, 9, 1.6); l.position.set(0, 2.4, -1.4); k.root.add(l)
    for (const x of [-4, 4]) for (const z of [-4, 1.4]) k.box(0.09, 2.7, 0.09, M(DARKWOOD), x, 0, z); for (const z of [-4, -1.3, 1.4]) for (let i = 0; i <= 16; i++) { const u = i / 16 * 2 - 1; const b = k.ball(0.035, bulbs, u * 4, 2.3 + u * u * 0.35, z); b.castShadow = false }
    k.thing({ id: 'lights', use: 'lamp', name: 'Turn the string lights on', off: 'Turn the string lights off', said: 'turns the string lights on', saidOff: 'turns the string lights off', on: true, at: [4, 1.3, 1.4], tick: (t) => { bulbs.emissiveIntensity = t.on ? 1.6 : 0; l.intensity = t.on ? 5 : 0 } })
    k.music(3.4, 0.45, -3.6); k.box(0.5, 0.45, 0.4, M(DARKWOOD), 3.4, 0, -3.6); k.spot('stand', 2.4, -2.6, -2.4, ['dance', 'drink'], { weight: -0.6 }); k.spot('stand', -1.8, 1, 2.6, ['drink', 'phone'])
  } },
  bbq: { W: 12, D: 10, floor: 0x55525a, surface: 'concrete', bed: { loops: { city: 0.7, crickets: 1 } }, make(k) {
    const z = -3.2
    k.counter(-2, 0.1, z, { d: 0.7, front: 0x4b4750 }); k.counter(1.1, 2.4, z, { d: 0.7, front: 0x4b4750 }); k.box(1, 0.86, 0.66, M(STEEL, 0.35, 0.7), 0.6, 0, z); for (let i = 0; i < 12; i++) k.box(0.015, 0.012, 0.5, M(INK, 0.4, 0.7), 0.2 + i * 0.072, 0.87, z, { r: 0 })
    for (const [i, a] of [0.32, 0.55, 0.8].entries()) k.box(0.13, 0.03, 0.09, M([0x6a3423, 0x7a3f28, 0x5a2d1f][i], 0.7), a, 0.884, z + 0.06, { r: 0.012, yaw: i })
    k.thing({ id: 'grill', use: 'bbq', at: [0.6, 0.98, z + 0.2], from: [0.6, 0.86, z], r: 0.4, hit: 0.35 }); k.tap(1.7, 0.9, z - 0.2, { id: 'sink' })
    k.table(2, 0.8, 0.74, -0.2, 0.2, M(WOOD)); for (const [bz, yaw] of [[-0.55, 0], [0.95, PI]]) { k.box(1.9, 0.05, 0.32, M(WOOD), -0.2, 0.42, bz); k.legs(1.8, 0.3, 0.42, M(WOOD), -0.2, bz); for (const x of [-0.5, 0.5]) k.spot('sit', -0.2 + x, bz, yaw, ['drink', 'eat', 'phone'], { h: 0.47 }) }
    k.lamp(-1.4, 2.1, z - 0.1, { id: 'lamp', stand: 1.2, shade: 0.14, power: 4.5, reach: 9 }); k.candles(-0.2, 0.74, 0.2); for (const x of [-4.4, 4.4]) k.tree(x, -3.4, 1.1)
    k.spot('stand', 0.5, z + 0.75, PI, ['cook'], { starts: 'grill' }); k.spot('stand', -1.2, z + 0.75, PI, ['chop']); k.spot('stand', 2.6, -1, -1.6, ['drink', 'phone'])
  } },
  pool: { W: 14, D: 12, floor: 0x6b6770, surface: 'tile', wet: true, hole: { x: 0, z: -1.6, w: 7, d: 4 }, bed: { loops: { pool: 1, crickets: 0.6, city: 0.5 } }, make(k) {
    const h = { x: 0, z: -1.6, w: 7, d: 4 }, tile = M(0x4f8f9f, 0.4)
    k.box(h.w, 0.1, h.d, tile, h.x, -1.5, h.z, { r: 0 }); for (const s of [-1, 1]) { k.box(h.w, 1.45, 0.1, tile, h.x, -1.46, h.z + s * (h.d / 2 + 0.04), { r: 0 }); k.box(0.1, 1.45, h.d, tile, h.x + s * (h.w / 2 + 0.04), -1.46, h.z, { r: 0 }) }
    const w = k.water(h.w, h.d, h.x, -0.14, h.z); k.dim = w.dim; const l = new THREE.PointLight(0x7fe0ff, 5, 7, 1.5); l.position.set(0, 0.35, h.z); k.root.add(l)
    k.blocks.push({ minX: h.x - h.w / 2, maxX: h.x + h.w / 2, minZ: h.z - h.d / 2, maxZ: h.z + h.d / 2 })
    k.thing({ id: 'water', use: 'splash', at: [0, 0, h.z + h.d / 2 - 0.15], hit: 0.4, tick: (t, dt, c) => w.tick(c) })
    k.thing({ id: 'pool-lights', use: 'lamp', name: 'Turn the pool lights on', off: 'Turn the pool lights off', said: 'turns the pool lights on', saidOff: 'turns the pool lights off', on: true, at: [4.3, 0.75, 1.3], tick: (t) => { l.intensity = t.on ? 5 : 0 } }); k.box(0.16, 0.8, 0.16, M(INK), 4.3, 0, 1.3)
    for (const x of [-4.9, 4.9]) for (const z of [-2.6, -0.8]) { const yaw = x < 0 ? PI / 2 : -PI / 2; k.box(0.66, 0.1, 1.9, M(0x9a9296, 1), x, 0.26, z, { yaw, r: 0.04 }); for (const a of [-0.7, 0.7]) k.box(0.05, 0.26, 0.6, M(WOOD), x + a, 0, z); k.spot('lie', x + Math.sign(x) * -0.12, z, yaw, ['sleep'], { h: 0.36, weight: -0.4 }) }
    for (const [x, yaw] of [[-1.5, 0.4], [1.4, -0.6]]) k.spot('float', x, h.z + 0.4, yaw, ['swim'], { h: -0.14, weight: -1.4, from: [x, h.z + h.d / 2 + 0.45] })
    for (const x of [-6, 6]) k.plant(x, -4.6, 2.4); k.lamp(-4.9, 1.9, 0.9, { id: 'lamp', stand: 1.9, shade: 0.13, power: 3.5, reach: 8 }); k.spot('stand', 1.6, 2.2, PI, ['drink', 'phone'])
  } },
  garden: { W: 14, D: 12, floor: 0x2f3f2a, surface: 'grass', bed: { loops: { city: 0.6, crickets: 1.2 } }, make(k) {
    k.tree(-4.6, -3.6, 1.3); k.tree(4.4, -4.2, 1.5); k.tree(5.4, -0.8, 1); k.box(3.4, 0.22, 0.9, M(0x33251e, 1), -0.8, 0, -4.4, { r: 0.05 })
    for (let i = 0; i < 26; i++) { const x = -2.35 + rnd() * 3.1, z = -4.7 + rnd() * 0.6, h = 0.2 + rnd() * 0.25; k.tube(0.008, h, M(LEAF), x, 0.2, z); k.ball(0.05, M([0xb4566a, 0xc9a24d, 0x8a6fb0, 0xd0c8cc][i % 4], 0.8), x, 0.22 + h, z, 0.7) }
    k.box(1.7, 0.05, 0.42, M(WOOD), 2.2, 0.42, -2.2); k.box(1.7, 0.4, 0.05, M(WOOD), 2.2, 0.5, -2.42); k.legs(1.6, 0.4, 0.42, M(INK), 2.2, -2.2); for (const x of [1.8, 2.6]) k.spot('sit', x, -2.2, 0, ['read', 'phone', 'drink'], { h: 0.47 })
    for (let i = 0; i < 7; i++) k.tube(0.32, 0.03, M(STONE), Math.sin(i) * 0.25, 0, 4.6 - i * 1.15)
    k.tap(-3.4, 0.5, -4.2, { id: 'garden-tap', basin: false, h: 0.18, len: 0.62, reach: 0.12 }); k.box(0.12, 0.52, 0.12, M(DARKWOOD), -3.4, 0, -4.24); k.lamp(0.4, 1.6, -1.1, { id: 'lamp', stand: 1.6, shade: 0.12, power: 4, reach: 9 })
    k.spot('stand', -1.4, -3.55, PI, ['garden']); k.spot('stand', -0.2, -3.55, PI, ['garden']); k.spot('stand', -2.6, 0.6, 1, ['phone', 'drink'])
  } },
  street: { W: 16, D: 14, floor: 0x3f3e45, surface: 'concrete', bed: { loops: { city: 1.2, crickets: 0.3 } }, make(k) {
    for (let x = -7; x < 8; x += 2) k.box(0.02, 0.004, k.D, M(0x2b2a30), x, 0, 0, { r: 0 }); for (let z = -6; z < 7; z += 2) k.box(k.W, 0.004, 0.02, M(0x2b2a30), 0, 0, z, { r: 0 })
    for (const x of [-5.5, 0, 5.5]) { k.box(1.6, 0.35, 1.6, M(0x5a565e), x, 0, -5); k.tree(x, -5, 1.25) }
    for (const x of [-2.8, 2.8]) { k.lamp(x, 2.9, -3.6, { id: `lamp${x}`, stand: 2.9, shade: 0.18, power: 9, reach: 12, at: [x, 1.4, -3.6] }); k.box(1.7, 0.05, 0.45, M(WOOD), x, 0.42, -2.6); k.box(1.7, 0.4, 0.05, M(WOOD), x, 0.5, -2.84); k.legs(1.6, 0.42, 0.42, M(INK), x, -2.6); for (const a of [-0.4, 0.4]) k.spot('sit', x + a, -2.6, 0, ['phone', 'read', 'drink'], { h: 0.47 }) }
    k.spot('stand', -1, 0.4, 0.7, ['phone', 'drink']); k.spot('stand', 1.2, 1, -1.2, ['phone'])
  } },
}
