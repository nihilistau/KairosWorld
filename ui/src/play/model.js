import * as THREE from 'three'
import { disposePlace, loadPlace } from '../world3d/place.js'
import { activity } from './acting.js'
import { clipNear } from './doors.js'
import { HOUSE } from './house.js'
import { daylight, isOutside, roomKind } from './kinds.js'
import { homely } from './marks.js'
import { buildGrid, isOpen } from './nav.js'
import { makePlace, triangles } from './place.js'
import { skyDome } from './render/sky.js'
import { glow, makeThing, puffs } from './things.js'

// A hand-made model as a place to be in. The model brings its look, with its light baked in; the ways
// out, what moves and what can be used come from its own marks (extras.kw), house.js adds what they
// don't say, and what is left is worked out. Everything else in the game treats it like any other place.

const YAW = { '-x': Math.PI / 2, '+x': -Math.PI / 2, '-z': 0, '+z': Math.PI }
const R = Math.PI / 180
// Leaves give way when you walk into them; what stands far off or only glows is not in the way either.
const SOFT = /leaf|leaves|frond|palm|grass|tuft|foliage|flower|cane|strap|frangipani|drawn-grass|glint|glow|pool-|steam|halo|ripple/i
const AIR = new Set(['backdrop', 'flame', 'steam', 'rainglass'])
const dark = new THREE.DataTexture(new Uint8Array([6, 6, 9, 255]), 1, 1); dark.needsUpdate = true

/** What the model says about itself: nodes with extras.kw. */
function marks(group) {
  const out = { parts: {}, exits: {}, uses: [] }, p = new THREE.Vector3(), f = new THREE.Vector3()
  group.traverse((o) => {
    const k = o.userData.kw
    if (!k) return
    o.getWorldPosition(p); f.set(0, 0, 1).transformDirection(o.matrixWorld)
    if (k.motion) {
      const axis = Array.isArray(k.axis) ? new THREE.Vector3(...k.axis) : new THREE.Vector3(+(k.axis === 'x'), +(k.axis === 'y' || !k.axis), +(k.axis === 'z')), at = o.position.clone(), q = o.quaternion.clone(), from = k.closed || 0, turn = new THREE.Quaternion(), by = new THREE.Vector3(), turns = k.motion !== 'slide'
      const part = out.parts[k.part] = {
        node: o, motion: k.motion, axis: k.axis || 'y', amount: k.amount, up: -from,
        set: (u) => { const a = from + (k.amount - from) * u; if (turns) o.quaternion.copy(q).multiply(turn.setFromAxisAngle(axis, a)); else o.position.copy(at).add(by.copy(axis).multiplyScalar(a).applyQuaternion(q)) },
        // Hang it on something else while it is shut.
        move: (to) => { to.attach(o); q.copy(o.quaternion); at.copy(o.position); if (turns) q.multiply(turn.setFromAxisAngle(axis, -from)); else at.sub(by.copy(axis).multiplyScalar(from).applyQuaternion(q)) },
      }
      if (k.motion === 'slide' && k.axis === 'y') part.panel = o.clone()
      part.set(0)
    } else if (k.exit) out.exits[k.exit] = { at: { x: p.x, y: p.y, z: p.z, yaw: Math.atan2(f.x, f.z) }, part: k.part, size: k.size }
    else if (k.use) out.uses.push({ use: k.use, at: p.toArray(), yaw: Math.atan2(f.x, f.z), part: k.part, name: k.name })
  })
  return out
}

// A roller door is painted rolled up, so only its lowest panel is there. The ones above it are the same.
function panels(p, box) {
  const h = box.max.y - box.min.y
  for (let i = 1; (i - 1) * h < p.up; i++) { const c = p.panel.clone(); delete c.userData.kw; c.position.set(0, i * h, 0); c.quaternion.identity(); p.node.add(c) }
}

