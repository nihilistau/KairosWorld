import * as THREE from 'three'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { leaves, looking, moved, pair, seats, thingOf } from './marks.js'
import { BODY, CELL, isOpen, keepReachable, nearest } from './nav.js'
import { makePlace, triangles } from './place.js'
import { outlook } from './outlook.js'
import { skyDome } from './render/sky.js'
import { makeThing } from './things.js'

// Places modelled at full size (tools/world3d/areas). Their light is baked into a picture, so a room full
// of lamps costs no more than an empty one. The lamps are still there for people, for highlights and for
// shadows of whoever stands in their light; on the baked surfaces they only take light away.

const PI = Math.PI, HERE = `${import.meta.env?.BASE_URL ?? '/'}areas/`
// How a place sounds underfoot and around, and how its picture is graded: `exposure` how bright, `deep` how dark the
// shadows, `tone` how strong the colours, `shine` how much lamps glint, `ripple` how rough the wet is, `glint` how far
// street lamps show in it, `glow` more or less light from what shines by itself, `air` its haze and rain, `probe` where
// its reflections are caught from. `dark`: how much colour the darks keep, how dark they are, and below what light they
// count as dark. `mirror`: the surfaces that show the place upside down, how far they smear it (`reach`), how much
// bumps bend it (`bend`), how much light the edges of stones gather (`rim`) and how much of the picture
// rough parts such as joints lose (`cut`).
// `gloss`: surfaces that catch the windows and lamps, as [times as rough, how much they mirror straight on, how much of that
// is kept in dark corners, how many times as strong as in truth (paintings are generous)].
// `hide`: surfaces of the model that are not drawn (the renderer's own rain replaced the modelled streaks).
const LOOK = {
  'john-lucia-lounge': { gloss: { walnut: [1.7, 0.08, 1, 3.4], book3: [0.6, 0.09, 1, 4], teal: [0.75, 0.05, 1, 3], floor: [0.9, 0.05, 0.6, 2] }, surface: 'wood', exposure: 0.8, deep: 1.1, tone: 0.86, glow: { shade: 0.3, 'white-in': 1.8, bulb: 0.4, city: 0.85 } },
  library: { gloss: { top: [0.6, 0.08, 0.6, 2.5] }, blur: { from: 4, to: 10, max: 0.0025 }, surface: 'wood', mirror: { of: ['floor'], f0: 0.14 }, exposure: 0.62, deep: 1.2, dark: [0.4, 0.85, 0.08], shine: 1.2, air: { lamp: 0.001 }, glow: { city: 0.74 }, bed: { echo: 0.24, loops: { room: 1 } } },
  'campus-cafe': { gloss: { table: [0.8, 0.09, 1, 3], 'table-far': [0.7, 0.16, 1, 4], 'table-left': [0.7, 0.14, 1, 3], floor: [0.62, 0.2, 0.9, 4] }, surface: 'wood', mirror: { of: ['stone'], f0: 0.33, reach: 0.3, bend: 0 }, exposure: 0.84, deep: 1, glow: { quad: 0.82, paving: 0.55, edge: 2.2, chrome: 2.4, steel: 1.7, head: 0.85 }, bed: { echo: 0.2, loops: { room: 0.8, crowd: 0.8, fridge: 0.3 } } },
  'food-court': { gloss: { table: [0.8, 0.08, 0.9, 2], seat: [1, 0.04, 0.4, 1] }, blur: { from: 4, to: 10, max: 0.0035 }, surface: 'tile', mirror: { of: ['floor'], f0: 0.06, reach: 0.9 }, exposure: 0.86, deep: 1.15, dark: [0.4, 0.9, 0.08], air: { lamp: 0.0015 }, bed: { echo: 0.34, loops: { room: 0.6, crowd: 1, fridge: 0.3 } } },
  'shopping-mall': { gloss: { panel: [0.75, 0.07, 0.5, 1.5], band: [0.75, 0.07, 0.5, 1.5], pilaster: [0.75, 0.07, 0.5, 1.5] }, blur: { from: 7, to: 24, max: 0.005 }, surface: 'tile', mirror: { of: ['floor'], reach: 0.6, bend: 0.13, cut: 0.45, f0: 0.54 }, exposure: 1, deep: 1.12, glow: { sky: 0.6 }, bed: { echo: 0.4, loops: { room: 0.6, crowd: 1 } } },
  university: { hide: ['streaks'], surface: 'wet', mirror: { of: ['paving'], reach: 0.6, bend: 0.3, rim: 0.2, cut: 0.7, f0: 0.62 }, exposure: 0.7, shine: 0.25, dark: [0.75, 0.88, 0.08], glow: { sky: 0.85, tube: 1.6 }, air: { lamp: 0.001, fog: 0.0015, rain: 0.6 } },
  'shannon-world': { surface: 'wet', blur: { from: 60, to: 320, max: 0.0016 }, mirror: { of: ['road'], f0: 0.6, reach: 0.4, bend: 0.35, rim: 0.8, cut: 0.35 }, exposure: 0.98, deep: 0.62, tone: 0.93, dark: [0.55, 0.84, 0.1], shine: 0.5, ripple: 1.4, glint: 0.04, probe: [0, 4, 4], gloss: { slabs: [1, 0.05, 0.8, 1.5] }, glow: { lights: 0.6, towers: 0.5, far: 0.38, sky: 0.6, lens: 3.2, panes: 0.8 }, air: { lamp: 0.0001, fog: 0.0002, rain: 0.7 } },
  'john-lucia-home': { hide: ['streaks'], blur: { from: 12, to: 45, max: 0.003 }, surface: 'wet', mirror: { of: ['lane'], reach: 0.35, bend: 0.1, rim: 1.4, cut: 0.7 }, gloss: { brick: [0.6, 0.05, 1, 1.5], slate: [0.7, 0.06, 1, 1.3], vroof: [0.7, 0.06, 1, 1.4], kerb: [0.8, 0.08, 1, 2], chrome: [1, 0.3, 1, 2] }, exposure: 0.9, deep: 1, dark: [0.7, 0.85, 0.08], shine: 1, glow: { halo: 2.2, sky: 1.5, lantern: 1.6 }, air: { lamp: 0.0004, fog: 0.0012, rain: 0.7 } },
}

