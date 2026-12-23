import React, { Suspense, lazy, useCallback, useEffect, useMemo, useState } from 'react'
import { api } from './api.js'
import { canDraw3d } from './scene3d.js'
import World3DView from './World3DView.jsx'
import { onBlocks } from './blockmap/spots.js'

// The 3D street blocks load only when the neighbourhood is opened.
const BlockMap = lazy(() => import('./blockmap/BlockMap.jsx'))

// The Map app: a small window for getting about. Two levels: the neighbourhood (buildings and areas,
// with travel times on the roads) and one site (its rooms). A site whose places have 3D models is a
// miniature on a plinth, with a little figure for everyone where they are; other sites, and "Plan",
// show the rooms as pins linked like a floor plan. Pick a place to see who is there; go with the
// button or a double-click, bringing whoever is with you. Being in a place is the location view's
// job (the world panel), not the map's. The world clock lives in the header.

const SKIPS = [
  { label: '+15 min', do: 'skip', minutes: 15 },
  { label: '+1 hour', do: 'skip', minutes: 60 },
  { label: 'Morning', do: 'skip_to', time: '08:00' },
  { label: 'Midday', do: 'skip_to', time: '12:00' },
  { label: 'Evening', do: 'skip_to', time: '18:00' },
  { label: 'Night', do: 'skip_to', time: '22:00' },
]

// Places without a map spot get a tidy circle, so a new world is still readable.
function spots(list) {
  const placed = {}
  const loose = list.filter((p) => !p.map)
  list.forEach((p) => { if (p.map) placed[p.id] = p.map })
  loose.forEach((p, i) => {
    const a = (i / Math.max(1, loose.length)) * Math.PI * 2
    placed[p.id] = { x: 50 + 36 * Math.cos(a), y: 50 + 36 * Math.sin(a) }
  })
  return placed
}

function initials(name) { return name.split(/\s+/).map((w) => w[0]).join('').slice(0, 2).toUpperCase() }

function trip(minutes, skipFrom) {
  if (minutes === 0) return 'You are here'
  if (minutes == null) return 'No way to get there'
  if (minutes < skipFrom) return `${minutes} min walk`
  return `${minutes} min trip (the clock moves on)`
}

