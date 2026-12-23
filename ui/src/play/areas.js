import * as THREE from 'three'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { leaves, looking, moved, pair, seats, thingOf } from './marks.js'
import { BODY, CELL, isOpen, keepReachable, nearest } from './nav.js'
import { makePlace, triangles } from './place.js'
import { makeThing } from './things.js'

// Places modelled at full size (tools/world3d/areas). Their light is baked into a picture, so a room full
// of lamps costs no more than an empty one. The lamps are still there for people, for highlights and for
// shadows of whoever stands in their light; on the baked surfaces they only take light away.

const PI = Math.PI, HERE = `${import.meta.env?.BASE_URL ?? '/'}areas/`
// How a place sounds underfoot and around, and how its picture is graded: `exposure` how bright, `deep` how dark the
// shadows, `tone` how strong the colours, `shine` how much lamps glint, `ripple` how rough the wet is, `glint` how far
// street lamps show in it, `glow` more or less light from what shines by itself, `air` its haze and rain, `probe` where
// its reflections are caught from.
const LOOK = {
  'john-lucia-lounge': { surface: 'wood', exposure: 0.72, deep: 1.15, tone: 0.84 },
  library: { surface: 'wood', exposure: 0.5, deep: 1.3, bed: { echo: 0.24, loops: { room: 1 } } },
  'campus-cafe': { surface: 'wood', exposure: 0.72, deep: 1.15, bed: { echo: 0.2, loops: { room: 0.8, crowd: 0.8, fridge: 0.3 } } },
  'food-court': { surface: 'tile', exposure: 0.75, deep: 1.2, bed: { echo: 0.34, loops: { room: 0.6, crowd: 1, fridge: 0.3 } } },
  'shopping-mall': { surface: 'tile', exposure: 0.85, deep: 1.2, bed: { echo: 0.4, loops: { room: 0.6, crowd: 1 } } },
  university: { surface: 'wet', exposure: 0.6, shine: 0.6, air: { lamp: 0.001, fog: 0.0015, rain: 0.25 } },
  'shannon-world': { surface: 'wet', exposure: 0.8, deep: 0.85, shine: 1, ripple: 2.5, glint: 0.1, probe: [0, 4, 4], glow: { lights: 3.5, towers: 1.1, far: 0.7, sky: 0.9 }, air: { lamp: 0.0001, fog: 0.0003, rain: 0.25 } },
  'john-lucia-home': { surface: 'wet', exposure: 0.62, air: { lamp: 0.0004, fog: 0.0015, rain: 0.25 } },
}

let known = null
/** The ids that have a model. */
export function modelled() {
  known ||= fetch(`${HERE}index.json`).then((r) => (r.ok ? r.json() : [])).then((l) => new Set(Array.isArray(l) ? l : []), () => { known = null; return new Set() })
  return known
}

const V = (a) => new THREE.Vector3(...a)
const picture = (name) => new THREE.TextureLoader().loadAsync(HERE + name).then((t) => { t.flipY = false; t.channel = 1; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; return t })

/** The modelled place `id`, or null when there is none. `exits` are the world's ways out of it. */
export async function modelPlace({ id, name, exits = [] }) {
  if (!(await modelled()).has(id)) return null
  const file = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(`${HERE}${id}.glb`)
  const about = file.scene.userData, [light, lampLight] = await Promise.all([picture(about.light.map), about.light.lamps ? picture(about.light.lamps) : null])
  return build({ id, name, exits, root: file.scene, about, light, lampLight })
}

// -- surfaces -------------------------------------------------------------------------------------------

