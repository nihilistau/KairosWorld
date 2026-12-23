import React, { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { api } from './api.js'
import World3DView from './World3DView.jsx'
import { canDraw3d } from './scene3d.js'
import { BUILTIN, PANELS, bestColumns, clamp, fill, loadLayouts, presets, storeLayouts } from './layouts.js'

// The room's stage as movable panels: the world (pictures and clips of where you are), the
// people here (one tile each, sized to fit), and the chat. Panels drag by their title, resize
// from the corner, and fold to their title bar. Layouts are kept per user in this browser.

// -- layout state ---------------------------------------------------------------------------------

export function useLayout(user) {
  const [st, setSt] = useState(() => loadLayouts(user))
  useEffect(() => { setSt(loadLayouts(user)) }, [user])
  const save = (next) => { setSt(next); storeLayouts(user, next) }
  return {
    ...st,
    presets: presets(st),
    setBox: (id, box) => save({ ...st, name: st.name.endsWith('*') ? st.name : `${st.name}*`,
      current: { ...st.current, [id]: box } }),
    apply: (name) => save({ ...st, name, current: fill(presets(st)[name]) }),
    saveAs: (name) => {
      const n = name.trim().replace(/\*$/, '')
      if (n) save({ ...st, name: n, saved: { ...st.saved, [n]: st.current } })
    },
    remove: (name) => {
      const saved = { ...st.saved }
      delete saved[name]
      const next = { ...st, saved }
      if (!BUILTIN[name] && st.default === name) next.default = 'Side by side'
      if (st.name.replace(/\*$/, '') === name) { next.name = BUILTIN[name] ? name : next.default; next.current = fill(presets(next)[next.name]) }
      save(next)
    },
    makeDefault: (name) => save({ ...st, default: name }),
    reset: () => save({ ...st, name: st.default, current: fill(presets(st)[st.default]) }),
    setMoments: (moments) => save({ ...st, moments }),
    setLocked: (locked) => save({ ...st, locked }),
  }
}

function useNarrow() {
  const q = '(max-width: 760px)'
  const [narrow, setNarrow] = useState(() => window.matchMedia(q).matches)
  useEffect(() => {
    const m = window.matchMedia(q)
    const on = () => setNarrow(m.matches)
    m.addEventListener('change', on)
    return () => m.removeEventListener('change', on)
  }, [])
  return narrow
}

function useSize(ref) {
  const [size, setSize] = useState({ w: 0, h: 0 })
  useLayoutEffect(() => {
    if (!ref.current) return
    const ro = new ResizeObserver(([e]) => setSize({ w: e.contentRect.width, h: e.contentRect.height }))
    ro.observe(ref.current)
    return () => ro.disconnect()
  }, [])
  return size
}

// -- the stage and its panels -----------------------------------------------------------------------

export function Stage({ layout, backdrop, panels }) {
  const ref = useRef(null)
  const narrow = useNarrow()
  const [order, setOrder] = useState(PANELS)
  const front = (id) => setOrder((o) => [...o.filter((x) => x !== id), id])
  return (
    <main className={`stage panels ${narrow ? 'flow' : ''}`}
          style={backdrop ? { '--backdrop': `url(${backdrop.url})` } : undefined}>
      <div className="stage-inner" ref={ref}>
      {PANELS.map((id) => panels[id] && (
        <Panel key={id} id={id} stage={ref} box={layout.current[id]} z={order.indexOf(id) + 1}
               locked={layout.locked || narrow} narrow={narrow} onFront={() => front(id)}
               onBox={(b) => layout.setBox(id, b)} title={panels[id].title} tools={panels[id].tools}
               glow={panels[id].glow}>
          {panels[id].body}
        </Panel>
      ))}
      </div>
    </main>
  )
}

function Panel({ id, stage, box, z, locked, narrow, onFront, onBox, title, tools, glow, children }) {
  const drag = (e, mode) => {
    if (locked || e.button !== 0) return
    if (e.target.closest('button, select, input')) return
    e.preventDefault()
    const r = stage.current.getBoundingClientRect()
    const x0 = e.clientX, y0 = e.clientY, b0 = { ...box }
    const move = (ev) => {
      const dx = ((ev.clientX - x0) / r.width) * 100
      const dy = ((ev.clientY - y0) / r.height) * 100
      const snap = (v) => Math.round(v * 2) / 2
      const b = mode === 'move'
        ? { ...b0, x: snap(b0.x + dx), y: snap(b0.y + dy) }
        : { ...b0, w: snap(b0.w + dx), h: snap(b0.h + dy) }
      onBox(clamp(b))
    }
    const up = () => { window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up) }
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerup', up)
  }
  const style = narrow ? undefined : {
    left: `${box.x}%`, top: `${box.y}%`, width: `${box.w}%`, height: box.c ? 'auto' : `${box.h}%`, zIndex: z,
  }
  return (
    <section className={`panel win panel-${id} ${box.c ? 'folded' : ''} ${glow ? 'speaking' : ''}`} style={style}
             onPointerDown={onFront}>
      <div className={`panel-title ${locked ? '' : 'grab'}`} onPointerDown={(e) => drag(e, 'move')}
           onDoubleClick={() => onBox({ ...box, c: !box.c })}>
        <span className="panel-name">{title}</span>
        <span className="grow" />
        {tools}
        <button className="ghost fold" title={box.c ? 'Open' : 'Fold away'} onClick={() => onBox({ ...box, c: !box.c })}>
          {box.c ? '▸' : '▾'}
        </button>
      </div>
      {!box.c && <div className="panel-body">{children}</div>}
      {!box.c && !locked && <div className="panel-resize" title="Drag to resize" onPointerDown={(e) => drag(e, 'size')} />}
    </section>
  )
}

