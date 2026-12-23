import * as THREE from 'three'
import { Exit } from './doors.js'
import { Kit, ROOMS, reseed } from './furnish.js'
import { daylight, isOutside, roomKind } from './kinds.js'
import { buildGrid, isOpen, keepReachable, nearest } from './nav.js'

// A place you can be in: its model plus what the game needs to know about it. Made from any
// scene by makePlace(); the plain rooms at the bottom stand in where no model exists yet.

/** Corners of every visible triangle under `root`, in the place's own space. */
export function triangles(roots, skip = () => false) {
  const out = [], a = new THREE.Vector3(), ix = []
  for (const root of roots) {
    root.updateMatrixWorld(true)
    root.traverse((o) => {
      if (!o.isMesh || !o.visible || o.isSkinnedMesh || skip(o)) return
      const p = o.geometry.attributes.position, idx = o.geometry.index
      const n = idx ? idx.count : p.count, copies = o.isInstancedMesh ? o.count : 1
      for (let c = 0; c < copies; c++) {
        const m = o.matrixWorld.clone()
        if (o.isInstancedMesh) { const k = new THREE.Matrix4(); o.getMatrixAt(c, k); m.multiply(k) }
        ix.length = 0
        for (let i = 0; i < p.count; i++) { a.fromBufferAttribute(p, i).applyMatrix4(m); ix.push(a.x, a.y, a.z) }
        for (let i = 0; i < n; i++) { const k = (idx ? idx.getX(i) : i) * 3; out.push(ix[k], ix[k + 1], ix[k + 2]) }
      }
    })
  }
  return new Float32Array(out)
}

/**
 * spec: {id, name, root, solids?, exits: [{to, kind, at, size, part, label, travel}], spots, things,
 *        spawn: {at: [x, z], yaw}, bed, surface, wet, bounds?, floor?, blocks?, skip?}
 */
export function makePlace(spec) {
  const root = spec.root
  const solids = spec.solids || [root]
  const box = new THREE.Box3()
  if (spec.bounds) box.set(new THREE.Vector3(spec.bounds.minX, -1, spec.bounds.minZ), new THREE.Vector3(spec.bounds.maxX, 4, spec.bounds.maxZ))
  else solids.forEach((s) => box.expandByObject(s))
  const bounds = { minX: Math.max(-30, box.min.x - 0.2), maxX: Math.min(30, box.max.x + 0.2), minZ: Math.max(-30, box.min.z - 0.2), maxZ: Math.min(30, box.max.z + 0.2) }
  const place = {
    id: spec.id, name: spec.name, root, solids, spots: spec.spots || [], things: spec.things || [], exits: [],
    spawn: spec.spawn || { at: [0, 0], yaw: 0 }, bed: spec.bed || { loops: { room: 1 } }, surface: spec.surface || 'wood', wet: !!spec.wet,
    model: spec.model || null, bounds,
  }
  // The floor right inside each door is always clear.
  const clears = (spec.exits || []).map((e) => {
    const s = Math.sin(e.at.yaw), c = Math.cos(e.at.yaw), x = e.at.x + s * 0.32, z = e.at.z + c * 0.32
    return { minX: x - 0.45, maxX: x + 0.45, minZ: z - 0.45, maxZ: z + 0.45 }
  })
  place.grid = buildGrid(triangles(solids, spec.skip), bounds, { floor: spec.floor || 0, blocks: spec.blocks || [], clears })
  // Beyond a door's plane is the next room, not this one.
  place.exits = (spec.exits || []).map((e) => new Exit(place, e))
  opening(place)
  const seeds = [place.spawn.at, ...place.exits.map((e) => e.inside)]
  const main = keepReachable({ ...place.grid, open: place.grid.open.slice() }, [seeds[0]])
  place.grid.open = main.open
  if (!isOpen(place.grid, ...place.spawn.at)) place.spawn.at = nearest(place.grid, ...place.spawn.at, 6) || place.spawn.at
  place.cutOff = place.exits.filter((e) => !nearest(place.grid, ...e.inside, 0.7)).map((e) => e.to)
  for (const s of place.spots) if (!s.from) s.from = nearest(place.grid, s.x + Math.sin(s.yaw || 0) * (s.kind === 'stand' ? 0 : 0.5), s.z + Math.cos(s.yaw || 0) * (s.kind === 'stand' ? 0 : 0.5), 2) || undefined
  return place
}

