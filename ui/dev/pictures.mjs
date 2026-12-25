// The small pictures of the Browse list: node ui/dev/pictures.mjs [thing ...] [--outfits [--world shannon]]
// Things go to ui/public/things/<thing>.webp, outfits beside their models in the world's scene3d/wardrobe.
// Needs Playwright with a Chromium, which the app itself does not.
import fs from 'node:fs'
import http from 'node:http'
import { createRequire } from 'node:module'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { build } from 'esbuild'

const need = createRequire(import.meta.url), UI = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const load = () => { try { return need('playwright') } catch { return need(path.join(process.env.NODE_PATH || '/usr/lib/node_modules', 'playwright')) } }
const args = process.argv.slice(2), at = args.indexOf('--world'), world = at < 0 ? 'shannon' : args.splice(at, 2)[1], outfits = args.includes('--outfits'), only = args.filter((a) => a[0] !== '-')
const scene = path.join(UI, '../worlds', world, 'scene3d'), out = path.join(UI, 'public/things')
const { outputFiles: [{ contents: code }] } = await build({ entryPoints: [path.join(UI, 'dev/pictures.page.js')], bundle: true, format: 'esm', write: false, logLevel: 'warning' })
const srv = http.createServer((q, s) => {
  if (q.url === '/') { s.setHeader('content-type', 'text/html'); return s.end('<script type=module src=/p.js></script>') }
  if (q.url === '/p.js') { s.setHeader('content-type', 'text/javascript'); return s.end(code) }
  fs.createReadStream(path.join(scene, path.normalize(decodeURIComponent(q.url)))).on('error', () => { s.statusCode = 404; s.end() }).pipe(s)
}).listen(0, '127.0.0.1')
await new Promise((ok) => srv.once('listening', ok))
const b = await load().chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), page = await b.newPage()
page.on('pageerror', (e) => console.error(e.message))
await page.goto(`http://127.0.0.1:${srv.address().port}/`); await page.waitForFunction('window.ready')
let n = 0, size = 0
const save = (to, url) => { const d = Buffer.from(url.split(',')[1], 'base64'); fs.mkdirSync(path.dirname(to), { recursive: true }); fs.writeFileSync(to, d); n++; size += d.length }
if (outfits) {
  for (const who of fs.readdirSync(path.join(scene, 'wardrobe'))) for (const f of fs.readdirSync(path.join(scene, 'wardrobe', who))) if (f.endsWith('.glb') && (!only.length || only.includes(who))) save(path.join(scene, 'wardrobe', who, f.replace('.glb', '.webp')), await page.evaluate(([a, o]) => window.person(a, o), [`/people/${who}.glb`, `/wardrobe/${who}/${f}`]))
} else for (const k of only.length ? only : await page.evaluate(() => window.things)) save(path.join(out, `${k}.webp`), await page.evaluate((k) => window.thing(k), k))
console.log(`${n} pictures, ${Math.round(size / 1024)} KB`)
await b.close(); srv.close()