export function LayoutMenu({ layout }) {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState('')
  const box = useRef(null)
  const base = layout.name.replace(/\*$/, '')
  useEffect(() => {
    if (!open) return
    const off = (e) => { if (!box.current?.contains(e.target)) setOpen(false) }
    document.addEventListener('pointerdown', off)
    return () => document.removeEventListener('pointerdown', off)
  }, [open])
  return (
    <div className={`layout-menu ${open ? 'open' : ''}`} ref={box}>
      <button className="pill" onClick={() => setOpen(!open)} title="Panel layouts">⊞ {layout.name}</button>
      {open && (
        <div className="layout-pop win">
          <div className="lp-row">
            {Object.keys(layout.presets).map((n) => (
              <span key={n} className="pill-group">
                <button className={`pill ${base === n ? 'on' : ''}`} onClick={() => layout.apply(n)}>
                  {layout.default === n ? '★ ' : ''}{n}
                </button>
                {layout.saved[n] && (
                  <button className="pill x-pill" title={BUILTIN[n] ? `Restore the built-in ${n}` : `Delete ${n}`}
                          onClick={() => layout.remove(n)}>{BUILTIN[n] ? '↺' : '×'}</button>
                )}
              </span>
            ))}
          </div>
          <div className="lp-row">
            <button onClick={() => layout.saveAs(base)} disabled={!layout.name.endsWith('*')}
                    title={`Keep these positions as ${base}`}>Save over {base}</button>
            <button onClick={() => layout.makeDefault(base)} disabled={layout.default === base || !layout.presets[base]}>
              Make {base} the default</button>
            <button onClick={layout.reset} title="Go back to the default layout">Reset</button>
          </div>
          <form className="lp-row" onSubmit={(e) => { e.preventDefault(); layout.saveAs(name); setName('') }}>
            <input value={name} placeholder="Save as a new layout…" onChange={(e) => setName(e.target.value)} />
            <button type="submit" disabled={!name.trim()}>Save</button>
          </form>
          <div className="lp-row">
            <label><input type="checkbox" checked={layout.locked} onChange={(e) => layout.setLocked(e.target.checked)} /> Lock panels</label>
            <label title="Pictures and videos a story brings up">
              <input type="checkbox" checked={layout.moments === 'panels'}
                     onChange={(e) => layout.setMoments(e.target.checked ? 'panels' : 'popup')} /> Story pictures play in the panels
            </label>
          </div>
          <div className="muted">Drag a panel by its title, resize from its corner, double-click a title to fold it.</div>
        </div>
      )}
    </div>
  )
}

