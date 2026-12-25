import * as THREE from 'three'
import { parts } from './dyes.js'
import { heightAt, isOpen, nearest } from './nav.js'

// What is around you, for the engine to read your words by ("turn off the lamp", "put a cake on the
// table"): the switches here, what can be recoloured, free floor before you, and the table top you face.

const DOWN = new THREE.Vector3(0, -1, 0), V = () => new THREE.Vector3()

/** Free floor in front of the eye, turned to face you. */
export function floorAhead(p, eye, dir, people = []) {
  const a = Math.atan2(dir.x, dir.z)
  for (const d of [1.9, 1.5, 2.4, 1.1, 3]) for (const turn of [0, 0.35, -0.35, 0.8, -0.8, 1.6, -1.6, 3.1]) {
    const x = eye.x + Math.sin(a + turn) * d, z = eye.z + Math.cos(a + turn) * d
    // Room all round it, so that it isn't half in a wall, and not in a doorway.
    if (![[0, 0], [0.4, 0], [-0.4, 0], [0, 0.4], [0, -0.4]].every(([i, j]) => isOpen(p.grid, x + i, z + j)) || p.exits.some((e) => Math.hypot(e.at.x - x, e.at.z - z) < 1) || people.some((w) => Math.hypot(w.x - x, w.z - z) < 0.75) || near(p, x, z)) continue
    return spot(x, heightAt(p.grid, x, z), z, eye)
  }
  const n = nearest(p.grid, eye.x + Math.sin(a) * 1.5, eye.z + Math.cos(a) * 1.5, 3)
  return n ? spot(n[0], heightAt(p.grid, ...n), n[1], eye) : null
}
// Something put there before.
const near = (p, x, z) => [...(p.brought?.values() || [])].some((b) => Math.abs(b.root.position.y - heightAt(p.grid, x, z)) < 0.05 && Math.hypot(b.root.position.x - x, b.root.position.z - z) < (b.foot ? 0.45 + Math.max(...b.foot) / 2 : 0.35))
const spot = (x, y, z, eye) => ({ x, y, z, yaw: Math.atan2(eye.x - x, eye.z - z) })

/** The level surface at (x, z) between knee and chest, if it is wide enough to put something on. */
function levelAt(p, x, z, floor, r = 0.1) {
  const o = V(), at = (a, b) => { const l = p.sight.distance(o.set(a, floor + 1.35, b), DOWN, 0, 1.3); return l < 1.05 ? floor + 1.35 - l : null }
  const y = at(x, z)
  if (y === null) { for (const b of p.brought?.values() || []) if (b.what.top) { const q = V().set(x, 0, z).sub(b.root.position).applyAxisAngle(new THREE.Vector3(0, 1, 0), -b.root.rotation.y); if (Math.abs(q.x) < b.foot[0] / 2 - 0.1 && Math.abs(q.z) < b.foot[1] / 2 - 0.1) return b.root.position.y + b.what.top * b.root.scale.y } return null }
  for (const [i, j] of [[r, 0], [-r, 0], [0, r], [0, -r]]) { const q = at(x + i, z + j); if (q === null || Math.abs(q - y) > 0.012) return null }
  return y
}

/** The table top you look at, or the nearest one ahead. Places taken by something you put there are passed over. */
export function topAhead(p, eye, dir, look = 0) {
  const r = look > 1 ? 0.07 : 0.1, step = look ? 0.45 : 1
  const floor = heightAt(p.grid, eye.x, eye.z), full = [...(p.brought?.values() || [])].filter((b) => !b.foot).map((b) => b.root.position), free = (x, z) => full.every((q) => Math.hypot(q.x - x, q.z - z) > 0.12 + r)
  const l = p.sight.distance(eye, dir, 0.05, 5)
  if (l < 5) { const h = V().copy(dir).multiplyScalar(l + 0.05).add(eye), y = free(h.x, h.z) ? levelAt(p, h.x, h.z, floor, r) : null; if (y !== null && Math.abs(y - h.y) < 0.2) return spot(h.x, y, h.z, eye) }
  const a = Math.atan2(dir.x, dir.z); let best = null
  for (let d = 0.6; d < 4; d += 0.17 * step) for (let t = -0.75; t <= 0.76; t += 0.15 * step) {
    const s = d + Math.abs(t) * 2.2; if (best && s >= best.s) continue
    const x = eye.x + Math.sin(a + t) * d, z = eye.z + Math.cos(a + t) * d
    if (!free(x, z)) continue
    // Seats and beds are level too, but nobody means those by "the table".
    if (p.spots.some((q) => !/stand|lean/.test(q.kind) && Math.hypot(q.x - x, q.z - z) < (/lie|recline/.test(q.kind) ? 1 : 0.42))) continue
    const y = levelAt(p, x, z, floor, r)
    // Nothing between you and it, so not on the other side of a wall.
    if (y !== null) { const to = V().set(x, y + 0.06, z).sub(eye), far = to.length(); if (p.sight.distance(eye, to.normalize(), 0.05, far - 0.04) === Infinity) best = { s, ...spot(x, y, z, eye) } }
  }
  // On a full table, look closer, and then a smaller gap will do.
  if (!best && look < 2) return topAhead(p, eye, dir, look + 1)
  if (best) delete best.s
  return best
}

/** Open water before you, for what floats: a clear patch near where people swim. */
export function waterAhead(p, eye, dir) {
  const a = Math.atan2(dir.x, dir.z), floats = [...(p.brought?.values() || [])].map((b) => b.root.position), o = V(); let best = null
  for (const s of p.spots) {
    if (s.kind !== 'float') continue
    const y = s.h ?? -0.14
    // Nothing over it, so not under the edge.
    const clear = (x, z) => p.sight.distance(o.set(x, y + 1.2, z), DOWN, 0, 1.15) === Infinity
    for (let i = 0; i < 24; i++) {
      const r = 0.5 + 0.35 * Math.floor(i / 6), t = i * 1.05, x = s.x + Math.sin(t) * r, z = s.z + Math.cos(t) * r
      if (floats.some((q) => Math.hypot(q.x - x, q.z - z) < 1.1) || ![[0, 0], [0.6, 0], [-0.6, 0], [0, 0.6], [0, -0.6]].every(([i, j]) => clear(x + i, z + j))) continue
      const d = Math.hypot(x - eye.x, z - eye.z), off = Math.abs(Math.atan2(Math.sin(Math.atan2(x - eye.x, z - eye.z) - a), Math.cos(Math.atan2(x - eye.x, z - eye.z) - a))), cost = Math.abs(d - 3) + off * 4
      if (!best || cost < best.cost) best = { cost, ...spot(x, y, z, eye) }
    }
  }
  if (best) delete best.cost
  return best
}

export function around(game) {
  const p = game.here, eye = game.controls.free ? game.camera.position : V().set(game.controls.x, game.camera.position.y, game.controls.z), dir = game.camera.getWorldDirection(V())
  return {
    things: p.things.filter((t) => t.toggle).map((t) => ({ id: t.id, use: t.use, name: t.name, off: t.off, on: t.on })),
    dyes: Object.keys(parts(p)), floor: floorAhead(p, eye, dir, game.at(p.id)), top: topAhead(p, eye, dir), water: waterAhead(p, eye, dir),
  }
}
