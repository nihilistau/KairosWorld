import * as THREE from 'three'
import { disposePlace, loadPlace } from '../world3d/place.js'
import { activity } from './acting.js'
import { clipNear } from './doors.js'
import { Kit, reseed } from './furnish.js'
import { HOUSE } from './house.js'
import { daylight, isOutside, roomKind } from './kinds.js'
import { buildGrid, isOpen } from './nav.js'
import { makePlace, triangles } from './place.js'
import { skyDome } from './render/sky.js'
import { made } from './render/surfaces.js'
import { makeThing } from './things.js'

// A hand-made model as a place to be in. The model brings its look, with its light baked in; the ways
// out, spots and things to use come from its own marks (extras.kw), then from house.js, then from
// what can be worked out. Everything else in the game treats it like any other place.

const YAW = { '-x': Math.PI / 2, '+x': -Math.PI / 2, '-z': 0, '+z': Math.PI }
const R = Math.PI / 180
// Leaves give way when you walk into them; what stands far off or only glows is not in the way either.
const SOFT = /leaf|leaves|frond|palm|grass|tuft|foliage|flower|cane|strap|frangipani|drawn-grass|glint|glow|pool-|steam|halo|ripple/i
const AIR = new Set(['backdrop', 'flame', 'steam', 'rainglass'])
const dark = new THREE.DataTexture(new Uint8Array([6, 6, 9, 255]), 1, 1); dark.needsUpdate = true

/** Take the triangles inside a box out of the model and hang them on `pivot`: a door's leaf, usually. */
function cutOut(group, box, pivot, keep) {
  const v = new THREE.Vector3(), whole = new THREE.Box3(), inv = pivot.matrixWorld.clone().invert()
  let n = 0
  group.traverse((o) => {
    if (!o.isMesh || o.userData.part || keep.test(o.material.name) || !o.geometry.index) return
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox()
    if (!whole.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld).intersectsBox(box)) return
    const p = o.geometry.attributes.position, ix = o.geometry.index, inside = new Uint8Array(p.count), out = [], rest = []
    for (let i = 0; i < p.count; i++) inside[i] = box.containsPoint(v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld)) ? 1 : 0
    for (let i = 0; i < ix.count; i += 3) { const a = ix.getX(i), b = ix.getX(i + 1), c = ix.getX(i + 2); (inside[a] && inside[b] && inside[c] ? out : rest).push(a, b, c) }
    if (!out.length) return
    const g = new THREE.BufferGeometry()
    for (const [k, a] of Object.entries(o.geometry.attributes)) g.setAttribute(k, a)
    g.setIndex(out); o.geometry.setIndex(rest)
    const m = new THREE.Mesh(g, o.material); m.userData = { ...o.userData, part: true }
    m.matrixAutoUpdate = false; m.matrix.multiplyMatrices(inv, o.matrixWorld)
    pivot.add(m); n += out.length / 3
  })
  return n
}

/** What the model says about itself: nodes with extras.kw. */
function marks(group) {
  const out = { parts: {}, exits: {}, uses: [] }, p = new THREE.Vector3(), f = new THREE.Vector3()
  group.traverse((o) => {
    const k = o.userData.kw
    if (!k) return
    o.getWorldPosition(p); f.set(0, 0, 1).transformDirection(o.matrixWorld)
    if (k.motion) {
      const axis = Array.isArray(k.axis) ? new THREE.Vector3(...k.axis) : new THREE.Vector3(+(k.axis === 'x'), +(k.axis === 'y' || !k.axis), +(k.axis === 'z')), at = o.position.clone(), q = o.quaternion.clone(), from = k.closed || 0, turn = new THREE.Quaternion(), by = new THREE.Vector3()
      out.parts[k.part] = { node: o, set: (u) => { const a = from + (k.amount - from) * u; if (k.motion === 'hinge' || k.motion === 'turn') o.quaternion.copy(q).multiply(turn.setFromAxisAngle(axis, a)); else o.position.copy(at).add(by.copy(axis).multiplyScalar(a).applyQuaternion(q)) } }
      out.parts[k.part].set(0)
    } else if (k.exit) out.exits[k.exit] = { at: { x: p.x, y: p.y, z: p.z, yaw: Math.atan2(f.x, f.z) }, part: k.part, size: k.size }
    else if (k.use) out.uses.push({ use: k.use, id: k.part || k.use, at: p.toArray(), part: k.part, name: k.name })
  })
  return out
}

