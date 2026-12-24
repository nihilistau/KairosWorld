import * as THREE from 'three'
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js'
import { loadGLB } from './place.js'
import { standAt } from './cast.js'
import { makeFoot, onPlan } from './miniature.js'

// Who is standing where. Each person's model carries clips named after what they can do (stand,
// sit, lean ...); each place lists spots with a pose, and words that say what the spot is for.
// In the Map's miniature they are little figures instead: standing, a bit too big, on a disc.

const RIM = new THREE.Color('#8b7fd8')
const SMILE = 0.35      // how much of a smile everybody wears at rest

function personMaterial(src, uniforms) {
  const m = src.clone()
  if (m.map) m.map.anisotropy = 8
  const wet = /^(eyes|mouth)$/.test(src.name)      // eyes carry their own painted glint; neither takes rim light
  m.envMapIntensity = wet ? 0.1 : /hair/.test(src.name) ? 0.35 : 1
  const hair = /hair/.test(src.name)      // turns away from the eye everywhere: rim only at the very edge, and darker on the inside
  const skin = /^(face|skin)$/.test(src.name) && m.vertexColors      // no rim light where the skin is in shadow (nostrils, between the lips)
  if (m.alphaTest) m.alphaToCoverage = true
  if (wet) m.roughness = Math.max(m.roughness, 0.6)
  m.customProgramCacheKey = () => (wet ? 'kw-wet' : hair ? 'kw-hair' : skin ? 'kw-skin' : /lashes/.test(src.name) ? 'kw-lash' : 'kw-person')
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uRimColor; uniform vec3 uRimFrom; uniform float uRimPower, uPersonGain;')
      // lashes, brows, nostrils and dark hair stay dark: a lamp's gloss would lay a grey veil over them
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
        float gloss = ${wet ? '0.1' : hair ? '0.25' : skin || /lashes/.test(src.name) ? 'mix( 0.05, 1.0, smoothstep( 0.02, 0.28, diffuseColor.r ) )' : '1.0'};
        material.specularColor *= gloss; material.specularColorBlended *= gloss; material.specularF90 *= gloss;`)
      .replace('#include <opaque_fragment>', `
        { float f = pow( 1.0 - clamp( dot( normalize( normal ), normalize( vViewPosition ) ), 0.0, 1.0 ), ${hair ? '7.0' : '5.0'} );
          f *= smoothstep( 0.05, 0.7, dot( normalize( normal ), uRimFrom ) );      // from behind, above and one side, as the painter lit them
          outgoingLight = outgoingLight * uPersonGain + uRimColor * f * uRimPower * ${wet || /lashes/.test(src.name) ? '0.0 * ' : ''}${hair ? '( gl_FrontFacing ? 1.0 : 0.0 ) * ' : ''}( ${hair ? '0.10' : '0.35'} + ${hair ? '1.5' : '0.65'} * diffuseColor.rgb )${skin ? ' * smoothstep( 0.35, 0.85, vColor.g )' : ''};
          ${hair ? 'if ( ! gl_FrontFacing ) outgoingLight *= 0.6;' : ''} }
        #include <opaque_fragment>`)
  }
  return m
}

// What turning the head and eyes needs: which way each bone faces when the body looks straight ahead.
function makeGaze(body, root) {
  const part = (name) => {
    const bone = body.getObjectByName(name)
    let ahead = null
    body.traverse((o) => {
      const i = o.isSkinnedMesh && !ahead ? o.skeleton.bones.indexOf(bone) : -1
      if (i >= 0) ahead = new THREE.Vector3(0, 0, 1).transformDirection(o.skeleton.boneInverses[i])
    })
    return bone && ahead ? { bone, ahead, turn: 0 } : null
  }
  const head = part('head'), eyes = ['eye.L', 'eye.R', 'eyeL', 'eyeR'].map(part).filter(Boolean)
  if (!head || !eyes.length) return null
  const v = () => new THREE.Vector3(), q = () => new THREE.Quaternion()
  return { root, head, eyes, wait: 1, drift: new THREE.Vector2(), target: v(), at: v(), now: v(), want: v(), side: v(), up: v(), axis: v(), q: q(), p: q(), d: q() }
}

