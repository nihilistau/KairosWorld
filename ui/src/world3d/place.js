import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { bakedMaterial, makeUniforms } from './materials.js'
import { fxMaterial, halo, rainVolume } from './fx.js'

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)

export function loadGLB(url) {
  return new Promise((ok, bad) => loader.load(url, ok, undefined, (e) => bad(new Error(`${url}: ${e?.message || 'could not load'}`))))
}

// One place, ready to draw: { group, info, uniforms, shell, vista, wet, probe }. `trim` is for the Map's
// miniature (miniature.js): given a part's material name and effect, the planes that cut it, or null to drop it.
export async function loadPlace(url, info, { lite = false, time, trim = null } = {}) {
  const gltf = await loadGLB(url)
  const group = new THREE.Group()
  group.name = info.id
  const shared = makeUniforms(info.lmScale)
  if (time) shared.uTime = time
  shared.uRain.value = info.rain && !trim ? 1 : 0
  const cache = new Map()
  const out = { group, info, uniforms: shared, shell: [], vista: [], wet: [], halos: [] }
  gltf.scene.updateMatrixWorld(true)
  const meshes = []
  gltf.scene.traverse((o) => { if (o.isMesh) meshes.push(o) })
  for (const o of meshes) {
    // Primitives of one object arrive as children of a group that holds the tags.
    const tags = { ...(o.parent?.userData || {}), ...o.userData }
    const src = o.material
    const fx = tags.fx || src.userData.fx
    const key = `${src.uuid}|${fx || ''}`
    let m = cache.get(key)
    if (!m) {
      if (fx === 'backdrop') m = new THREE.MeshBasicMaterial({ map: src.emissiveMap || src.map, color: new THREE.Color().setScalar(src.emissiveIntensity ?? 1), side: THREE.DoubleSide })
      else m = (fx && fxMaterial(fx, shared, src)) || (tags.light === 'none' ? plainGlow(src) : bakedMaterial(src, shared, tags))
      m.name = src.name
      if (trim) {
        const planes = trim(src.name, fx)
        m.visible = !!planes
        if (planes && !m.isShaderMaterial) m.clippingPlanes = planes
      }
      cache.set(key, m)
    }
    o.material = m
    o.userData.tags = tags
    if (fx === 'wet' || fx === 'water') { out.wet.push(o); o.userData.fx = fx }
    if (tags.part === 'shell') out.shell.push(o)
    if (tags.part === 'vista') out.vista.push(o)
    if (m.transparent) o.renderOrder = fx === 'steam' ? 3 : fx === 'flame' ? 4 : 2
    if (fx === 'flame' && !lite) {
      const p = new THREE.Vector3().setFromMatrixPosition(o.matrixWorld)
      const h = halo(new THREE.Color(1, 0.62, 0.30), 0.42, 0.28 * (info.halo ?? 1)); h.position.copy(p); h.position.y += 0.02
      group.add(h); out.halos.push(h)
    }
  }
  group.add(gltf.scene)
  if (!lite) {
    for (const g of info.glows || []) {
      const h = halo(new THREE.Color(...g.color), g.size, g.power); h.position.set(...g.at)
      group.add(h); out.halos.push(h)
    }
  }
  if (info.rain && !lite) {
    for (const r of Array.isArray(info.rain) ? info.rain : [typeof info.rain === 'object' ? info.rain : {}]) {
      const v = rainVolume(shared, r)
      v.userData.tags = { part: 'rain' }
      group.add(v)
    }
  }
  if (lite) out.shell.concat(out.vista).forEach((o) => { o.visible = false })
  return out
}

// Bulbs, screens and other things that carry their own light.
function plainGlow(src) {
  const m = new THREE.MeshBasicMaterial({ side: src.side, transparent: src.transparent, opacity: src.opacity, alphaTest: src.alphaTest, depthWrite: src.depthWrite })
  const glows = src.emissive && src.emissive.r + src.emissive.g + src.emissive.b > 0
  if (glows) { m.color.copy(src.emissive).multiplyScalar(src.emissiveIntensity ?? 1); m.map = src.emissiveMap } else { m.color.copy(src.color); m.map = src.map }
  return m
}

const MAPS = ['map', 'lightMap', 'normalMap', 'emissiveMap', 'roughnessMap', 'metalnessMap']

export function disposePlace(p) {
  p?.group.traverse((o) => {
    if (!o.isMesh && !o.isSprite) return
    const m = o.material
    if (o.isMesh) {
      o.geometry.dispose()
      for (const k of MAPS) if (m[k]) { m[k].dispose(); m[k].source.data?.close?.() }   // close: the decoded picture itself
    }
    m.dispose()
  })
  p?.group.removeFromParent()
}
