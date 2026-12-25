import * as THREE from 'three'
import { WORN, partsOf } from './parts.js'
import { dyeOf } from './render/surfaces.js'

// Gives things and clothes another colour without a new model: the surface keeps its own light and dark,
// and only what colour that is changes (surfaces.js does it in the shader).

const KIND = { plain: 0, stripes: 1, checks: 2, dots: 3 }
// Rooms are lit for dark surfaces, so a colour straight off a paint card would glow.
const DEEP = 0.48
const brightness = new WeakMap()
const small = () => (small.c ||= Object.assign(document.createElement('canvas'), { width: 24, height: 24 }).getContext('2d', { willReadFrequently: true }))

/** How bright a material is on average, 0 to 1, in linear light. */
function average(m, o) {
  if (brightness.has(m)) return brightness.get(m)
  const c = m.color || new THREE.Color(1, 1, 1); let l = 0.3 * c.r + 0.6 * c.g + 0.1 * c.b
  if (o?.instanceColor) { const a = o.instanceColor.array, n = Math.min(a.length, 600); let s = 0; for (let i = 0; i < n; i += 3) s += 0.3 * a[i] + 0.6 * a[i + 1] + 0.1 * a[i + 2]; l *= s / (n / 3) }
  const pic = m.map?.image
  if (pic) {
    try {
      const q = small(); q.clearRect(0, 0, 24, 24); q.drawImage(pic, 0, 0, 24, 24)
      const d = q.getImageData(0, 0, 24, 24).data; let s = 0, w = 0
      for (let i = 0; i < d.length; i += 4) { const a = d[i + 3] / 255; s += a * (0.3 * (d[i] / 255) ** 2.2 + 0.6 * (d[i + 1] / 255) ** 2.2 + 0.1 * (d[i + 2] / 255) ** 2.2); w += a }
      if (w > 1) l *= s / w
    } catch { l *= 0.2 }      // a picture the page may not read: a fair guess
  }
  else if (m.vertexColors && o?.geometry?.attributes.color) { const a = o.geometry.attributes.color, n = Math.min(a.count, 400); let s = 0; for (let i = 0; i < n; i++) s += 0.3 * a.getX(i) + 0.6 * a.getY(i) + 0.1 * a.getZ(i); l *= s / n }
  l = Math.max(0.004, l); brightness.set(m, l)
  return l
}

function put(m, o, dye, { size, own = false }) {
  const U = dyeOf(m)
  if (!dye) { U.kwDye.value.w = 0; U.kwCloth.value.x = 0; return }
  const c = new THREE.Color(dye.color), k = KIND[dye.pattern] || 0
  U.kwDye.value.set(c.r * DEEP, c.g * DEEP, c.b * DEEP, 1); U.kwDyeBy.value = average(m, o); if (dye.mark) { c.set(dye.mark); U.kwMark.value.set(c.r * DEEP, c.g * DEEP, c.b * DEEP, 1) } else U.kwMark.value.w = 0; U.kwCloth.value.set(k, size, U.kwCloth.value.z, own ? 1 : 0)
}

/** Every named material under `root`, by name: [[material, a mesh that has it]...]. New things stand apart. */
function named(root) {
  const by = new Map(), seen = new Set()
  const walk = (o) => { if (o.userData.brought || o.userData.fleeting) return; if (o.isMesh) for (const m of [].concat(o.material)) if (m.name && m.isMeshStandardMaterial && !seen.has(m)) { seen.add(m); if (!by.has(m.name)) by.set(m.name, []); by.get(m.name).push([m, o]) } o.children.forEach(walk) }
  walk(root)
  return by
}

/** The parts of a place that can be recoloured: {words: [[material, mesh]...]}. Worked out once. */
export function parts(p) {
  if (p.parts) return p.parts
  const by = named(p.root), out = {}
  for (const [word, names] of Object.entries(partsOf(p.id, [...by.keys()], !p.walls))) out[word] = names.flatMap((n) => by.get(n))
  return (p.parts = out)
}

/** Colour the place as asked: {part: {color, pattern}}. What is no longer listed gets its own colour back. True when anything changed. */
export function dyePlace(p, dyes = {}) {
  const key = JSON.stringify(dyes)
  if (key === (p.dyed || '{}')) return false
  p.dyed = key
  for (const [word, list] of Object.entries(parts(p))) for (const [m, o] of list) put(m, o, dyes[word], { size: /walls|house|floor|fence/.test(word) ? 3.2 : /rug|curtains|bed|umbrella/.test(word) ? 5.5 : 9 })
  return true
}

/** Colour someone's clothes and hair: {top, tee, bottoms, dress, shoes, hair} -> {color, pattern}. */
export function dyePerson(model, worn = {}) {
  const key = JSON.stringify(worn) + (model.userData.wearing || '')
  if (key === (model.userData.worn || '{}')) return
  model.userData.worn = key
  for (const [name, list] of namedOn(model)) for (const [part, re] of Object.entries(WORN)) if (re.test(name)) for (const [m, o] of list) {
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox()
    // Stripes go by the garment's own height, so they sit still on it however its wearer moves.
    const h = o.geometry.boundingBox.max.y - o.geometry.boundingBox.min.y || 1
    put(m, o, worn[part], { size: (part === 'bottoms' || part === 'dress' ? 16 : part === 'shoes' ? 4 : 10) / h, own: true })
  }
}
const namedOn = (model) => { const was = model.userData.fleeting; model.userData.fleeting = false; const by = named(model); model.userData.fleeting = was; return by }