// Let feet reach just past the door plane, in the doorway only.
function opening(place) {
  const g = place.grid, w = g.w, CELL = 0.08
  for (const e of place.exits) {
    const half = Math.min((e.passW || e.w) / 2 - 0.12, 0.9)
    for (let i = 0; i < g.open.length; i++) {
      const x = g.x + ((i % w) + 0.5) * CELL, z = g.z + (Math.floor(i / w) + 0.5) * CELL
      const dx = x - e.at.x, dz = z - e.at.z
      if (Math.abs(dx) > 2 || Math.abs(dz) > 2) continue
      const c = Math.cos(e.at.yaw), s = Math.sin(e.at.yaw), lx = dx * c - dz * s, lz = dx * s + dz * c
      if (Math.abs(lx - (e.passX || 0)) < half && lz > -0.3 && lz < 0.65) g.open[i] = 1
      else if (lz <= -0.02 && lz > -0.6 && Math.abs(lx) < e.w) g.open[i] = 0
    }
  }
}

// -- plain rooms ------------------------------------------------------------------------------------

const M = (color, roughness = 0.9) => new THREE.MeshStandardMaterial({ color, roughness })

/** A simple furnished room (or open ground) with a door for each way out, for places without a
 *  model. What is in it comes from what the place is for (kinds.js, furnish.js). */
