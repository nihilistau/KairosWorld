import * as THREE from 'three'
import { mergeGeometries, mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { NOISE } from './materials.js'

// The Map's little model of a site: the places' own models cut down like an architect's (cast.js), set
// on a timber plinth with lawn between them, plain walls round the rooms, a front path, fences and trees.
// One unit is still a metre; it only looks small, because of the long lens, the desk lamp and the soft edges.

export const WALL = 0.95      // walls, windows, doors and curtains are cut here
const LOW = 0.42              // and here along the front of the house, so nothing stands hidden behind it
const TALL = 1.45             // furniture is cut here, below the hanging cupboards and lamps
const PLANT = 2.1             // and garden plants here
const GAP = 0.15              // what the floor plan leaves between two rooms
const RIM = { west: 0.7, east: 0.9, north: 1.1, south: 0.9 }      // lawn round the outside
const DEEP = 1.1              // the plinth

// The piece of a yard the model shows, in the yard's own metres: [x0, x1, z0, z1]. The painters' yards run
// on into the street and the dark; a yard that is not named here shows its whole floor.
const PARTS = {
  home: [-6.8, 6.3, -4.0, 1.5],
  pool: [-6.7, 1.2, -6.1, 4.9],
  patio: [-3.0, 3.0, -4.2, 4.2],
  'bbq-area': [-2.6, 3.4, -3.9, 3.4],
  backyard: [-3.0, 3.0, -2.1, 2.3],
}

const FITTINGS = /wall|reveal|splash|window|curtain|door|latch|lever|trim|frame|mount|^art|mirror|well|cladding|band|sill|skirting/
const PLANTS = /^(leaf|bark|barkwet|strap|cane|palm|sprig|frangipani|petal|table-grass|pot|glaze|bbq-straps|house-straps)/
const LAMPS = /bulb|shade-in|^shade|lit-shade|flame|pendant-white/
const WHOLE = /^car-cover/      // never cut
// No weather, no painters' glints or washes of light, no stray posts, one lawn all round instead of pieces,
// and none of the plants they put out of focus in front.
const GONE = /^(dew|puddle|glint|wash-|damp|rim-|edge-line|festoon|lantern|spike|dry-glass|lawn|front-lawn|grass-|gate|paling|kerb|lamp-pole|street-|soffit|ceiling)|gleam|-soft-|washer-line|timber-\(0\.125/
const HOUSE = /^(by-|render|window|door|reveal|frame|art|trim|band|sill|mount)/      // pieces of the house that a yard brought along
const PALE = { name: /^washer-(body|lip|flap)/, k: 3 }      // charcoal machines in a dark corner: lighter paint, or the laundry has nothing to know it by
const NO_FX = new Set(['rainglass', 'steam', 'backdrop', 'glass', 'flame'])

// Trees that would shade half the model at full size: how much smaller, and where they stand (the yard's metres).
const TREES = { backyard: { name: /^(frangipani|barkwet|petal)/, k: 0.66, at: [-0.9, 0, -0.4] } }

const D2R = Math.PI / 180
const indoor = (info) => !info.plan.open

// Where a point of a place stands on the plan. Turns are quarter turns.
export function onPlan(info, x, z) {
  const { at, rot = 0 } = info.plan, c = Math.round(Math.cos(rot * D2R)), s = Math.round(Math.sin(rot * D2R))
  return [at[0] + x * c + z * s, at[1] - x * s + z * c]
}

// The floor a place gets in the model: {x0, x1, z0, z1}.
export function floorOf(info) {
  const [w, d] = info.size || [4, 4], [x0, x1, z0, z1] = PARTS[info.id] || [-w / 2, w / 2, -d / 2, d / 2]
  const a = onPlan(info, x0, z0), b = onPlan(info, x1, z1)
  return { x0: Math.min(a[0], b[0]), x1: Math.max(a[0], b[0]), z0: Math.min(a[1], b[1]), z1: Math.max(a[1], b[1]) }
}

// What stays of each part of a place, by its material's name and effect, and where it is cut (see cast.js).
// Plants may lean a little way out of their yard, but not into the house.
export function cutter(info, all) {
  const f = floorOf(info), inside = indoor(info), tree = TREES[info.id], more = 0.45, rooms = all.filter((o) => o !== info && indoor(o)).map(floorOf)
  const lean = (x0, x1, z0, z1) => (rooms.some((r) => r.x0 < x1 && r.x1 > x0 && r.z0 < z1 && r.z1 > z0) ? 0 : more)
  const garden = (y) => [f.x0 - lean(f.x0 - more, f.x0, f.z0, f.z1), f.x1 + lean(f.x1, f.x1 + more, f.z0, f.z1), y, f.z0 - lean(f.x0, f.x1, f.z0 - more, f.z0), f.z1 + lean(f.x0, f.x1, f.z1, f.z1 + more)]
  const box = (y, grow = 0.01) => [f.x0 - grow, f.x1 + grow, y, f.z0 - grow, f.z1 + grow]
  const fitting = { box: box(WALL), lower: box(LOW) }, thing = { box: box(TALL) }, plant = { box: garden(PLANT) }, whole = { box: box(5) }, fence = { box: box(0.95) }
  const about = tree && { k: tree.k, at: new THREE.Vector3(...(([x, z]) => [x, 0, z])(onPlan(info, tree.at[0], tree.at[2]))) }
  return (name, fx) => {
    if (NO_FX.has(fx) || GONE.test(name) || (!inside && HOUSE.test(name))) return null
    if (tree?.name.test(name)) return { box: box(5, 1.5), about }
    const r = WHOLE.test(name) ? whole : /fence/.test(name) ? fence : !inside && PLANTS.test(name) ? plant : inside && FITTINGS.test(name) ? fitting : thing
    return LAMPS.test(name) ? { ...r, glow: true } : PALE.name.test(name) ? { ...r, paler: PALE.k } : r
  }
}

// -- light -----------------------------------------------------------------------------------------

const LAMP = new THREE.Vector3(-0.62, 1, 0.12)      // from here, high on the left

// The desk lamp over the model, and what the room gives back. Its shadows are drawn once, not every frame.
export function deskLamp(box) {
  const mid = box.getCenter(new THREE.Vector3()), r = box.getSize(new THREE.Vector3()).length() / 2
  const lamp = new THREE.DirectionalLight('#ffe2c2', 2.5)
  lamp.position.copy(mid).addScaledVector(LAMP.clone().normalize(), r + 6); lamp.target.position.copy(mid)
  lamp.castShadow = true
  lamp.shadow.mapSize.set(3072, 3072); lamp.shadow.radius = 3; lamp.shadow.bias = -0.0006; lamp.shadow.normalBias = 0.03
  Object.assign(lamp.shadow.camera, { left: -r, right: r, top: r, bottom: -r, near: 1, far: 2 * r + 12 })
  return [new THREE.HemisphereLight('#d6d4e6', '#8a7a72', 1.75), lamp, lamp.target]
}

// -- what stands under and round the places ----------------------------------------------------------

const BOX = `float outside( vec2 q, vec4 b ) { vec2 d = max( vec2( b.x - q.x, b.z - q.y ), vec2( q.x - b.y, q.y - b.w ) ); return length( max( d, 0.0 ) ) + min( max( d.x, d.y ), 0.0 ); }`
const vec4 = (f) => new THREE.Vector4(f.x0, f.x1, f.z0, f.z1)

// A matt colour with a pattern in it: `look` is GLSL that changes `c`, given the place `p` in metres.
function patterned(params, look, uniforms = {}, head = '') {
  const m = new THREE.MeshLambertMaterial(params)
  m.customProgramCacheKey = () => look
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms)
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = ( modelMatrix * vec4( position, 1.0 ) ).xyz;')
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vAt; ${NOISE} ${head}`)
      .replace('#include <color_fragment>', `#include <color_fragment>\n{ vec3 p = vAt, c = diffuseColor.rgb; ${look} diffuseColor.rgb = c; }`)
  }
  return m
}

