// What a line of sight hits. The hand-made rooms have hundreds of thousands of triangles, so looking
// at each one for every move of the pointer is too slow: boxes around ever smaller groups of them
// narrow it down to a few.

const LEAF = 8

export class Sight {
  /** tris: nine numbers per triangle, as triangles() in place.js gives them. */
  constructor(tris) {
    const n = tris.length / 9
    this.tris = tris; this.order = new Uint32Array(n); this.box = []; this.kids = []
    const mid = new Float32Array(n * 3)
    for (let i = 0; i < n; i++) { this.order[i] = i; for (let a = 0; a < 3; a++) { const k = i * 9 + a; mid[i * 3 + a] = (tris[k] + tris[k + 3] + tris[k + 6]) / 3 } }
    if (n) this.split(0, n, mid)
  }
  split(from, to, mid) {
    const { tris, order } = this, at = this.kids.length / 2, lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity], cl = [...lo], ch = [...hi]
    for (let i = from; i < to; i++) {
      const t = order[i]
      for (let a = 0; a < 3; a++) {
        const c = mid[t * 3 + a]; if (c < cl[a]) cl[a] = c; if (c > ch[a]) ch[a] = c
        for (let k = t * 9 + a, e = k + 9; k < e; k += 3) { const v = tris[k]; if (v < lo[a]) lo[a] = v; if (v > hi[a]) hi[a] = v }
      }
    }
    this.box.push(...lo, ...hi); this.kids.push(from, to)
    const w = [0, 1, 2].map((a) => ch[a] - cl[a]), a = w.indexOf(Math.max(...w))
    if (to - from <= LEAF || !(w[a] > 1e-6)) return at
    let i = from, j = to - 1; const cut = (cl[a] + ch[a]) / 2
    while (i <= j) { if (mid[order[i] * 3 + a] < cut) i++; else { const t = order[i]; order[i] = order[j]; order[j--] = t } }
    if (i === from || i === to) i = (from + to) >> 1
    this.split(from, i, mid)                      // the first half is always the next one along
    this.kids[at * 2] = -1; this.kids[at * 2 + 1] = this.split(i, to, mid)
    return at
  }
  /** How far along the ray (o, d: {x, y, z}, d of length one) the first surface is, or Infinity. */
  distance(o, d, near = 0, far = Infinity) {
    if (!this.kids.length) return Infinity
    const O = [o.x, o.y, o.z], D = [d.x, d.y, d.z], { box, kids, order } = this, todo = [0]
    let best = far, hit = false
    while (todo.length) {
      const n = todo.pop(); let t0 = near, t1 = best
      for (let a = 0; a < 3 && t0 <= t1; a++) {
        const l = box[n * 6 + a], h = box[n * 6 + 3 + a]
        if (Math.abs(D[a]) < 1e-9) { if (O[a] < l || O[a] > h) t1 = -1; continue }
        const p = (l - O[a]) / D[a], q = (h - O[a]) / D[a]
        t0 = Math.max(t0, Math.min(p, q)); t1 = Math.min(t1, Math.max(p, q))
      }
      if (t0 > t1) continue
      if (kids[n * 2] < 0) { todo.push(kids[n * 2 + 1], n + 1); continue }
      for (let i = kids[n * 2]; i < kids[n * 2 + 1]; i++) { const t = this.touch(order[i] * 9, O, D); if (t > near && t < best) { best = t; hit = true } }
    }
    return hit ? best : Infinity
  }
  touch(k, [ox, oy, oz], [dx, dy, dz]) {
    const T = this.tris, ax = T[k], ay = T[k + 1], az = T[k + 2], ex = T[k + 3] - ax, ey = T[k + 4] - ay, ez = T[k + 5] - az, fx = T[k + 6] - ax, fy = T[k + 7] - ay, fz = T[k + 8] - az
    const px = dy * fz - dz * fy, py = dz * fx - dx * fz, pz = dx * fy - dy * fx, det = ex * px + ey * py + ez * pz
    if (Math.abs(det) < 1e-12) return Infinity
    const sx = ox - ax, sy = oy - ay, sz = oz - az, u = (sx * px + sy * py + sz * pz) / det
    if (u < 0 || u > 1) return Infinity
    const qx = sy * ez - sz * ey, qy = sz * ex - sx * ez, qz = sx * ey - sy * ex, v = (dx * qx + dy * qy + dz * qz) / det
    return v < 0 || u + v > 1 ? Infinity : (fx * qx + fy * qy + fz * qz) / det
  }
}