// A door for a way out nobody has placed: somewhere along the walls with floor in front of it, as far
// from the others as it can be.
function findDoor(grid, size, taken) {
  let best = null, far = -1
  for (const [wall, len, half] of [['-x', size[1], size[0] / 2], ['+x', size[1], size[0] / 2], ['-z', size[0], size[1] / 2], ['+z', size[0], size[1] / 2]]) for (let s = -len / 2 + 0.7; s <= len / 2 - 0.7; s += 0.3) {
    const yaw = YAW[wall], sg = wall[0] === '-' ? -1 : 1, [x, z] = wall[1] === 'x' ? [sg * half, s] : [s, sg * half], c = Math.cos(yaw), n = Math.sin(yaw)
    if (![[-0.35, 0.5], [0, 0.5], [0.35, 0.5], [0, 0.9]].every(([a, b]) => isOpen(grid, x + c * a + n * b, z - n * a + c * b))) continue
    const d = Math.min(9, ...taken.map((t) => Math.hypot(t.x - x, t.z - z)))
    if (d > far + 0.01) { far = d; best = { x, y: 0, z, yaw } }
  }
  return best
}

// The lamps the light was baked with, for what is not baked: people, doors and small things.
function lampsFrom(info, root, out) {
  const all = info.lights || [], own = all.filter((l) => /people/.test(l.name)), rank = (l) => l.watts * (l.type === 'area' ? 0.5 : l.cone ? 0.8 : 1) / (1 + 0.04 * (l.at[0] ** 2 + l.at[2] ** 2))
  const list = (own.length ? [...own, ...all.filter((l) => /^sky/.test(l.name))] : all.filter((l) => l.at[1] > 0.4)).sort((a, b) => rank(b) - rank(a)).slice(0, 6)
  return list.map((l, i) => {
    const c = new THREE.Color(...l.color), reach = out ? 14 : 9
    // A lamp's own cone, a panel facing down or in as a wide soft one.
    const q = l.dir ? new THREE.SpotLight(c, l.watts / (4 * Math.PI), reach, Math.min((l.cone || 2.4) / 2, 1.45), l.soft ?? 1, 2) : new THREE.PointLight(c, l.watts / (4 * Math.PI) * (l.type === 'area' ? 0.8 : 1), reach, 2)
    q.position.set(...l.at); root.add(q)
    if (l.dir) { q.target.position.set(...l.at).add(new THREE.Vector3(...l.dir)); root.add(q.target) }
    q.castShadow = i < 3
    if (q.castShadow) { q.shadow.mapSize.set(512, 512); q.shadow.camera.near = 0.08; q.shadow.bias = -0.004; q.shadow.normalBias = 0.03; q.shadow.radius = 5 }
    q.userData.full = q.intensity
    return q
  })
}

// Board fence and hedge along the sides the model leaves open, with gaps where the ways out are.
function closeOff(kit, edges, exits) {
  const board = made(0x2f231e, 0.75, 0, 'deck'), post = made(0x1b1513, 0.7, 0, 'wood'), leaf = made(0x141d10, 1, 0, 'leaf')
  for (const [wall, [a, b, at]] of Object.entries(edges)) {
    const x = wall[1] === 'x', s = wall[0] === '-' ? -1 : 1, put = (u, d) => (x ? [s * (at + d), u] : [u, s * (at + d)]), yaw = x ? Math.PI / 2 : 0
    const gaps = exits.filter((e) => e.wall === wall).map((e) => [x ? e.at.z : e.at.x, (e.size?.[0] || 2.4) / 2]).sort((p, q) => p[0] - q[0])
    let from = a
    for (const [g, half] of [...gaps, [b + 9, 9]]) {
      const to = Math.min(b, g - half), len = to - from, mid = (from + to) / 2
      if (len > 0.25) {
        const [fx, fz] = put(mid, 0.34), [hx, hz] = put(mid, 0.06)
        kit.box(len, 1.8, 0.04, board, fx, 0, fz, { yaw, r: 0 })
        for (let u = from; u <= to + 0.01; u += len / Math.max(1, Math.round(len / 2))) { const [px, pz] = put(u, 0.3); kit.box(0.09, 1.9, 0.09, post, px, 0, pz) }
        kit.box(len, 0.62, 0.3, leaf, hx, 0, hz, { yaw, r: 0.1 }); kit.leaves(Math.round(len * 170), hx, 0.4, hz, x ? 0.24 : len / 2, 0.42, x ? len / 2 : 0.24, { size: 0.06, box: true })
      }
      from = g + half
    }
  }
}