let known = null
/** Where the floor is a little higher or lower than the ground (a footpath, a verandah), as boxes that feet stand on. */
export function rises(tris, b, walked = () => true, cell = 0.1, step = 0.22) {
  const w = Math.ceil((b.maxX - b.minX) / cell), h = Math.ceil((b.maxZ - b.minZ) / cell), top = new Float32Array(w * h).fill(-9)
  for (let i = 0; i < tris.length; i += 9) {
    const [ax, ay, az, bx, by, bz, cx, cy, cz] = tris.subarray ? tris.subarray(i, i + 9) : tris.slice(i, i + 9)
    if (Math.max(ay, by, cy) > step || Math.min(ay, by, cy) < -step) continue
    const d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz), flat = Math.hypot((by - ay) * (cz - az) - (bz - az) * (cy - ay), (bx - ax) * (cy - ay) - (by - ay) * (cx - ax))
    if (Math.abs(d) < 1e-7 || flat > Math.abs(d) * 0.4) continue
    const x0 = Math.max(0, Math.ceil((Math.min(ax, bx, cx) - b.minX) / cell - 0.5)), x1 = Math.min(w - 1, (Math.max(ax, bx, cx) - b.minX) / cell - 0.5)
    const z0 = Math.max(0, Math.ceil((Math.min(az, bz, cz) - b.minZ) / cell - 0.5)), z1 = Math.min(h - 1, (Math.max(az, bz, cz) - b.minZ) / cell - 0.5)
    for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) {
      const px = b.minX + (x + 0.5) * cell, pz = b.minZ + (z + 0.5) * cell
      const u = ((bz - cz) * (px - cx) + (cx - bx) * (pz - cz)) / d, v = ((cz - az) * (px - cx) + (ax - cx) * (pz - cz)) / d
      if (u < -1e-4 || v < -1e-4 || u + v > 1.0001) continue
      top[z * w + x] = Math.max(top[z * w + x], u * ay + v * by + (1 - u - v) * cy)
    }
  }
  // The middle of each cell and those round it, so that a pebble or a joint is no step; then boxes of one height.
  const y = new Int8Array(w * h), near = []
  for (let z = 0; z < h; z++) for (let x = 0; x < w; x++) {
    near.length = 0
    for (let j = Math.max(0, z - 1); j <= Math.min(h - 1, z + 1); j++) for (let i = Math.max(0, x - 1); i <= Math.min(w - 1, x + 1); i++) if (top[j * w + i] > -1) near.push(top[j * w + i])
    if (near.length && walked(b.minX + (x + 0.5) * cell, b.minZ + (z + 0.5) * cell)) y[z * w + x] = Math.round(near.sort((p, q) => p - q)[near.length >> 1] / 0.02)
  }
  const out = []
  for (let z = 0; z < h; z++) for (let x = 0; x < w; x++) {
    const k = y[z * w + x]
    if (Math.abs(k) < 2) continue
    let x1 = x, z1 = z
    while (x1 + 1 < w && y[z * w + x1 + 1] === k) x1++
    grow: while (z1 + 1 < h) { for (let i = x; i <= x1; i++) if (y[(z1 + 1) * w + i] !== k) break grow; z1++ }
    for (let j = z; j <= z1; j++) y.fill(0, j * w + x, j * w + x1 + 1)
    out.push({ minX: b.minX + x * cell, maxX: b.minX + (x1 + 1) * cell, minZ: b.minZ + z * cell, maxZ: b.minZ + (z1 + 1) * cell, y: k * 0.02 })
  }
  return out.length ? out : null
}

