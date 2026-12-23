// Where feet can go. Read straight from a place's own geometry, so any model walks without a
// hand-made collision mesh: triangles are laid onto a grid seen from above, and a cell is open
// when there is a floor and nothing between shin and head height.
//
// Plain numbers in, plain numbers out (no three.js), so it is tested in node.

export const CELL = 0.08
const SHIN = 0.22, HEAD = 1.7
export const BODY = 0.2        // half a person's width, for walking round things

/** triangles: a Float32Array of xyz corners in metres (y up). bounds: {minX, maxX, minZ, maxZ}. */
export function buildGrid(triangles, bounds, { floor = 0, blocks = [], clears = [] } = {}) {
  const w = Math.max(1, Math.ceil((bounds.maxX - bounds.minX) / CELL))
  const h = Math.max(1, Math.ceil((bounds.maxZ - bounds.minZ) / CELL))
  const solid = new Uint8Array(w * h), ground = new Uint8Array(w * h)
  const poly = [], tmp = []
  for (let i = 0; i < triangles.length; i += 9) {
    const T = triangles
    const y0 = T[i + 1], y1 = T[i + 4], y2 = T[i + 7]
    const lo = Math.min(y0, y1, y2) - floor, hi = Math.max(y0, y1, y2) - floor
    if (hi > -0.12 && lo < SHIN) {
      // Floor: nearly level and near the ground.
      const ux = T[i + 3] - T[i], uy = y1 - y0, uz = T[i + 5] - T[i + 2]
      const vx = T[i + 6] - T[i], vy = y2 - y0, vz = T[i + 8] - T[i + 2]
      const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx
      const l = Math.hypot(nx, ny, nz)
      if (l > 0 && Math.abs(ny) / l > 0.8 && hi < SHIN) {
        poly.length = 0
        for (let k = 0; k < 9; k += 3) poly.push(T[i + k], T[i + k + 2])
        fill(poly, bounds, w, h, ground, false)
      }
    }
    if (hi < SHIN || lo > HEAD) continue
    // Solid: the part of the triangle inside the body's height, seen from above.
    clip(T, i, floor + SHIN, floor + HEAD, tmp, poly)
    if (poly.length) fill(poly, bounds, w, h, solid, true)
  }
  const g = { w, h, x: bounds.minX, z: bounds.minZ, solid, ground, open: null }
  for (const b of blocks) paint(g, solid, b, 1)
  for (const c of clears) { paint(g, solid, c, 0); paint(g, ground, c, 1) }
  close(ground, w, h)
  g.open = inflate(solid, ground, w, h, Math.round(BODY / CELL))
  return g
}

function paint(g, arr, r, v) {
  const x0 = Math.floor((r.minX - g.x) / CELL), x1 = Math.ceil((r.maxX - g.x) / CELL)
  const z0 = Math.floor((r.minZ - g.z) / CELL), z1 = Math.ceil((r.maxZ - g.z) / CELL)
  for (let z = Math.max(0, z0); z < Math.min(g.h, z1); z++) for (let x = Math.max(0, x0); x < Math.min(g.w, x1); x++) arr[z * g.w + x] = v
}

function clip(T, i, lo, hi, tmp, out) {
  let a = [[T[i], T[i + 1], T[i + 2]], [T[i + 3], T[i + 4], T[i + 5]], [T[i + 6], T[i + 7], T[i + 8]]]
  for (const [lim, up] of [[lo, true], [hi, false]]) {
    const b = []
    for (let k = 0; k < a.length; k++) {
      const p = a[k], q = a[(k + 1) % a.length]
      const pin = up ? p[1] >= lim : p[1] <= lim, qin = up ? q[1] >= lim : q[1] <= lim
      if (pin) b.push(p)
      if (pin !== qin) { const t = (lim - p[1]) / (q[1] - p[1]); b.push([p[0] + t * (q[0] - p[0]), lim, p[2] + t * (q[2] - p[2])]) }
    }
    a = b
    if (!a.length) break
  }
  out.length = 0
  for (const p of a) out.push(p[0], p[2])
}

