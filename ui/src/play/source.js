import * as THREE from 'three'
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js'
import { loadGLB } from '../world3d/place.js'
import { modelPlace as areaPlace } from './areas.js'
import { dyePerson, dyePlace } from './dyes.js'
import { mannequin } from './mannequin.js'
import { Mirror, dropModel, modelPlace } from './model.js'
import { plainPlace } from './place.js'
import { burn, furnish } from './objects.js'
import { fit, light, outlook } from './outlook.js'
import { Pipeline } from './render/pipeline.js'
import { Probes } from './render/probe.js'
import { AIR, Sky } from './render/sky.js'
import { dress, drip, paint, roomUniforms } from './render/surfaces.js'
import { clothOf, dressIn, undress } from './wardrobe.js'
import { Atmosphere } from './weather.js'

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
  const air = new Atmosphere(); air.set(map.now, map.look?.weather)
  const lampsOf = (id) => S.map.look?.places?.[id]?.light || null
  // Everything outside, as it is now: the sky, then the light each place gets from it.
  const outside = (places) => { const A = air.now; AIR.flash.value = A.flash; AIR.rain.value = A.rain; drip(Math.min(1, A.rain)); const new_ = sky?.set(A); for (const p of places) light(p, A, lampsOf(p.id)); return new_ }
  // What was asked for here: other colours, new things. True when that changed anything to be seen.
  const wished = (p, from) => { const a = dyePlace(p, S.map.look?.places?.[p.id]?.dyes), b = furnish(p, S.map.items || [], from); if (b) { dress(p.scene, p.room); for (const q of p.brought.values()) q.root.traverse((o) => { if (o.isMesh && !o.material.transparent) o.castShadow = o.receiveShadow = true }) } return a || b }
  const people = new Map()         // model -> whose it is
  // Someone's own colours, and the outfit they changed into. A new outfit is fetched first, and goes on when it is there.
  const clad = async (m, id) => {
    const on = S.map.look?.outfits?.[id], url = on && models.wardrobe?.[id]?.[on.outfit], want = url ? on.outfit : null
    m.userData.want = want
    if (want !== (m.userData.wearing || null)) {
      if (!want) undress(m)
      else {
        const gltf = await (avatars[url] ||= loadGLB(url)).catch((e) => { delete avatars[url]; console.warn(`${id}, ${want}: ${e.message}`); return null })
        if (!gltf || m.userData.want !== want || !people.has(m)) return
        if (dressIn(m, gltf, want)) for (const o of m.userData.outfit) o.material.userData.lift = 0.11
      }
    }
    clothOf(m, S.map.look?.outfits?.[id]?.fabric)
    dyePerson(m, S.map.look?.clothes?.[id])
  }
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
    /** What the engine says now. `at`: be there at once, with nothing to watch. */
    world(m, { at = false } = {}) {
      const was = JSON.stringify(S.map.look?.places)
      S.map = m; air.set(m.now, m.look?.weather, { at })
      for (const p of made) if (p.scene && wished(p, S.from?.(p))) p.stale = 0.3
      for (const [model, id] of people) clad(model, id)
      if (!air.moving) { const lamps = was !== JSON.stringify(m.look?.places); if (outside(made) || lamps) for (const p of made) p.stale = 0.6 }
      else if (was !== JSON.stringify(m.look?.places)) outside(made)
    },
    get air() { return air },
    /** Tells where someone stands in a place, so that nothing new shuts them in. */
    set from(f) { S.from = f },
    /** What the sounds of a place go by. */
    weather: (p) => ({ air: air.now, outside: !p.walls, asked: !!S.map.look?.weather }),
    underfoot: (p) => (p.walls ? null : air.air.snow > 0.5 ? { surface: 'snow' } : { surface: p.surface, wet: p.wet && air.air.rain > 0.1 }),
    renderer(canvas) {
      renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' })
      renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap
      paint(renderer); sky = new Sky(renderer); sky.set(air.now); probes = new Probes(renderer); pipe = new Pipeline(renderer); mirror = new Mirror()
      return renderer
    },
    get pipe() { return pipe },
    resize(w, h, pr) { pipe.size(Math.round(w * pr), Math.round(h * pr)) },
    has: (id) => !!byId()[id],
    async place(id) {
      const me = byId()[id], info = models.places?.[id], spec = { id, name: me.name, kind: me.kind, exits: ways(id), sky: sky.texture }
      // The world's own model, then one that comes with the app, else (or when it won't load) a furnished room.
      const p = (info && await modelPlace({ ...spec, url: info.glb, info }).catch((e) => { console.warn(`${id}: ${e.message}`); return null }))
        || await areaPlace(spec).catch((e) => { console.warn(`${id}: ${e?.message || e}`); return null }) || plainPlace(spec)
      made.add(p)
      p.scene = new THREE.Scene(); p.scene.add(p.root); p.room = roomUniforms(); p.room.kwWet.value = p.wetness || 0;
      if (p.walls) { p.room.kwBox.value = 1; p.room.kwMin.value.set(...p.walls.min); p.room.kwMax.value.set(...p.walls.max); p.room.kwEye.value.set(...p.probe) }
      // Doors move, so they are followed from frame to frame like people are.
      for (const e of p.exits) e.group.traverse((o) => { if (o !== e.portal) o.layers.enable(1) })
      for (const t of p.things) t.tick?.(1, 0)
      p.scene.environmentIntensity = p.look?.fill ?? 1; shades(p, true)
      if (!p.out) outlook(p, { outside: !p.walls })
      fit(p); outside([p])
      wished(p); burn(p, 1, 0)
      dress(p.scene, p.room); probes.take(p)
      return p
    },
    async person(id) {
      const url = models.people?.[id], gltf = url && await (avatars[id] ||= loadGLB(url).catch((e) => { console.warn(`${id}: ${e.message}`); return null }))
      const m = gltf ? avatar(gltf) : mannequin(id, build(id))
      m.userData.fleeting = true
      m.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.layers.enable(1); o.material.userData.lift = gltf ? 0.11 : 0.045 } })
      people.set(m, id); await clad(m, id)
      return m
    },
    /** Someone's model is no longer used. */
    parted(m) { people.delete(m) },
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
    tick(dt, t, p) {
      clock = t; for (const f of p.ticks || []) f(t)
      burn(p, dt, t)
      if (air.tick(dt, S.strike)) {
        // While it changes, the place you are in follows; the others are brought up to date at the end.
        const over = !air.moving; outside(over ? made : [p]); S.changing = (S.changing || 0) + dt
        if (over || S.changing > 1.3) { S.changing = 0; if (!air.flash) for (const q of over ? made : [p]) q.stale = Math.max(q.stale || 0, 0.01) }
      }
      if (p.stale > 0) { p.stale -= dt; if (p.stale <= 0) probes.take(p, { bounces: 1 }) }
    },
    /** Called with the seconds until the thunder is heard. */
    set strike(f) { S.strike = f },
    begin(dt) { pipe.begin(dt) },
    draw(p, cam, rt, dt, portal) {
      dress(p.scene, p.room); shades(p)
      // Seen through a doorway the camera is cut off at the door; the mirror needs it whole.
      if (p.model?.wet.length) { eye.copy(cam, false); if (portal && S.lens) eye.projectionMatrix.copy(S.lens); eye.matrixWorld.copy(cam.matrixWorld); eye.matrixWorldInverse.copy(cam.matrixWorldInverse); mirror.draw(renderer, p, eye, pipe.w, pipe.h) }
      if (!portal) S.lens = (S.lens || new THREE.Matrix4()).copy(cam.projectionMatrix)
      if (portal) { for (const f of p.ticks || []) f(clock); pipe.portal(p, cam, rt) } else pipe.render(p, cam, dt)
    },
    free(p) { made.delete(p); p.env?.dispose(); p.cover?.map.dispose(); p.free ? p.free() : dropModel(p) },
    dispose() { pipe.dispose(); probes.dispose(); sky.dispose(); mirror.dispose(); renderer.dispose() },
  }
}