/** The ids that have a model. */
export function modelled() {
  known ||= fetch(`${HERE}index.json`).then((r) => (r.ok ? r.json() : [])).then((l) => new Set(Array.isArray(l) ? l : []), () => { known = null; return new Set() })
  return known
}

const V = (a) => new THREE.Vector3(...a)
const picture = (name) => new THREE.TextureLoader().loadAsync(HERE + name).then((t) => { t.flipY = false; t.channel = 1; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; return t })

/** The modelled place `id`, or null when there is none. `exits` are the world's ways out of it. */
export async function modelPlace({ id, name, exits = [], sky = null }) {
  if (!(await modelled()).has(id)) return null
  const file = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(`${HERE}${id}.glb`)
  const about = file.scene.userData, [light, lampLight] = await Promise.all([picture(about.light.map), about.light.lamps ? picture(about.light.lamps) : null])
  return build({ id, name, exits, root: file.scene, about, light, lampLight, sky })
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
    radiance += iblRadiance*mix(1.,clamp(dot(irradiance,${LUM})/max(all,1e-4),.08,1.5),smoothstep(.1,.45,material.roughness)*(1.-kwKeep))*kwGain; }`)

// A street lamp throws its light straight down, but its glass is seen in a wet road from far away.
const GLINT = `
  #ifdef KW_GLINT
  { ReflectedLight r = ReflectedLight(vec3(0.),vec3(0.),vec3(0.),vec3(0.)); IncidentLight g; g.visible = true;
    for(int i=0;i<KW_GLINT;i++){ vec3 l = (viewMatrix*vec4(kwGlint[i],1.)).xyz-geometryPosition; g.direction = normalize(l); g.color = kwGlow[i]/dot(l,l);
      RE_Direct(g,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,r); }
    kwR = r.directSpecular; }
  #endif`

// Wet and polished ground shows the place upside down (Mirror in model.js draws it). What is a little rough smears the
// picture towards the eye and away from it, far more than sideways: that makes streaks of lamps and windows.
const MIRROR = `
  #ifdef KW_MIRROR
  { vec4 q = uReflectMatrix*vec4(vKwW,1.); vec2 at = q.xy/q.w, tilt = (normal-(viewMatrix*vec4(0.,1.,0.,0.)).xyz).xy; float r = material.roughness, away = length(vViewPosition);
    at += tilt*kwMirror.y*vec2(.35,1.)/(1.+away*.12);
    float reach = kwMirror.x*r*(.35+.65/(1.+away*.15)), lod = 1.+r*4.; vec3 sum = vec3(0.); float all = 0.;
    float wob = fract(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))+kwTime*37.7)-.5;
    for(int i=-6;i<=6;i++){ float f = (float(i)+wob)/6., w = exp(-3.*f*f); sum += min(textureLod(uReflect,at+vec2(0.,f*reach),lod).rgb,vec3(60.))*w; all += w; }
    float edge = smoothstep(-.02,.03,at.x)*smoothstep(1.02,.97,at.x); sum /= all;
    // The worn edge of a stone leans every way, so it gathers light from all round: a thin bright line, far off too.
    float rim = smoothstep(.04,.3,length(tilt)*(1.+min(away,30.)*.06)); vec3 round_ = textureLod(uReflect,clamp(at+vec2(0.,.12),.1,.9),6.).rgb;
    sum = sum*(1.-kwMirror.w*smoothstep(.25,.6,r))+round_*kwMirror.z*rim; radiance = mix(radiance,sum,edge); }
  #endif`