// -- pictures --------------------------------------------------------------------------------------

// Keeps the last picture that loaded and swaps only when the next has loaded, so a slow
// gateway never blanks the panel. A failed url is retried after a few seconds.
function useStableImage(url) {
  const [shown, setShown] = useState(null)
  const [failed, setFailed] = useState({})
  useEffect(() => {
    if (!url || shown === url || failed[url]) return
    let gone = false
    const img = new Image()
    img.onload = () => { if (!gone) setShown(url) }
    img.onerror = () => {
      if (gone) return
      setFailed((f) => ({ ...f, [url]: true }))
      setTimeout(() => setFailed((f) => { const n = { ...f }; delete n[url]; return n }), 8000)
    }
    img.src = url
    return () => { gone = true }
  }, [url, failed[url]])
  return url ? shown : null
}

function Shown({ m, fit = 'contain', onEnded, fallback }) {
  const isVideo = m?.type === 'video'
  const src = useStableImage(isVideo ? null : m?.url)
  const [sound, setSound] = useState(false)
  if (isVideo) {
    return (
      <div className="shown">
        <video key={m.url} src={m.url} autoPlay muted={!sound} loop={!onEnded} playsInline onEnded={onEnded}
               style={{ objectFit: fit }} />
        <button className="pill sound" onClick={() => setSound(!sound)} title={sound ? 'Mute' : 'Sound on'}>
          {sound ? '🔊' : '🔈'}</button>
      </div>
    )
  }
  return (
    <div className="shown">
      {src && fit === 'contain' && <img className="shown-bg" src={src} alt="" aria-hidden="true" />}
      {src ? <img src={src} alt={m.name || ''} style={{ objectFit: fit }} /> : fallback}
    </div>
  )
}

const label = (m) => {
  if (m.outfit) return m.outfit
  const n = (m.name || m.id).replace(/\s*\((backdrop|[^)]*clip)\)\s*$/i, '')
  const parts = n.split(/\s+-\s+|:\s+/)
  return parts[parts.length - 1] || n
}

// "Auto" (or the place itself, `home`) plus one pill per group; a group opens a row of its choices.
function Pills({ groups, names, items, pick, onPick, open, onOpen, home, extra }) {
  const present = groups.filter((g) => items.some((m) => m.group === g))
  const list = open ? items.filter((m) => m.group === open) : []
  if (!present.length && !extra) return null
  return (
    <div className="pills" onPointerDown={(e) => e.stopPropagation()}>
      <div className="pill-row">
        <button className={`pill ${!pick ? 'on' : ''}`} onClick={() => { onPick(null); onOpen(null) }}
                title={home ? 'Back to the place itself' : 'Let the world choose'}>{home || 'Auto'}</button>
        {present.map((g) => {
          const n = items.filter((m) => m.group === g).length
          const has = items.find((m) => m.id === pick)?.group === g
          return (
            <button key={g} className={`pill ${open === g ? 'open' : ''} ${has ? 'on' : ''}`}
                    onClick={() => onOpen(open === g ? null : g)}>
              {names[g] || g} <small>{n}</small>
            </button>
          )
        })}
        {extra}
      </div>
      {list.length > 0 && (
        <div className="pill-row choices">
          {list.map((m) => (
            <button key={m.id} className={`pill ${pick === m.id ? 'on' : ''}`} onClick={() => onPick(m.id)}
                    title={m.name}>{m.type === 'video' ? '▶ ' : ''}{label(m)}</button>
          ))}
        </div>
      )}
    </div>
  )
}

// What you picked by hand, per world, kept in this browser.
export function usePicks(world) {
  const key = `kw-picks:${world || '-'}`
  const [picks, setPicks] = useState({})
  useEffect(() => {
    try { setPicks(JSON.parse(localStorage.getItem(key) || '{}')) } catch { setPicks({}) }
  }, [key])
  const set = (k, v) => setPicks((p) => {
    const n = { ...p }
    if (v == null) delete n[k]; else n[k] = v
    localStorage.setItem(key, JSON.stringify(n))
    return n
  })
  return [picks, set]
}

