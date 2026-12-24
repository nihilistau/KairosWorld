// Photograph a person from several sides at once, in the app's own renderer.
//   node people/look.mjs shannon out.png "stand 0,1.5,1.2,0,1.5,0,25" "sit ..." [size=640x800] [cols=4] [t=1.5] [clip=walk] [shape=smile:1] [place=_studio] [bind=1] [hide=wall]
// Each view: <spot> <camera x,y,z, looking at x,y,z, fov, roll> [seconds] [clip], measured from where the person is (metres).
// clip= plays another of their clips there; bind=1 leaves the clips out (the shape as it was modelled, head straight, eyes on the camera); hide= leaves out parts of the place whose material matches.
import { createServer } from 'node:http'
import { readFile, writeFile } from 'node:fs/promises'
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
const [who, dest, ...rest] = process.argv.slice(2)
const args = Object.fromEntries(rest.filter((s) => /^\w+=/.test(s)).map((s) => [s.slice(0, s.indexOf('=')), s.slice(s.indexOf('=') + 1)]))
const views = rest.filter((s) => !/^\w+=/.test(s)).map((s) => { const [spot, cam, t, clip] = s.split(' '); return { spot, cam: cam.split(',').map(Number), t: t && Number(t), clip } })
const [W, H] = (args.size || '640x800').split('x').map(Number)
const cols = Number(args.cols || Math.min(4, views.length)), rows = Math.ceil(views.length / cols)

const main = `
import { World3D } from ${JSON.stringify(path.join(ui, 'src/world3d/engine.js'))}
window.shoot = async ({ who, place, views, W, H, cols, rows, shape, t, set, bind, hide, clip }) => {
  const canvas = document.createElement('canvas'); document.body.append(canvas)
  const w = new World3D(canvas, { base: '/out/', still: true, pixelRatio: 1 })
  w.resize(W, H)
  w.people.sources[who] = 'people/' + who + '.glb'
  const info = await fetch('/out/' + place + '/place.json').then((r) => r.json())
  await w.showPlace(place, { ...info, glb: place + '/packed.glb' })
  if (hide) w.places[place].group.traverse((o) => { if (o.isMesh && new RegExp(hide).test(o.material.name)) o.visible = false })
  Object.assign(w.post.settings, set || {})
  const aim = w.aim.bind(w)      // the engine widens tall windows; here the fov asked for is the one used
  w.aim = () => { aim(); w.camera.fov = w.hero.fov; w.camera.updateProjectionMatrix() }
  const sheet = document.createElement('canvas'); sheet.width = W * cols; sheet.height = H * rows
  const g = sheet.getContext('2d')
  let k = 0
  for (const v of views) {
    await w.setPeople([{ id: who, name: who, spot: v.spot, location: place }])
    const p = w.people.on[who], at = p.root.position, yaw = p.root.rotation.y
    const own = v.clip || clip
    if (own) { p.mixer.stopAllAction(); p.mixer.clipAction((await w.people.model(who)).animations.find((a) => a.name === own)).play() }
    if (p.mixer) { const a = v.t ?? t; if (a) p.mixer.setTime(a) }
    if (bind) { p.mixer.stopAllAction(); if (p.gaze) p.gaze.head = { ...p.gaze.head, bone: p.root.children.find((o) => o.name === 'still') || p.root.add(Object.assign(p.head.clone(false), { name: 'still' })).children.at(-1) } }      // eyes still look, the head stays
    if (shape) p.body.traverse((o) => { for (const [n, x] of Object.entries(shape)) if (o.morphTargetDictionary && n in o.morphTargetDictionary) o.morphTargetInfluences[o.morphTargetDictionary[n]] = x })
    const s = Math.sin(yaw), c = Math.cos(yaw), put = (x, y, z) => [at.x + x * c + z * s, at.y + y, at.z - x * s + z * c]
    w.hero = { at: put(...v.cam.slice(0, 3)), look: put(...v.cam.slice(3, 6)), fov: v.cam[6] || 40, roll: v.cam[7] || 0, shift: [0, 0], limits: { yaw: 9, up: 9, down: 9 } }
    w.frame(0.016); w.frame(0.0001)
    g.drawImage(canvas, (k % cols) * W, Math.floor(k / cols) * H); k++
  }
  let tris = 0; w.people.on[who]?.body.traverse((o) => { if (o.isMesh) tris += (o.geometry.index?.count || o.geometry.attributes.position.count) / 3 })
  return [sheet.toDataURL('image/png'), tris]
}`
const js = (await build({ stdin: { contents: main, resolveDir: ui, loader: 'js' }, bundle: true, write: false, format: 'esm', nodePaths: [path.join(ui, 'node_modules')], logLevel: 'error' })).outputFiles[0].text
const types = { '.glb': 'model/gltf-binary', '.json': 'application/json', '.png': 'image/png' }
const srv = createServer(async (q, r) => {
  const u = new URL(q.url, 'http://x').pathname
  if (u === '/') return r.setHeader('content-type', 'text/html').end('<body><script type="module" src="/main.js"></script>')
  if (u === '/main.js') return r.setHeader('content-type', 'text/javascript').end(js)
  const f = path.join(OUT, u.replace('/out/', ''))
  if (!f.startsWith(OUT) || !existsSync(f)) return r.writeHead(404).end()
  r.setHeader('content-type', types[path.extname(f)] || 'application/octet-stream').end(await readFile(f))
}).listen(0)
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const p = await b.newPage()
p.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver|404/.test(m.text())) console.log(m.type(), m.text().slice(0, 800)) })
p.on('pageerror', (e) => console.log('pageerror', e.message))
await p.goto(`http://127.0.0.1:${srv.address().port}/`)
await p.waitForFunction(() => window.shoot)
const shape = args.shape && Object.fromEntries(args.shape.split(',').map((s) => { const [n, x] = s.split(':'); return [n, Number(x ?? 1)] }))
const [url, tris] = await p.evaluate((a) => window.shoot(a), { who, place: args.place || '_studio', views, W, H, cols, rows, shape, bind: !!args.bind, hide: args.hide, clip: args.clip, t: Number(args.t || 0), set: args.set && JSON.parse(args.set) })
await writeFile(dest, Buffer.from(url.split(',')[1], 'base64'))
console.log(dest, Math.round(tris), 'triangles')
await b.close(); srv.close()