// The soft shadow under someone standing. One geometry and material, shared by everybody.
function makeBlob() {
  const n = 64, d = new Uint8Array(n * n * 4)
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const a = Math.max(0, 1 - Math.hypot(x - 31.5, y - 31.5) / 32); d.set([0, 0, 0, Math.round(200 * a * a)], (y * n + x) * 4)
  }
  const map = new THREE.DataTexture(d, n, n); map.needsUpdate = true; map.minFilter = map.magFilter = THREE.LinearFilter
  return { geometry: new THREE.PlaneGeometry(0.95, 0.75).rotateX(-Math.PI / 2),
    material: new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }) }
}

// The best free spot for someone doing `doing`: a word match first, then the order they are listed.
export function chooseSpot(spots, doing, taken) {
  const words = (doing || '').toLowerCase()
  const free = (spots || []).filter((s) => !taken.has(s.id))
  const score = (s) => (s.for || []).reduce((n, w) => n + (words.includes(w) ? 1 : 0), 0)
  return free.map((s, i) => [score(s), -i, s]).sort((a, b) => b[0] - a[0] || b[1] - a[1])[0]?.[2] || null
}

// Whether a spot can be seen from where the painter stood. Rooms also have spots behind the painter, for the walkable 2.0.
export function inPicture(spot, hero) {
  if (!hero) return true
  const [f, d] = [[hero.look[0] - hero.at[0], hero.look[2] - hero.at[2]], [spot.at[0] - hero.at[0], spot.at[2] - hero.at[2]]], n = Math.hypot(...f)
  const ahead = (d[0] * f[0] + d[1] * f[1]) / n, side = (d[1] * f[0] - d[0] * f[1]) / n
  return ahead > 0.3 && Math.abs((side / ahead) * (9 / 16) / Math.tan(hero.fov * Math.PI / 360) - 2 * (hero.shift?.[0] || 0)) < 0.95
}

const FIGURE = 1.42       // how much bigger than life the figures are
const onFeet = (spots) => (spots || []).filter((s) => ['stand', 'talk', 'lean', 'cook'].includes(s.pose || 'stand'))

export class People {
  constructor(world) {
    this.world = world
    this.list = []; this.on = {}; this.models = {}
    this.absent = []      // people somewhere on show who have no model, or no free spot
    this.speaking = null
    this.blob = makeBlob()
    this.group = new THREE.Group(); this.group.name = 'people'
    world.scene.add(this.group)
    this.uniforms = { uRimColor: { value: RIM }, uRimFrom: { value: new THREE.Vector3(0.62, 0.62, -0.48).normalize() }, uPersonGain: { value: 1 } }
    this.sources = {}     // id -> glb path, from the manifest
  }

  set(list) { this.list = list; return this.settle() }

  model(id) {
    const url = this.sources[id]
    if (!url) return null
    return (this.models[id] ||= loadGLB(`${this.world.base}${url}`).catch((e) => { console.warn(e.message); return null }))
  }

  // Put everyone where they belong in whatever is on show. Someone who is still doing the same
  // thing in the same place is left alone, so a refresh never makes anybody jump.
  async settle() {
    const job = (this.job = Symbol('settle'))
    const w = this.world
    const models = {}
    await Promise.all(this.list.filter((p) => w.places[p.location]).map(async (p) => { models[p.id] = await this.model(p.id) }))
    if (this.job !== job) return
    const taken = {}, stay = {}
    for (const p of this.list) {
      const x = this.on[p.id]
      if (!x || x.at !== w.places[p.location] || x.doing !== (p.doing || '') || (p.spot && p.spot !== x.spot.id)) continue
      stay[p.id] = x; (taken[p.location] ||= new Set()).add(x.spot.id)
    }
    for (const [id, x] of Object.entries(this.on)) if (!stay[id]) this.take(x)
    this.on = stay; this.absent = []
    for (const p of this.list) {
      const place = w.places[p.location]
      if (!place || this.on[p.id]) continue
      const used = (taken[p.location] ||= new Set())
      const spot = p.spot ? (place.info.spots || []).find((s) => s.id === p.spot) : (w.mode === 'mini' && chooseSpot(onFeet(place.info.spots), p.doing, used)) || chooseSpot(w.mode === 'mini' ? place.info.spots : (place.info.spots || []).filter((q) => inPicture(q, place.info.hero)), p.doing, used)
      if (!spot || !models[p.id]) { this.absent.push({ id: p.id, place: p.location }); continue }
      used.add(spot.id)
      this.on[p.id] = this.put(p, models[p.id], place, spot)
    }
    w.makeRoom()
    if (w.mode === 'mini') w.renderer.shadowMap.needsUpdate = true
    this.say(this.speaking)
  }