// -- the world panel -------------------------------------------------------------------------------

const PLACE_GROUPS = ['here', 'around', 'video', 'event', 'object']
const isStill = (m) => m.type === 'image' && (m.group === 'here' || m.group === 'around')

// The location view. A place with a 3D model is simply that: you are in it, live, with whoever is
// here, and its doors take you on. Its still pictures are not offered (the model replaces them);
// clips, events and things play over it when picked. A place without a model shows its pictures.
// `paused` stops the drawing while another window is in front; `onGo` (place id) moves you.
export function WorldPanel({ items = [], location, picks, setPick, moment, onMomentDone, scene, people = [], speaking, paused, onGo }) {
  const key = `place:${location?.id}`
  const [open, setOpen] = useState(null)
  const [all, setAll] = useState(false)
  const body = useRef(null)
  const size = useSize(body)
  useEffect(() => { setOpen(null); setAll(false) }, [location?.id])
  const names = { here: location?.name || 'Here', around: 'Around', video: 'Clips', event: 'Happening', object: 'Things here' }
  const narrow = useNarrow()
  const has3d = !!scene?.places?.[location?.id] && canDraw3d()
  const offer = has3d ? items.filter((m) => !isStill(m)) : items
  const chosen = offer.find((m) => m.id === picks[key])     // a still picked before there was a model no longer counts
  const pick = chosen ? chosen.id : has3d ? null : picks[key]
  const in3d = has3d && !chosen
  const crowd = people.map((p) => ({ ...p, location: location?.id }))
  const auto = items.find((m) => m.type === 'image') || items[0]
  const m = chosen || auto
  const grid = all ? items.filter((x) => x.type === 'image' && (!open || x.group === open)) : []
  const cols = bestColumns(grid.length, size.w, size.h, 16 / 10)
  return (
    <div className="world-panel" ref={body}>
      {in3d && (
        <World3DView scene={scene} place={location.id} names={{ [location.id]: location.name }} people={crowd}
                     speaking={speaking} paused={paused || !!moment} scroll={narrow} />
      )}
      {moment ? (
        <div className="tile moment">
          <Shown m={moment} fit="contain" onEnded={moment.type === 'video' ? onMomentDone : undefined} />
          <button className="pill moment-x" onClick={onMomentDone} title="Back to the place">×</button>
        </div>
      ) : grid.length > 1 ? (
        <div className="tiles" style={{ gridTemplateColumns: `repeat(${cols}, 1fr)` }}>
          {grid.map((x) => (
            <div key={x.id} className="tile" onClick={() => { setPick(key, x.id); setAll(false) }} title={x.name}>
              <Shown m={x} fit="cover" />
            </div>
          ))}
        </div>
      ) : in3d ? null : m ? (
        <div className="tile"><Shown m={m} /></div>
      ) : (
        <div className="panel-empty">
          No pictures of {location?.name || 'this place'} yet.<br />
          <span className="muted">Add some in the Media app and link them to the place.</span>
        </div>
      )}
      {!moment && (
        <div className="pills-foot">
          {in3d && <Exits to={location.exits} onGo={onGo} />}
          <Pills groups={PLACE_GROUPS} names={names} items={offer} pick={pick} open={open} onOpen={setOpen}
                 home={has3d ? location.name : null}
                 onPick={(id) => { setPick(key, id); setAll(false) }}
                 extra={!has3d && items.filter((x) => x.type === 'image').length > 1 && (
                   <button className={`pill ${all ? 'on' : ''}`} onClick={() => setAll(!all)}
                           title="Show every picture at once">All</button>
                 )} />
        </div>
      )}
    </div>
  )
}

