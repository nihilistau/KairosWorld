import * as THREE from 'three'

// Small things people hold. Built on demand, in metres, held at their middle.
const mat = (c, r = 0.6, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m })

export const PROPS = {
  mug() {
    const g = new THREE.Group()
    const pts = [[0, -0.045], [0.034, -0.045], [0.04, -0.04], [0.041, 0.045], [0.036, 0.045], [0.035, -0.035], [0, -0.035]].map(([x, y]) => new THREE.Vector2(x, y))
    g.add(new THREE.Mesh(new THREE.LatheGeometry(pts, 28), mat(0x8c857f, 0.5)))
    const tea = new THREE.Mesh(new THREE.CircleGeometry(0.035, 24), mat(0x2a1710, 0.25)); tea.rotation.x = -Math.PI / 2; tea.position.y = 0.03; g.add(tea)
    const h = new THREE.Mesh(new THREE.TorusGeometry(0.025, 0.006, 8, 20, Math.PI), mat(0x8c857f, 0.5)); h.rotation.z = -Math.PI / 2; h.position.x = 0.04; g.add(h)
    return g
  },
  glass() {
    const g = new THREE.Group()
    const m = new THREE.MeshStandardMaterial({ color: 0xcfd6e6, transparent: true, opacity: 0.32, roughness: 0.05 })
    const pts = [[0.03, -0.09], [0.004, -0.085], [0.004, -0.02], [0.03, 0.0], [0.036, 0.04], [0.03, 0.09]].map(([x, y]) => new THREE.Vector2(x, y))
    g.add(new THREE.Mesh(new THREE.LatheGeometry(pts, 28), m))
    const w = new THREE.Mesh(new THREE.SphereGeometry(0.031, 20, 10, 0, 6.3, Math.PI / 2, Math.PI / 2), mat(0x3a0a16, 0.2)); w.position.y = 0.032; g.add(w)
    return g
  },
  phone() {
    const g = new THREE.Group()
    g.add(new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.145, 0.008), mat(0x15161a, 0.35)))
    const s = new THREE.Mesh(new THREE.PlaneGeometry(0.064, 0.136), new THREE.MeshBasicMaterial({ color: 0x8fa6d8 })); s.position.z = 0.0046
    const back = s.clone(); back.rotation.y = Math.PI; back.position.z = -0.0046; back.material = mat(0x22242a, 0.4)
    s.rotation.y = Math.PI; s.position.z = -0.005; g.add(s)
    return g
  },
  book() {
    const g = new THREE.Group()
    for (const s of [-1, 1]) {
      const c = new THREE.Mesh(new THREE.BoxGeometry(0.135, 0.2, 0.006), mat(0x2c3038, 0.8)); c.position.set(s * 0.066, 0, 0.012); c.rotation.y = s * 0.22; g.add(c)
      const p = new THREE.Mesh(new THREE.BoxGeometry(0.126, 0.19, 0.012), mat(0xd9d0bf, 0.95)); p.position.set(s * 0.064, 0, 0.002); p.rotation.y = s * 0.22; g.add(p)
    }
    return g
  },
  spoon() {
    const g = new THREE.Group()
    const s = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.007, 0.28, 10), mat(0x8a6038, 0.8)); s.position.y = -0.08; g.add(s)
    const b = new THREE.Mesh(new THREE.SphereGeometry(0.026, 14, 10), mat(0x8a6038, 0.8)); b.scale.set(1, 1.3, 0.35); b.position.y = -0.23; g.add(b)
    return g
  },
}
