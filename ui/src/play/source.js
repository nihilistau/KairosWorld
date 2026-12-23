import * as THREE from 'three'
import { mannequin } from './mannequin.js'
import { plainPlace } from './place.js'

// Where places and people come from, and how they are drawn.
export async function makeSource({ map, characters }) {
  const S = { map }, made = new Set()
  const byId = () => Object.fromEntries(S.map.places.map((p) => [p.id, p]))
  const cast = Object.fromEntries(characters.map((c) => [c.id, c]))
  const build = (id) => (/^he\b/i.test(cast[id]?.pronouns || '') ? 'male' : 'female')
  let renderer
  // Connections are written on either end; a door shows on both.
  const ways = (id) => {
    const all = byId(), me = all[id]
    const ids = new Set(me?.connections || [])
    for (const p of S.map.places) if (p.connections?.includes(id)) ids.add(p.id)
    return [...ids].filter((x) => all[x] && all[x].kind !== 'region').map((to) => ({ to, label: all[to].name, travel: me.travel?.[to] ?? all[to].travel?.[id] ?? 0, kind: all[to].kind === 'outdoor' || me.kind === 'outdoor' ? 'slide' : 'hinge' }))
  }
  return {
    world(m) { S.map = m; for (const p of made) p.clock?.(m.now) },
    renderer(canvas) { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; return renderer },
    has: (id) => !!byId()[id],
    async place(id) {
      const me = byId()[id]
      const p = plainPlace({ id, name: me.name, kind: me.kind, exits: ways(id), now: S.map.now }); made.add(p)
      p.scene = new THREE.Scene(); p.scene.background = new THREE.Color(0x101522); p.scene.add(p.root)
      return p
    },
    async person(id) { const m = mannequin(id, build(id)); m.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true }); return m },
    nextHop(from, to) {
      const prev = { [from]: null }, q = [from]
      while (q.length) { const n = q.shift(); if (n === to) break; for (const w of ways(n)) if (!(w.to in prev)) { prev[w.to] = n; q.push(w.to) } }
      if (!(to in prev)) return null
      let n = to; while (prev[n] && prev[n] !== from) n = prev[n]
      return n
    },
    draw(p, cam, rt) { renderer.setRenderTarget(rt); renderer.render(p.scene, cam); renderer.setRenderTarget(null) },
    free(p) { made.delete(p) },
    dispose() { renderer.dispose() },
  }
}
