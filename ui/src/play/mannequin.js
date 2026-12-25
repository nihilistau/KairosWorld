import * as THREE from 'three'
import { made, metric } from './render/surfaces.js'

// A plain figure for people who have no avatar yet: other worlds, passers-by, new characters.
// It has a real skeleton, so every movement works on it. Its colours come from the id, so the
// same person always looks the same.

export function mannequin(id = 'someone', build = 'female') {
  let h = 7
  for (const c of id) h = (h * 31 + c.charCodeAt(0)) >>> 0
  const hue = (h % 360) / 360
  const skin = made(new THREE.Color().setHSL(0.055, 0.36, 0.3 + (h >> 9) % 22 / 100), 0.52, 0, 'smooth')
  const top = made(new THREE.Color().setHSL(hue, 0.2, 0.15), 0.92, 0, 'fabric')
  const legs = made(new THREE.Color().setHSL((hue + 0.55) % 1, 0.16, 0.09), 0.9, 0, 'fabric')
  const hair = made(new THREE.Color().setHSL(0.06, 0.4, 0.03 + (h >> 5) % 12 / 100), 0.45, 0, 'smooth')
  Object.assign(top, { name: 'top' }); Object.assign(legs, { name: 'legs' }); Object.assign(hair, { name: 'hair' })
  const shoes = hair.clone(); shoes.userData = { ...hair.userData }; shoes.name = 'shoes'
  const g = new THREE.Group(), m = build === 'male' ? 1 : 0
  const bone = (name, parent, x, y, z) => {
    const b = new THREE.Bone(); b.name = name
    b.position.set(x, y, z).sub(parent.userData.at || new THREE.Vector3())
    b.userData.at = new THREE.Vector3(x, y, z)
    parent.add(b)
    return b
  }
  const limb = (b, to, r0, r1, mat) => {
    const d = new THREE.Vector3().subVectors(to, b.userData.at), l = d.length()
    const mesh = new THREE.Mesh(new THREE.CapsuleGeometry(1, 1, 8, 22), mat)
    const p = mesh.geometry.attributes.position
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i), u = (Math.max(-0.5, Math.min(0.5, y)) + 0.5), r = r0 + (r1 - r0) * u
      p.setXYZ(i, p.getX(i) * r, u * l + (y - Math.max(-0.5, Math.min(0.5, y))) * r, p.getZ(i) * r)
    }
    mesh.geometry.computeVertexNormals(); mesh.geometry = metric(mesh.geometry)
    mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize())
    b.add(mesh)
    return mesh
  }
  const V = (x, y, z) => new THREE.Vector3(x, y, z), sh = 0.165 + m * 0.03
  const hips = bone('hips', g, 0, 0.93, 0)
  const s1 = bone('spine', hips, 0, 1.04, 0), s2 = bone('spine1', s1, 0, 1.18, 0), s3 = bone('spine2', s2, 0, 1.3, 0)
  const neck = bone('neck', s3, 0, 1.43, 0), head = bone('head', neck, 0, 1.5, 0.01)
  limb(hips, V(0, 1.02, 0), 0.125, 0.115, legs).scale.set(1.15, 1, 0.85)
  limb(s1, V(0, 1.2, 0), 0.112, 0.125 + m * 0.02, top).scale.set(1.05, 1, 0.8)
  limb(s2, V(0, 1.35, 0), 0.125 + m * 0.02, 0.12, top).scale.set(1.15, 1, 0.8)
  limb(neck, V(0, 1.52, 0), 0.05, 0.047, skin)
  const skull = new THREE.Mesh(new THREE.SphereGeometry(0.1, 24, 18), skin); skull.scale.set(0.86, 1.14, 0.98); skull.position.set(0, 0.1, 0.01); head.add(skull)
  const cap = new THREE.Mesh(new THREE.SphereGeometry(0.108, 24, 18, 0, Math.PI * 2, 0, Math.PI * (m ? 0.5 : 0.62)), hair)
  cap.scale.set(0.9, 1.15, 1.02); cap.rotation.x = -0.45; cap.position.set(0, 0.108, -0.004); head.add(cap)
  for (const x of [-0.033, 0.033]) { const e = new THREE.Mesh(new THREE.SphereGeometry(0.0095, 10, 8), hair); e.position.set(x, 0.105, 0.1); head.add(e) }
  for (const [n, s] of [['left', 1], ['right', -1]]) {
    const cl = bone(`${n}shoulder`, s3, s * 0.05, 1.39, 0), a = bone(`${n}arm`, cl, s * sh, 1.39, 0)
    const f = bone(`${n}forearm`, a, s * (sh + 0.2), 1.2, 0), w = bone(`${n}hand`, f, s * (sh + 0.38), 1.03, 0.02)
    limb(a, V(s * (sh + 0.2), 1.2, 0), 0.052 + m * 0.008, 0.042, top); limb(f, V(s * (sh + 0.38), 1.03, 0.02), 0.04, 0.03, top)
    limb(w, V(s * (sh + 0.45), 0.96, 0.025), 0.034, 0.03, skin).scale.set(0.7, 1, 1)
    const t = bone(`${n}upleg`, hips, s * 0.09, 0.9, 0), k = bone(`${n}leg`, t, s * 0.095, 0.49, 0.005), an = bone(`${n}foot`, k, s * 0.095, 0.085, 0)
    limb(t, V(s * 0.095, 0.49, 0.005), 0.083, 0.06, legs); limb(k, V(s * 0.095, 0.085, 0), 0.058, 0.04, legs)
    const shoe = limb(an, V(s * 0.1, 0.035, 0.12), 0.043, 0.04, shoes); shoe.scale.set(1.05, 1, 0.8)
  }
  return g
}