/** One material for a surface whose light is in the picture. */
function bake(m, room) {
  m.lightMap = room.light; m.lightMapIntensity = room.scale * PI; m.userData.baked = true
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, room.uniforms, { kwF0: { value: m.userData.f0 ?? 0.04 }, kwKeep: { value: m.userData.keep || 0 }, kwGain: { value: m.userData.gain || 1 }, kwDeep: room.deep, kwShine: room.shine, kwTone: room.tone, kwDark: room.dark })
    const n = room.uniforms.kwFrom?.value.length, g = (m.userData.f0 ?? 0) > 0.1 ? room.uniforms.kwGlint?.value.length : 0
    if (m.userData.mirror) Object.assign(sh.uniforms, room.mirror)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <lightmap_pars_fragment>', `#include <lightmap_pars_fragment>\n ${m.userData.mirror ? '#define KW_MIRROR\n uniform sampler2D uReflect; uniform mat4 uReflectMatrix; uniform vec4 kwMirror;' : ''}\n uniform float kwF0, kwKeep, kwGain, kwDeep, kwShine, kwTone; uniform vec3 kwDark;\n${n ? `#define KW_FROM ${n}\n uniform vec4 kwFrom[KW_FROM]; uniform float kwOn[KW_FROM], kwDim; uniform sampler2D kwLampMap;` : ''}${g ? `#define KW_GLINT ${g}\n uniform vec3 kwGlint[KW_GLINT], kwGlow[KW_GLINT];` : ''}`)
      .replace('#include <color_fragment>', `#include <color_fragment>\n diffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb,${LUM})),diffuseColor.rgb,kwTone);`)
      // How much it mirrors when looked at straight on: a wet or polished floor more than most.
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>\n material.specularColor = vec3(kwF0); material.specularColorBlended = mix(material.specularColor,diffuseColor.rgb,metalnessFactor);`)
      .replace('#include <lights_fragment_begin>', `vec3 kwF = vec3(0.), kwU = vec3(0.), kwS = vec3(0.); float kwOpen = 1.; vec3 kwR = vec3(0.), kwLost = vec3(0.);\n${BEGIN}\n${GLINT}`)
      .replace('#include <lights_fragment_maps>', MAPS + MIRROR)
      // The paintings' darks are near neutral and deep, however coloured the lamps.
      .replace('#include <opaque_fragment>', `{ float l = dot(outgoingLight,${LUM}), k = smoothstep(0.,kwDark.z,l); outgoingLight = mix(mix(l*vec3(.98,1.,1.07),outgoingLight,kwDark.x),outgoingLight,k)*mix(kwDark.y,1.,k); }\n#include <opaque_fragment>`)
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n reflectedLight.directDiffuse = vec3(0.); reflectedLight.directSpecular *= kwOpen*kwShine; reflectedLight.directSpecular += kwR;\n ' +
        // A mirrored surface has its reflection already: the renderer need not look for one.
        (m.userData.mirror ? 'roughnessFactor = 1.;' : 'metalnessFactor = max(metalnessFactor,(kwF0-.04)/.66);'))
  }
  m.customProgramCacheKey = () => `area${room.uniforms.kwFrom?.value.length || 0} ${(m.userData.f0 ?? 0) > 0.1 ? room.uniforms.kwGlint?.value.length || 0 : 0}${m.userData.mirror ? ' mirror' : ''}`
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
    else { if (how === 'glow') m.userData.baked = true; if (m.transparent) glass(m); if (/^(rain|drops|streaks)$/.test(m.name)) m.userData.sharp = true }   // drops stay crisp in front of a soft distance
  })
  return done
}

// -- the place -------------------------------------------------------------------------------------------

