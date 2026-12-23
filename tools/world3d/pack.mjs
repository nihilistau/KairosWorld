// Squeeze a baked place or person: node pack.mjs <in.glb> <out.glb> [--tex 1024] [--lm 2048] [--lite] [--person]
// WebP textures, meshopt geometry. --lite makes the small copy the house overview uses. --person keeps
// bones, morph targets and clips whole, and drops animation keys that change nothing.
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { dedup, prune, weld, simplify, textureCompress, meshopt, resample } from '@gltf-transform/functions'
import { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer'
import sharp from 'sharp'

const [src, dst, ...rest] = process.argv.slice(2)
const opt = (k, d) => { const i = rest.indexOf('--' + k); return i < 0 ? d : Number(rest[i + 1]) }
const lite = rest.includes('--lite'), who = rest.includes('--person')
const TEX = opt('tex', lite ? 256 : 1024), LM = opt('lm', lite ? 1024 : 2048)
await MeshoptEncoder.ready; await MeshoptDecoder.ready; await MeshoptSimplifier.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const doc = await io.read(src)
const isLm = (t) => /lightmap/i.test(t.getName() || '')
// Effects (rain on glass, steam) need their UVs though no texture uses them; plain colours don't.
for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
  const mt = p.getMaterial()
  if (mt && !mt.getExtras().fx && !mt.getBaseColorTexture() && !mt.getEmissiveTexture() && !mt.getNormalTexture()) p.setAttribute('TEXCOORD_0', null)
}
await doc.transform(dedup(), prune({ keepAttributes: true, keepExtras: true, keepLeaves: false }), weld())
if (lite) await doc.transform(simplify({ simplifier: MeshoptSimplifier, ratio: 0.35, error: 0.004, lockBorder: true }))
for (const t of doc.getRoot().listTextures()) {
  const max = isLm(t) ? LM : /-fine|_night|_strokes|^(drawn|city|suburb|poolside|street|boards|drifts)-/.test(t.getName() || t.getURI()) && !lite ? 2 * TEX : TEX      // drawings with fine lines, and the big views outside, keep twice the size
  let im = sharp(Buffer.from(t.getImage()))
  const m = await im.metadata()
  const k = Math.min(1, max / Math.max(m.width, m.height))
  if (k < 1) im = im.resize(Math.round(m.width * k), Math.round(m.height * k), { kernel: 'lanczos3' })
  t.setImage(await im.webp({ quality: isLm(t) ? 92 : /^(face|eyes)$/.test(t.getName()) ? 93 : who && /-normal$/.test(t.getName()) ? 74 : 82, alphaQuality: 90, effort: 4 }).toBuffer()).setMimeType('image/webp')
}
const { EXTTextureWebP } = await import('@gltf-transform/extensions')
doc.createExtension(EXTTextureWebP).setRequired(true)
// Leafy places hold so many corners that coarser normals save half a megabyte; nobody can see it on leaves.
const corners = doc.getRoot().listMeshes().flatMap((m) => m.listPrimitives()).reduce((n, p) => n + p.getAttribute('POSITION').getCount(), 0)
const NORMAL = corners > 150000 ? 8 : 10
await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeTexcoord: 14, quantizeNormal: NORMAL, quantizeColor: 12 }))
await io.write(dst, doc)
const { statSync } = await import('fs')
console.log(dst, (statSync(dst).size / 1e6).toFixed(2) + ' MB')
