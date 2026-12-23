import React, { Suspense, lazy, useCallback, useEffect, useMemo, useState } from 'react'
import { api } from './api.js'
import { onBlocks } from './blockmap/spots.js'

// The 3D street blocks load only when the neighbourhood is opened.
const BlockMap = lazy(() => import('./blockmap/BlockMap.jsx'))

// The Map app. Two levels: the neighbourhood (buildings and areas, with travel times on the
// roads) and one site (its rooms, linked like a floor plan). Pick a place to see who is there,
// then go, bringing whoever is with you. The world clock lives in the header.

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

export default function MapApp({ world, user, onClose, onMoved }) {
  const [m, setM] = useState(null)
  const [view, setView] = useState(null)     // false = the neighbourhood, else a site id (null: not chosen yet)
  const [pick, setPick] = useState(null)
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
    const want = new URLSearchParams(location.search).get('map')
    load().then((d) => d && setView((v) => v ?? (want === 'world' ? false : want || d.site)))
  }, [load])

  const byId = useMemo(() => Object.fromEntries((m?.places || []).map((p) => [p.id, p])), [m])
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
  const crowd = (p) => view ? p.people : m.places.filter((q) => q.site === p.id || q.id === p.id).flatMap((q) => q.people)
  const sel = pick && byId[pick]
  const blocks = !view && onBlocks(m.places)   // a world laid out on the street blocks shows them; any other keeps its pins

  const act = async (fn) => {
    setBusy(true); setErr('')
    try { await fn() } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }
  const go = () => act(async () => {
    await api.move(world, user, sel.id, Object.keys(bring).filter((k) => bring[k]))
    onMoved()
  })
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
            <button className={!view ? 'on' : ''} onClick={() => { setView(false); setPick(null) }}>{region?.name || 'World'}</button>
            {view && <><span>›</span><button className="on">{byId[view]?.name}</button></>}
          </span>
          <button className="x" onClick={onClose} title="Close">×</button>
        </div>
        <div className="clockbar">
          <span className="clock-now">{m.time}{m.clock.mode === 'paused' ? ' (paused)' : ''}</span>
          <button onClick={pause} disabled={busy}>{m.clock.mode === 'paused' ? 'Resume' : 'Pause'}</button>
          {SKIPS.map((s) => <button key={s.label} onClick={() => skip(s)} disabled={busy}>{s.label}</button>)}
          <span className="muted">You are in {here?.name}</span>
        </div>
        {err && <div className="err" onClick={() => setErr('')}>{err}</div>}
        <div className="map-body">
          {blocks && (
            <Suspense fallback={<div className="hint">Unfolding the map…</div>}>
              <BlockMap places={m.places} here={m.here} onPick={setPick} />
            </Suspense>
          )}
          {!blocks && <div className={`map-sheet ${view ? 'site' : 'region'}`}>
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
                        onDoubleClick={() => { if (!view && p.kind !== 'room') { setView(p.id); setPick(null) } }}>
                  <span className="pin-name">{isDoor ? `${p.name} (way out)` : p.name}</span>
                  {people.length > 0 && (
                    <span className="pin-people">
                      {people.map((x) => <span key={x.id} className={`dot ${x.you ? 'you' : ''}`} title={`${x.name}${x.doing ? `, ${x.doing}` : ''}`}>{initials(x.name)}</span>)}
                    </span>
                  )}
                </button>
              )
            })}
          </div>}
          <aside className="map-side">
            {!sel && (
              <div className="muted">
                Pick a place to see who is there. {view ? 'The top pin is the way out.' : 'Open a building to see its rooms.'}
              </div>
            )}
            {sel && (
              <>
                <h3>{sel.name}</h3>
                {sel.description && <p className="desc">{sel.description}</p>}
                <div className="muted">{trip(sel.minutes, m.skip_from)}</div>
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
                {!view && sel.kind !== 'room' && sel.parent === region?.id && (
                  <button className="ghost" onClick={() => { setView(sel.id); setPick(null) }}>Open {sel.name}</button>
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
                    <button className="go" onClick={go} disabled={busy || sel.minutes == null}>Go to {sel.name}</button>
                  </div>
                )}
              </>
            )}
          </aside>
        </div>
      </section>
    </div>
  )
}
