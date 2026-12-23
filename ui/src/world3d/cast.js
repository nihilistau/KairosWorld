import * as THREE from 'three'

// Turns one place's own model into its piece of the Map's miniature. Everything is cut to size, sorted
// by picture so that each is one draw, and painted for a desk lamp instead of the place's own lamps: of
// the light in the bake only its shading and a little of its colour are kept, so a dark lounge and a
// bright kitchen read alike and nothing glitters.

const GRID = 0.2              // for finding room to stand, metres
const FINE = 0.015            // corners closer than this become one: it is a third of a pixel
const SMALL = 0.45            // things smaller than this get their picture's colour, not the picture
const LUM = [0.2126, 0.7152, 0.0722]
const lum = (r, g, b) => r * LUM[0] + g * LUM[1] + b * LUM[2]

// The light a mesh carries, by corner: linear, as materials.js decodes it. Null if it carries none.
function lightOf(o, scale, pixels) {
  const c = o.geometry.attributes.color, uv = o.geometry.attributes.uv1, m = o.material
  if (m.lightMap && uv) {
    const px = pixels(m.lightMap), n = px.width
    return (i, out) => {
      const x = Math.min(n - 1, Math.max(0, Math.floor(uv.getX(i) * n))), y = Math.min(n - 1, Math.max(0, Math.floor(uv.getY(i) * n))), k = (y * n + x) * 4
      for (let j = 0; j < 3; j++) out[j] = (px.data[k + j] / 255) ** 2 * scale
    }
  }
  if (m.vertexColors && c) return (i, out) => { out[0] = c.getX(i) ** 2 * scale; out[1] = c.getY(i) ** 2 * scale; out[2] = c.getZ(i) ** 2 * scale }
  return null
}

// Small copies of pictures, to look things up in.
function reader() {
  const kept = new Map()
  return (map) => {
    if (!kept.has(map.source)) {
      const n = 256, c = document.createElement('canvas'); c.width = c.height = n
      const g = c.getContext('2d', { willReadFrequently: true })
      g.drawImage(map.image, 0, 0, n, n)
      kept.set(map.source, g.getImageData(0, 0, n, n))
    }
    return kept.get(map.source)
  }
}

// The middle colour of a picture, linear.
function average({ data }) {
  const c = [0, 0, 0]
  for (let i = 0; i < data.length; i += 64) for (let j = 0; j < 3; j++) c[j] += (data[i + j] / 255) ** 2.2
  return c.map((x) => x / (data.length / 64))
}

// How a place's floor is on the whole: how much light falls there, and how pale it is.
function measure(meshes, scale, pixels) {
  const v = [0, 0, 0], q = new THREE.Vector3()
  let sum = 0, pale = 0, n = 0
  for (const o of meshes) {
    const light = lightOf(o, scale, pixels), { normal, position } = o.geometry.attributes
    if (!light || !normal) continue
    const turn = new THREE.Matrix3().getNormalMatrix(o.matrixWorld)
    const c = o.material.color, a = o.material.map ? average(pixels(o.material.map)) : [1, 1, 1], colour = Math.log(lum(c.r * a[0], c.g * a[1], c.b * a[2]) + 1e-2)
    const step = Math.max(1, Math.floor(position.count / 300)), w = Math.min(4, new THREE.Box3().setFromObject(o).getSize(q).x * q.z)      // a floor counts for more than a cup
    for (let i = 0; i < position.count; i += step) {
      if (q.fromBufferAttribute(position, i).applyMatrix4(o.matrixWorld).y > 0.1 || q.fromBufferAttribute(normal, i).applyMatrix3(turn).normalize().y < 0.7) continue
      light(i, v); sum += Math.log(lum(...v) + 1e-3) * w * step; pale += colour * w * step; n += w * step
    }
  }
  return n ? [Math.exp(sum / n), Math.exp(pale / n)] : [0.3, 0.1]
}