const solid = (geometry, material, shades = true) => Object.assign(new THREE.Mesh(geometry, material), { castShadow: shades, receiveShadow: true })

// Many small shapes in one draw, each with its own colour.
class Kit {
  constructor() { this.parts = [] }

  add(g, colour, shade = null) {
    const c = new THREE.Color(colour), n = g.attributes.position.count, a = new Float32Array(n * 3)
    for (let i = 0; i < n; i++) { const k = shade ? shade(g.attributes.position.getY(i)) : 1; a[i * 3] = c.r * k; a[i * 3 + 1] = c.g * k; a[i * 3 + 2] = c.b * k }
    g.setAttribute('color', new THREE.BufferAttribute(a, 3))
    g.deleteAttribute('uv')
    this.parts.push(g.index ? g.toNonIndexed() : g)
  }

  box(x0, x1, y0, y1, z0, z1, colour) { this.add(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0).translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), colour) }

  mesh(material) { return this.parts.length ? [solid(mergeGeometries(this.parts), material)] : [] }
}

function roundedRect(x0, x1, z0, z1, r) {
  const s = new THREE.Shape()       // drawn in x, -z, so that it faces up once laid down
  s.moveTo(x0 + r, -z1); s.lineTo(x1 - r, -z1); s.absarc(x1 - r, -z1 + r, r, -Math.PI / 2, 0)
  s.lineTo(x1, -z0 - r); s.absarc(x1 - r, -z0 - r, r, 0, Math.PI / 2)
  s.lineTo(x0 + r, -z0); s.absarc(x0 + r, -z0 - r, r, Math.PI / 2, Math.PI)
  s.lineTo(x0, -z1 + r); s.absarc(x0 + r, -z1 + r, r, Math.PI, Math.PI * 1.5)
  return s
}

