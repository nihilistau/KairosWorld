import * as THREE from 'three'
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'
import { made, metric } from './render/surfaces.js'
import { glow } from './things.js'

// Small helpers for everything in objects.js and its lists: stuffs, turned shapes, flames, print.

export const PI = Math.PI, WARM = 0xffc07a
export const col = (c, k = 1) => new THREE.Color(c).multiplyScalar(k)
export const mixed = (a, b, t) => new THREE.Color(a).lerp(new THREE.Color(b), t)
export const cloth = (c) => made(c, 0.95, 0, 'fabric'), wood = (c = 0x5a4031) => made(c, 0.6, 0, 'wood')
export const smooth = (c, r = 0.4) => made(c, r, 0, 'smooth'), steel = (c = 0x9a9da6, r = 0.3) => made(c, r, 0.85, 'smooth')
export const glass = (c = 0xb9d2d6, o = 0.32) => Object.assign(new THREE.MeshStandardMaterial({ color: c, roughness: 0.06, metalness: 0, transparent: true, opacity: o, side: THREE.DoubleSide, depthWrite: false }), { userData: { of: 'smooth' } })
export const shine = (c, k) => new THREE.MeshStandardMaterial({ color: 0x111111, emissive: c, emissiveIntensity: k })
export const mesh = (g, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); return o }
export const lathe = (pts, n = 40) => metric(new THREE.LatheGeometry(pts.map(([x, y]) => new THREE.Vector2(x, y)), n))
export const both = (m) => { m.side = THREE.DoubleSide; return m }
export const many = (g, m, list) => {      // [x, y, z, size, colour?, turn?]
  const im = new THREE.InstancedMesh(g, m, list.length), q = new THREE.Matrix4(), t = new THREE.Quaternion(), e = new THREE.Euler()
  list.forEach(([x, y, z, s = 1, c, r], i) => { im.setMatrixAt(i, q.compose(new THREE.Vector3(x, y, z), t.setFromEuler(e.set(...(r || [0, 0, 0]))), new THREE.Vector3(s, s, s))); if (c != null) im.setColorAt(i, new THREE.Color(c)) })
  im.computeBoundingSphere(); return im
}
/** A flame and its glow. Returns how to make it flicker. */
export const flame = (k, x, y, z, s = 1) => {
  const a = glow(0xffb060, 0.09 * s), b = glow(0xff8a3a, 0.3 * s); a.position.set(x, y, z); b.position.copy(a.position); a.material.color.multiplyScalar(5); k.root.add(a, b)
  return (on, c) => { a.visible = b.visible = on > 0.01; a.material.opacity = on * (0.85 + 0.12 * Math.sin(c * 11 + x * 40)); a.scale.set(0.07 * s, (0.12 + 0.012 * Math.sin(c * 9 + x * 60)) * s, 1); b.material.opacity = on * 0.22 }
}
/** A round bar through points: a handle, a frame, a cable. */
export const bar = (k, pts, r, m, { closed = false, n = 40 } = {}) => k.add(mesh(metric(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)), closed, 'catmullrom', 0.35), n, r, 10, closed)), m), 0, 0, 0)
/** A ring lying flat (or, with `up`, standing). */
export const ring = (k, R, r, m, x, y, z, { up = false, n = 48, arc = PI * 2 } = {}) => { const g = new THREE.TorusGeometry(R, r, 14, n, arc); if (!up) g.rotateX(PI / 2); return k.add(mesh(metric(g), m), x, y, z) }
/** A turned shape standing at a place. */
export const turned = (k, pts, m, x = 0, y = 0, z = 0) => k.add(mesh(lathe(pts), m), x, y, z)
/** A rounded slab, tilted as wanted: [w, h, d] about its own middle. */
export const slab = (k, [w, h, d], m, x, y, z, { r = 0.02, tilt = 0, yaw = 0, roll = 0, seg = 3 } = {}) => { const b = k.add(mesh(metric(new RoundedBoxGeometry(w, h, d, seg, Math.min(r, w / 2.01, h / 2.01, d / 2.01)), { grain: false }), m), x, y, z); b.rotation.set(tilt, yaw, roll, 'YXZ'); return b }
/** Four legs splayed a little outward. */
export const feet = (k, w, d, h, m, { r = 0.018, lean = 0.12, x = 0, z = 0 } = {}) => { for (const a of [-1, 1]) for (const b of [-1, 1]) { const l = k.tube(r * 0.7, h, m, x + a * w / 2, 0, z + b * d / 2, r); l.rotation.set(-b * lean, 0, a * lean) } }
/** A picture drawn on a canvas, as a material. */
export const drawn = (w, h, f, { rough = 0.6, glow: lit = 0 } = {}) => {
  const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4
  return new THREE.MeshStandardMaterial(lit ? { color: 0x050505, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: lit, roughness: rough } : { map: t, roughness: rough })
}
/** A flat face with a picture on it. `flat`: lying, seen from above. */
export const face = (k, w, h, m, x, y, z, { flat = false, yaw = 0, tilt = 0 } = {}) => { const o = k.add(mesh(new THREE.PlaneGeometry(w, h), m), x, y, z); o.castShadow = false; o.rotation.set(flat ? -PI / 2 : tilt, yaw, 0, 'YXZ'); return o }
/** Folded cloth: `n` layers with round fronts. */
export const folded = (k, w, d, h, n, m, x, y, z, { yaw = 0 } = {}) => { for (let i = 0; i < n; i++) slab(k, [w - (i % 2) * 0.006, h / n * 1.06, d - (i % 3) * 0.006], m, x, y + h * (i + 0.5) / n, z, { r: h / n * 0.5, yaw, seg: 4 }) }
/** A rolled towel or mat, lying along x. The end shows the roll. */
export const rolled = (k, r, w, m, x, y, z, yaw = 0) => {
  const pts = []; for (let i = 0; i <= 70; i++) { const a = i / 70 * PI * 2 * 4, q = r * (0.12 + 0.88 * i / 70); pts.push(new THREE.Vector2(Math.cos(a) * q, Math.sin(a) * q)) }
  const s = new THREE.Shape(), t = r * 0.17; pts.forEach((p, i) => s[i ? 'lineTo' : 'moveTo'](p.x, p.y)); for (let i = pts.length; i--;) { const p = pts[i], l = p.length() || 1; s.lineTo(p.x * (1 - t / l), p.y * (1 - t / l)) }
  const g = new THREE.ExtrudeGeometry(s, { depth: w, bevelEnabled: false, curveSegments: 1 }).translate(0, 0, -w / 2).rotateY(PI / 2); return k.add(mesh(metric(g), m), x, y + r, z, yaw)
}
