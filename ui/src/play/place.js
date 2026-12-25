import * as THREE from 'three'
import { Exit } from './doors.js'
import { Kit, ROOMS, reseed } from './furnish.js'
import { isOutside, roomKind } from './kinds.js'
import { skyDome } from './render/sky.js'
import { made } from './render/surfaces.js'
import { buildGrid, isOpen, keepReachable, nearest } from './nav.js'
import { Sight } from './sight.js'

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
 *        spawn: {at: [x, z], yaw}, bed, surface, wet, bounds?, reach?, floor?, steps?, blocks?, clears?, skip?, tris?}
 */
export function makePlace(spec) {
  const root = spec.root
  const solids = spec.solids || [root]
  const box = new THREE.Box3()
  if (spec.bounds) box.set(new THREE.Vector3(spec.bounds.minX, -1, spec.bounds.minZ), new THREE.Vector3(spec.bounds.maxX, 4, spec.bounds.maxZ))
  else solids.forEach((s) => box.expandByObject(s))
  const far = spec.reach || 30, bounds = { minX: Math.max(-far, box.min.x - 0.2), maxX: Math.min(far, box.max.x + 0.2), minZ: Math.max(-far, box.min.z - 0.2), maxZ: Math.min(far, box.max.z + 0.2) }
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
  const tris = spec.tris || triangles(solids, spec.skip)
  place.sight = new Sight(tris)
  place.grid = buildGrid(tris, bounds, { floor: spec.floor || 0, blocks: spec.blocks || [], clears: [...clears, ...(spec.steps || []), ...(spec.clears || [])] })
  place.grid.steps = spec.steps || null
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

/** A simple furnished room (or open ground) with a door for each way out, for places without a
 *  model. What is in it comes from what the place is for (kinds.js, furnish.js). */
export function plainPlace({ id, name, kind = 'room', exits = [], sky = null }) {
  const root = new THREE.Group(), what = roomKind({ id, name, kind }), R = ROOMS[what], outside = isOutside(what)
  reseed(id)
  // A hall may have doors on its side walls too; any other room is as wide as its doors need.
  const gap = outside ? 2.2 : 1.35, W = Math.max(R.W, what === 'hall' ? 1.6 + exits.length * 0.9 : 0.5 + exits.length * gap), D = R.D, H = 2.6
  const kit = new Kit(root, W, D, sky)
  const slab = (w, h, d, m, x, y, z) => { const b = kit.box(w, h, d, m, x, y, z, { r: 0 }); b.castShadow = false; return b }
  const floor = made(R.floor, { planks: 0.42, deck: 0.5, tile: 0.4 }[R.of] ?? 0.8, 0, R.of, { wet: outside }), hole = R.hole
  floor.name = !outside ? 'floor' : R.of === 'grass' ? 'lawn' : R.of === 'deck' ? 'deck' : 'paving'
  if (hole) {
    const l = hole.x - hole.w / 2, r = hole.x + hole.w / 2, n = hole.z - hole.d / 2, f = hole.z + hole.d / 2
    slab(W, 0.1, n + D / 2, floor, 0, -0.1, (n - D / 2) / 2); slab(W, 0.1, D / 2 - f, floor, 0, -0.1, (f + D / 2) / 2)
    slab(l + W / 2, 0.1, hole.d, floor, (l - W / 2) / 2, -0.1, hole.z); slab(W / 2 - r, 0.1, hole.d, floor, (r + W / 2) / 2, -0.1, hole.z)
  } else slab(W, 0.1, D, floor, 0, -0.1, 0)
  if (!outside) {
    const wall = made(R.wall, 0.88, 0, R.wallOf || 'plaster'), trim = made(0x1f1c20, 0.6, 0, 'wood'), over = made(0x5a565e, 0.92, 0, 'plaster')
    wall.name = 'wall'; over.name = 'ceiling'
    slab(W + 0.2, H, 0.1, wall, 0, 0, -D / 2 - 0.05); slab(W + 0.2, H, 0.1, wall, 0, 0, D / 2 + 0.05)
    slab(0.1, H, D, wall, -W / 2 - 0.05, 0, 0); slab(0.1, H, D, wall, W / 2 + 0.05, 0, 0); slab(W, 0.1, D, over, 0, H, 0)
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
    // A board fence with planting in front of it, lit from below, and a hedge along the way in.
    const leaf = made(0x141d10, 1, 0, 'leaf'), board = Object.assign(made(0x2f231e, 0.75, 0, 'deck'), { name: 'fence' }), post = made(0x1b1513, 0.7, 0, 'wood')
    const hedge = (w, d, x, z) => { kit.box(w, 0.95, d, leaf, x, 0, z, { r: 0.12 }); kit.leaves(Math.round(Math.max(w, d) * 150), x, 0.52, z, w / 2, 0.5, d / 2 + 0.02, { size: 0.055, box: true }) }
    const fence = (len, x, z, yaw) => { kit.box(len, 1.75, 0.04, board, x, 0, z, { yaw, r: 0 }); for (let i = 0; i <= len / 2; i++) { const o = i * 2 - len / 2; kit.box(0.09, 1.86, 0.09, post, x + Math.cos(yaw) * o, 0, z - Math.sin(yaw) * o) } }
    fence(W, 0, -D / 2 - 0.12, 0); fence(D, -W / 2 - 0.12, 0, Math.PI / 2); fence(D, W / 2 + 0.12, 0, Math.PI / 2)
    const beds = Math.round(W / 1.5)
    for (let i = 0; i < beds; i++) { const x = (i + 0.5) / beds * W - W / 2; if (what !== 'garden') kit.leaves(130, x, 0.42, -D / 2 + 0.16, 0.5, 0.42 + (i * 7 % 3) * 0.12, 0.2, { size: 0.075, shell: 0.3 }); if (i % 3 === 1) kit.uplight(x, -D / 2 + 0.42) }
    let from = -W / 2
    for (const x of [...list.filter((e) => e.at.z === D / 2).map((e) => e.at.x), W / 2 + 0.75]) { const to = x - 0.75; if (to - from > 0.2) hedge(to - from, 0.4, (from + to) / 2, D / 2 + 0.1); from = x + 0.75 }
    far = new THREE.Mesh(new THREE.CircleGeometry(80, 48), new THREE.MeshBasicMaterial({ toneMapped: true })); far.rotation.x = -Math.PI / 2; far.position.y = hole ? -1.7 : -0.12; far.userData.ghost = true; root.add(far)
  }
  // Nearly all light comes from lamps and from what the walls and sky give back (render/probe.js).
  // This one stands for the sky's own direction, so it is only there outside.
  let main = null
  if (outside) {
    main = new THREE.DirectionalLight(0xffffff, 1); main.position.set(6, 12, 5); main.target.position.set(0, 0, -0.3); Object.assign(main.shadow.camera, { left: -11, right: 11, top: 11, bottom: -11, far: 40 })
    main.castShadow = true; main.shadow.mapSize.set(1024, 1024); main.shadow.bias = -0.0008; main.shadow.normalBias = 0.03; main.shadow.radius = 5; root.add(main, main.target); kit.lamps.push(main)
  }
  kit.merge()
  const place = makePlace({
    id, name, root, exits: list, spawn: { at: [0, D / 2 - 1.1], yaw: 0 }, surface: R.surface, wet: R.wet, bed: { echo: outside ? 0.02 : 0.16, ...R.bed, loops: { ...R.bed.loops } },
    spots: kit.spots, things: kit.things, blocks: kit.blocks, bounds: outside ? { minX: -W / 2, maxX: W / 2, minZ: -D / 2, maxZ: D / 2 + 0.6 } : undefined,
  })
  Object.assign(place, {
    // Nothing here is painted in: lamps, windows and the sky are lights of their own.
    baked: false, sunny: outside ? 0 : 1, windows: outside ? null : kit.panes,
    lamps: kit.lamps, ticks: kit.ticks, probe: [0, outside ? 1.7 : 1.5, outside ? 1 : D * 0.16], walls: outside ? null : { min: [-W / 2, 0, -D / 2], max: [W / 2, H, D / 2] },
    air: outside ? { lamp: 0.012, fog: 0.012, fall: 0.25, rain: 1, start: 3, color: new THREE.Color(0x1c1a26) } : { lamp: 0.0035 }, look: { fill: outside ? 1.4 : 1.5 }, wetness: outside ? 1 : 0,
  })
  const C = (night, day, gold, d, g) => new THREE.Color(night).lerp(new THREE.Color(day), d).lerp(new THREE.Color(gold), g * 0.7)
  const panes = kit.lamps.filter((l) => l.userData.window)
  if (panes.length) {
    // Windows let in what the sky has: a little violet at night, most of the light by day.
    for (const l of panes) l.userData.night = l.intensity
    place.clock = ({ day, gold, flash }) => { for (const l of panes) { l.intensity = l.userData.night * (1 + day * 7 + flash * 9); l.color.copy(C(0x9a94c4, 0xe6e6e8, 0xffc392, day, gold)) } }
  }
  if (outside) {
    // The sky, and the light it gives, follow the world's clock (sky.js paints it).
    if (sky) root.add(skyDome(sky))
    let known = false
    place.clock = ({ day, gold, clear, snow, flash, sun }) => {
      far.material.color.copy(C(0x0c0c10, 0x3c4038, 0x2c2428, day, gold)); far.material.color.lerp(new THREE.Color(0xc8ccd6).multiplyScalar(0.12 + day * 0.7), snow * 0.9)
      main.intensity = 0.3 + day * (0.9 + 5 * clear) + flash * 4; main.color.copy(C(0x8f8ac0, 0xdfe4f0, 0xffb07a, day, gold)).lerp(C(0x8f8ac0, 0xfff1dc, 0xff9a4e, day, gold), clear)
      if (clear > 0 && day > 0) main.position.set(Math.cos(sun.round) * Math.cos(sun.high), Math.sin(sun.high), Math.sin(sun.round) * Math.cos(sun.high)).multiplyScalar(14); else main.position.set(6, 12, 5)
      const l = place.bed.loops; if ('crickets' in l) l.crickets = day > 0.6 ? 0 : 0.8
      if (!known) { known = true; if (day > 0.6) for (const t of place.things) if (t.on && t.use === 'lamp') t.on = false }
    }
  }
  return place
}