// Mark the cells a flat polygon [x,z, x,z...] covers. `edges` also marks every cell its outline
// passes through, so a wall seen edge-on (no area from above) still blocks.
function fill(poly, b, w, h, arr, edges) {
  const n = poly.length / 2
  let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity
  for (let k = 0; k < n; k++) {
    const x = poly[2 * k], z = poly[2 * k + 1]
    if (x < minX) minX = x; if (x > maxX) maxX = x; if (z < minZ) minZ = z; if (z > maxZ) maxZ = z
  }
  const z0 = Math.max(0, Math.floor((minZ - b.minZ) / CELL)), z1 = Math.min(h - 1, Math.floor((maxZ - b.minZ) / CELL))
  const x0 = Math.max(0, Math.floor((minX - b.minX) / CELL)), x1 = Math.min(w - 1, Math.floor((maxX - b.minX) / CELL))
  if (x1 < x0 || z1 < z0) return
  for (let z = z0; z <= z1; z++) {
    const cz = b.minZ + (z + 0.5) * CELL
    let a = Infinity, c = -Infinity
    for (let k = 0; k < n; k++) {
      const ax = poly[2 * k], az = poly[2 * k + 1], m = (k + 1) % n, bx = poly[2 * m], bz = poly[2 * m + 1]
      if ((az <= cz) !== (bz <= cz)) { const x = ax + ((cz - az) / (bz - az)) * (bx - ax); if (x < a) a = x; if (x > c) c = x }
    }
    if (c < a) continue
    const i0 = Math.max(x0, Math.ceil((a - b.minX) / CELL - 0.5)), i1 = Math.min(x1, Math.floor((c - b.minX) / CELL - 0.5))
    for (let x = i0; x <= i1; x++) arr[z * w + x] = 1
  }
  if (!edges) return
  for (let k = 0; k < n; k++) {
    const m = (k + 1) % n, ax = poly[2 * k], az = poly[2 * k + 1], bx = poly[2 * m], bz = poly[2 * m + 1]
    const steps = Math.min(4000, Math.ceil(Math.hypot(bx - ax, bz - az) / (CELL * 0.5)) + 1)
    for (let s = 0; s <= steps; s++) {
      const x = Math.floor((ax + (bx - ax) * s / steps - b.minX) / CELL), z = Math.floor((az + (bz - az) * s / steps - b.minZ) / CELL)
      if (x >= 0 && x < w && z >= 0 && z < h) arr[z * w + x] = 1
    }
  }
}

// Close pinholes in the floor (gaps between boards and tiles).
function close(ground, w, h) {
  const src = ground.slice()
  for (let z = 1; z < h - 1; z++) for (let x = 1; x < w - 1; x++) {
    const i = z * w + x
    if (!src[i] && ((src[i - 1] && src[i + 1]) || (src[i - w] && src[i + w]))) ground[i] = 1
  }
}

function inflate(solid, ground, w, h, r) {
  const open = new Uint8Array(w * h), off = []
  for (let z = -r; z <= r; z++) for (let x = -r; x <= r; x++) if (x * x + z * z <= r * r + 0.5) off.push([x, z])
  open.set(ground)
  for (let z = 0; z < h; z++) for (let x = 0; x < w; x++) {
    if (!solid[z * w + x]) continue
    for (const [dx, dz] of off) {
      const X = x + dx, Z = z + dz
      if (X >= 0 && X < w && Z >= 0 && Z < h) open[Z * w + X] = 0
    }
  }
  return open
}

export function cellAt(g, x, z) { return [Math.floor((x - g.x) / CELL), Math.floor((z - g.z) / CELL)] }
export function isOpen(g, x, z) {
  const [cx, cz] = cellAt(g, x, z)
  return cx >= 0 && cx < g.w && cz >= 0 && cz < g.h && g.open[cz * g.w + cx] === 1
}
/** How high the ground is there: 0, but for the steps a place lists as {minX, maxX, minZ, maxZ, y}. */
export function heightAt(g, x, z) {
  for (const s of g?.steps || []) if (x >= s.minX && x <= s.maxX && z >= s.minZ && z <= s.maxZ) return s.y
  return 0
}
function centre(g, i) { return [g.x + ((i % g.w) + 0.5) * CELL, g.z + (Math.floor(i / g.w) + 0.5) * CELL] }

/** Only keep the floor that can be walked to from one of the seeds [[x, z]...]. */
export function keepReachable(g, seeds) {
  const seen = new Uint8Array(g.w * g.h), stack = []
  for (const [x, z] of seeds) { const n = nearest(g, x, z); if (n) { const [cx, cz] = cellAt(g, ...n); const i = cz * g.w + cx; if (!seen[i]) { seen[i] = 1; stack.push(i) } } }
  while (stack.length) {
    const i = stack.pop(), x = i % g.w
    for (const j of [x > 0 ? i - 1 : -1, x < g.w - 1 ? i + 1 : -1, i - g.w, i + g.w]) if (j >= 0 && j < seen.length && !seen[j] && g.open[j]) { seen[j] = 1; stack.push(j) }
  }
  g.open = seen
  return g
}