const LUM = 'vec3(.3,.6,.1)'
const BEGIN = THREE.ShaderChunk.lights_fragment_begin
  // What each lamp would give with nothing in its way, on the plain and on the bumpy surface, and what is left with people in it.
  .replace(/get(?:Point|Spot|Directional)LightInfo\([^;]*;/g, '$&\n kwF += max(dot(nonPerturbedNormal,directLight.direction),0.)*directLight.color; kwU += max(dot(normal,directLight.direction),0.)*directLight.color;')
  .replace(/RE_Direct\( directLight/g, 'kwS += max(dot(nonPerturbedNormal,directLight.direction),0.)*directLight.color;\n $&')
const MAPS = THREE.ShaderChunk.lights_fragment_maps.replace('vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity;', `
    vec3 kwT = lightMapTexel.rgb*lightMapTexel.rgb, lightMapIrradiance = kwT/max(1.-kwT,vec3(.006)); lightMapIrradiance = pow(lightMapIrradiance,vec3(kwDeep))*lightMapIntensity;
    #ifdef KW_FROM
    if(kwDim>.0){
      // Some lamps are off: the share of the light that is not theirs stays, and theirs is split by how near each one is.
      vec3 s = texture2D(kwLampMap,vLightMapUv).rgb; s *= s; vec3 n = normalize((vec4(nonPerturbedNormal,0.)*viewMatrix).xyz); float all = 1e-5, on = 0.;
      for(int i=0;i<KW_FROM;i++){ vec3 l = kwFrom[i].xyz-vKwW; float d2 = dot(l,l)+.02, a = kwFrom[i].w*max(dot(n,l)*inversesqrt(d2)*.85+.15,.02)/d2; all += a; on += a*kwOn[i]; }
      lightMapIrradiance *= mix(vec3(1.),s,1.-on/all);
    }
    #endif
    { float full = dot(kwF,${LUM}), had = dot(lightMapIrradiance,${LUM});
      // A lamp that something stands in front of makes no highlight here.
      kwOpen = clamp(had*1.15/max(full,1e-4),0.,1.); kwOpen *= kwOpen;
      float soft = max(had-full,had*.35); lightMapIrradiance *= clamp((soft+dot(kwU,${LUM}))/max(soft+full,1e-4),.45,1.8);
      lightMapIrradiance *= 1.-min(dot(kwF-kwS,${LUM})/max(had,full*.6+1e-4),.85); }`)
  // The reflection is caught once, in the middle of the room: in a dark corner there is less of it.
  .replace('radiance += iblRadiance;', `{ float all = dot(textureLod(envMap,envMapRotation*transformNormalByInverseViewMatrix(geometryNormal,viewMatrix),ENVMAP_MAX_LOD).rgb,${LUM})*PI*envMapIntensity;
    radiance += iblRadiance*mix(1.,clamp(dot(irradiance,${LUM})/max(all,1e-4),.08,1.5),smoothstep(.1,.45,material.roughness)); }`)

// A street lamp throws its light straight down, but its glass is seen in a wet road from far away.
const GLINT = `
  #ifdef KW_GLINT
  { ReflectedLight r = ReflectedLight(vec3(0.),vec3(0.),vec3(0.),vec3(0.)); IncidentLight g; g.visible = true;
    for(int i=0;i<KW_GLINT;i++){ vec3 l = (viewMatrix*vec4(kwGlint[i],1.)).xyz-geometryPosition; g.direction = normalize(l); g.color = kwGlow[i]/dot(l,l);
      RE_Direct(g,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,r); }
    kwR = r.directSpecular; }
  #endif`

/** One material for a surface whose light is in the picture. */
function bake(m, room) {
  m.lightMap = room.light; m.lightMapIntensity = room.scale * PI; m.userData.baked = true
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, room.uniforms, { kwF0: { value: m.userData.f0 ?? 0.04 }, kwDeep: room.deep, kwShine: room.shine, kwTone: room.tone })
    const n = room.uniforms.kwFrom?.value.length, g = (m.userData.f0 ?? 0) > 0.1 ? room.uniforms.kwGlint?.value.length : 0
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <lightmap_pars_fragment>', `#include <lightmap_pars_fragment>\n uniform float kwF0, kwDeep, kwShine, kwTone;\n${n ? `#define KW_FROM ${n}\n uniform vec4 kwFrom[KW_FROM]; uniform float kwOn[KW_FROM], kwDim; uniform sampler2D kwLampMap;` : ''}${g ? `#define KW_GLINT ${g}\n uniform vec3 kwGlint[KW_GLINT], kwGlow[KW_GLINT];` : ''}`)
      .replace('#include <color_fragment>', `#include <color_fragment>\n diffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb,${LUM})),diffuseColor.rgb,kwTone);`)
      // How much it mirrors when looked at straight on: a wet or polished floor more than most.
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>\n material.specularColor = vec3(kwF0); material.specularColorBlended = mix(material.specularColor,diffuseColor.rgb,metalnessFactor);`)
      .replace('#include <lights_fragment_begin>', `vec3 kwF = vec3(0.), kwU = vec3(0.), kwS = vec3(0.); float kwOpen = 1.; vec3 kwR = vec3(0.), kwLost = vec3(0.);\n${BEGIN}\n${GLINT}`)
      .replace('#include <lights_fragment_maps>', MAPS)
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n reflectedLight.directDiffuse = vec3(0.); reflectedLight.directSpecular *= kwOpen*kwShine; reflectedLight.directSpecular += kwR;\n metalnessFactor = max(metalnessFactor,(kwF0-.04)/.66);')
  }
  m.customProgramCacheKey = () => `area${room.uniforms.kwFrom?.value.length || 0} ${(m.userData.f0 ?? 0) > 0.1 ? room.uniforms.kwGlint?.value.length || 0 : 0}`
}
/** A sky farther off than the camera sees is still drawn, behind everything. */
function beyond(m) {
  m.onBeforeCompile = (sh) => { sh.vertexShader = sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n if(gl_Position.w>300.) gl_Position.z = min(gl_Position.z,gl_Position.w*.99999-.003);') }
  m.customProgramCacheKey = () => 'far'
}
/** Glass keeps its reflections however clear it is. */
function glass(m) {
  m.premultipliedAlpha = true
  m.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', `gl_FragColor = vec4((totalDiffuse+totalEmissiveRadiance)*diffuseColor.a+totalSpecular*${m.userData.air ? '0.' : 'max(diffuseColor.a,.35)'}, diffuseColor.a);`).replace('#include <premultiplied_alpha_fragment>', '') }
  m.customProgramCacheKey = () => (m.userData.air ? 'airy' : 'glass')
}

function dressed(root, room) {
  const done = new Set()
  root.traverse((o) => {
    if (!o.isMesh) return
    const m = o.material, how = m.userData.lit
    o.castShadow = false; o.receiveShadow = true
    if (how === 'glow') { o.geometry.computeBoundingSphere(); if (o.geometry.boundingSphere.radius * o.matrixWorld.getMaxScaleOnAxis() > 250) o.frustumCulled = false }
    if (m.transparent) o.renderOrder = how === 'bake' ? 2 : 1
    if (done.has(m)) return
    done.add(m)
    // A lacquer coat reads as a little less rough: it is one layer here.
    if (m.userData.coat) m.roughness *= 1 - 0.35 * m.userData.coat
    for (const t of [m.map, m.normalMap, m.roughnessMap, m.emissiveMap]) if (t) t.anisotropy = 8
    if (o.frustumCulled === false) beyond(m)
    if (how === 'bake') bake(m, room)
    else { if (how === 'glow') m.userData.baked = true; if (m.transparent) glass(m) }
  })
  return done
}

// -- the place -------------------------------------------------------------------------------------------

function build({ id, name, exits, root, about, light, lampLight }) {
  const look = LOOK[id] || {}, marks = [], parts = {}, glows = {}, lights = []
  root.updateMatrixWorld(true)
  root.traverse((o) => { if (o.userData.kw && !o.isMesh) marks.push([o, o.userData.kw]) })

  // Lamps with a switch, and where their share of the light comes from.
  const from = (about.switches || []).flatMap((s) => s.from.map((f) => [s.part, f])).slice(0, 48), on = new Array(from.length).fill(1)
  const room = { light, deep: { value: look.deep || 1 }, shine: { value: look.shine || 0.3 }, tone: { value: look.tone || 1 }, scale: about.light.scale, uniforms: lampLight && from.length ? { kwFrom: { value: from.map(([, f]) => new THREE.Vector4(...f)) }, kwOn: { value: on }, kwDim: { value: 0 }, kwLampMap: { value: lampLight } } : {} }
  const down = look.glint ? marks.filter(([, kw]) => kw.light?.cone).slice(0, 8) : []
  if (down.length) Object.assign(room.uniforms, { kwGlint: { value: down.map(([o]) => o.position.clone()) }, kwGlow: { value: down.map(([, { light: l }]) => new THREE.Vector3(...new THREE.Color(l.color)).multiplyScalar(l.power / (4 * PI) * look.glint)) } })
  const mats = dressed(root, room)
  for (const m of mats) m.emissiveIntensity *= look.glow?.[m.name] ?? 1
  if (look.ripple) for (const m of mats) if (m.normalMap && m.userData.f0 > 0.1) m.normalScale.multiplyScalar(look.ripple)

  for (const [o, kw] of marks) {
    if (kw.motion) { (parts[kw.part] ||= []).push({ o, kw, at: o.position.clone(), q: o.quaternion.clone() }); o.traverse((c) => { c.layers.enable(1) }) }
    if (kw.use === 'lamp' || kw.glows) o.traverse((c) => { if (c.isMesh) { c.material = c.material.clone(); c.material.userData = { ...c.material.userData }; if (c.material.userData.lit === 'bake') bake(c.material, room); mats.add(c.material); (glows[kw.part] ||= []).push([c.material, c.material.emissiveIntensity]) } })
    if (kw.light) lights.push([o, kw])
  }
  const lamps = lights.map(([o, kw], i) => {
    const L = kw.light, full = L.power / (4 * PI)
    const l = L.cone ? new THREE.SpotLight(L.color, full, 0, Math.min(PI / 2 - 0.01, L.cone * PI / 360), Math.max(0.05, L.blend), 2) : new THREE.PointLight(L.color, full, 0, 2)
    l.position.copy(o.position); root.add(l)
    if (L.cone) { l.target.position.copy(o.position).add(V(L.aim)); root.add(l.target) }
    // Only people cast shadows: the room's own are in the picture.
    l.castShadow = i < 3
    if (l.castShadow) { l.shadow.mapSize.set(512, 512); l.shadow.camera.near = 0.05; l.shadow.camera.far = 12; l.shadow.bias = -0.004; l.shadow.normalBias = 0.03; l.shadow.radius = 4 }
    l.userData.full = full; l.userData.part = kw.part || []
    return l
  })

  // What feet and clicks meet: everything that stays put, in blocks so that a ray need not try it all.
  const moving = new Set(Object.values(parts).flat().map((p) => p.o)), still = []
  root.traverse((o) => { if (o.isMesh && !o.material.userData.air) { let q = o; while (q && !moving.has(q)) q = q.parent; if (!q) still.push(o) } })
  // Leaves that hang over a path are walked through; elsewhere a bush is in the way.
  const leafy = (o) => /^(leaf|blade|bark)/.test(o.material.name), over = (x, z) => about.clear.some(([a, b, c, d]) => x > a && x < c && z > b && z < d)
  let met = triangles(still, about.clear && leafy)
  if (about.clear) { const L = triangles(still.filter(leafy)), k = []; for (let i = 0; i < L.length; i += 9) if (!over((L[i] + L[i + 3] + L[i + 6]) / 3, (L[i + 2] + L[i + 5] + L[i + 8]) / 3)) for (let j = 0; j < 9; j++) k.push(L[i + j]); met = [...met].concat(k) }
  const solids = blocks(met), w = about.walk
  const bounds = { minX: w[0], minZ: w[1], maxX: w[2], maxZ: w[3] }

  const { list, shut } = pair(exits, marks.filter(([, kw]) => kw.exit).map(([o, kw]) => ({ ...kw, o })))
  const ways = list.filter((e) => e.mark).map(({ mark, ...e }) => {
    const ahead = new THREE.Vector3(0, 0, -1).applyQuaternion(mark.o.quaternion), yaw = Math.atan2(ahead.x, ahead.z), at = mark.o.position
    const mine = mark.part ? leaves(mark.part, Object.keys(parts)) : [], frame = new THREE.Matrix4().makeRotationY(yaw).setPosition(at).invert()
    let back = 0
    for (const p of mine) for (const l of parts[p]) {
      const b = boxOf(l.kw, frame); back = Math.min(back, b.min.z - 0.015)
      // A hinged door swings into the room, so that it never goes behind the picture of the next one.
      if (l.kw.motion === 'hinge') { set([l], 0.5); const c = new THREE.Box3().setFromObject(l.o).applyMatrix4(frame); set([l], 0); if (c.max.z < b.max.z + 0.1) l.kw = { ...l.kw, amount: -l.kw.amount } }
    }
    const mv = parts[mine[0]]?.[0].kw.motion
    return { ...e, kind: mv === 'hinge' || mv === 'slide' || mv === 'lift' ? mv : 'open', size: mark.size, at: { x: at.x + ahead.x * back, y: 0, z: at.z + ahead.z * back, yaw }, part: { set: (u) => mine.forEach((p) => set(parts[p], u)) }, used: mine }
  })
  const view = about.view, high = view.at[1] > 2.5 && ways[0]
  // A painter who floats above the street: one starts at a way out.
  const spawn = high ? { at: [high.at.x + Math.sin(high.at.yaw), high.at.z + Math.cos(high.at.yaw)], yaw: high.at.yaw + PI } : { at: [view.at[0], view.at[2]], yaw: looking(view.yaw) }
  const wall = shut.filter((m) => !m.part).map((m) => { const [a] = m.size, s = Math.abs(Math.sin(new THREE.Euler().setFromQuaternion(m.o.quaternion, 'YXZ').y)) > 0.7, p = m.o.position; return { minX: p.x - (s ? 0.15 : a / 2), maxX: p.x + (s ? 0.15 : a / 2), minZ: p.z - (s ? a / 2 : 0.15), maxZ: p.z + (s ? a / 2 : 0.15) } })
  const make = (more) => makePlace({ id, name, root, solids, tris: met, exits: [...ways, ...more], spawn: { ...spawn, at: [...spawn.at] }, bounds, reach: 80, blocks: wall, spots: marks.flatMap(([, kw]) => seats(kw)), surface: look.surface || (about.outside ? 'concrete' : 'wood'), wet: about.outside, bed: { echo: about.outside ? 0.02 : 0.18, loops: about.outside ? { city: 1 } : { room: 1 }, ...look.bed } })
  let place = make([])
  // Ways the world knows and the model does not: a plain door against a free bit of wall.
  const lost = list.filter((e) => !e.mark)
  if (lost.length) {
    const more = lost.reduce((got, { mark, ...e }) => { void mark; const at = freeWall(place, solids, got, about.outside); return at ? [...got, { ...e, kind: about.outside ? 'path' : 'hinge', at }] : got }, [])
    for (const e of place.exits) e.group.removeFromParent()
    place = make(more)
  }

  // Seen through a doorway from the next place, a door's own leaves are left out, as the game does with its own doors.
  for (const e of place.exits) {
    const way = ways.find((w) => w.to === e.to), mine = (way?.used || []).flatMap((p) => parts[p].map((l) => l.o))
    if (mine.length) Object.defineProperty(e.group, 'visible', { get: () => mine[0].visible, set: (v) => { for (const o of mine) o.visible = v } })
  }

  // What can be done here.
  const used = new Set(ways.flatMap((e) => e.used)), doors = new Set(shut.flatMap((m) => (m.part ? leaves(m.part, Object.keys(parts)) : [])))
  const add = (spec, box) => { const t = makeThing(root, { hit: box ? Math.min(0.4, Math.max(0.16, Math.min(box[1][0] - box[0][0], box[1][1] - box[0][1], box[1][2] - box[0][2]) * 0.7)) : 0.25, ...spec }, place.things.length); if (t) place.things.push(t) }
  // Doors that are no way out (shops) keep feet out while they are shut; what is behind them cannot be reached until then.
  const gates = new Map()
  for (const [o, kw] of marks) if (/door|gate/.test(kw.part) && kw.motion && !kw.exit && !used.has(kw.part) && !doors.has(kw.part) && kw.box[1][1] - kw.box[0][1] > 1.6 && parts[kw.part][0].o === o) gates.set(kw.part, gateOf(place, kw.box))
  for (const g of gates.values()) g(0)
  const near = () => keepReachable({ ...place.grid, open: place.grid.open.slice() }, [place.spawn.at])
  let mine = near()
  for (const [o, kw] of marks) {
    const spec = !kw.exit && !used.has(kw.part) && !doors.has(kw.part) && thingOf(kw)
    if (!spec) continue
    if (kw.use === 'lamp') { add({ ...spec, at: kw.at || top(kw.box), tick: lamp(kw.part, lamps, glows[kw.part] || [], from, room.uniforms) }, null); continue }
    if (kw.motion) {
      const leaf = parts[kw.part], gate = gates.get(kw.part)
      if (leaf[0].o !== o) continue
      add({ ...spec, at: gate ? front(mine, kw.box) : reach(place, kw.box), part: { set: (u) => { set(leaf, u); if (gate?.(u)) far() } } }, kw.box)
      continue
    }
    // Long shelves can be used all along.
    for (const b of cut(kw.box)) { const at = reach(place, b); add({ ...spec, id: b.i ? `${spec.id}-${b.i}` : spec.id, at, ...flow(kw.use, b, at) }, b) }
  }

  const behind = gates.size ? place.things.filter((t) => !nearest(mine, t.at.x, t.at.z, 1.6)).map((t) => [t, t.at.y]) : []
  const far = () => { mine = near(); for (const [t, y] of behind) t.at.y = nearest(mine, t.at.x, t.at.z, 1.6) ? y : -99 }
  if (behind.length) far()

  Object.assign(place, {
    lamps, ticks: [], view, walls: about.walls || null, probe: look.probe || middle(place, about, view), look: { fill: 1, exposure: look.exposure || 1 }, wetness: 0,
    air: about.outside ? { lamp: 0.012 * Math.min(1, 30 / Math.max(1, ...lamps.map((l) => l.userData.full))), fog: 0.012, fall: 0.25, rain: 1, start: 3, color: new THREE.Color(0x15131c), ...look.air } : { lamp: 0.0035 },
    free() { root.traverse((o) => { o.geometry?.dispose() }); for (const s of solids) s.geometry.dispose(); light.dispose(); lampLight?.dispose(); for (const m of mats) { for (const t of [m.map, m.normalMap, m.roughnessMap, m.emissiveMap]) t?.dispose(); m.dispose() } },
  })
  return place
}

const set = (list, u) => { for (const { o, kw, at, q } of list) { const m = moved(kw, u); o.position.copy(at).add(V(m.at).applyQuaternion(q)); o.quaternion.copy(q).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...m.turn))) } }
const boxOf = (kw, frame) => new THREE.Box3(V(kw.box[0]), V(kw.box[1])).applyMatrix4(frame)
const top = ([a, b]) => [(a[0] + b[0]) / 2, a[1] + (b[1] - a[1]) * 0.8, (a[2] + b[2]) / 2]

/** The room's triangles in blocks of a metre and a half, for walking and clicking on. They are never drawn. */
function blocks(T, size = 1.5) {
  const by = new Map(), m = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })
  for (let i = 0; i < T.length; i += 9) {
    const k = [0, 1, 2].map((a) => Math.floor((T[i + a] + T[i + 3 + a] + T[i + 6 + a]) / 3 / size)).join()
    let l = by.get(k); if (!l) by.set(k, l = [])
    for (let j = 0; j < 9; j++) l.push(T[i + j])
  }
  return [...by.values()].map((l) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(l), 3)); return new THREE.Mesh(g, m) })
}

/** A lamp's switch: its bulb, its light on people, and its share of the baked light. */
function lamp(part, lamps, glow, from, U) {
  const mine = lamps.filter((l) => l.userData.part.includes(part)), at = from.map(([p], i) => (p === part ? i : -1)).filter((i) => i >= 0)
  let k = 1
  return (t, dt) => {
    const to = t.on ? 1 : 0
    if (Math.abs(k - to) < 1e-3) { if (k === to) return; k = to } else k += (to - k) * (1 - Math.exp(-dt * 12))
    for (const l of mine) { (l.userData.k ||= {})[part] = k; const all = l.userData.part; l.intensity = l.userData.full * all.reduce((s, p) => s + (l.userData.k[p] ?? 1), 0) / all.length }
    for (const [m, e] of glow) m.emissiveIntensity = e * k
    if (U.kwOn) { for (const i of at) U.kwOn.value[i] = k; U.kwDim.value = U.kwOn.value.some((v) => v < 1) ? 1 : 0 }
  }
}

/** Where a hand goes: the side of the box that is nearest to where one can stand. */
function reach(place, [a, b]) {
  const c = [(a[0] + b[0]) / 2, Math.min(Math.max((a[1] + b[1]) / 2, a[1] + 0.05), Math.max(a[1] + 0.05, 1.35)), (a[2] + b[2]) / 2], p = nearest(place.grid, c[0], c[2], 4)
  if (p) for (const [i, v] of [[0, p[0]], [2, p[1]]]) c[i] = Math.min(b[i], Math.max(a[i], v)) * 0.8 + c[i] * 0.2
  return c
}
function cut([a, b]) {
  const i = b[0] - a[0] > b[2] - a[2] ? 0 : 2, n = Math.min(6, Math.max(1, Math.round((b[i] - a[i]) / 2))), step = (b[i] - a[i]) / n
  return Array.from({ length: n }, (_, k) => { const p = a.slice(), q = b.slice(); p[i] = a[i] + step * k; q[i] = p[i] + step; return Object.assign([p, q], { i: k }) })
}
/** Where water or coffee starts to run: the end of the spout, or one side of a machine's front. */
function flow(use, [a, b], at) {
  const i = b[0] - a[0] > b[2] - a[2] ? 0 : 2, h = b[1] - a[1], p = [(a[0] + b[0]) / 2, 0, (a[2] + b[2]) / 2]
  if (use === 'tap') { p[i] += Math.sign(at[i] - p[i]) * Math.max(0, (b[i] - a[i]) / 2 - 0.018); p[1] = b[1] - h * 0.34; return { from: p, len: Math.max(0.06, h * 0.64), r: 0.007 } }
  if (use === 'coffee') { p[i] = a[i] + (b[i] - a[i]) * 0.35; p[2 - i] = at[2 - i]; p[1] = a[1] + h * 0.45; return { from: p, len: Math.max(0.05, h * 0.25) } }
  return {}
}

/** Feet cannot pass a shut door that is no way out (a shop's): the floor under it opens and closes with it. */
function gateOf(place, [a, b]) {
  const g = place.grid, cells = []
  for (let z = a[2] - BODY; z <= b[2] + BODY; z += CELL / 2) for (let x = a[0] - BODY; x <= b[0] + BODY; x += CELL / 2) if (isOpen(g, x, z)) cells.push(Math.floor((z - g.z) / CELL) * g.w + Math.floor((x - g.x) / CELL))
  let was = null
  return (u) => { const now = u > 0.7; if (now === was) return false; was = now; for (const i of cells) g.open[i] = now ? 1 : 0; return true }
}
/** The handle of such a door: on the side one comes from. */
function front(grid, [a, b]) {
  const c = [(a[0] + b[0]) / 2, 1.05, (a[2] + b[2]) / 2], p = nearest(grid, c[0], c[2], 2)
  if (p) { const l = Math.hypot(p[0] - c[0], p[1] - c[2]) || 1; c[0] += (p[0] - c[0]) / l * 0.3; c[2] += (p[1] - c[2]) / l * 0.3 }
  return c
}

/** The point the room is seen from for its reflections: its middle, clear of furniture. */
function middle(place, about, view) {
  if (about.outside) return [place.spawn.at[0], 3, place.spawn.at[1]]
  const w = about.walls, c = w ? [(w.min[0] + w.max[0]) / 2, (w.min[2] + w.max[2]) / 2] : [view.at[0], view.at[2]]
  const p = nearest(place.grid, ...c, 6) || c
  return [p[0], 1.5, p[1]]
}

/** A flat bit of wall with room in front of it, for a door the model does not have. */
function freeWall(place, solids, taken, outside) {
  const g = place.grid, ray = new THREE.Raycaster(), d = new THREE.Vector3(), side = new THREE.Vector3(), o = new THREE.Vector3()
  const others = [...place.exits.map((e) => e.at), ...taken.map((e) => e.at)], sp = place.spawn.at
  let best = null
  const hit = (x, y, z) => { ray.set(o.set(x, y, z), d); ray.far = 2.2; const h = ray.intersectObjects(solids, false)[0]; return h ? h.distance : null }
  for (let z = 4; z < g.h - 4; z += 5) for (let x = 4; x < g.w - 4; x += 5) {
    if (!g.open[z * g.w + x]) continue
    const X = g.x + (x + 0.5) * CELL, Z = g.z + (z + 0.5) * CELL
    if (others.some((e) => Math.hypot(e.x - X, e.z - Z) < 2)) continue
    for (let k = 0; k < 4; k++) {
      d.set([0, 1, 0, -1][k], 0, [1, 0, -1, 0][k]); side.set(d.z, 0, -d.x)
      if (!isOpen(g, X + side.x * 0.5, Z + side.z * 0.5) || !isOpen(g, X - side.x * 0.5, Z - side.z * 0.5)) continue
      if (outside) { const s = -Math.hypot(X - sp[0], Z - sp[1]); if (!best || s > best.s) best = { s, x: X, z: Z, yaw: Math.atan2(-d.x, -d.z) }; continue }
      const all = [[0, 1], [-0.45, 1], [0.45, 1], [-0.45, 0.35], [0.45, 0.35], [-0.45, 1.95], [0.45, 1.95]].map(([a, y]) => hit(X + side.x * a, y, Z + side.z * a))
      if (all.includes(null)) continue
      const near = Math.min(...all), bend = Math.max(...all) - near
      if (bend > 0.06 || near > 1.2) continue
      const s = -Math.hypot(X - sp[0], Z - sp[1]) * 0.3 - bend * 40
      if (!best || s > best.s) best = { s, x: X + d.x * (near - 0.004), z: Z + d.z * (near - 0.004), yaw: Math.atan2(-d.x, -d.z) }
    }
  }
  return best && { x: best.x, y: 0, z: best.z, yaw: best.yaw }
}