export async function modelPlace({ id, name, kind = 'room', url, info, exits = [], now = '', sky = null }) {
  const about = HOUSE[id] || {}, what = roomKind({ id, name, kind }), outside = about.out ?? (isOutside(what) || !!info.plan?.open), time = { value: 0 }
  const model = await loadPlace(url, info, { time }), root = new THREE.Group(), U = model.uniforms, [W, D] = info.size || [6, 6]
  root.add(model.group); root.updateMatrixWorld(true)
  model.group.traverse((o) => {
    if (!o.isMesh && !o.isSprite) return
    const m = o.material, fx = o.userData.tags?.fx
    // One picture is made from many here, so edges need no help from the graphics card's own smoothing.
    m.alphaToCoverage = false
    o.receiveShadow = !!m.userData.baked; o.castShadow = false
    if (m.isShaderMaterial || o.isSprite || AIR.has(fx)) o.userData.ghost = true
    // Outside, the sky is the world's own and follows its clock.
    if (outside && fx === 'backdrop') o.visible = false
  })
  U.uReflect.value = dark
  const said = marks(model.group)

  // Ways out.
  const solid = (o) => !SOFT.test(o.material.name) && !AIR.has(o.userData.tags?.fx) && !o.userData.ghost && !o.userData.part
  const wallAt = (wall, at, edge) => { const x = wall[1] === 'x', e = edge ?? (wall[0] === '-' ? -1 : 1) * (x ? W : D) / 2; return x ? { x: e, z: at } : { x: at, z: e } }
  const list = [], later = [], spare = [...(about.ways || [])]
  for (const e of exits) {
    const mark = said.exits[e.to], h = about.exits?.[e.to] || spare.shift()
    if (mark) list.push({ ...e, at: mark.at, size: mark.size, part: said.parts[mark.part] || null, kind: mark.part ? e.kind : outside ? 'path' : 'open' })
    else if (h) {
      const yaw = YAW[h.wall], at = { ...wallAt(h.wall, h.at, h.edge), y: h.y || 0, yaw }, n = 0.013
      at.x += Math.sin(yaw) * n; at.z += Math.cos(yaw) * n
      list.push({ ...e, wall: h.wall, at, size: h.size, kind: h.kind || (h.size ? 'hinge' : 'path'), look: h.glass ? { glass: true } : {}, leaf: h.leaf })
    } else later.push(e)
  }
  const tris = triangles([root], (o) => !solid(o)), B = about.bounds, bounds = B ? { minX: B[0], maxX: B[1], minZ: B[2], maxZ: B[3] } : { minX: -W / 2 - 0.1, maxX: W / 2 + 0.1, minZ: -D / 2 - 0.1, maxZ: D / 2 + 0.1 }
  for (const e of [...list]) { bounds.minX = Math.min(bounds.minX, e.at.x - 0.65); bounds.maxX = Math.max(bounds.maxX, e.at.x + 0.65); bounds.minZ = Math.min(bounds.minZ, e.at.z - 0.65); bounds.maxZ = Math.max(bounds.maxZ, e.at.z + 0.65) }
  if (later.length) {
    const grid = buildGrid(tris, bounds)
    for (const e of later) { const at = findDoor(grid, [W, D], list.map((q) => q.at)); if (at) list.push({ ...e, at, kind: outside ? 'path' : 'hinge' }) }
  }
  for (const e of list) {
    if (!e.leaf) continue
    // The model's own door: everything in the doorway's thickness, but not its frame or the wall.
    const [w, h] = e.size, s = Math.sin(e.at.yaw), c = Math.cos(e.at.yaw), pivot = new THREE.Group(), q = new THREE.Vector3(e.at.x, e.at.y, e.at.z), box = new THREE.Box3()
    for (const a of [-1, 1]) for (const d of [-0.07, 0.13]) box.expandByPoint(new THREE.Vector3(q.x + c * a * (w / 2 + 0.025) + s * d, q.y - 0.02, q.z - s * a * (w / 2 + 0.025) + c * d))
    box.max.y = q.y + h + 0.03
    pivot.position.set(q.x + c * e.leaf * w / 2, q.y, q.z - s * e.leaf * w / 2); pivot.rotation.y = e.at.yaw; root.add(pivot); pivot.updateMatrixWorld(true)
    if (cutOut(model.group, box, pivot, /trim|wall|floor|skirt|plaster|frame/i) < 2) { pivot.removeFromParent(); continue }
    e.part = { node: pivot, set: (u) => { pivot.rotation.y = e.at.yaw + e.leaf * 1.62 * u } }
  }

  // What the model leaves open is closed off here.
  reseed(id)
  const extra = new THREE.Group(), kit = new Kit(extra, W, D, sky); root.add(extra)
  if (about.edges) closeOff(kit, about.edges, list)
  for (const [x0, x1, z] of about.ends || []) kit.box(x1 - x0, 3.1, 0.12, made(0x4b464c, 0.9, 0, 'plaster'), (x0 + x1) / 2, 0, z + 0.06, { r: 0 })
  kit.merge()

  // Where people can be: the model's own list, with what house.js changes.
  const spots = [], change = { ...about.spots }
  for (const s of info.spots || []) {
    const c = change[s.id]; delete change[s.id]
    if (c === null) continue
    const h = s.at[1], pose = s.pose || 'stand', does = [...new Set((s.for || []).map(activity).filter(Boolean))]
    spots.push({ kind: pose === 'sit' ? (h > 0.58 ? 'stool' : 'sit') : pose === 'lean' ? 'lean' : pose === 'swim' ? 'float' : /recline|lounge/.test(pose) ? 'recline' : pose === 'lie' ? 'lie' : 'stand', x: s.at[0], z: s.at[2], yaw: (s.yaw || 0) * R, does: does.length ? does : ['phone', ''], ...(h > 0.2 ? { h } : {}), id: s.id, ...c })
  }
  for (const [k, c] of Object.entries(change)) if (c?.kind) spots.push({ id: k, does: [''], ...c })

  const things = [], uses = [...said.uses.map((u) => ({ ...u, part: said.parts[u.part] })), ...(about.things || []).filter((t) => !said.uses.some((u) => u.use === t.use))]
  uses.forEach((s, i) => { const t = makeThing(root, s, i); if (t) things.push(t) })
  const lamps = lampsFrom(info, root, outside)
  // One switch for the room's lamps: down low, or up as they were painted.
  let k = 1
  if (about.light) things.push(makeThing(root, { id: 'lights', use: 'lamp', at: about.light, on: true, name: 'Turn the lights up', off: 'Turn the lights down', tick: (t, dt) => {
    const to = t.on ? 1 : 0; if (Math.abs(to - k) < 1e-3 && k === to) return
    k += (to - k) * (1 - Math.exp(-dt * 7)); if (Math.abs(to - k) < 2e-3) k = to
    U.uGain.value = 0.16 + 0.84 * k; for (const l of lamps) l.intensity = l.userData.full * (0.1 + 0.9 * k)
  } }))
  if (about.screen) things.push(screen(root, about.screen))

  const spawn = about.spawn || [0, 0, 0]
  const place = makePlace({
    id, name, root, exits: list, spots, things, tris, bounds, spawn: { at: [spawn[0], spawn[1]], yaw: spawn[2] }, bed: about.bed || { loops: outside ? { rainOutside: 0.5, city: 0.7 } : { room: 0.8 }, echo: outside ? 0.02 : 0.16 },
    surface: about.surface || (outside ? 'concrete' : 'wood'), wet: !!about.wet, steps: about.steps, blocks: [...(about.blocks || []), ...(outside ? [] : [[-W, -W / 2, -D, D], [W / 2, W, -D, D], [-W, W, -D, -D / 2], [-W, W, D / 2, D]])].map(([minX, maxX, minZ, maxZ]) => ({ minX, maxX, minZ, maxZ })),
  })
  for (const e of place.exits) if (e.part?.node) e.group.attach(e.part.node)
  const H = 2.65
  Object.assign(place, {
    model, lamps, ticks: [(t) => { time.value = t }], probe: info.probe || [0, 1.5, 0], walls: outside ? null : { min: [-W / 2, 0, -D / 2], max: [W / 2, H, D / 2] },
    air: outside ? { lamp: 0.004, fog: 0.004, fall: 0.25, rain: info.rain ? 0 : 1, start: 8, color: new THREE.Color(0x15131c) } : { lamp: 0.001 }, look: { fill: 1 }, wetness: 0,
  })
  if (sky) root.add(skyDome(sky))
  if (outside) {
    place.daylight = new THREE.Vector3()
    place.clock = (iso) => { const { day, gold } = daylight(iso), C = (n, d, g) => new THREE.Color(n).lerp(new THREE.Color(d), day).lerp(new THREE.Color(g), gold * 0.7); place.air.color.copy(C(0x15131c, 0x7d818c, 0x5a3d42)); const c = new THREE.Color(0xdfe4ee).lerp(new THREE.Color(0xe0a78c), gold * 0.6).multiplyScalar(3 * day); place.daylight.set(c.r, c.g, c.b); return day }
    place.clock(now)
  }
  if (model.wet.length) { const b = new THREE.Box3().setFromObject(model.wet[0]); model.level = info.waterLevel ?? b.max.y }
  return place
}