/** The closest open point to (x, z), or null when nothing is within `reach` metres. */
export function nearest(g, x, z, reach = 4) {
  if (isOpen(g, x, z)) return [x, z]
  const [cx, cz] = cellAt(g, x, z), R = Math.ceil(reach / CELL)
  let best = null, bd = Infinity
  for (let r = 1; r <= R && r * CELL <= Math.sqrt(bd) + CELL; r++) {
    for (let d = -r; d <= r; d++) for (const [X, Z] of [[cx + d, cz - r], [cx + d, cz + r], [cx - r, cz + d], [cx + r, cz + d]]) {
      if (X < 0 || X >= g.w || Z < 0 || Z >= g.h || !g.open[Z * g.w + X]) continue
      const p = centre(g, Z * g.w + X), q = (p[0] - x) ** 2 + (p[1] - z) ** 2
      if (q < bd) { bd = q; best = p }
    }
  }
  return best
}

/** Move from (x, z) by (dx, dz), sliding along whatever is in the way. */
export function slide(g, x, z, dx, dz) {
  const n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / (CELL * 0.5)))
  const sx = dx / n, sz = dz / n
  for (let i = 0; i < n; i++) {
    if (isOpen(g, x + sx, z + sz)) { x += sx; z += sz }
    else if (isOpen(g, x + sx, z)) x += sx
    else if (isOpen(g, x, z + sz)) z += sz
    else break
  }
  return [x, z]
}

function clearLine(g, a, b) {
  const d = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(d / (CELL * 0.5))
  for (let i = 1; i < n; i++) if (!isOpen(g, a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)) return false
  return true
}

/** A walkable way from a to b as [[x, z]...] with the corners pulled tight, or null. */
export function findPath(g, ax, az, bx, bz) {
  const from = nearest(g, ax, az), to = nearest(g, bx, bz)
  if (!from || !to) return null
  if (clearLine(g, from, to)) return [from, to]
  const [sx, sz] = cellAt(g, ...from), [ex, ez] = cellAt(g, ...to)
  const W = g.w, start = sz * W + sx, goal = ez * W + ex, N = W * g.h
  const cost = new Float32Array(N).fill(Infinity), prev = new Int32Array(N).fill(-1), done = new Uint8Array(N)
  const heap = [[0, start]]
  const push = (e) => { let i = heap.push(e) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p } }
  const pop = () => {
    const top = heap[0], last = heap.pop()
    if (heap.length) { heap[0] = last; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++; if (heap[i][0] <= heap[c][0]) break; [heap[i], heap[c]] = [heap[c], heap[i]]; i = c } }
    return top
  }
  const guess = (i) => { const dx = Math.abs((i % W) - ex), dz = Math.abs(Math.floor(i / W) - ez); return Math.max(dx, dz) + 0.414 * Math.min(dx, dz) }
  cost[start] = 0
  while (heap.length) {
    const [, i] = pop()
    if (done[i]) continue
    if (i === goal) break
    done[i] = 1
    const x = i % W, z = Math.floor(i / W)
    for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) {
      if (!dx && !dz) continue
      const X = x + dx, Z = z + dz
      if (X < 0 || X >= W || Z < 0 || Z >= g.h) continue
      const j = Z * W + X
      if (!g.open[j] || done[j] || (dx && dz && (!g.open[z * W + X] || !g.open[Z * W + x]))) continue
      const c = cost[i] + (dx && dz ? 1.414 : 1)
      if (c < cost[j]) { cost[j] = c; prev[j] = i; push([c + guess(j), j]) }
    }
  }
  if (cost[goal] === Infinity) return null
  const cells = []
  for (let i = goal; i !== -1; i = prev[i]) cells.push(centre(g, i))
  cells.reverse(); cells[0] = from; cells[cells.length - 1] = to
  const out = [cells[0]]
  let k = 0
  while (k < cells.length - 1) {
    let j = Math.min(cells.length - 1, k + 160)
    while (j > k + 1 && !clearLine(g, cells[k], cells[j])) j--
    out.push(cells[j]); k = j
  }
  return out
}