// Mown in stripes, and darker close to the house.
function lawn(shape, rooms) {
  const near = [...rooms, ...Array(16)].slice(0, 16).map((f) => (f ? vec4(f) : new THREE.Vector4(1e4, 1e4, 1e4, 1e4)))
  return solid(new THREE.ShapeGeometry(shape, 8).rotateX(-Math.PI / 2), patterned({ color: '#ffffff' }, `
    float d = 9.0; for ( int i = 0; i < 16; i ++ ) d = min( d, outside( p.xz, rooms[ i ] ) );
    float n = kwFbm( p.xz * 0.9 ), blades = kwNoise( p.xz * vec2( 14.0, 22.0 ) ), mown = smoothstep( -0.25, 0.25, sin( p.x * 3.7 ) );
    c = mix( vec3( 0.085, 0.135, 0.045 ), vec3( 0.150, 0.205, 0.070 ), n * 0.8 + mown * 0.22 ) * ( 0.84 + 0.32 * blades );
    c *= 1.0 - 0.45 * exp( - max( d, 0.0 ) / 0.35 );`, { rooms: { value: near } }, `uniform vec4 rooms[ 16 ]; ${BOX}`), false)
}

// The table it stands on: lit in the middle, dark under the plinth's edge, gone by the window's.
function table(f, away) {
  const cx = (f.x0 + f.x1) / 2, cz = (f.z0 + f.z1) / 2, w = f.x1 - f.x0, d = f.z1 - f.z0
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w + 120, d + 120).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
    uniforms: { base: { value: vec4(f) }, away: { value: away } },
    vertexShader: 'varying vec3 p; void main() { p = ( modelMatrix * vec4( position, 1.0 ) ).xyz; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }',
    fragmentShader: `varying vec3 p; uniform vec4 base; uniform vec3 away; ${BOX}
      void main() { float d = max( outside( p.xz, base ), 0.0 ), s = max( outside( p.xz - vec2( 1.0, 0.25 ), base ), 0.0 );
        vec3 c = mix( vec3( 0.058, 0.050, 0.052 ), away, smoothstep( 1.0, 24.0, d ) );
        gl_FragColor = vec4( c * ( 1.0 - 0.78 * exp( - s * s / 3.0 ) ) * ( 1.0 - 0.55 * exp( - d / 0.35 ) ), 1.0 ); }`,
  }))
  m.position.set(cx, -DEEP, cz)
  return m
}