export function plainPlace({ id, name, kind = 'room', exits = [], now = '' }) {
  const root = new THREE.Group(), what = roomKind({ id, name, kind }), R = ROOMS[what], outside = isOutside(what)
  reseed(id)
  // A hall may have doors on its side walls too; any other room is as wide as its doors need.
  const gap = outside ? 2.2 : 1.35, W = Math.max(R.W, what === 'hall' ? 1.6 + exits.length * 0.9 : 0.5 + exits.length * gap), D = R.D, H = 2.6
  const kit = new Kit(root, W, D)
  const slab = (w, h, d, m, x, y, z) => { const b = kit.box(w, h, d, m, x, y, z, { r: 0 }); b.castShadow = false; return b }
  const floor = M(R.floor), hole = R.hole
  if (hole) {
    const l = hole.x - hole.w / 2, r = hole.x + hole.w / 2, n = hole.z - hole.d / 2, f = hole.z + hole.d / 2
    slab(W, 0.1, n + D / 2, floor, 0, -0.1, (n - D / 2) / 2); slab(W, 0.1, D / 2 - f, floor, 0, -0.1, (f + D / 2) / 2)
    slab(l + W / 2, 0.1, hole.d, floor, (l - W / 2) / 2, -0.1, hole.z); slab(W / 2 - r, 0.1, hole.d, floor, (r + W / 2) / 2, -0.1, hole.z)
  } else slab(W, 0.1, D, floor, 0, -0.1, 0)
  if (!outside) {
    const wall = M(R.wall), trim = M(0x2f2a30)
    slab(W + 0.2, H, 0.1, wall, 0, 0, -D / 2 - 0.05); slab(W + 0.2, H, 0.1, wall, 0, 0, D / 2 + 0.05)
    slab(0.1, H, D, wall, -W / 2 - 0.05, 0, 0); slab(0.1, H, D, wall, W / 2 + 0.05, 0, 0); slab(W, 0.1, D, M(0x5b5660), 0, H, 0)
    slab(W, 0.09, 0.02, trim, 0, 0, -D / 2 + 0.01); for (const s of [-1, 1]) slab(0.02, 0.09, D, trim, s * (W / 2 - 0.01), 0, 0)
  }
  R.make(kit)
  let far = null

  // Ways out: along the near wall, then the side walls. Outside, they are gaps in the hedge.
  const n = exits.length, room = Math.max(1, Math.floor(W / gap)), front = Math.min(n, room), step = Math.min(W / Math.max(1, front), outside ? 4 : 2)
  const slots = []
  for (let i = 0; i < front; i++) slots.push({ x: (i - (front - 1) / 2) * step, z: D / 2, yaw: Math.PI })
  slots.push({ x: -W / 2, z: 0.4, yaw: Math.PI / 2 }, { x: W / 2, z: 0.4, yaw: -Math.PI / 2 }, { x: -W / 2, z: -1.4, yaw: Math.PI / 2 }, { x: W / 2, z: -1.4, yaw: -Math.PI / 2 })
  const list = exits.slice(0, slots.length).map((e, i) => ({ ...e, kind: outside ? 'path' : e.kind || 'hinge', at: slots[i] }))
  if (outside) {
    const leaf = M(0x24331f, 1), hedge = (w, d, x, z) => kit.box(w, 1.15, d, leaf, x, 0, z, { r: 0.12 })
    hedge(W, 0.5, 0, -D / 2 - 0.1); hedge(0.5, D, -W / 2 - 0.1, 0); hedge(0.5, D, W / 2 + 0.1, 0)
    let from = -W / 2
    for (const x of [...list.filter((e) => e.at.z === D / 2).map((e) => e.at.x), W / 2 + 0.75]) { const to = x - 0.75; if (to - from > 0.2) hedge(to - from, 0.4, (from + to) / 2, D / 2 + 0.1); from = x + 0.75 }
    far = new THREE.Mesh(new THREE.CircleGeometry(80, 48), new THREE.MeshBasicMaterial({ toneMapped: true })); far.rotation.x = -Math.PI / 2; far.position.y = hole ? -1.7 : -0.12; far.userData.ghost = true; root.add(far)
  }
  const fill = new THREE.HemisphereLight(outside ? 0xaab4d8 : 0xd6cfe0, outside ? 0x4a4038 : 0x7a675c, 1.35); root.add(fill)
  const main = outside ? new THREE.DirectionalLight(0xffffff, 1) : new THREE.SpotLight(0xffe0bd, 17, 14, 1.32, 1, 1.5)
  if (outside) { main.position.set(6, 12, 5); Object.assign(main.shadow.camera, { left: -11, right: 11, top: 11, bottom: -11, far: 40 }) } else main.position.set(0.2, H - 0.06, 0.5)
  main.target.position.set(0, 0, -0.3)
  main.castShadow = true; main.shadow.mapSize.set(1024, 1024); main.shadow.camera.near = 0.1; main.shadow.bias = -0.0008; main.shadow.normalBias = 0.03; main.shadow.radius = 5
  root.add(main, main.target)
  const place = makePlace({
    id, name, root, exits: list, spawn: { at: [0, D / 2 - 1.1], yaw: 0 }, surface: R.surface, wet: R.wet, bed: { echo: outside ? 0.02 : 0.16, ...R.bed, loops: { ...R.bed.loops } },
    spots: kit.spots, things: kit.things, blocks: kit.blocks, bounds: outside ? { minX: -W / 2, maxX: W / 2, minZ: -D / 2, maxZ: D / 2 + 0.6 } : undefined,
  })
  if (outside) {
    // The sky, and the light it gives, follow the world's clock.
    const sky = new THREE.Mesh(new THREE.SphereGeometry(90, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { low: { value: new THREE.Color() }, high: { value: new THREE.Color() } },
      vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: 'uniform vec3 low, high; varying vec3 d; void main(){ gl_FragColor=vec4(mix(low, high, pow(clamp(normalize(d).y,0.,1.),.55)),1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' }))
    sky.userData.ghost = true; sky.renderOrder = -1; root.add(sky)
    const C = (night, day, gold, d, g) => new THREE.Color(night).lerp(new THREE.Color(day), d).lerp(new THREE.Color(gold), g * 0.7)
    place.clock = (iso) => {
      const { day, gold } = daylight(iso)
      sky.material.uniforms.low.value.copy(C(0x1a2030, 0xa9b7c6, 0xd98a5c, day, gold)); sky.material.uniforms.high.value.copy(C(0x0a0e1a, 0x6485ab, 0x5a5f8c, day, gold))
      far.material.color.copy(C(0x10161a, 0x5d6b52, 0x5a4a40, day, gold)); kit.dim?.(0.75 + day * 1.3)
      fill.intensity = 0.9 + day * 1.5; main.intensity = 0.45 + day * 3.3; main.color.copy(C(0xb9c2e0, 0xfff2df, 0xffb27a, day, gold))
      const l = place.bed.loops; if ('crickets' in l) l.crickets = day > 0.6 ? 0 : 0.8
      return day
    }
    if (place.clock(now) > 0.6) for (const t of place.things) if (t.on && t.use === 'lamp') t.on = false
  }
  return place
}