// A curtain hangs from its outer end and is pulled out along the window, to the middle where there are two.
function stretch(p, other) {
  const a = p.axis, d = Math.sign(p.amount), box = new THREE.Box3().setFromObject(p.node), end = d > 0 ? box.min[a] : box.max[a], wide = box.max[a] - box.min[a], at = p.node.position[a], size = p.node.scale[a]
  let goes = Math.abs(p.amount)
  if (other && other !== p) { const b = other.shut || new THREE.Box3().setFromObject(other.node); goes = Math.max(goes, ((d > 0 ? b.max[a] : -b.min[a]) - d * end) / 2 - wide + 0.02) }
  p.shut = box
  p.set = (u) => { const s = 1 + u * goes / wide; p.node.position[a] = end + (at - end) * s; p.node.scale[a] = size * s }
}

// A marked way out: how its door opens and how wide the doorway is, both from the door itself. Two
// leaves of one doorway (door-x and door-x-2) move as one.
function doorway(mark, parts, out) {
  const p = parts[mark.part], twin = parts[`${mark.part}-2`]
  if (!p) return { at: mark.at, kind: out ? 'path' : 'open', size: mark.size }
  const box = new THREE.Box3(), v = new THREE.Vector3(), c = Math.cos(mark.at.yaw), s = Math.sin(mark.at.yaw)
  for (const q of [p, twin]) q?.node.traverse((o) => {
    if (!o.isMesh) return
    const a = o.geometry.attributes.position, step = Math.max(1, Math.floor(a.count / 4000))
    o.updateWorldMatrix(true, false)
    for (let i = 0; i < a.count; i += step) { v.fromBufferAttribute(a, i).applyMatrix4(o.matrixWorld); const x = v.x - mark.at.x, z = v.z - mark.at.z; box.expandByPoint(v.set(x * c - z * s, v.y - mark.at.y, x * s + z * c)) }
  })
  const kind = p.motion !== 'slide' ? (/gate/.test(mark.part) ? 'gate' : 'hinge') : p.axis === 'y' ? 'lift' : 'slide'
  // The picture behind it is a little smaller than the door, so that it stays inside the frame.
  const w = Math.min(4.6, Math.max(0.6, box.max.x - box.min.x)), h = kind === 'gate' ? box.max.y : kind === 'lift' ? 2.3 : Math.max(1.9, Math.min(2.6, box.max.y))
  return { at: mark.at, kind, size: mark.size || [w, h], part: { set: (u) => { p.set(u); twin?.set(u) }, move: (to) => { p.move(to); twin?.move(to) } } }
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
    if (fx === 'flame') { const p = new THREE.Vector3().setFromMatrixPosition(o.matrixWorld), h = model.halos.find((q) => Math.hypot(q.position.x - p.x, q.position.z - p.z) < 1e-3 && Math.abs(q.position.y - p.y) < 0.03); if (h) h.userData.flame = o }
  })
  U.uReflect.value = dark
  const said = marks(model.group), box = new THREE.Box3()
  for (const [k, p] of Object.entries(said.parts)) if (p.motion === 'slide') { if (p.axis === 'y') panels(p, box.setFromObject(p.node)); else if (/curtain/.test(k)) stretch(p, said.parts[k.replace(/left|right/, (w) => (w === 'left' ? 'right' : 'left'))]) }

  // Ways out.
  const solid = (o) => !SOFT.test(o.material.name) && !AIR.has(o.userData.tags?.fx) && !o.userData.ghost
  const wallAt = (wall, at, edge) => { const x = wall[1] === 'x', e = edge ?? (wall[0] === '-' ? -1 : 1) * (x ? W : D) / 2; return x ? { x: e, z: at } : { x: at, z: e } }
  const list = [], later = [], spare = [...(about.ways || [])]
  for (const e of exits) {
    const mark = said.exits[e.to], h = !mark && spare.shift()
    if (mark) list.push({ ...e, ...doorway(mark, said.parts, outside) })
    else if (h) {
      const yaw = YAW[h.wall], at = { ...wallAt(h.wall, h.at, h.edge), y: h.y || 0, yaw }, n = 0.013
      at.x += Math.sin(yaw) * n; at.z += Math.cos(yaw) * n
      list.push({ ...e, wall: h.wall, at, size: h.size, kind: h.kind || (h.size ? 'hinge' : 'path') })
    } else later.push(e)
  }
  const tris = triangles([root], (o) => !solid(o)), B = about.bounds, bounds = B ? { minX: B[0], maxX: B[1], minZ: B[2], maxZ: B[3] } : { minX: -W / 2 - 0.1, maxX: W / 2 + 0.1, minZ: -D / 2 - 0.1, maxZ: D / 2 + 0.1 }
  for (const e of [...list]) { bounds.minX = Math.min(bounds.minX, e.at.x - 0.65); bounds.maxX = Math.max(bounds.maxX, e.at.x + 0.65); bounds.minZ = Math.min(bounds.minZ, e.at.z - 0.65); bounds.maxZ = Math.max(bounds.maxZ, e.at.z + 0.65) }
  if (later.length) {
    const grid = buildGrid(tris, bounds)
    for (const e of later) { const at = findDoor(grid, [W, D], list.map((q) => q.at)); if (at) list.push({ ...e, at, kind: outside ? 'path' : 'hinge' }) }
  }

  // Where people can be: the model's own list, with what house.js changes.
  const spots = [], change = { ...about.spots }
  for (const s of info.spots || []) {
    const c = change[s.id]; delete change[s.id]
    if (c === null) continue
    const h = s.at[1], pose = s.pose || 'stand', does = [...new Set((s.for || []).map(activity).filter(Boolean))]
    spots.push({ kind: pose === 'sit' ? (h > 0.58 ? 'stool' : 'sit') : pose === 'lean' ? 'lean' : pose === 'swim' ? 'float' : pose === 'lounge' ? 'sit' : pose === 'recline' ? 'recline' : pose === 'lie' ? 'lie' : 'stand', x: s.at[0], z: s.at[2], yaw: (s.yaw || 0) * R, does: does.length ? does : ['phone', ''], ...(h > 0.2 ? { h } : {}), id: s.id, ...c })
  }
  for (const [k, c] of Object.entries(change)) if (c?.kind) spots.push({ id: k, does: [''], ...c })
  // Seats, beds and water that are marked in the model and that the list doesn't have.
  for (const u of said.uses) {
    const [x, h, z] = u.at, kind = u.use === 'sit' ? (h > 0.58 && !/bed|table/.test(u.name) ? 'stool' : 'sit') : u.use === 'swim' ? 'float' : u.use === 'lie' ? (/lounger/.test(u.name) ? 'recline' : 'lie') : null
    if (!kind || h < 0.25 && kind !== 'float' || change[u.name] === null || /loo|bed$/.test(u.name) || spots.some((s) => s.id === u.name || (s.kind !== 'stand' && Math.hypot(s.x - x, s.z - z) < 0.5))) continue
    spots.push({ id: u.name, kind, x, z, yaw: u.yaw, h, does: kind === 'float' ? ['swim'] : /chair|stool|bench/.test(u.name) && outside ? ['read', 'phone', 'drink'] : ['phone', 'read'], ...change[u.name] })
  }

  // What the marks offer, with what house.js knows about each one (where its water starts, say).
  const things = [], ways = new Set(list.flatMap((e) => { const m = said.exits[e.to]?.part; return m ? [m, `${m}-2`] : [] })), handled = new Set(), more = { ...about.uses }, dims = [], lum = { value: outside ? 0.45 : 0.32 }, bright = lum.value
  const add = (s) => { const t = makeThing(root, { lum, ...s }, things.length); if (t) things.push(t); return t }
  const lamps = lampsFrom(info, root, outside), flames = model.halos.filter((h) => h.userData.flame)
  for (const u of said.uses) {
    const s = homely(u), key = s?.id, c = more[key] ?? more[u.use]
    if (!s || c === null || (s.use === 'open' && ways.has(u.part))) continue
    const own = u.part && !ways.has(u.part) ? said.parts[u.part] : null
    if (own && s.use !== 'shower') handled.add(u.part)
    const spec = { ...s, at: u.at, ...(own && s.use !== 'shower' ? (s.use === 'washer' ? { load: own } : { part: own }) : {}), ...c }
    if (s.use === 'candle') Object.assign(spec, candle(root, u.at, flames))
    if (s.use === 'tv' && about.screen) { things.push(screen(root, about.screen)); continue }
    if (s.use === 'tv') continue
    const t = add(spec)
    if (t?.use === 'lamp') dims.push(t)
  }
  // Moving parts nothing was said about: drawers, a freezer, a curtain.
  for (const [part, p] of Object.entries(said.parts)) {
    const s = !ways.has(part) && !handled.has(part) && !/-2$/.test(part) && more[part] !== null && homely({ part })
    if (s) add({ ...s, at: box.setFromObject(p.node).getCenter(new THREE.Vector3()), part: p, ...more[part] })
  }
  for (const t of about.things || []) add(t)
  // The light is baked, so a lamp takes its share of the whole room's with it. A switch works them all.
  const all = dims.find((t) => t.id === 'lights') || (!dims.length && about.light ? add({ id: 'lights', ...homely({ use: 'light' }), at: about.light }) : null), each = dims.filter((t) => t !== all)
  if (all && each.length) all.set = (on) => { for (const t of each) t.on = on }
  const near = lamps.map((l) => each.map((t, i) => [t.at.distanceToSquared(l.position), i]).sort((a, b) => a[0] - b[0])[0]?.[1]), k = (each.length ? each : [all]).map(() => 1)
  const first = all || each[0]
  if (first) first.tick = (dt) => {
    let moved = false
    k.forEach((v, i) => { const to = (each[i] || all)?.on === false ? 0 : 1; if (v === to) return; moved = true; const n = v + (to - v) * (1 - Math.exp(-dt * 7)); k[i] = Math.abs(to - n) < 2e-3 ? to : n })
    if (!moved) return
    U.uGain.value = 0.16 + 0.84 * k.reduce((a, b) => a + b) / k.length; lum.value = bright * U.uGain.value; lamps.forEach((l, i) => { l.intensity = l.userData.full * (0.1 + 0.9 * k[near[i] ?? 0]) })
  }

  const spawn = about.spawn || [0, 0, 0]
  const place = makePlace({
    id, name, root, exits: list, spots, things, tris, bounds, spawn: { at: [spawn[0], spawn[1]], yaw: spawn[2] }, bed: about.bed || { loops: outside ? { rainOutside: 0.5, city: 0.7 } : { room: 0.8 }, echo: outside ? 0.02 : 0.16 },
    surface: about.surface || (outside ? 'concrete' : 'wood'), wet: !!about.wet, steps: about.steps, blocks: [...(about.blocks || []), ...(outside ? [] : [[-W, -W / 2, -D, D], [W / 2, W, -D, D], [-W, W, -D, -D / 2], [-W, W, D / 2, D]])].map(([minX, maxX, minZ, maxZ]) => ({ minX, maxX, minZ, maxZ })), clears: (about.clears || []).map(([minX, maxX, minZ, maxZ]) => ({ minX, maxX, minZ, maxZ })),
  })
  for (const e of place.exits) e.part?.move(e.group)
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

/** A candle's flames go out and come back. One that was painted unlit has a flame made for it. */
function candle(root, at, flames) {
  const mine = flames.filter((h) => Math.hypot(h.position.x - at[0], h.position.z - at[2]) < 0.45).flatMap((h) => [h, h.userData.flame])
  if (mine.length) return { on: true, tick: (t) => { for (const o of mine) o.visible = t.on } }
  const g = glow(0xffa050, 0.3), f = puffs({ n: 10, size: 0.012, rise: 0.035, spread: 0.004, grow: -0.5, color: 0xffb060, speed: 1.8, add: true })
  f.userData.ghost = true; g.position.set(at[0], at[1] + 0.03, at[2]); f.position.copy(g.position); root.add(g, f)
  return { on: false, tick: (t, dt, c) => { g.visible = f.visible = t.on; g.material.opacity = 0.35 + 0.05 * Math.sin(c * 9); f.material.uniforms.t.value = c; f.material.uniforms.k.value = 1 } }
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