// One wall in every gap between two rooms, and one all round: low where nothing but garden lies in front.
function walls(rooms) {
  const kit = new Kit(), seen = new Set(), side = '#a89f9f', top = '#e6ddd2', t = GAP - 0.05
  const wall = (x0, x1, z0, z1, h) => {
    const key = [x0, x1, z0, z1].map((v) => v.toFixed(2)).join()
    if (seen.has(key)) return
    seen.add(key)
    const thin = (GAP - t) / 2, along = x1 - x0 > z1 - z0
    kit.box(x0 + (along ? 0 : thin), x1 - (along ? 0 : thin), -0.03, h, z0 + (along ? thin : 0), z1 - (along ? thin : 0), side)
    kit.box(x0 - 0.01, x1 + 0.01, h, h + 0.035, z0 - 0.01, z1 + 0.01, top)
  }
  for (const f of rooms) {
    const front = !rooms.some((g) => g !== f && g.z0 > f.z1 - 0.1 && g.z0 < f.z1 + 0.5 && g.x0 < f.x1 && g.x1 > f.x0)
    wall(f.x0 - GAP, f.x1 + GAP, f.z0 - GAP, f.z0, WALL)
    wall(f.x0 - GAP, f.x1 + GAP, f.z1, f.z1 + GAP, front ? LOW : WALL)
    wall(f.x0 - GAP, f.x0, f.z0, f.z1, WALL)
    wall(f.x1, f.x1 + GAP, f.z0, f.z1, WALL)
  }
  return kit.mesh(new THREE.MeshLambertMaterial({ vertexColors: true }))
}

// A paling fence along the two far sides, and the street front of the house: its door, step and path, a
// letterbox, and a clipped hedge along the footpath.
function joinery(f, street, door) {
  const kit = new Kit(), wood = ['#7a5f4c', '#725845', '#816653']
  const far = f.z0 + 0.32, right = f.x1 - 0.32
  for (let x = f.x0 + 1.4, i = 0; x < f.x1 - 1.0; x += 0.42, i++) kit.box(x, x + 0.37, 0, 0.72, far - 0.03, far + 0.03, wood[(i * 7) % 3])
  for (let z = f.z0 + 1.0, i = 0; z < f.z1 - 1.4; z += 0.42, i++) kit.box(right - 0.03, right + 0.03, 0, 0.72, z, z + 0.37, wood[(i * 5) % 3])
  if (street && door != null) {
    for (let x = street.x0 - 0.1, i = 0; x < -1.0; x += 0.62, i++) kit.box(x, x + 0.56, -0.02, 0.035, door - 0.55, door + 0.55, i % 2 ? '#b9b1ac' : '#c6beb7')
    kit.box(-0.98, -0.16, -0.02, 0.13, door - 0.8, door + 0.8, '#b5ada9')
    kit.box(-0.2, -0.11, 0, WALL + 0.06, door - 0.62, door + 0.62, '#e6ddd2')
    kit.box(-0.24, -0.12, 0.13, WALL + 0.02, door - 0.5, door + 0.5, '#8a4f36')
    const x = street.x0 + 0.35, z = door + 1.0
    kit.box(x - 0.06, x + 0.06, 0, 0.55, z - 0.06, z + 0.06, '#5b5257')
    kit.box(x - 0.22, x + 0.22, 0.55, 0.85, z - 0.15, z + 0.15, '#c8553d')
    kit.add(new THREE.CylinderGeometry(0.05, 0.07, 2.5, 10).translate(x - 0.25, 1.25, z + 2.6), '#4a4448')      // and a street lamp, lit
    kit.box(x - 0.31, x + 0.35, 2.47, 2.55, z + 2.52, z + 2.68, '#4a4448')
    const lit = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.07, 0.14).translate(x + 0.08, 2.44, z + 2.6), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 1.7, 0.9) }))
    return [lit, ...kit.mesh(new THREE.MeshLambertMaterial({ vertexColors: true }))]
  }
  return kit.mesh(new THREE.MeshLambertMaterial({ vertexColors: true }))
}

