import { World3D } from '../../../ui/src/world3d/engine.js'

// The page shot.mjs photographs. ?place=<id> [&yaw= &pitch= &zoom=] [&people=id:spot,...] [&shape=open:1,blink:0.5] [&clip=walk] [&open=1] or ?house=1
const q = new URLSearchParams(location.search)
const canvas = document.querySelector('canvas')
const w = new World3D(canvas, { base: '/out/', still: true, pixelRatio: 1 })
window.world = w
w.resize(innerWidth, innerHeight)
const load = (u) => fetch(u).then((r) => (r.ok ? r.json() : null)).catch(() => null)
const run = async () => {
  w.moment = Number(q.get('t') || 0)      // people too: how far into their clip
  const people = (q.get('people') || '').split(',').filter(Boolean).map((s) => { const [id, spot] = s.split(':'); return { id, name: id, spot, location: q.get('place') } })
  people.forEach((p) => { w.people.sources[p.id] = `people/${p.id}.glb` })
  if (q.get('who')) q.get('who').split(',').forEach((s) => { const [id, loc] = s.split('@'); people.push({ id, name: id, location: loc }); w.people.sources[id] = `people/${id}.glb` })
  await w.setPeople(people)
  if (q.get('house')) {
    const plan = await load('/plan.json')
    for (const [id, p] of Object.entries(plan.places)) Object.assign(p, await load(`/out/${id}/place.json`), { id, glb: `${id}/packed.glb`, lite: `${id}/lite.glb` })
    await w.showMini(plan)
    w.mini.pitch = Number(q.get('pitch') || w.mini.pitch); w.mini.yaw = Number(q.get('yaw') || w.mini.yaw); w.mark(q.get('mark')); w.fit()
  } else {
    const id = q.get('place'), info = await load(`/out/${id}/place.json`)
    const glb = q.get('glb') || `${id}/packed.glb`
    await w.showPlace(id, { ...info, glb })
    for (const k of ['yaw', 'pitch', 'zoom']) if (q.get(k)) w.goal[k] = Number(q.get(k))
    if (q.get('set')) Object.assign(w.post.settings, JSON.parse(q.get('set')))
    if (q.get('cam')) { const v = q.get('cam').split(',').map(Number); w.hero = { at: v.slice(0, 3), look: v.slice(3, 6), fov: v[6] || 50, shift: [0, 0], limits: { yaw: 9, up: 9, down: 9 } } }
  }
  if (q.get('clip')) for (const [id, x] of Object.entries(w.people.on)) {      // another of their clips than the spot's own, at t seconds
    const a = (await w.people.model(id)).animations.find((k) => k.name === q.get('clip'))
    if (a) { x.mixer.stopAllAction(); const c = x.mixer.clipAction(a); c.play(); c.time = w.moment % a.duration; x.mixer.update(0) }
  }
  if (q.get('open')) w.scene.traverse((o) => {      // every movable part this far open, 0..1
    const m = o.userData?.kw; if (!m?.motion) return
    if (m.motion === 'hinge') o.rotation[m.axis] += m.amount * q.get('open'); else o.position[m.axis] += m.amount * q.get('open')
  })
  if (q.get('shape')) {      // shape=open:1,round:0.5   faces: blink, smile, open, round, brows
    const want = Object.fromEntries(q.get('shape').split(',').map((s) => { const [n, x] = s.split(':'); return [n, Number(x ?? 1)] }))
    Object.values(w.people.on).forEach((p) => p.body.traverse(face))
    function face(o) { for (const n in want) { const i = o.morphTargetDictionary?.[n]; if (i !== undefined) o.morphTargetInfluences[i] = want[n] } }
  }
  w.time.value = Number(q.get('t') || 3)
  w.frame(0.016); w.frame(0.016)
  document.title = 'ready'
}
run().catch((e) => { console.error(e.stack || e); document.title = 'failed' })