/** The television: dark glass until it is on, then moving light. */
function screen(root, { x, y, z, yaw, w, h }) {
  const mat = new THREE.ShaderMaterial({ uniforms: { t: { value: 0 }, k: { value: 0 } }, vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `uniform float t,k; varying vec2 u; float h(float n){ return fract(sin(n*91.7)*4375.5); }
      void main(){ float s=floor(t/3.7), f=fract(t/3.7); vec3 a=vec3(h(s),h(s+3.),h(s+7.)), b=vec3(h(s+1.),h(s+4.),h(s+9.)); float y=u.y+.08*sin(u.x*5.+t*.4+s); vec3 c=mix(a*.35,b,smoothstep(.2,.8,y)); c+=.5*exp(-60.*dot(u-vec2(.3+.4*h(s+2.)+f*.1,.45),u-vec2(.3+.4*h(s+2.)+f*.1,.45))); gl_FragColor=vec4(mix(vec3(.004),c*1.4,k),1.); }` })
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat); m.position.set(x, y, z); m.rotation.y = yaw; root.add(m)
  const l = new THREE.PointLight(0x9fb4ff, 0, 6, 1.8); l.position.set(x + Math.sin(yaw) * 0.6, y, z + Math.cos(yaw) * 0.6); root.add(l)
  let k = 0
  return makeThing(root, { id: 'tv', use: 'tv', at: [x, y, z], tick: (t, dt, c) => { k += ((t.on ? 1 : 0) - k) * (1 - Math.exp(-dt * 6)); mat.uniforms.t.value = c; mat.uniforms.k.value = k; l.intensity = k * (1.5 + 0.5 * Math.sin(c * 2.3)); m.visible = k > 0.01 } })
}

