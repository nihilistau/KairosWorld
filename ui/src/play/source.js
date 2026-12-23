import * as THREE from 'three'
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js'
import { loadGLB } from '../world3d/place.js'
import { modelPlace as areaPlace } from './areas.js'
import { daylight } from './kinds.js'
import { mannequin } from './mannequin.js'
import { Mirror, dropModel, modelPlace } from './model.js'
import { plainPlace } from './place.js'
import { Pipeline } from './render/pipeline.js'
import { Probes } from './render/probe.js'
import { Sky } from './render/sky.js'
import { dress, metric, paint, roomUniforms } from './render/surfaces.js'

// Somebody's own model, with materials of their own so that no two people share a light.
function avatar(gltf) {
  const m = cloneSkinned(gltf.scene), mats = new Map()
  m.traverse((o) => {
    if (!o.isMesh) return
    o.frustumCulled = false
    if (!mats.has(o.material)) {
      const c = o.material.clone(), n = c.name; c.userData = {}
      // Eyes carry a painted glint, and dark hair would turn grey under every lamp's shine.
      if (/^(eyes|mouth)$/.test(n)) { c.envMapIntensity = 0.1; c.roughness = Math.max(c.roughness, 0.6) } else if (/hair|lash/.test(n)) { c.envMapIntensity = 0.35; c.roughness = Math.max(c.roughness, 0.55) }
      if (c.map) c.map.anisotropy = 8
      mats.set(o.material, c)
    }
    o.material = mats.get(o.material)
    if (o.material.transparent) o.renderOrder = 2
  })
  return m
}