// Paint that takes the lamp's light and shadow, times what is kept of the baked light.
function paint(map, lightMap, alphaTest, ref, even, uniforms) {
  const m = new THREE.MeshLambertMaterial({ map, alphaTest, vertexColors: true, side: THREE.DoubleSide })
  if (map) map.anisotropy = 8
  if (lightMap) m.addEventListener('dispose', () => { lightMap.dispose(); lightMap.source.data?.close?.() })      // it is not one of the material's own
  m.customProgramCacheKey = () => `kw-cast-${lightMap ? 'm' : 'v'}`
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, { uGain: uniforms.uGain, uScale: uniforms.uLmScale, uRef: { value: ref }, uEven: { value: even }, uBaked: { value: lightMap } })
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>\n${lightMap ? 'attribute vec2 uv1; varying vec2 vBaked;' : 'attribute vec3 baked; varying vec3 vBaked;'}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvBaked = ${lightMap ? 'uv1' : 'baked'};`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform float uGain, uScale, uRef, uEven; ${lightMap ? 'uniform sampler2D uBaked; varying vec2 vBaked;' : 'varying vec3 vBaked;'}`)
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = pow( diffuseColor.rgb, vec3( 0.72 ) ) * 0.60;')      // paint: no blacks, no glaring whites
      .replace('#include <opaque_fragment>', `
        vec3 e = ${lightMap ? 'texture2D( uBaked, vBaked ).rgb; e *= e * uScale' : 'vBaked'};
        float l = dot( e, vec3( ${LUM.join(', ')} ) ) + 1e-3;
        outgoingLight *= mix( vec3( 1.0 ), min( e / l, 2.5 ), 0.35 ) * clamp( pow( l / uRef, 0.42 ), 0.42, 1.45 ) * uEven * uGain;
        #include <opaque_fragment>`)
  }
  return m
}

// The corners of one draw, grown triangle by triangle.
class Pile {
  constructor() { this.pos = []; this.nrm = []; this.uv = []; this.uv1 = []; this.tint = []; this.baked = []; this.index = [] }

  add(v) {
    this.pos.push(v[0], v[1], v[2]); this.nrm.push(v[3], v[4], v[5]); this.uv.push(v[6], v[7]); this.uv1.push(v[8], v[9])
    this.tint.push(v[10], v[11], v[12]); this.baked.push(v[13], v[14], v[15])
    return this.pos.length / 3 - 1
  }

  geometry(map, lightMap) {
    const g = new THREE.BufferGeometry(), put = (n, list, k) => g.setAttribute(n, new THREE.BufferAttribute(new Float32Array(list), k))
    put('position', this.pos, 3); put('normal', this.nrm, 3); put('color', this.tint, 3)
    if (map) put('uv', this.uv, 2)
    if (lightMap) put('uv1', this.uv1, 2); else put('baked', this.baked, 3)
    g.setIndex(this.index)
    return g
  }
}

// Keep the part of a triangle inside the box [x0, x1, y1, z0, z1]; corners made by a cut are new ones.
const SIDES = [[0, 1, 0], [0, -1, 1], [1, -1, 2], [2, 1, 3], [2, -1, 4]]      // axis, which way is in, which bound
function clip(poly, box) {
  for (const [axis, way, b] of SIDES) {
    const out = [], far = poly.map((v) => (v[axis] - box[b]) * way)
    for (let i = 0; i < poly.length; i++) {
      const j = (i + 1) % poly.length
      if (far[i] >= 0) out.push(poly[i])
      if ((far[i] >= 0) !== (far[j] >= 0)) { const t = far[i] / (far[i] - far[j]); out.push(poly[i].map((x, k) => x + (poly[j][k] - x) * t)) }
    }
    if (out.length < 3) return null
    poly = out
  }
  return poly
}