// The ways out of the place you are in: one click takes you there, with whoever is with you.
function Exits({ to = [], onGo }) {
  const [going, setGoing] = useState(false)
  if (!to.length || !onGo) return null
  const go = async (id) => { setGoing(true); try { await onGo(id) } finally { setGoing(false) } }
  return (
    <div className="pill-row exits" role="group" aria-label="Go to" onPointerDown={(e) => e.stopPropagation()}>
      <span>Go to</span>
      {to.map((p) => (
        <button key={p.id} className="pill" disabled={going} onClick={() => go(p.id)}
                title={p.minutes >= 5 ? `${p.minutes} min away; the clock moves on` : `Go to ${p.name}, with whoever is with you`}>
          {p.name}{p.out ? ' (way out)' : ''}{p.minutes >= 5 ? <small>{p.minutes} min</small> : null}</button>
      ))}
    </div>
  )
}

// -- the people panel ------------------------------------------------------------------------------

const PERSON_GROUPS = ['outfit', 'scene', 'video']
const PERSON_NAMES = { outfit: 'Outfits', scene: 'Scenes', video: 'Clips' }

export function PeoplePanel({ world, people, media = {}, bust, speaking, picks, setPick, moments = {}, onMomentDone, onWear }) {
  const body = useRef(null)
  const size = useSize(body)
  if (!people.length) {
    return <div className="people-panel panel-empty" ref={body}>Nobody else is here.</div>
  }
  const cols = bestColumns(people.length, size.w, size.h, 0.75)
  return (
    <div className="people-panel" ref={body}>
      <div className="tiles" style={{ gridTemplateColumns: `repeat(${cols}, 1fr)` }}>
        {people.map((p) => (
          <PersonTile key={p.id} world={world} person={p} items={media[p.id] || []} bust={bust}
                      speaking={speaking === p.id} pick={picks[`person:${p.id}`]}
                      onPick={(id) => setPick(`person:${p.id}`, id)}
                      moment={moments[p.id]} onMomentDone={() => onMomentDone(p.id)} onWear={onWear} />
        ))}
      </div>
    </div>
  )
}

function PersonTile({ world, person, items, bust, speaking, pick, onPick, moment, onMomentDone, onWear }) {
  const [open, setOpen] = useState(null)
  const chosen = items.find((m) => m.id === pick)
  const auto = { id: 'auto', type: 'image', name: person.name, url: api.portraitUrl(world, person.id, person.mood, person.outfit, bust) }
  const m = moment || chosen || auto
  const wear = chosen?.group === 'outfit' && chosen.outfit && chosen.outfit !== person.outfit
  return (
    <div className={`tile person ${speaking ? 'speaking' : ''}`}>
      <Shown m={m} onEnded={moment?.type === 'video' ? onMomentDone : undefined}
             fallback={<div className="por-initial">{person.name.slice(0, 1)}</div>} />
      {moment && <button className="pill moment-x" onClick={onMomentDone} title="Back to their picture">×</button>}
      {person.needs && (
        <div className="por-needs" title={Object.entries(person.needs).map(([k, v]) => `${k} ${Math.round(v)}`).join(' · ')}>
          {Object.entries(person.needs).map(([k, v]) => (
            <span key={k} className={`need ${v < 25 ? 'low' : v < 55 ? 'mid' : ''}`}><i style={{ height: `${v}%` }} /><b>{k.slice(0, 3)}</b></span>
          ))}
          {person.desires?.length > 0 && <div className="por-desire">{person.desires.map((d) => d.replace(/^You're /, '').replace(/^You'd like to /, 'would like to ').replace(/\.$/, '')).join(' · ')}</div>}
        </div>
      )}
      <div className="tile-foot">
        <div className="por-caption">
          <span className="por-name">{person.name}</span>
          <span className="por-mood">{person.mood}</span>
          {person.doing && <span className="por-where">{person.doing}</span>}
        </div>
        {!moment && (
          <Pills groups={PERSON_GROUPS} names={PERSON_NAMES} items={items} pick={pick} onPick={onPick}
                 open={open} onOpen={setOpen}
                 extra={wear && (
                   <button className="pill wear" title={`${person.name} changes into ${chosen.outfit}`}
                           onClick={() => { onWear(person.id, chosen.outfit); onPick(null) }}>Wear {chosen.outfit}</button>
                 )} />
        )}
      </div>
    </div>
  )
}