// Where places and people come from, and how they are drawn.
// `models` is what the world has made by hand ({places, people}, from api.scene3d): anything not in
// it, or that will not load, is made here instead.
export async function makeSource({ map, characters, models = {} }) {
  const S = { map }, made = new Set()
  const byId = () => Object.fromEntries(S.map.places.map((p) => [p.id, p]))
  const cast = Object.fromEntries(characters.map((c) => [c.id, c]))
  const build = (id) => (/^he\b/i.test(cast[id]?.pronouns || '') ? 'male' : 'female')
  const avatars = {}, eye = new THREE.PerspectiveCamera()
  let renderer, pipe, probes, sky, mirror, clock = 0
  const setSky = () => sky?.set(daylight(S.map.now))
  // A lamp's shadows are drawn again only while someone moves near it or something in the room changes.
  const at = new THREE.Vector3(), by = new THREE.Vector3()
  const shades = (p, all) => {
    for (const l of p.lamps || []) {
      if (!l.castShadow) continue
      l.shadow.autoUpdate = false
      l.shadow.needsUpdate = all || p.stale > 0 || (l.intensity > 0.01 && (l.isDirectionalLight || p.exits.some((e) => e.open > 0 && e.open < 1) || p.scene.children.concat(p.root.children).some((o) => o.userData.fleeting && o.getWorldPosition(by).distanceTo(l.getWorldPosition(at)) < Math.min(l.distance || 9, 5))))
    }
  }
  // Connections are written on either end; a door shows on both.
  const ways = (id) => {
    const all = byId(), me = all[id]
    const ids = new Set(me?.connections || [])
    for (const p of S.map.places) if (p.connections?.includes(id)) ids.add(p.id)
    return [...ids].filter((x) => all[x] && all[x].kind !== 'region').map((to) => ({ to, label: all[to].name, travel: me.travel?.[to] ?? all[to].travel?.[id] ?? 0, kind: all[to].kind === 'outdoor' || me.kind === 'outdoor' ? 'slide' : 'hinge' }))
  }
  return {
    world(m) { S.map = m; if (setSky()) for (const p of made) { p.clock?.(m.now); p.stale = 1 } },
    renderer(canvas) {
      renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' })
      renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap
      paint(renderer); sky = new Sky(renderer); setSky(); probes = new Probes(renderer); pipe = new Pipeline(renderer); mirror = new Mirror()
      return renderer
    },
    get pipe() { return pipe },
    resize(w, h, pr) { pipe.size(Math.round(w * pr), Math.round(h * pr)) },
    has: (id) => !!byId()[id],
    async place(id) {
      const me = byId()[id], info = models.places?.[id], spec = { id, name: me.name, kind: me.kind, exits: ways(id), now: S.map.now, sky: sky.texture }
      // The world's own model, then one that comes with the app, else (or when it won't load) a furnished room.
      const p = (info && await modelPlace({ ...spec, url: info.glb, info }).catch((e) => { console.warn(`${id}: ${e.message}`); return null }))
        || await areaPlace(spec).catch((e) => { console.warn(`${id}: ${e?.message || e}`); return null }) || plainPlace(spec)
      made.add(p)
      p.scene = new THREE.Scene(); p.scene.add(p.root); p.room = roomUniforms(); p.room.kwWet.value = p.wetness || 0; if (p.daylight) p.room.kwDay.value = p.daylight
      if (p.walls) { p.room.kwBox.value = 1; p.room.kwMin.value.set(...p.walls.min); p.room.kwMax.value.set(...p.walls.max); p.room.kwEye.value.set(...p.probe) }
      // Doors move, so they are followed from frame to frame like people are.
      for (const e of p.exits) e.group.traverse((o) => { if (o !== e.portal) o.layers.enable(1) })
      for (const t of p.things) t.tick?.(1, 0)
      p.scene.environmentIntensity = p.look?.fill ?? 1; shades(p, true)
      dress(p.scene, p.room); probes.take(p)
      return p
    },
    async person(id) {
      const url = models.people?.[id], gltf = url && await (avatars[id] ||= loadGLB(url).catch((e) => { console.warn(`${id}: ${e.message}`); return null }))
      const m = gltf ? avatar(gltf) : mannequin(id, build(id))
      m.userData.fleeting = true
      m.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.layers.enable(1); o.material.userData.lift = gltf ? 0.11 : 0.045 } })
      return m
    },
    nextHop(from, to) {
      const prev = { [from]: null }, q = [from]
      while (q.length) { const n = q.shift(); if (n === to) break; for (const w of ways(n)) if (!(w.to in prev)) { prev[w.to] = n; q.push(w.to) } }
      if (!(to in prev)) return null
      let n = to; while (prev[n] && prev[n] !== from) n = prev[n]
      return n
    },
    /** Something in the place was switched on or off: the light it gives all round is taken again. */
    changed(p) { p.stale = 0.45 },
    /** You went through a door (`m` takes the old room to the new), or are suddenly somewhere else. */
    crossed(m) { pipe.rebase(m) },
    jumped() { pipe.fresh = true },
    tick(dt, t, p) { clock = t; for (const f of p.ticks || []) f(t); if (p.stale > 0) { p.stale -= dt; if (p.stale <= 0) probes.take(p, { bounces: 1 }) } },
    begin(dt) { pipe.begin(dt) },
    draw(p, cam, rt, dt, portal) {
      dress(p.scene, p.room); shades(p)
      // Seen through a doorway the camera is cut off at the door; the mirror needs it whole.
      if (p.model?.wet.length) { eye.copy(cam, false); if (portal && S.lens) eye.projectionMatrix.copy(S.lens); eye.matrixWorld.copy(cam.matrixWorld); eye.matrixWorldInverse.copy(cam.matrixWorldInverse); mirror.draw(renderer, p, eye, pipe.w, pipe.h) }
      if (!portal) S.lens = (S.lens || new THREE.Matrix4()).copy(cam.projectionMatrix)
      if (portal) { for (const f of p.ticks || []) f(clock); pipe.portal(p, cam, rt) } else pipe.render(p, cam, dt)
    },
    free(p) { made.delete(p); p.env?.dispose(); p.free ? p.free() : dropModel(p) },
    dispose() { pipe.dispose(); probes.dispose(); sky.dispose(); mirror.dispose(); renderer.dispose() },
  }
}