// Trees, bushes and hedges on the lawn, clear of every place. The same ones each time.
function greenery(f, floors, street, door) {
  let seed = 23
  const r = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 }
  const kit = new Kit(), taken = [], balls = [0, 1, 2].map(() => {      // three lumpy balls, turned and scaled into everything
    const g = mergeVertices(new THREE.IcosahedronGeometry(1, 4).deleteAttribute('normal').deleteAttribute('uv')), p = g.attributes.position, a = r() * 9, v = new THREE.Vector3()
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i)
      v.multiplyScalar(1 + 0.07 * Math.sin(v.x * 5 + a) * Math.sin(v.y * 6 + a * 2) + 0.05 * Math.sin(v.z * 9 + a) * Math.sin(v.x * 11))
      p.setXYZ(i, v.x, v.y, v.z)
    }
    g.computeVertexNormals()
    return g
  })
  const clump = (x, y, z, s, tall, colour) => {
    const g = balls[Math.floor(r() * 3)].clone().rotateY(r() * 6.28).scale(s, s * tall, s).translate(x, y, z)
    kit.add(g, colour, (h) => 0.55 + 0.6 * Math.min(1, Math.max(0, (h - y + s * tall) / (2 * s * tall))))
  }
  const green = () => new THREE.Color().setHSL(0.22 + r() * 0.08, 0.38, 0.15 + r() * 0.07)
  const clear = (x, z, k) => floors.every((g) => x < g.x0 - k || x > g.x1 + k || z < g.z0 - k || z > g.z1 + k)
  const bush = (x, z, k) => { taken.push([x, z, k]); for (let n = 0; n < 3; n++) { const a = n * 2.1 + r(); clump(x + Math.cos(a) * k * 0.4, k * 0.5, z + Math.sin(a) * k * 0.4, k * (0.6 + r() * 0.2), 0.85, green()) }
    if (r() < 0.4) { const c = ['#f3e9e0', '#e3a7b4', '#e9c46a'][Math.floor(r() * 3)]; for (let n = 0; n < 9; n++) { const a = r() * 6.28, q = k * r() * 0.8; kit.add(new THREE.IcosahedronGeometry(0.055, 0).translate(x + Math.cos(a) * q, k * 1.12 - q * q * 0.5 / k, z + Math.sin(a) * q), c) } }
  }
  const tree = (x, z, k) => {
    taken.push([x, z, k])
    kit.add(new THREE.CylinderGeometry(0.06, 0.10, 1.3, 8).translate(x, 0.65, z), '#6b5344')
    const c = green()
    for (let n = 0; n < 5; n++) { const a = n * 1.26 + r(); clump(x + Math.cos(a) * k * 0.45, 1.35 + k * (0.35 + (n % 2) * 0.35), z + Math.sin(a) * k * 0.45, k * (0.55 + r() * 0.15), 0.9, c.clone().multiplyScalar(0.9 + r() * 0.25)) }
  }
  if (street && door != null) {
    for (let z = door + 1.7; z < street.z1 + 0.2; z += 0.42) clump(street.x0 + 0.1, 0.24, z, 0.30, 1.0, '#4b6238')
    tree(street.x0 + 1.7, door + 3.4, 0.85)
  }
  for (let i = 0; i < 500 && taken.length < 34; i++) {
    const x = f.x0 + 0.7 + r() * (f.x1 - f.x0 - 1.4), z = f.z0 + 0.7 + r() * (f.z1 - f.z0 - 1.4), k = 0.22 + r() * r() * 0.42
    if (clear(x, z, k + 0.16) && !taken.some((t) => Math.hypot(t[0] - x, t[1] - z) < (t[2] + k) * 1.35)) bush(x, z, k)
  }
  balls.forEach((g) => g.dispose())
  return kit.mesh(patterned({ vertexColors: true }, 'float n = kwNoise( p.xz * 13.0 + p.y * 9.0 ) * 0.6 + kwNoise( p.zy * 27.0 + p.x * 8.0 ) * 0.4; c *= 0.55 + 0.95 * n;'))
}