  put(p, gltf, place, spot0) {
    const mini = this.world.mode === 'mini'
    const spot = mini ? { ...spot0, pose: 'stand' } : spot0
    const root = new THREE.Group()
    const body = cloneSkinned(gltf.scene)
    const mats = new Map(), skeletons = new Set(), lids = []
    const glow = { value: 0.5 }     // the rim light: brighter on whoever is speaking
    body.traverse((o) => {
      if (!o.isMesh) return
      o.frustumCulled = false
      const src = o.material
      if (!mats.has(src)) mats.set(src, personMaterial(src, { ...this.uniforms, uRimPower: glow }))
      o.material = mats.get(src)
      if (o.material.transparent) o.renderOrder = 2
      o.userData.person = p.id
      if (o.skeleton) skeletons.add(o.skeleton)
      const blink = o.morphTargetDictionary?.blink
      if (blink !== undefined) lids.push([o.morphTargetInfluences, blink])
      const smile = o.morphTargetDictionary?.smile
      if (smile !== undefined) o.morphTargetInfluences[smile] = SMILE
    })
    root.add(body)
    const mixer = new THREE.AnimationMixer(body)
    const clip = (...names) => {
      for (const n of names) { const c = gltf.animations.find((k) => k.name === n); if (c) return mixer.clipAction(c) }
      return null
    }
    const high = spot.pose === 'sit' && spot.at[1] > 0.58      // a stool, the edge of a bed: the feet hang
    const rest = clip(high ? 'perch' : spot.pose, spot.pose, 'stand') || (gltf.animations[0] && mixer.clipAction(gltf.animations[0]))
    const talk = (spot.pose || 'stand') === 'stand' ? clip('talk') : null
    if (rest) {
      rest.play()
      rest.time = this.world.still ? (this.world.moment || 0) % rest.getClip().duration : rest.getClip().duration * ((p.id.charCodeAt(0) * 0.37) % 1)
      mixer.update(0)
    }
    if (mini) {      // on open floor near their spot; whoever sits or lies in the place itself stands beside it, facing you
      const upright = onFeet([spot0]).length, [x, z] = onPlan(place.info, spot0.at[0], spot0.at[2])
      const others = Object.values(this.on).filter((o) => o.at === place).map((o) => o.root.position), at = standAt(place, x, z, others)
      root.position.set(at.x, 0, at.z); root.scale.setScalar(FIGURE)
      root.rotation.y = (upright ? (spot0.yaw || 0) + (place.info.plan.rot || 0) : this.world.mini.yaw) * Math.PI / 180
      body.traverse((o) => { o.castShadow = o.isMesh })
    } else {
      root.position.set(...spot.at)
      root.rotation.y = (spot.yaw || 0) * Math.PI / 180
    }
    place.group.add(root)
    const foot = mini ? makeFoot(p.you) : null
    if (foot) { root.add(foot); body.position.y += 0.07 }
    if (onFeet([spot]).length) {
      const b = new THREE.Mesh(this.blob.geometry, this.blob.material); b.position.y = 0.006; b.renderOrder = 1; root.add(b)
    }
    const head = body.getObjectByName('head') || body
    const gaze = mini ? null : makeGaze(body, root)
    return { root, body, foot, mixer, rest, talk, glow, head, mats: [...mats.values()], skeletons, lids, gaze, blink: 1 + Math.random() * 3, at: place, place: p.location, doing: p.doing || '', spot }
  }

  // Take one person off the stage. Their model stays loaded; only this copy's own parts go.
  take(x) {
    x.root.removeFromParent()
    x.mixer.stopAllAction()
    x.mats.forEach((m) => m.dispose())
    x.foot?.traverse((o) => { o.geometry.dispose(); o.material.dispose() })
    x.skeletons.forEach((s) => s.dispose())
  }

  leave() {
    Object.values(this.on).forEach((x) => this.take(x))
    this.on = {}; this.absent = []
  }

  // Whoever is speaking is lit a little brighter, and moves their hands if they can.
  say(id) {
    this.speaking = id
    for (const [k, x] of Object.entries(this.on)) {
      const on = k === id
      if (!x.talk || x.talking === on || (!on && !x.talking)) continue
      x.talking = on
      const [from, to] = on ? [x.rest, x.talk] : [x.talk, x.rest]
      to.reset().play(); from.crossFadeTo(to, 0.4, false)
    }
  }

