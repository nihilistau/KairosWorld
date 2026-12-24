// Photograph the app's own 3D view, headless.
//   node view/shot.mjs <place|house> <out.png> [key=value ...]     e.g. yaw=0.3 people=shannon:bed clip=wave t=1.2 size=1280x720
import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { createRequire } from 'node:module'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const ui = path.join(here, '../../../ui')
const need = createRequire(path.join(ui, 'package.json'))
const { build } = createRequire(need.resolve('vite'))('esbuild')
const { chromium } = createRequire('/opt/node22/lib/node_modules/')('playwright')
const OUT = process.env.KW3D_OUT || path.join(process.env.HOME, 'w3d/out')
const [what, dest, ...kv] = process.argv.slice(2)
const args = Object.fromEntries(kv.map((s) => [s.slice(0, s.indexOf('=')), s.slice(s.indexOf('=') + 1)]))
const [W, H] = (args.size || '1280x720').split('x').map(Number); delete args.size

const js = (await build({ entryPoints: [path.join(here, 'main.js')], bundle: true, write: false, format: 'esm', nodePaths: [path.join(ui, 'node_modules')], logLevel: 'error' })).outputFiles[0].text
const types = { '.glb': 'model/gltf-binary', '.json': 'application/json', '.png': 'image/png', '.js': 'text/javascript' }
const srv = createServer(async (q, r) => {
  const u = new URL(q.url, 'http://x').pathname
  if (u === '/') return r.setHeader('content-type', 'text/html').end('<body style="margin:0;background:#000"><canvas style="width:100vw;height:100vh;display:block"></canvas><script type="module" src="/main.js"></script>')
  if (u === '/main.js') return r.setHeader('content-type', 'text/javascript').end(js)
  const f = u === '/plan.json' ? path.join(here, '../plan.json') : path.join(OUT, u.replace('/out/', ''))
  if (!f.startsWith(OUT) && !f.endsWith('plan.json') || !existsSync(f)) return r.writeHead(404).end()
  r.setHeader('content-type', types[path.extname(f)] || 'application/octet-stream').end(await readFile(f))
}).listen(0)
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 })
p.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver/.test(m.text())) console.log(m.type(), m.text().slice(0, 1500)) })
p.on('pageerror', (e) => console.log('pageerror', e.message))
const q = new URLSearchParams(what === 'house' ? { house: '1', ...args } : { place: what, ...args })
await p.goto(`http://127.0.0.1:${srv.address().port}/?${q}`)
await p.waitForFunction(() => ['ready', 'failed'].includes(document.title), null, { timeout: 150000 })
const url = await p.evaluate(() => { window.world.frame(0.0001); return document.querySelector('canvas').toDataURL('image/png') })
const { writeFile } = await import('node:fs/promises')
await writeFile(dest, Buffer.from(url.split(',')[1], 'base64'))
if (args.stats) console.log(JSON.stringify(await p.evaluate(() => ({ ...window.world.renderer.info.render, ...window.world.renderer.info.memory }))))
await b.close(); srv.close()