// Everything under and round the places. Returns the parts, and the box the camera frames.
export function makeBase(places, away) {
  const floors = places.map((p) => p.floor), rooms = places.filter((p) => indoor(p.info)).map((p) => p.floor)
  const f = { x0: Math.min(...floors.map((g) => g.x0)) - RIM.west, x1: Math.max(...floors.map((g) => g.x1)) + RIM.east,
    z0: Math.min(...rooms.map((g) => g.z0), ...floors.map((g) => g.z0 + 1)) - RIM.north, z1: Math.max(...floors.map((g) => g.z1)) + RIM.south }
  const street = places.find((p) => p.info.id === 'home')?.floor, hall = places.find((p) => p.info.id === 'hallway')?.floor
  const door = hall ? (hall.z0 + hall.z1) / 2 : null
  const top = roundedRect(f.x0 + 0.2, f.x1 - 0.2, f.z0 + 0.2, f.z1 - 0.2, 1.0), body = roundedRect(f.x0, f.x1, f.z0, f.z1, 1.2)
  for (const p of places) for (const o of p.wet) {        // the lawn is open where there is a pool
    if (indoor(p.info)) continue
    const b = new THREE.Box3().setFromObject(o)
    for (const s of [top, body]) s.holes.push(new THREE.Path([[b.min.x, -b.min.z], [b.min.x, -b.max.z], [b.max.x, -b.max.z], [b.max.x, -b.min.z]].map(([x, y]) => new THREE.Vector2(x, y))))
  }
  const slab = new THREE.ExtrudeGeometry(body, { depth: DEEP - 0.30, bevelSize: 0.12, bevelThickness: 0.12, bevelSegments: 4, curveSegments: 12 })
  slab.rotateX(-Math.PI / 2).translate(0, -DEEP + 0.06, 0)
  const plinth = solid(slab, patterned({ color: '#6b4e3d' }, 'c *= 0.80 + 0.40 * kwFbm( vec2( ( p.x + p.z ) * 0.7, p.y * 16.0 ) );'))
  const grass = lawn(top, rooms); grass.position.y = -0.03
  const beds = floors.filter((g) => g !== street)
  const path = street && door != null ? [{ x0: street.x0 - 1, x1: 0, z0: door - 0.7, z1: door + 0.7 }, { ...street, z1: door - 0.9 }, { x0: -2.6, x1: 0, z0: street.z0, z1: street.z1 }] : street ? [street] : []
  return {
    parts: [table(f, away), plinth, grass, ...walls(rooms), ...joinery(f, street, door), ...greenery(f, [...beds, ...path], street, door)],
    box: new THREE.Box3(new THREE.Vector3(f.x0, -DEEP, f.z0), new THREE.Vector3(f.x1, 0.3, f.z1)),
  }
}

// The disc each figure stands on, like a playing piece, with a dark line round it so it shows on timber.
export function makeFoot(you) {
  const foot = new THREE.Mesh(new THREE.CylinderGeometry(0.29, 0.32, 0.08, 28).translate(0, 0.045, 0),
    new THREE.MeshLambertMaterial({ color: you ? '#4fc3d6' : '#e2bd90', emissive: you ? '#1d6b78' : '#5a4228' }))
  foot.add(new THREE.Mesh(new THREE.CylinderGeometry(0.365, 0.365, 0.02, 28).translate(0, 0.012, 0), new THREE.MeshBasicMaterial({ color: '#120d0c' })))
  return foot
}