function build({ id, name, exits, root, about, light, lampLight, sky }) {
  const look = LOOK[id] || {}, marks = [], parts = {}, glows = {}, lights = []
  root.updateMatrixWorld(true)
  root.traverse((o) => { if (o.userData.kw && !o.isMesh) marks.push([o, o.userData.kw]) })

  // Lamps with a switch, and where their share of the light comes from.
  const from = (about.switches || []).flatMap((s) => s.from.map((f) => [s.part, f])).slice(0, 48), on = new Array(from.length).fill(1)
  const room = { light, deep: { value: look.deep || 1 }, shine: { value: look.shine || 0.3 }, tone: { value: look.tone || 1 }, dark: { value: new THREE.Vector3(...(look.dark || [0.45, 0.7, 0.1])) }, scale: about.light.scale, uniforms: lampLight && from.length ? { kwFrom: { value: from.map(([, f]) => new THREE.Vector4(...f)) }, kwOn: { value: on }, kwDim: { value: 0 }, kwLampMap: { value: lampLight } } : {} }
  const down = look.glint ? marks.filter(([, kw]) => kw.light?.cone).slice(0, 8) : []
  if (down.length) Object.assign(room.uniforms, { kwGlint: { value: down.map(([o]) => o.position.clone()) }, kwGlow: { value: down.map(([, { light: l }]) => new THREE.Vector3(...new THREE.Color(l.color)).multiplyScalar(l.power / (4 * PI) * look.glint)) } })
  const mirrors = []
  if (look.mirror) {
    root.traverse((o) => { if (o.isMesh && look.mirror.of.includes(o.material.name)) { o.material.userData.mirror = true; mirrors.push(o); if (look.mirror.f0) o.material.userData.f0 = look.mirror.f0 } })
    room.mirror = { uReflect: { value: null }, uReflectMatrix: { value: new THREE.Matrix4() }, kwMirror: { value: new THREE.Vector4(look.mirror.reach ?? 0.5, look.mirror.bend ?? 0.25, look.mirror.rim ?? 0, look.mirror.cut ?? 0) } }
  }
  if (look.gloss) root.traverse((o) => { const g = o.isMesh && look.gloss[o.material.name]; if (g && !o.material.userData.keep) { o.material.roughness *= g[0]; o.material.userData.f0 = g[1]; o.material.userData.keep = g[2]; o.material.userData.gain = g[3] } })
  if (look.hide) root.traverse((o) => { if (o.isMesh && look.hide.includes(o.material.name)) o.visible = false })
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
    const more = lost.reduce((got, { mark, ...e }) => { void mark; const at = freeWall(place, got, about.outside); return at ? [...got, { ...e, kind: about.outside ? 'path' : 'hinge', at }] : got }, [])
    for (const e of place.exits) e.group.removeFromParent()
    place = make(more)
  }

  place.grid.steps = rises(met, bounds, (x, z) => [[0, 0], [0.1, 0], [-0.1, 0], [0, 0.1], [0, -0.1]].some(([i, j]) => isOpen(place.grid, x + i, z + j)))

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
    lamps, ticks: [], view, walls: about.walls || null, probe: look.probe || middle(place, about, view), look: { fill: 1, exposure: look.exposure || 1, blur: look.blur || null }, wetness: 0,
    air: about.outside ? { lamp: 0.012 * Math.min(1, 30 / Math.max(1, ...lamps.map((l) => l.userData.full))), fog: 0.012, fall: 0.25, rain: 1, start: 3, color: new THREE.Color(0x15131c), ...look.air } : { lamp: 0.0035, ...look.air },
    free() { root.traverse((o) => { o.geometry?.dispose() }); for (const s of solids) s.geometry.dispose(); light.dispose(); lampLight?.dispose(); for (const m of mats) { for (const t of [m.map, m.normalMap, m.roughnessMap, m.emissiveMap]) t?.dispose(); m.dispose() } },
  })
  if (mirrors.length) place.model = { wet: mirrors, level: Math.max(...mirrors.map((o) => new THREE.Box3().setFromObject(o).max.y)), uniforms: room.mirror }
  // The world's own sky stands behind the painted one, for when that is not the hour or the weather.
  place.sunlit = 1.5
  outlook(place, { outside: !!about.outside, sky: true })
  if (sky) root.add(skyDome(sky))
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
function freeWall(place, taken, outside) {
  const g = place.grid, d = new THREE.Vector3(), side = new THREE.Vector3(), o = new THREE.Vector3()
  const others = [...place.exits.map((e) => e.at), ...taken.map((e) => e.at)], sp = place.spawn.at
  let best = null
  const hit = (x, y, z) => { const l = place.sight.distance(o.set(x, y, z), d, 0, 2.2); return l < Infinity ? l : null }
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