// `place` as place.js loaded it, already standing where the plan puts it. `rule(name)` says how much of a
// part to keep: null for nothing, or { box: [x0, x1, y1, z0, z1], lower: box for its south side, about: a scaling, glow, paler: times }.
// Replaces place.group with the cast one, whose metres are the site's, and adds place.busy: where nobody can stand.
export function castPlace(place, floor, rule) {
  const { group, uniforms } = place, scale = uniforms.uLmScale.value, pixels = reader()
  const meshes = [], water = []
  group.traverse((o) => {
    if (!o.isMesh || !o.visible) return
    if (o.userData.fx === 'water') water.push(o)
    else if (!o.material.transparent && !o.material.isShaderMaterial && rule(o.material.name)) meshes.push(o)
  })
  const [ref, pale] = measure(meshes, scale, pixels), even = Math.min(1.25, Math.max(0.55, (0.075 / pale) ** 0.5)), piles = new Map()
  const nx = Math.ceil((floor.x1 - floor.x0) / GRID), nz = Math.ceil((floor.z1 - floor.z0) / GRID), busy = new Uint8Array(nx * nz)
  const fill = (x0, x1, z0, z1) => {
    for (let z = Math.max(0, Math.floor((z0 - floor.z0) / GRID)); z <= Math.min(nz - 1, Math.floor((z1 - floor.z0) / GRID)); z++)
      for (let x = Math.max(0, Math.floor((x0 - floor.x0) / GRID)); x <= Math.min(nx - 1, Math.floor((x1 - floor.x0) / GRID)); x++) busy[z * nx + x] = 1
  }
  const p = new THREE.Vector3(), e = [0, 0, 0]
  for (const o of meshes) {
    const { box, lower, about, glow, paler = 1 } = rule(o.material.name), m = o.material, g = o.geometry, a = g.attributes
    const small = !glow && !m.alphaTest && m.map && new THREE.Box3().setFromObject(o).getSize(p).length() < SMALL ? average(pixels(m.map)) : null
    const light = lightOf(o, scale, pixels), map = small ? null : m.map || null, lightMap = (!glow && m.lightMap && a.uv1 && m.lightMap) || null
    const key = `${map?.source.uuid}|${lightMap?.source.uuid}|${m.alphaTest}|${!!glow}`      // copies of a texture share one picture
    if (!piles.has(key)) piles.set(key, Object.assign(new Pile(), { map, lightMap, alphaTest: m.alphaTest, glow }))
    const pile = piles.get(key), turn = new THREE.Matrix3().getNormalMatrix(o.matrixWorld)
    // Something without baked light holds its finished colour: take the place's light back out of it.
    const k = (light || glow ? 1 : 1 / ref) * paler, tint = [m.color.r, m.color.g, m.color.b].map((c, j) => c * k * (small ? small[j] : 1)), most = Math.max(...tint)
    if (!glow && most > 0.8) for (let i = 0; i < 3; i++) tint[i] *= 0.8 / most
    const corners = new Array(a.position.count)
    const corner = (i) => {
      if (corners[i]) return corners[i]
      const v = new Array(16).fill(0)
      p.fromBufferAttribute(a.position, i).applyMatrix4(o.matrixWorld)
      if (about) p.sub(about.at).multiplyScalar(about.k).add(about.at)
      v[0] = p.x; v[1] = p.y; v[2] = p.z
      if (a.normal) { p.fromBufferAttribute(a.normal, i).applyMatrix3(turn).normalize(); v[3] = p.x; v[4] = p.y; v[5] = p.z } else v[4] = 1
      if (map && a.uv) { v[6] = a.uv.getX(i); v[7] = a.uv.getY(i) }
      if (lightMap) { v[8] = a.uv1.getX(i); v[9] = a.uv1.getY(i) }
      if (light) light(i, e); else e.fill(ref)
      for (let j = 0; j < 3; j++) { v[10 + j] = tint[j]; v[13 + j] = e[j] }
      return (corners[i] = v)
    }
    const at = new Int32Array(a.position.count).fill(-1), n = g.index ? g.index.count : a.position.count
    const put = (i) => (at[i] >= 0 ? at[i] : (at[i] = pile.add(corners[i])))
    // Corners that lie as good as together, face the same way and share a bit of picture count as one.
    const first = new Map(), step = (x, n) => Math.floor((x - Math.floor(x)) * n)
    const same = (i) => {
      const v = corner(i), [x, y, z] = [v[0] - floor.x0, v[1], v[2] - floor.z0].map((q) => (Math.round(q / FINE) + 2048) & 4095)
      const face = (Math.round(v[3]) + 1) * 9 + (Math.round(v[4]) + 1) * 3 + Math.round(v[5]) + 1, bit = lightMap ? step(v[8], 16) * 16 + step(v[9], 16) : map ? step(v[6], 16) * 16 + step(v[7], 16) : 0
      const key = (((x * 4096 + y) * 4096 + z) * 27 + face) * 256 + bit
      if (!first.has(key)) first.set(key, i)
      return first.get(key)
    }
    for (let t = 0; t < n; t += 3) {
      const ids = [0, 1, 2].map((j) => same(g.index ? g.index.getX(t + j) : t + j)), tri = ids.map(corner)
      if (ids[0] === ids[1] || ids[1] === ids[2] || ids[2] === ids[0]) continue
      const b = lower && Math.min(tri[0][2], tri[1][2], tri[2][2]) > floor.z1 - 0.16 ? lower : box
      if (tri.every((v) => v[0] >= b[0] && v[0] <= b[1] && v[1] <= b[2] && v[2] >= b[3] && v[2] <= b[4])) pile.index.push(...ids.map(put))
      else {
        const poly = clip(tri, b)
        if (!poly) continue
        const made = poly.map((v) => { const i = tri.indexOf(v); return i < 0 ? pile.add(v) : put(ids[i]) })
        for (let i = 2; i < made.length; i++) pile.index.push(made[0], made[i - 1], made[i])
      }
      const y = tri.map((v) => v[1])
      if (Math.max(...y) > 0.16 && Math.min(...y) < 1.5) fill(Math.min(tri[0][0], tri[1][0], tri[2][0]), Math.max(tri[0][0], tri[1][0], tri[2][0]), Math.min(tri[0][2], tri[1][2], tri[2][2]), Math.max(tri[0][2], tri[1][2], tri[2][2]))
    }
  }

  const cast = new THREE.Group(), kept = new Set()
  cast.name = group.name
  for (const { map, lightMap, alphaTest, glow, index, ...rest } of piles.values()) {
    if (!index.length) continue
    const pile = Object.assign(new Pile(), rest, { index })
    const mesh = new THREE.Mesh(pile.geometry(map, lightMap), glow ? new THREE.MeshBasicMaterial({ map, vertexColors: true, side: THREE.DoubleSide }) : paint(map, lightMap, alphaTest, ref, even, uniforms))
    mesh.castShadow = mesh.receiveShadow = !glow
    kept.add(map?.source); kept.add(lightMap?.source)
    cast.add(mesh)
  }
  for (const o of water) {
    const b = new THREE.Box3().setFromObject(o)
    fill(b.min.x, b.max.x, b.min.z, b.max.z)
    cast.attach(o)
  }
  group.traverse((o) => {
    if (!o.isMesh) return
    o.geometry.dispose()
    for (const n of ['map', 'lightMap', 'normalMap', 'emissiveMap', 'roughnessMap', 'metalnessMap']) if (o.material[n] && !kept.has(o.material[n].source)) o.material[n].source.data?.close?.()
    o.material.dispose()
  })
  group.removeFromParent()
  Object.assign(place, { group: cast, floor, wet: water, busy: { cells: busy, nx, nz } })
}

// The free bit of a place's floor nearest (x, z), clear of furniture, walls and whoever is there already.
export function standAt(place, x, z, others = []) {
  const { floor: f, busy: { cells, nx, nz } } = place, open = place.info.plan.open, reach = Math.round(0.36 / GRID)
  let best = null
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const cx = f.x0 + (i + 0.5) * GRID, cz = f.z0 + (j + 0.5) * GRID
    if (cx < f.x0 + 0.4 || cx > f.x1 - 0.4 || cz < f.z0 + 0.4 || cz > f.z1 - (open ? 0.4 : 0.75)) continue       // off the near wall, so the feet show
    const d = (cx - x) ** 2 + (cz - z) ** 2
    if (best && d >= best.d) continue
    if (others.some((o) => Math.hypot(o.x - cx, o.z - cz) < 1.0)) continue
    let free = true
    for (let v = -reach; free && v <= reach; v++) for (let u = -reach; u <= reach; u++) if (u * u + v * v <= reach * reach + 1 && cells[(j + v) * nx + i + u]) { free = false; break }
    if (free) best = { d, x: cx, z: cz }
  }
  return best || { x: (f.x0 + f.x1) / 2, z: (f.z0 + f.z1) / 2 }
}
