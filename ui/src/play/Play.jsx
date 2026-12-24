import React, { Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { api } from '../api.js'
import { Game } from './game.js'
import { makeSource } from './source.js'
import './play.css'

const PlayMap = React.lazy(() => import('./map.jsx'))

// Kairos-World 2.0: the whole app inside the 3D world. You are the camera. What people say
// floats by them, ways out and things to use are marked in the room, and everything else the
// original has (memory, editors, story...) is on the phone you carry.

const PREFS = 'kw-play'
const loadPrefs = () => { try { return JSON.parse(localStorage.getItem(PREFS)) || {} } catch { return {} } }
const START = { all: 0.8, world: 1, voices: 1, picture: 'auto', blur: 0.5, calm: false, exits: true, log: false, helped: false }

export default function Play({ world, user, room, live, busy, error, onSend, onDismissError, onReload, onEvents, apps, onApp, app, playing, auto, onAuto, onStop, onClassic, settings, onError }) {
  const canvas = useRef(null), game = useRef(null), layer = useRef(null)
  const [state, setState] = useState('loading')
  const [place, setPlace] = useState(null)
  const [free, setFree] = useState(false)
  const [locked, setLocked] = useState(false)
  const [seat, setSeat] = useState(null)
  const [phone, setPhone] = useState(false)
  const [prompt, setPrompt] = useState(null)
  const [menu, setMenu] = useState(null)            // a person's menu: {id, name}
  const [trip, setTrip] = useState(null)
  const [mapOpen, setMapOpen] = useState(false)
  const [fade, setFade] = useState(false)
  const [follow, setFollow] = useState([])
  const [bare, setBare] = useState(false)           // interface hidden
  const [said, setSaid] = useState({})              // id -> {text, until}
  const [mine, setMine] = useState(null)
  const [done, setDone] = useState([])              // what you have done, to go with your next words
  const [prefs, setPrefsRaw] = useState(() => ({ ...START, ...loadPrefs() }))
  const setPrefs = (p) => setPrefsRaw((o) => { const n = { ...o, ...p }; localStorage.setItem(PREFS, JSON.stringify(n)); return n })
  const [map, setMap] = useState(null)
  const say = useRef(null)
  const R = useRef({}); R.current = { room, busy, map, prefs, follow, user, world, playing, app, phone, mapOpen, menu, trip }

  const anyPanel = !!(phone || mapOpen || trip || (app && app !== 'chat'))

  // -- the engine's truth, and moving in it --------------------------------------------------------

  const people = useCallback((m) => {
    const r = R.current.room
    const info = Object.fromEntries([...(r?.people || []), ...(r?.away || [])].map((p) => [p.id, p]))
    return m.places.flatMap((p) => p.people.map((x) => ({ id: x.id, name: x.name, you: x.you, place: p.id, doing: x.doing || '', mood: info[x.id]?.mood, outfit: info[x.id]?.outfit })))
  }, [])
  // Answers can come late: one asked for before the last move, or before a newer one, is out of date.
  const asked = useRef({ last: 0, from: 0 })
  const refresh = useCallback(async () => {
    const A = asked.current, n = ++A.last, m = await api.map(world, user)
    if (n < A.from) return m
    A.from = n
    setMap(m); R.current.map = m
    game.current?.source.world(m)
    await game.current?.sync(people(m))
    return m
  }, [world, user, people])

  // Walking about is told to the engine once you have settled in a room (or speak in it).
  const pending = useRef(null)
  const moving = useRef(0)     // moves the engine has not answered yet
  const commit = useCallback(async () => {
    const p = pending.current
    if (!p) return
    clearTimeout(p.timer); pending.current = null
    if (p.to === R.current.map?.here) return
    try {
      const with_ = R.current.follow.filter((id) => R.current.map?.with_you?.includes(id))
      moving.current++
      await api.move(world, user, p.to, with_); asked.current.from = asked.current.last + 1
      await refresh(); onReload()
    } catch (e) { onError(e.message); await refresh().catch(() => {}) } finally { moving.current-- }
  }, [world, user, refresh, onReload, onError])
  const arrived = useCallback((p) => {
    setPlace({ id: p.id, name: p.name }); setMenu(null); setPrompt(null); setDone([])
    clearTimeout(pending.current?.timer)
    const later = () => { if (R.current.busy) pending.current = { to: p.id, timer: setTimeout(later, 800) }; else commit() }
    pending.current = { to: p.id, timer: setTimeout(later, 1500) }
  }, [commit])

  const jump = useCallback(async (to, travel = false) => {
    setMapOpen(false); setTrip(null); setPhone(false); setFade(true)
    await new Promise((r) => setTimeout(r, 420))
    try {
      const from = game.current.here?.id
      if (travel || to !== R.current.map?.here) {
        clearTimeout(pending.current?.timer); pending.current = null
        const with_ = R.current.follow.filter((id) => R.current.map?.with_you?.includes(id))
        await api.move(world, user, to, with_); asked.current.from = asked.current.last + 1
        await refresh()
        onReload()
      }
      await game.current.enter(to, { from })
    } catch (e) { onError(e.message) } finally { setFade(false) }
  }, [world, user, refresh, onReload, onError])

  // -- start -----------------------------------------------------------------------------------------

  useEffect(() => {
    let gone = false, g = null
    ;(async () => {
      try {
        const m = await api.map(world, user)
        const people_ = await Promise.all(m.places.flatMap((p) => p.people).map((p) => api.get(world, 'character', p.id).catch(() => null)))
        const models = await api.scene3d(world).catch(() => ({}))
        if (gone) return
        const source = await makeSource({ world, map: m, models, characters: people_.filter(Boolean).map((c) => c.data || c.character || c) })
        if (gone) return
        g = new Game(canvas.current, source, {
          place: (p) => arrived(p), free: setFree, lock: setLocked, seat: setSeat, follow: setFollow,
          person: (w) => setMenu({ id: w.id, name: w.name }),
          travel: (e) => setTrip({ to: e.to, label: e.label, minutes: e.travel }),
          used: (t, on) => { const s = on ? t.said : t.saidOff; if (s) setDone((d) => [...d.filter((x) => x.id !== t.id), { id: t.id, text: s }].slice(-3)) },
          key: (e) => keys(e), frame: () => overlay(),
        })
        game.current = g; if (import.meta.env.DEV || new URLSearchParams(location.search).has('debug')) window.kwGame = g
        g.sound.vol = { all: R.current.prefs.all, world: R.current.prefs.world, voices: R.current.prefs.voices }
        g.setPicture(R.current.prefs)
        await refresh()
        await g.enter(m.here)
        if (gone) return
        g.start(); setState('ready')
      } catch (e) { console.error(e); if (!gone) setState(`The 3D world didn't start: ${e.message}`) }
    })()
    return () => { gone = true; clearTimeout(pending.current?.timer); if (pending.current) commit(); g?.dispose(); game.current = null }
  }, [world, user])

  useEffect(() => {
    const t = setInterval(() => { if (!R.current.busy && !pending.current) refresh().catch(() => {}) }, 20000)
    return () => clearInterval(t)
  }, [refresh])
  // Moods, clothes and arrivals from the room's own refresh.
  useEffect(() => { if (state === 'ready' && !pending.current) refresh().catch(() => {}) }, [room?.now, room?.location?.id, room?.people?.length])
  // The engine moved you (a story, the map in another window): go there.
  useEffect(() => {
    const here = map?.here, g = game.current
    if (state === 'ready' && here && g?.here && !pending.current && !moving.current && g.here.id !== here && !fade) { setFade(true); setTimeout(() => (pending.current ? Promise.resolve() : g.enter(here, { from: g.here.id })).finally(() => setFade(false)), 400) }
  }, [map?.here])

  useEffect(() => { const s = game.current?.sound; if (s) for (const k of ['all', 'world', 'voices']) s.set(k, prefs[k]) }, [prefs.all, prefs.world, prefs.voices])
  useEffect(() => { game.current?.setPicture(prefs) }, [prefs.picture, prefs.blur, prefs.calm])
  useEffect(() => { const c = game.current?.controls; if (c) { c.enabled = !anyPanel; if (anyPanel) { c.keys.clear(); c.lock(false) } } }, [anyPanel, state])

  useEffect(() => { if (phone) game.current?.controls.tell('menu') }, [phone])

  // -- talk --------------------------------------------------------------------------------------------

  useEffect(() => onEvents((ev) => {
    const g = game.current
    if (ev.event === 'speaker') {
      setSaid((s) => ({ ...s, [ev.id]: { text: '', until: Infinity } }))
      g?.turnToSpeaker(ev.id)
    }
    if (ev.event === 'done') {
      const id = ev.row.speaker
      g?.hear(id, ev.row.text, { mood: ev.mood, final: true })
      const extra = g ? Math.max(0, (g.sound.talking.get(id)?.until || 0) - performance.now() / 1000) * 1000 : 0
      setSaid((s) => ({ ...s, [id]: { text: ev.row.text, until: Date.now() + Math.max(extra + 2500, 4000 + ev.row.text.length * 45) } }))
    }
  }), [onEvents])
  const heard = useRef('')
  useEffect(() => {
    if (!live) { heard.current = ''; return }
    const g = game.current
    if (!live.text.startsWith(heard.current)) { g?.buffers.delete(live.speaker); g?.sound.hush(live.speaker) }
    heard.current = live.text
    if (live.text) g?.hear(live.speaker, live.text)
    setSaid((s) => ({ ...s, [live.speaker]: { text: live.text, until: Infinity } }))
  }, [live?.speaker, live?.text])
  useEffect(() => {
    const t = setInterval(() => {
      setSaid((s) => { const n = Object.fromEntries(Object.entries(s).filter(([, v]) => v.until > Date.now())); return Object.keys(n).length === Object.keys(s).length ? s : n })
      setMine((m) => (m && m.until < Date.now() ? null : m))
    }, 600)
    return () => clearInterval(t)
  }, [])

  const speak = async (text) => {
    if (R.current.busy) return
    const g = game.current
    const acts = done.map((d) => d.text)
    const whole = [acts.length ? `*${acts.join(', ')}*` : '', text.trim()].filter(Boolean).join(' ')
    setDone([])
    g?.spoke(whole)
    if (whole) setMine({ text: whole, until: Date.now() + 3500 + whole.length * 50 })
    await commit()
    onSend(whole)
  }
  const act = (kind) => {
    const { id, name } = menu
    setMenu(null)
    game.current.act(kind, id)
    const words = { hug: `*hugs ${name}*`, kiss: `*kisses ${name}*`, wave: `*waves at ${name}*` }[kind]
    if (words) setTimeout(() => { if (!R.current.busy) { setMine({ text: words, until: Date.now() + 4000 }); commit().then(() => onSend(words)) } }, kind === 'wave' ? 100 : 1500)
    if (kind === 'sit') setDone((d) => [...d, { id: 'sit', text: `sits down with ${name}` }])
    if (kind === 'talk') { game.current.controls.lookTo(game.current.people.get(id).headAt(), 1); say.current?.focus() }
    if (kind === 'memory') { game.current.controls.lock(false); onApp('memory') }
  }

  // -- keys ----------------------------------------------------------------------------------------------

  const keys = (e) => {
    if (e.code === 'Enter' || e.code === 'KeyT') { e.preventDefault(); game.current.controls.lock(false); say.current?.focus() }
    else if (e.code === 'KeyM') setMapOpen(true)
    else if (e.code === 'KeyP' || e.code === 'Tab') { e.preventDefault(); setPhone((v) => !v) }
    else if (e.code === 'KeyL') game.current.controls.lock(!game.current.controls.locked)
    else if (e.code === 'KeyX') setPrefs({ exits: !R.current.prefs.exits })
    else if (e.code === 'KeyH') setBare((v) => !v)
    else if (e.code === 'Escape') setMenu(null)
  }
  useEffect(() => {
    const f = (e) => {
      const r = R.current
      const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target?.tagName)
      // The key that opened a panel closes it too (the walking keys are off while one is open).
      const again = !typing && !e.repeat && ((r.phone && (e.code === 'KeyP' || e.code === 'Tab')) || (r.mapOpen && e.code === 'KeyM'))
      if (e.code !== 'Escape' && !again) return
      // Handled here: the camera's own key listener must not see it once the panel has closed.
      if (again) { e.preventDefault(); e.stopImmediatePropagation() }
      if (r.trip) setTrip(null)
      else if (r.mapOpen) setMapOpen(false)
      else if (r.app && r.app !== 'chat') onApp('chat')
      else if (r.phone) setPhone(false)
    }
    window.addEventListener('keydown', f)
    return () => window.removeEventListener('keydown', f)
  }, [onApp])

  // -- marks in the room, moved every frame without React -----------------------------------------------

  const tick = useRef(0)
  const overlay = () => {
    const g = game.current, el = layer.current
    if (!g?.here || !el) return
    const n = tick.current++
    const { w, h } = g.size
    const put = (node, v, { edge = false, lift = 0, near = 0, far = 99 } = {}) => {
      const s = g.screen(v)
      const on = (s.ok && s.x > 20 && s.x < w - 20 && s.y > 10 && s.y < h - 10) || edge
      if (!on || s.d < near || s.d > far) { node.style.opacity = 0; node.style.pointerEvents = 'none'; return s }
      let { x, y } = s
      if (edge) { if (!s.ok) { x = x < w / 2 ? w : 0; y = h * 0.5 } const half = Math.min(200, w / 2 - 8); x = Math.max(half, Math.min(w - half, x)); y = Math.max(170, Math.min(h - 150, y)) }
      node.style.transform = `translate(${x.toFixed(1)}px, ${(y - lift).toFixed(1)}px)`
      node.style.opacity = node.dataset.hidden === '1' && !edge ? 0.25 : 1
      node.style.pointerEvents = ''
      return s
    }
    // Nearest first: in a long hallway a door's name gives way to the one in front of it.
    const signs = [...el.querySelectorAll('[data-exit]')].map((node) => ({ node, e: g.here.exits.find((x) => x.to === node.dataset.exit) })), taken = []
    for (const s of signs) s.d = s.e ? g.camera.position.distanceTo(s.e.centre) : Infinity
    for (const { node, e } of signs.sort((p, q) => p.d - q.d)) {
      if (!e) { node.style.opacity = 0; continue }
      if (n % 12 === 0) node.dataset.hidden = g.hidden(e.centre) ? '1' : '0'
      if (!node.dataset.w) node.dataset.w = node.offsetWidth
      const s = put(node, e.centre), half = node.dataset.w / 2
      if (node.style.opacity === '0') continue
      if (taken.some((t) => Math.abs(t.x - s.x) < t.half + half + 6 && Math.abs(t.y - s.y) < 38)) { node.style.opacity = 0; node.style.pointerEvents = 'none' } else taken.push({ x: s.x, y: s.y, half })
    }
    for (const node of el.querySelectorAll('[data-who]')) {
      const p = g.people.get(node.dataset.who)
      if (!p || g.where.get(node.dataset.who) !== g.here.id) { node.style.opacity = 0; continue }
      const at = p.headAt(); at.y += 0.17
      const talks = node.dataset.edge === '1'
      const s = put(node, at, { edge: talks })
      if (s && talks) node.style.setProperty('--k', Math.max(0.82, Math.min(1.06, 1.12 - s.d * 0.05)))
    }
    if (n % 6 === 0) {
      const f = g.facing()
      const key = f ? f.thing?.id || f.exit?.to || f.person?.id || (f.seat && `${f.seat.x},${f.seat.z}`) : g.controls.seat ? 'up' : ''
      if (key !== overlay.key) {
        overlay.key = key
        setPrompt(!key ? null : f?.thing ? { do: f.thing.on && f.thing.toggle ? f.thing.off : f.thing.name } : f?.exit ? { do: f.exit.travel >= 5 ? `Leave for ${f.exit.label}` : `${{ slide: 'Slide the door open to', lift: 'Open the garage door to', gate: 'Open the gate to', open: 'Go to', path: 'Go to' }[f.exit.kind] || 'Open the door to'} the ${f.exit.label.toLowerCase()}` } : f?.person ? { do: `${f.person.name}…` } : f?.seat ? { do: /lie|recline/.test(f.seat.kind) ? 'Lie down' : f.seat.kind === 'float' ? 'Get in the water' : 'Sit down' } : { do: 'Get up' })
      }
    }
  }
  const refocus = () => { overlay.key = null }
  useEffect(refocus, [place?.id, seat])

  const here = useMemo(() => map?.places.find((p) => p.id === place?.id)?.people.filter((p) => !p.you) || [], [map, place?.id])
  const exits = game.current?.here?.exits || []
  const names = useMemo(() => Object.fromEntries([...(room?.people || []), ...(room?.away || [])].map((p) => [p.id, p.name])), [room])
  const me = map?.you

  return (
    <div className={`play ${bare ? 'bare' : ''} ${anyPanel ? 'dim' : ''} ${locked ? 'locked' : ''}`}>
      <canvas ref={canvas} />
      <div className="pl-marks" ref={layer}>
        {state === 'ready' && prefs.exits && !free && exits.map((e) => (
          <button key={`${place?.id}:${e.to}`} className="pl-exit" data-exit={e.to} onClick={() => game.current.leaveBy(e)}>
            <span>{e.label}</span>{e.travel >= 5 && <small>{e.travel} min</small>}
          </button>
        ))}
        {Object.entries(said).map(([id, s]) => (
          <div key={id} className="pl-bubble" data-who={id} data-edge="1">
            <div className="pl-bubble-in">
              <b>{names[id] || id}</b>
              <Words text={s.text} typing={s.until === Infinity && !s.text} />
            </div>
          </div>
        ))}
        {here.filter((p) => !said[p.id]).map((p) => <div key={p.id} className="pl-name" data-who={p.id}>{p.name}</div>)}
        {menu && (
          <div className="pl-person" data-who={menu.id} data-edge="1">
            <div className="pl-person-in">
              <button onClick={() => act('talk')}>Talk</button>
              <button onClick={() => act('wave')}>Wave</button>
              <button onClick={() => act('hug')}>Hug</button>
              <button onClick={() => act('kiss')}>Kiss</button>
              <button onClick={() => act('sit')}>Sit together</button>
              <button onClick={() => act('follow')}>{follow.includes(menu.id) ? 'Stay here' : 'Come with me'}</button>
              <button onClick={() => act('memory')}>Memories</button>
              <button className="x" onClick={() => setMenu(null)} title="Close">×</button>
            </div>
          </div>
        )}
      </div>
      {locked && <div className="pl-cross" />}

      <header className="pl-where">
        <h1 key={place?.id}>{place?.name}</h1>
        <p>{room?.time}{free ? ' · free camera' : ''}</p>
      </header>
      <nav className="pl-tools">
        <button className={free ? 'on' : ''} onClick={() => { refocus(); game.current?.setFree(!free) }} title="Switch between your own eyes and a free camera (F)">{free ? 'Back to first person' : 'Free camera'}</button>
        <button onClick={() => setMapOpen(true)} title="Open the map (M)">Map</button>
        <button onClick={() => setPhone(!phone)} title="Your phone: everything else (P)">Phone</button>
      </nav>

      <footer className="pl-talk">
        {mine && <div className="pl-mine">{mine.text}</div>}
        {prompt && !free && !anyPanel && <button className="pl-prompt" onClick={() => game.current.key({ code: 'KeyE' })}><kbd>E</kbd>{prompt.do}</button>}
        {error && <div className="pl-err" onClick={onDismissError}>{error}</div>}
        {playing && (
          <div className="pl-story"><span>▶ {playing.name}: {playing.beat_title}</span>
            <button onClick={() => onAuto(!auto)}>{auto ? 'Pause' : 'Carry on'}</button><button onClick={onStop}>Stop</button></div>
        )}
        {done.length > 0 && <div className="pl-done">{done.map((d) => <button key={d.id} title="Leave this out" onClick={() => setDone(done.filter((x) => x !== d))}>{d.text} ×</button>)}</div>}
        <form onSubmit={(e) => { e.preventDefault(); const v = say.current.value; say.current.value = ''; speak(v); if (!v) say.current.blur() }}>
          <input ref={say} aria-label="Say something" placeholder={busy ? 'Listening…' : here.length ? `Say something to ${here.map((p) => p.name).join(' and ')}` : 'Nobody else is here'}
                 onKeyDown={(e) => { if (e.key === 'Escape') e.target.blur() }} />
          <button disabled={busy} type="submit">Say</button>
        </form>
      </footer>

      {prefs.log && !anyPanel && <Log rows={room?.rows} me={me} names={names} />}

      <aside className={`pl-phone ${phone ? 'up' : ''}`} aria-hidden={!phone}>
        <div className="pl-phone-top"><span>{room?.time?.split(', ').pop()}</span><span className={`tb-light ${settings.model.state === 'ok' ? 'on' : settings.model.state === 'down' ? 'off' : 'wait'}`}>{settings.model.name || 'model'}</span></div>
        <div className="pl-apps">
          <button onClick={() => { setPhone(false); setMapOpen(true) }}><i>🗺</i>Map</button>
          {apps.filter((a) => !['chat', 'map'].includes(a.id)).map((a) => <button key={a.id} onClick={() => { setPhone(false); onApp(a.id) }}><i>{a.glyph}</i>{a.short || a.label}</button>)}
        </div>
        <div className="pl-set">
          <label>Sound<input type="range" min="0" max="1" step="0.05" value={prefs.all} onChange={(e) => setPrefs({ all: +e.target.value })} /></label>
          <label>Voices<input type="range" min="0" max="1.5" step="0.05" value={prefs.voices} onChange={(e) => setPrefs({ voices: +e.target.value })} /></label>
          <label>Room and things<input type="range" min="0" max="1.5" step="0.05" value={prefs.world} onChange={(e) => setPrefs({ world: +e.target.value })} /></label>
          <label>Picture<select value={prefs.picture} onChange={(e) => setPrefs({ picture: e.target.value })}>{[['auto', 'Automatic'], ['low', 'Low'], ['medium', 'Medium'], ['high', 'High'], ['ultra', 'Ultra']].map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select></label>
          <label>Motion blur<input type="range" min="0" max="1" step="0.1" value={prefs.blur} onChange={(e) => setPrefs({ blur: +e.target.value })} /></label>
          <label className="tick" title="Leaves more of the graphics card for the chat model"><input type="checkbox" checked={prefs.calm} onChange={(e) => setPrefs({ calm: e.target.checked })} />Hold to 30 frames a second</label>
          <label className="tick"><input type="checkbox" checked={prefs.exits} onChange={(e) => setPrefs({ exits: e.target.checked })} />Show the ways out</label>
          <label className="tick"><input type="checkbox" checked={prefs.log} onChange={(e) => setPrefs({ log: e.target.checked })} />Keep the conversation on screen</label>
          {settings.controls}
          <button onClick={onClassic}>Switch to the original interface</button>
        </div>
      </aside>

      {mapOpen && <div className="pl-map" onClick={(e) => e.target === e.currentTarget && setMapOpen(false)}><Suspense fallback={<p>Unfolding the map…</p>}><PlayMap map={map} here={place?.id} onGo={(id) => jump(id)} onClose={() => setMapOpen(false)} /></Suspense></div>}
      {trip && (
        <div className="pl-ask"><p>Go to {trip.label}? It takes {trip.minutes} minutes, and the clock moves on.</p>
          <button className="primary" onClick={() => jump(trip.to, true)}>Go</button><button onClick={() => setTrip(null)}>Stay</button></div>
      )}
      <div className={`pl-fade ${fade || state === 'loading' ? 'on' : ''}`}>{state === 'loading' && <span>Opening the house…</span>}</div>
      {state !== 'ready' && state !== 'loading' && <div className="pl-ask"><p>{state}</p><button className="primary" onClick={onClassic}>Use the original interface</button></div>}
    </div>
  )
}

function Words({ text, typing }) {
  const box = useRef(null)
  useEffect(() => { if (box.current) box.current.scrollTop = box.current.scrollHeight }, [text])
  if (typing) return <div className="pl-words"><span className="pl-dots">…</span></div>
  return <div className="pl-words" ref={box}>{text.split(/(\*[^*]+\*?)/g).map((p, i) => (p.startsWith('*') ? <em key={i}>{p.replace(/\*/g, '')}</em> : p))}</div>
}

function Log({ rows = [], me, names }) {
  const end = useRef(null)
  useEffect(() => { end.current?.scrollIntoView({ block: 'end' }) }, [rows.length])
  return (
    <div className="pl-log">{rows.slice(-40).map((r, i) => (
      <p key={i} className={r.speaker === '_world' ? 'world' : r.speaker === me ? 'you' : ''}>{r.speaker !== '_world' && <b>{r.speaker === me ? 'You' : names[r.speaker] || r.speaker}</b>} {r.text}</p>))}<div ref={end} /></div>
  )
}