export default function MapApp({ world, user, scene, onClose, onMoved }) {
  const [m, setM] = useState(null)
  const [view, setView] = useState(null)     // false = the neighbourhood, else a site id (null: not chosen yet)
  const [pick, setPick] = useState(null)
  const [flat, setFlat] = useState(() => localStorage.getItem('kw-map-flat') === '1' || !canDraw3d())
  const [bring, setBring] = useState({})
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(() => api.map(world, user).then((d) => {
    setM(d)
    setBring((b) => Object.fromEntries(d.with_you.map((id) => [id, b[id] ?? true])))
    return d
  }).catch((e) => setErr(e.message)), [world, user])

  // ?map=world opens on the neighbourhood, ?map=<site id> on that site; otherwise where you are.
  useEffect(() => {
    const t = setInterval(load, 60000)      // people move about while you look
    return () => clearInterval(t)
  }, [load])
  useEffect(() => {
    const want = new URLSearchParams(location.search).get('map')
    load().then((d) => d && setView((v) => v ?? (want === 'world' ? false : want || d.site)))
  }, [load])

  const byId = useMemo(() => Object.fromEntries((m?.places || []).map((p) => [p.id, p])), [m])
  const everyone = useMemo(() => (m?.places || []).flatMap((p) => p.people.map((x) => ({ ...x, location: p.id }))), [m])
  const placeNames = useMemo(() => Object.fromEntries((m?.places || []).map((p) => [p.id, p.id === view ? `${p.name} (way out)` : p.name])), [m, view])
  const names = useMemo(() => Object.fromEntries((m?.places || []).flatMap((p) => p.people).map((x) => [x.id, x.name])), [m])

  if (!m) {
    return (
      <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
        <section className="win app-win map-win"><div className="win-title">Map</div>
          <div className="hint">{err || 'Unfolding the map…'}</div></section>
      </div>
    )
  }

  const region = m.places.find((p) => !p.parent)
  const shown = view
    ? m.places.filter((p) => p.parent === view || p.id === view)
    : m.places.filter((p) => region && p.parent === region.id)
  const pos = spots(shown.filter((p) => p.id !== view))
  if (view) pos[view] = { x: 50, y: 5 }  // the way in and out, at the top
  const ids = new Set(shown.map((p) => p.id))
  const roads = []
  shown.forEach((p) => p.connections.forEach((o) => {
    if (ids.has(o) && p.id < o) roads.push([p.id, o])
  }))
  // On the neighbourhood map, a site's people are everyone inside it.
  // Inside a site it is just the people in that place.
  const crowd = (p) => view ? p.people : m.places.filter((q) => q.site === p.id || q.id === p.id).flatMap((q) => q.people)
  const sel = pick && byId[pick]
  const blocks = !view && onBlocks(m.places)   // a world laid out on the street blocks shows them; any other keeps its pins

  const site3d = view ? shown.filter((p) => scene.places[p.id]?.plan).map((p) => p.id) : []
  const in3d = !flat && site3d.length > 0
  const unbuilt = in3d ? shown.filter((p) => !site3d.includes(p.id)) : []
  const open = (id) => { setView(id); setPick(null) }
  const swap = () => { localStorage.setItem('kw-map-flat', flat ? '0' : '1'); setFlat(!flat) }

  const act = async (fn) => {
    setBusy(true); setErr('')
    try { await fn() } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }
  const go = (id) => act(async () => {
    await api.move(world, user, id, Object.keys(bring).filter((k) => bring[k]))
    onMoved()
  })
  const enter = (id) => { setPick(id); if (id !== m.here && !busy && byId[id]?.minutes != null) go(id) }
  const call = (id) => act(async () => { await api.call(world, user, id); await load(); onMoved(false) })
  const skip = (s) => act(async () => { await api.clock(world, s); await load(); onMoved(false) })
  const pause = () => act(async () => { await api.clock(world, { do: m.clock.mode === 'paused' ? 'resume' : 'pause' }); await load() })

  const here = byId[m.here]
  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="win app-win map-win">
        <div className="win-title">
          Map
          <span className="crumbs">
            <button className={!view ? 'on' : ''} onClick={() => open(false)}>{region?.name || 'World'}</button>
            {view && <><span>›</span><button className="on">{byId[view]?.name}</button></>}
          </span>
          {site3d.length > 0 && canDraw3d() && (
            <button className="map-swap" onClick={swap} title={flat ? 'Show the little model' : 'Show the rooms as a flat plan'}>{flat ? 'Model' : 'Plan'}</button>
          )}
          <button className="x" onClick={onClose} title="Close">×</button>
        </div>
        <div className="clockbar">
          <span className="clock-now">{m.time}{m.clock.mode === 'paused' ? ' (paused)' : ''}</span>
          <button onClick={pause} disabled={busy}>{m.clock.mode === 'paused' ? 'Resume' : 'Pause'}</button>
          {SKIPS.map((s) => <button key={s.label} onClick={() => skip(s)} disabled={busy}>{s.label}</button>)}
        </div>
        {err && <div className="err" onClick={() => setErr('')}>{err}</div>}
        <div className="map-body">
          {in3d ? (
            <div className="map-sheet map-3d">
              <World3DView scene={scene} site={site3d} here={m.here} picked={pick} people={everyone}
                           names={placeNames} onPick={setPick} onEnter={enter} />
              {unbuilt.length > 0 && (
                <div className="map-doors">
                  {unbuilt.map((p) => (
                    <button key={p.id} className={`pill ${pick === p.id ? 'on' : ''}`} title="No 3D model yet" onClick={() => setPick(p.id)}>
                      {p.name}{p.people.length ? ` · ${p.people.length}` : ''}</button>
                  ))}
                </div>
              )}
            </div>
          ) : blocks ? (
            <Suspense fallback={<div className="hint">Unfolding the map…</div>}>
              <BlockMap places={m.places} here={m.here} onPick={setPick} />
            </Suspense>
          ) : (
          <div className={`map-sheet ${view ? 'site' : 'region'}`}>
            <svg className="roads" viewBox="0 0 100 100" preserveAspectRatio="none">
              {roads.map(([a, b]) => (
                <line key={a + b} x1={pos[a].x} y1={pos[a].y} x2={pos[b].x} y2={pos[b].y} />
              ))}
            </svg>
            {!view && roads.map(([a, b]) => {
              const mins = byId[a]?.travel?.[b] ?? byId[b]?.travel?.[a]
              return mins ? (
                <span key={`t${a}${b}`} className="road-mins"
                      style={{ left: `${(pos[a].x + pos[b].x) / 2}%`, top: `${(pos[a].y + pos[b].y) / 2}%` }}>{mins} min</span>
              ) : null
            })}
            {shown.map((p) => {
              const people = crowd(p)
              const mine = view ? p.id === m.here : p.id === m.site
              const isDoor = view && p.id === view
              return (
                <button key={p.id} className={`pin k-${p.kind} ${mine ? 'here' : ''} ${pick === p.id ? 'picked' : ''} ${isDoor ? 'door' : ''}`}
                        style={{ left: `${pos[p.id].x}%`, top: `${pos[p.id].y}%` }}
                        onClick={() => setPick(p.id)}
                        onDoubleClick={() => { if (view) enter(p.id); else if (p.kind !== 'room') open(p.id) }}>
                  <span className="pin-name">{isDoor ? `${p.name} (way out)` : p.name}</span>
                  {people.length > 0 && (
                    <span className="pin-people">
                      {people.map((x) => <span key={x.id} className={`dot ${x.you ? 'you' : ''}`} title={`${x.name}${x.doing ? `, ${x.doing}` : ''}`}>{initials(x.name)}</span>)}
                    </span>
                  )}
                </button>
              )
            })}
          </div>
          )}
          <aside className="map-side">
            {!sel && (
              <div className="muted">
                You are in {here?.name}. {!view ? 'Pick a place to see who is there, or open a building to see its rooms.'
                  : 'Pick a place to see who is there, or double-click to go. '}{view && (in3d ? 'Drag turns the model.' : 'The top pin is the way out.')}
              </div>
            )}
            {sel && (
              <>
                <div className="map-about">
                  <h3>{sel.name}</h3>
                  {sel.description && <p className="desc">{sel.description}</p>}
                  <div className="muted">{trip(sel.minutes, m.skip_from)}</div>
                </div>
                <div className="who-here">
                  {crowd(sel).length === 0 && <div className="muted">Nobody is here.</div>}
                  {crowd(sel).map((x) => (
                    <div key={x.id} className="who-row">
                      <span className={`dot ${x.you ? 'you' : ''}`}>{initials(x.name)}</span>
                      <span>{x.you ? 'You' : x.name}{x.doing ? `, ${x.doing}` : ''}</span>
                      {!x.you && !m.with_you.includes(x.id) && byId[m.here]?.site === sel.site && (
                        <button onClick={() => call(x.id)} disabled={busy} title="They're in the same building and can hear you">Call over</button>
                      )}
                    </div>
                  ))}
                </div>
                <div className="map-go">
                  {!view && sel.kind !== 'room' && sel.parent === region?.id && (
                    <button className="ghost" onClick={() => open(sel.id)}>Open {sel.name}</button>
                  )}
                  {sel.minutes > 0 && (
                    <div className="go-box">
                      {m.with_you.length > 0 && (
                        <div className="bring">
                          Bring:
                          {m.with_you.map((id) => (
                            <label key={id}>
                              <input type="checkbox" checked={!!bring[id]} onChange={(e) => setBring({ ...bring, [id]: e.target.checked })} />
                              {names[id] || id}
                            </label>
                          ))}
                        </div>
                      )}
                      <button className="go" onClick={() => go(sel.id)} disabled={busy || sel.minutes == null}>Go to {sel.name}</button>
                    </div>
                  )}
                </div>
              </>
            )}
          </aside>
        </div>
      </section>
    </div>
  )
}