  hit(ray) {
    let best = null
    for (const [id, x] of Object.entries(this.on)) {
      const c = new THREE.Vector3(); x.head.getWorldPosition(c)
      const s = new THREE.Vector3(); x.root.getWorldPosition(s)
      const seg = ray.ray.distanceSqToSegment(s, c)
      if (seg < 0.07 && (!best || seg < best.d)) best = { id, d: seg }
    }
    return best?.id || null
  }

  // Where each head is on screen, for the name tags. Someone without a model floats over the
  // middle of their place in the miniature, and has no spot at all (`off`) inside a place.
  tags() {
    const out = Object.entries(this.on).map(([id, x]) => {
      const v = new THREE.Vector3(); x.head.getWorldPosition(v); v.y += this.world.mode === 'mini' ? 0.45 : 0.26
      return { id, place: x.place, ...this.world.screen(v) }
    })
    const n = {}
    for (const { id, place } of this.absent) {
      const p = this.world.places[place], i = (n[place] = (n[place] ?? -1) + 1)
      const s = p && this.world.mode === 'mini' ? this.world.screen(new THREE.Vector3((p.floor.x0 + p.floor.x1) / 2, 0.9, (p.floor.z0 + p.floor.z1) / 2)) : null
      out.push(s ? { id, place, ...s, y: s.y - i * 24 } : { id, place, off: true })
    }
    return out
  }

  update(dt) {
    const still = this.world.still
    for (const [id, x] of Object.entries(this.on)) {
      x.mixer.update(still ? 0 : dt)
      if (x.gaze) this.lookAt(id, x, still ? 10 : dt)
      if (!still && x.lids.length) {     // a blink every few seconds, sometimes two together
        x.blink -= dt
        const k = Math.max(0, 1 - Math.abs(x.blink + 0.09) / 0.09)
        for (const [w, i] of x.lids) w[i] = k * k * (3 - 2 * k)
        if (x.blink < -0.18) x.blink = Math.random() < 0.15 ? 0.12 : 2 + Math.random() * 4
      }
      x.glow.value += ((id === this.speaking ? 1.5 : 0.5) - x.glow.value) * Math.min(1, dt * 5)
    }
  }

  // Whoever is listening looks at the one speaking; everybody else looks at you, the viewer, when you
  // are more or less in front of them. The eyes do most of it and the head follows a little way.
  lookAt(id, x, dt) {
    const g = x.gaze, who = this.speaking !== id && this.on[this.speaking]?.place === x.place ? this.on[this.speaking] : null
    const target = who ? who.head.getWorldPosition(g.target).add(g.up.set(0, 0.08, 0)) : g.target.copy(this.world.camera.position)
    if (!this.world.still) {       // eyes never rest dead still: a small jump now and then, and a glance away
      g.wait -= dt
      if (g.wait < 0) { const off = Math.random() < 0.22; g.drift.set((Math.random() - 0.5) * (off ? 0.9 : 0.05), (Math.random() - 0.6) * (off ? 0.35 : 0.03)); g.wait = off ? 0.6 + Math.random() : 1 + Math.random() * 3.5 }
    }
    g.root.updateMatrixWorld(true)
    const turn = (part, most, share) => {
      const b = part.bone
      b.getWorldPosition(g.at); b.getWorldQuaternion(g.q)
      g.now.copy(part.ahead).applyQuaternion(g.q)
      g.want.copy(target).sub(g.at).normalize()
      if (part !== g.head) { g.side.set(-g.want.z, 0, g.want.x).normalize(); g.want.addScaledVector(g.side, g.drift.x).addScaledVector(g.up.set(0, 1, 0), g.drift.y).normalize() }
      const angle = g.now.angleTo(g.want)
      const goal = angle > 1.25 ? 0 : Math.min(angle * share, most)
      part.turn += (goal - part.turn) * Math.min(1, dt * (part === g.head ? 3 : 14))
      if (part.turn < 1e-3) return
      g.axis.crossVectors(g.now, g.want).normalize()
      g.d.setFromAxisAngle(g.axis, part.turn)
      b.parent.getWorldQuaternion(g.p)
      b.quaternion.copy(g.p.invert().multiply(g.d).multiply(g.q))
      b.updateMatrixWorld(true)
    }
    turn(g.head, 0.42, 0.45)
    g.eyes.forEach((e) => turn(e, 0.42, 1))
  }

  dispose() {
    this.leave(); this.group.removeFromParent()
    this.blob.geometry.dispose(); this.blob.material.map.dispose(); this.blob.material.dispose()
  }
}
