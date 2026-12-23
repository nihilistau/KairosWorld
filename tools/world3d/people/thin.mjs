// Thin a mesh to about so many triangles, keeping some of its own vertices: node people/thin.mjs in.bin out.bin
// in: int32 vertices, triangles, wanted, extras; float32 positions, extras; uint32 corners. out: uint32 corners.
import { readFileSync, writeFileSync } from 'node:fs'
import { MeshoptSimplifier as S } from 'meshoptimizer'

const b = readFileSync(process.argv[2]), a = b.buffer.slice(b.byteOffset, b.byteOffset + b.length)
const [n, t, want, k] = new Int32Array(a, 0, 4)
const pos = new Float32Array(a, 16, n * 3), more = new Float32Array(a, 16 + n * 12, n * k), tri = new Uint32Array(a, 16 + n * 12 + n * k * 4, t * 3)
await S.ready
const [out] = S.simplifyWithAttributes(tri, pos, 3, more, k, new Array(k).fill(1), null, want * 3, 1, ['LockBorder'])      // its edges stay the clean curves they are
writeFileSync(process.argv[3], Buffer.from(out.buffer, out.byteOffset, out.byteLength))