/** Wet ground and water show the place upside down: drawn from below the surface, at half size. */
export class Mirror {
  constructor() { this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.cam = new THREE.PerspectiveCamera(); this.up = new THREE.Vector3(0, 1, 0); this.sees = new THREE.Frustum(); this.m = new THREE.Matrix4(); this.box = new THREE.Box3() }
  draw(renderer, p, cam, w, h) {
    const { model } = p, m = this.cam, y = model.level, U = model.uniforms, flip = new THREE.Matrix4()
    this.sees.setFromProjectionMatrix(this.m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse))
    if (cam.matrixWorld.elements[13] < y + 0.02 || !model.wet.some((o) => this.sees.intersectsObject(o))) return
    const W = Math.max(4, w >> 1), H = Math.max(4, h >> 1); if (this.rt.width !== W || this.rt.height !== H) this.rt.setSize(W, H)
    // The eye goes as far under the surface as it is above it; flipping left and right too keeps triangles facing the right way.
    m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = false
    m.matrixWorld.set(1, 0, 0, 0, 0, -1, 0, 2 * y, 0, 0, 1, 0, 0, 0, 0, 1).multiply(cam.matrixWorld).multiply(flip.makeScale(-1, 1, 1))
    m.matrix.copy(m.matrixWorld); m.matrixWorldInverse.copy(m.matrixWorld).invert()
    m.near = cam.near; m.far = cam.far; m.projectionMatrix.copy(cam.projectionMatrix); m.projectionMatrix.elements[8] *= -1
    U.uReflectMatrix.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(this.m.multiplyMatrices(m.projectionMatrix, m.matrixWorldInverse))
    clipNear(m, new THREE.Vector3(0, y - 0.02, 0), this.up)
    U.uReflect.value = dark
    const was = renderer.getRenderTarget(), hid = model.wet.filter((o) => o.visible)
    for (const o of hid) o.visible = false
    renderer.setRenderTarget(this.rt); renderer.clear(); renderer.render(p.scene, m); renderer.setRenderTarget(was)
    for (const o of hid) o.visible = true
    U.uReflect.value = this.rt.texture
  }
  dispose() { this.rt.dispose() }
}

export const dropModel = (p) => { if (p.model) disposePlace(p.model) }
