// Every call the room makes to the gateway. One place, so the room never invents a route.

import { did } from './did.js'

const post = (url, body = {}) => json(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

async function json(url, opts) {
  const r = await fetch(url, opts)
  if (!r.ok) {
    let msg = `${r.status}`
    try { const j = await r.json(); msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail) } catch {}
    throw new Error(msg)
  }
  return r.json()
}

export function download(blob, name) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 5000)
}

export const slug = (s) => (s || '').toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 64)

export const api = {
  health: () => json('/health'),
  profiles: () => json('/v1/profiles'),
  pingModel: (name) => json(`/v1/models/${encodeURIComponent(name)}/ping`),
  room: (world, user) => json(`/v1/worlds/${world}/room?user=${encodeURIComponent(user)}`),
  portraitUrl: (world, id, mood, outfit, bust) =>
    `/v1/worlds/${world}/character/${id}/portrait?mood=${mood || ''}&outfit=${outfit || ''}&v=${bust || 0}`,

  memories: (world, id, retired) => json(`/v1/worlds/${world}/character/${id}/memories?retired=${retired ? 'true' : 'false'}`),
  memoryHistory: (world, id, mid) => json(`/v1/worlds/${world}/character/${id}/memories/${mid}`),
  addMemory: (world, id, body) => json(`/v1/worlds/${world}/character/${id}/memories`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  reviseMemory: (world, id, mid, body) => json(`/v1/worlds/${world}/character/${id}/memories/${mid}`,
    { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  forgetMemory: (world, id, mid, reason) => json(`/v1/worlds/${world}/character/${id}/memories/${mid}?reason=${encodeURIComponent(reason || '')}`,
    { method: 'DELETE' }),
  map: (world, user) => json(`/v1/worlds/${world}/map?user=${encodeURIComponent(user)}`),
  move: (world, user, to, bring) => json(`/v1/worlds/${world}/move`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user, to, bring }) }),
  call: (world, user, who) => json(`/v1/worlds/${world}/call`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user, who }) }),
  clock: (world, action) => json(`/v1/worlds/${world}/clock`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(action) }),

  // Editors, packs, worlds and profiles (M5).
  worlds: () => json('/v1/worlds'),
  world: (world) => json(`/v1/worlds/${world}`),
  list: (world, kind) => json(`/v1/worlds/${world}/${kind}`),
  get: (world, kind, id) => json(`/v1/worlds/${world}/${kind}/${id}`),
  put: (world, kind, id, data) => json(`/v1/worlds/${world}/${kind}/${id}`,
    { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) })
    .then((r) => { did(`saved:${kind}`); return r }),
  rename: (world, id, name) => post(`/v1/worlds/${world}/character/${id}/rename`, { name }),
  del: (world, kind, id) => json(`/v1/worlds/${world}/${kind}/${id}`, { method: 'DELETE' }),
  putPersona: (world, id, text) => json(`/v1/worlds/${world}/character/${id}/persona`,
    { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text }) }),
  undo: (world) => json(`/v1/worlds/${world}/undo`, { method: 'POST' }),
  history: (world) => json(`/v1/worlds/${world}/history?limit=30`),
  graph: (world, who) => json(`/v1/worlds/${world}/graph${who ? `?who=${who}` : ''}`),
  newWorld: (id, name) => json('/v1/worlds-new',
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id, name }) }),
  importWorld: (file) => json('/v1/worlds-import', { method: 'POST', body: file }),
  importPack: (world, file) => json(`/v1/worlds/${world}/import`, { method: 'POST', body: file }),
  exportWorldUrl: (world) => `/v1/worlds/${world}/export-world`,
  async exportPack(world, refs, memories) {
    const r = await fetch(`/v1/worlds/${world}/export`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ refs, memories }) })
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.status)
    const name = (r.headers.get('content-disposition') || '').match(/filename="([^"]+)"/)?.[1] || 'pack.kwpack'
    download(await r.blob(), name)
  },
  putProfile: (name, body) => json(`/v1/profiles/users/${name}`,
    { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),

  memoryStatus: (world) => json(`/v1/worlds/${world}/memory/status`),

  // Streams a turn. onEvent gets each {event, ...} the gateway sends.
  // The room asks when it has been quiet; usually the answer is one "silent" event.
  nudge(world, user, onEvent) { return this.chat(world, user, null, onEvent, undefined, 'nudge') },

  storyScenes: (world) => json(`/v1/worlds/${world}/story/scenes`),
  storyScene: (world, id) => json(`/v1/worlds/${world}/story/scenes/${id}`),
  arcs: (world) => json(`/v1/worlds/${world}/story/arcs`),
  newArc: (world, body) => json(`/v1/worlds/${world}/story/arcs`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  markBeat: (world, arc, index, done) => json(`/v1/worlds/${world}/story/arcs/${arc}/beat`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ index, done }) }),
  journal: (world, who) => json(`/v1/worlds/${world}/story/journal/${who}`),
  arcPlay: (world, user, arc) => json(`/v1/worlds/${world}/story/arcs/${arc}/play`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user }) }),
  playStep(world, user, onEvent) { return this.chat(world, user, null, onEvent, undefined, 'story/play/step') },
  playStop: (world) => json(`/v1/worlds/${world}/story/play/stop`, { method: 'POST' }),
  playBeatDone: (world, user) => json(`/v1/worlds/${world}/story/play/beat-done`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user }) }),
  shutdownInfo: () => json('/v1/shutdown'),
  shutdown: (engine) => json('/v1/shutdown',
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ engine }) }),
  playAs: (world, user, character) => json(`/v1/worlds/${world}/play-as`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user, character }) }),

  life: (world) => json(`/v1/worlds/${world}/life`),
  lifeTick: (world, user) => json(`/v1/worlds/${world}/life`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user, quiet: true }) }),

  memoriesBulk: (world, id, body) => json(`/v1/worlds/${world}/character/${id}/memories-bulk`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  consolidate: (world, user) => json(`/v1/worlds/${world}/memory/consolidate`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user }) }),

  // The 3D models of the world's places and people, with the urls to load them from.
  scene3d: (world) => json(`/v1/worlds/${world}/scene3d`),

  // How people move: {builtin, saved}. One is saved, read and deleted as the kind `move`.
  moves: (world) => json(`/v1/worlds/${world}/moves`),

  // Pictures and videos.
  mediaList: (world, link, beat) => {
    const q = new URLSearchParams()
    if (link) q.set('link', link)
    if (beat) q.set('beat', beat)
    return json(`/v1/worlds/${world}/media-list${q.size ? `?${q}` : ''}`)
  },
  setCharState: (world, id, body) => json(`/v1/worlds/${world}/character/${id}/state`,
    { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  // Change the world by asking. `maybe`: only if the words are plainly about the hour or the weather.
  wishList: (world) => json(`/v1/worlds/${world}/wish/list`),
  wish: (world, user, text, around, maybe = false) => post(`/v1/worlds/${world}/wish`, { user, text, around, maybe }),
  mediaUrl: (world, id) => `/v1/worlds/${world}/media-file/${id}`,
  mediaUpload: (world, file, opts = {}) => {
    const q = new URLSearchParams({ filename: file.name })
    for (const [k, v] of Object.entries(opts)) if (v) q.set(k, Array.isArray(v) ? v.join(',') : v)
    return json(`/v1/worlds/${world}/media-upload?${q}`, { method: 'POST', body: file })
  },

  // First-time setup, the engine, and the lessons.
  setupNeeded: () => json('/v1/setup/needed'),
  setup: (refresh) => json(`/v1/setup${refresh ? '?refresh=true' : ''}`),
  setupStatus: () => json('/v1/setup/status'),
  setupPlan: (body) => post('/v1/setup/plan', body),
  setupStart: (agreed) => post('/v1/setup/start', { agreed }),
  setupPause: () => post('/v1/setup/pause'),
  setupServer: (body) => post('/v1/setup/server', body),
  setupCreate: (body) => post('/v1/setup/create', body),
  setupModel: (user, model) => post('/v1/setup/model', { user, model }),
  engine: (user) => json(`/v1/engine?user=${encodeURIComponent(user)}`),
  engineDo: (what, user) => post('/v1/engine', { do: what, user }),
  tutorials: (user) => json(`/v1/tutorials/${encodeURIComponent(user)}`),
  tutorialDo: (user, body) => post(`/v1/tutorials/${encodeURIComponent(user)}`, body),

  async chat(world, user, text, onEvent, signal, route = 'chat') {
    const r = await fetch(`/v1/worlds/${world}/${route}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(text === null ? { user } : { user, text }), signal,
    })
    if (!r.ok || !r.body) {
      let msg = `${r.status}`
      try { const j = await r.json(); msg = j.detail || msg } catch {}
      onEvent({ event: 'error', message: msg })
      return
    }
    const reader = r.body.getReader()
    const dec = new TextDecoder()
    let buf = ''
    for (;;) {
      const { value, done } = await reader.read()
      if (done) break
      buf += dec.decode(value, { stream: true })
      let i
      while ((i = buf.indexOf('\n\n')) >= 0) {
        const chunk = buf.slice(0, i)
        buf = buf.slice(i + 2)
        for (const line of chunk.split('\n')) {
          if (line.startsWith('data:')) {
            try { onEvent(JSON.parse(line.slice(5))) } catch {}
          }
        }
      }
    }
  },
}
