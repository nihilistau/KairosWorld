import * as THREE from 'three'
import { dyeOf } from './render/surfaces.js'

// Changes what someone wears. An outfit is a small model of its own (tools/world3d/people/outfits.py):
// the garments, the shoes and only the skin that shows outside them. It is hung on the wearer's own
// bones, and the clothes they came in are put away until they are wanted again.

// What an outfit takes the place of. Face, hair, eyes and jewellery stay.
const FIRST = /^(knit|shirt|collar|top|tee|teeband|neckband|buttons|jeans|legs|boots|sneakers|shoes|skin)$/

/** Everything someone came in that an outfit replaces. */
const first = (model) => { const out = []; model.traverse((o) => { if (o.isMesh && !o.userData.outfit && [].concat(o.material).some((m) => FIRST.test(m.name))) out.push(o) }); return out }

// Lucia's earrings are one mesh with the button of her jeans, which goes away with them: only its upper half stays.
const earrings = (o) => {
  const all = o.geometry, p = all.attributes.position, i = all.index, g = new THREE.BufferGeometry(), keep = []
  if (!all.boundingBox) all.computeBoundingBox()
  const mid = (all.boundingBox.min.y + all.boundingBox.max.y) / 2
  for (let t = 0; t < i.count; t += 3) if (p.getY(i.getX(t)) > mid) keep.push(i.getX(t), i.getX(t + 1), i.getX(t + 2))
  for (const [k, a] of Object.entries(all.attributes)) g.setAttribute(k, a)
  Object.assign(g.morphAttributes, all.morphAttributes); g.morphTargetsRelative = all.morphTargetsRelative; g.setIndex(keep)
  return g
}

/** Take an outfit off again. */
export function undress(model) {
  for (const o of model.userData.outfit || []) { o.removeFromParent(); o.skeleton?.dispose(); o.material.dispose() }
  for (const o of model.userData.put || []) o.visible = true
  for (const [o, g] of model.userData.half || []) o.geometry = g
  model.userData.half = null
  model.userData.outfit = model.userData.put = model.userData.wearing = null
}

/** Put an outfit (a loaded GLB) on a person. Returns false when it was not cut for them. */
export function dressIn(model, gltf, name) {
  const bones = new Map(), was = first(model); let lead = null
  model.traverse((o) => { if (o.isBone) bones.set(o.name, o); if (!lead && o.isSkinnedMesh && o.morphTargetInfluences && Object.keys(o.morphTargetDictionary).some((k) => k.startsWith('fit-'))) lead = o })
  const parts = []; gltf.scene.traverse((o) => { if (o.isSkinnedMesh) parts.push(o) })
  if (!parts.length || parts.some((o) => o.skeleton.bones.some((b) => !bones.has(b.name)))) return false
  undress(model)
  const mats = new Map()
  model.userData.outfit = parts.map((o) => {
    if (!mats.has(o.material)) { const c = o.material.clone(); c.name = o.material.name; c.userData = {}; if (c.map) c.map.anisotropy = 8; mats.set(o.material, c) }
    const m = new THREE.SkinnedMesh(o.geometry, mats.get(o.material))
    m.name = o.name; m.userData.outfit = true; m.frustumCulled = false; m.castShadow = m.receiveShadow = true; m.layers.enable(1)
    m.bind(new THREE.Skeleton(o.skeleton.bones.map((b) => bones.get(b.name)), o.skeleton.boneInverses), o.bindMatrix)
    // Cloth has a shape for every way of standing and sitting; the clips drive those of the first clothes, and these follow.
    if (lead && m.morphTargetDictionary) {
      const pairs = Object.entries(m.morphTargetDictionary).map(([k, i]) => [i, lead.morphTargetDictionary[k]]).filter(([, j]) => j !== undefined)
      const follow = () => { for (const [i, j] of pairs) m.morphTargetInfluences[i] = lead.morphTargetInfluences[j] }
      m.userData.follow = follow; follow(); m.onBeforeRender = follow; m.onBeforeShadow = follow
    }
    was[0].parent.add(m)
    return m
  })
  for (const o of was) o.visible = false
  model.traverse((o) => { if (o.isMesh && o.material.name === 'gold') { (model.userData.half ||= []).push([o, o.geometry]); o.geometry = earrings(o) } })
  model.userData.put = was; model.userData.wearing = name
  return true
}

// What each cloth does with the light: how rough it is, how deep its folds look, whether it has a pile.
const CLOTH = { satin: [0.3, 1.1], velvet: [0.95, 0.9, 1], linen: [0.96, 1.2], cotton: [0.92, 1], denim: [0.88, 1.3], leather: [0.36, 1.4] }

/** Make the outfit of another cloth, or ('') of its own again. */
export function clothOf(model, fabric = '') {
  for (const m of new Set((model.userData.outfit || []).map((o) => o.material))) {
    if (!/^(dress|dress-trim|top|legs)$/.test(m.name)) continue
    const was = (m.userData.was ||= { rough: m.roughness, deep: m.normalScale.x }), [rough, deep, pile = 0] = CLOTH[fabric] || [was.rough, 1]
    m.roughness = rough; m.normalScale.setScalar(was.deep * deep); dyeOf(m).kwCloth.value.z = pile
  }
}
