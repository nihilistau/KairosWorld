import React, { useEffect, useMemo, useRef, useState } from 'react'
import { canDraw3d } from './scene3d.js'

// A live 3D view. Two different things come out of it: the location view, which is one place at
// full size (`place`), and the Map's miniature of a whole site (`site`, a list of place ids).
// The engine in world3d/ draws; this owns it, sizes it, stops it when nobody can see it, and turns
// pointers into turning, zooming and picking. Names are HTML on top, so they stay sharp.
//
//   people    [{id, name, doing, location, you}]: everyone, wherever they are
//   paused    true while something else is in front: the last picture stays, nothing is drawn
//   scroll    true where the page itself scrolls (a panel on a phone): up and down stays the page's
//   onPick    (place id) a click in the miniature; onEnter (place id) a double-click

const initials = (name) => name.split(/\s+/).map((w) => w[0]).join('').slice(0, 2).toUpperCase()

export default function World3DView({ scene, place, site, people = [], names = {}, here, picked, speaking, paused, scroll, onPick, onEnter }) {
  const box = useRef(null)
  const tagEls = useRef({}), nameEls = useRef({})
  const [engine, setEngine] = useState(null)
  const [state, setState] = useState('loading')      // loading, ready, lost, or failed
  const [why, setWhy] = useState('')
  const [progress, setProgress] = useState(0)
  const [seen, setSeen] = useState(true)
  const [hover, setHover] = useState(null)
  const [absent, setAbsent] = useState([])
  const [tries, setTries] = useState(0)
  const live = useRef({})
  live.current = { picked, hover, here, onPick, onEnter }

  const fail = (e) => { setWhy(e?.message || String(e)); setState('failed') }

  // The engine, on a canvas of its own (a lost canvas can't be used again, so each try gets one).
  useEffect(() => {
    if (!canDraw3d()) { fail('This browser has no WebGL, which the 3D view needs.'); return }
    let gone = false, w = null
    const canvas = document.createElement('canvas')
    canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); if (!gone) { w?.stop(); setState('lost') } })
    canvas.addEventListener('webglcontextrestored', () => { if (!gone) setTries((n) => n + 1) })
    box.current.prepend(canvas)
    setState('loading')
    import('./world3d/engine.js').then(({ World3D }) => {
      if (gone) return
      w = new World3D(canvas)
      w.resize(box.current.clientWidth, box.current.clientHeight)
      if (import.meta.env.DEV || new URLSearchParams(location.search).has('debug3d')) canvas.world3d = w
      setEngine(w)
    }).catch((e) => !gone && fail(e))
    return () => { gone = true; setEngine(null); w?.dispose(); canvas.remove() }
  }, [tries])

  // Size, and whether any of it is on the screen.
  useEffect(() => {
    if (!engine) return
    const size = new ResizeObserver(() => {
      const { clientWidth: w, clientHeight: h } = box.current
      if (!w || !h) return
      engine.resize(w, h)
      engine.frame(0)        // resizing empties the canvas: fill it now, or it flickers
    })
    const view = new IntersectionObserver(([e]) => setSeen(e.isIntersecting))
    size.observe(box.current); view.observe(box.current)
    return () => { size.disconnect(); view.disconnect() }
  }, [engine])

  // What is on show. The old picture stays until the new one has loaded.
  const what = place ? scene.places[place]?.glb : (site || []).map((id) => scene.places[id]?.lite || scene.places[id]?.glb).join()
  useEffect(() => {
    if (!engine) return
    let gone = false
    setState('loading'); setProgress(0); setHover(null)
    engine.people.sources = scene.people
    const job = place
      ? engine.showPlace(place, scene.places[place])
      : engine.showMini({ ...scene, places: Object.fromEntries(site.map((id) => [id, scene.places[id]])) }, (p) => !gone && setProgress(p))
    job.then((shown) => {
      if (gone || !shown) return
      engine.frame(0)
      setAbsent(engine.people.absent.map((a) => a.id))
      setState('ready')
    }).catch((e) => !gone && fail(e))
    return () => { gone = true }
  }, [engine, what])

  const crowd = useMemo(() => people.map(({ id, name, doing, location, you }) => ({ id, name, doing, location, you })), [JSON.stringify(people)])
  useEffect(() => {
    if (!engine) return
    let gone = false
    engine.people.sources = scene.people
    engine.setPeople(crowd).then(() => {
      if (gone) return
      setAbsent(engine.people.absent.map((a) => a.id))
      if (!engine.running) engine.frame(0)
    })
    return () => { gone = true }
  }, [engine, crowd, scene.people])
  useEffect(() => { engine?.people.say(speaking || null) }, [engine, speaking, state])
  useEffect(() => { engine?.mark(place ? null : picked) }, [engine, picked, place, state])
  useEffect(() => { engine?.hover(hover) }, [engine, hover])

  useEffect(() => {
    if (!engine || paused || !seen || state === 'lost') return
    engine.start()
    return () => engine.stop()
  }, [engine, paused, seen, state === 'lost'])

  // Move the names with the picture. Straight to the DOM: this runs every frame.
  useEffect(() => {
    if (!engine) return
    const put = (el, x, y, show) => {
      if (show) el.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px) translate(-50%, -100%)`
      el.style.visibility = show ? 'visible' : 'hidden'
    }
    engine.onFrame = () => {
      const { picked: pick, hover: over, here: mine } = live.current
      const taken = []
      const free = (r) => !taken.some((t) => r[0] < t[2] && r[2] > t[0] && r[1] < t[3] && r[3] > t[1])
      const rect = (el, x, y) => { const w = el.offsetWidth / 2 + 2; return [x - w, y - el.offsetHeight, x + w, y] }
      for (const t of engine.people.tags()) {
        const el = tagEls.current[t.id]
        if (!el || t.off) continue
        // Two people close together stand side by side in the names too, and nobody's goes off the top.
        const y = engine.mode === 'place' ? Math.max(t.y, el.offsetHeight + 6) : t.y, side = el.offsetWidth + 4
        const x = t.x + ([0, side, -side].find((d) => free(rect(el, t.x + d, y))) ?? 0)
        put(el, x, y, t.ok)
        if (t.ok) taken.push(rect(el, x, y))
      }
      if (engine.mode !== 'mini') return
      // The place you point at or picked always shows its name; the rest where there is room.
      const first = (l) => (l.id === over ? 0 : l.id === pick ? 1 : l.id === mine ? 2 : 3)
      for (const l of engine.placeLabels().sort((a, b) => first(a) - first(b))) {
        const el = nameEls.current[l.id]
        if (!el) continue
        const line = el.offsetHeight + 1, must = first(l) < 2
        const dy = [0, -line, line, -2 * line, 2 * line].find((d) => free(rect(el, l.x, l.y + d))) ?? (must ? 0 : null)
        put(el, l.x, l.y + (dy || 0), l.ok && dy !== null)
        if (l.ok && dy !== null) taken.push(rect(el, l.x, l.y + dy))
      }
    }
    return () => { engine.onFrame = null }
  }, [engine])

  // Pointers: one turns (right button or Shift slides), two pinch and slide, a still one picks.
  useEffect(() => {
    if (!engine) return
    const el = box.current, down = new Map()
    let moved = false, queued = null
    const at = (e) => {
      const r = el.getBoundingClientRect()
      return engine.hit(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2)
    }
    const placeOf = (e) => {
      const name = e.target.closest?.('[data-place]')?.dataset.place
      if (name) return name
      const h = at(e)
      return h?.place || (h?.person && engine.people.on[h.person]?.place) || null
    }
    const onDown = (e) => {
      if (e.target.closest('.v3-tools, .v3-note')) return
      down.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY })
      if (down.size === 1) moved = false
    }
    const onMove = (e) => {
      const p = down.get(e.pointerId)
      if (!p) {
        if (e.pointerType !== 'mouse' || engine.mode !== 'mini') return
        if (!queued) requestAnimationFrame(() => { const q = queued; queued = null; if (engine.running) setHover(placeOf(q)) })
        queued = e
        return
      }
      if (!moved && Math.hypot(e.clientX - p.x0, e.clientY - p.y0) < 5) return
      if (!moved) { moved = true; setHover(null) }
      if (!el.hasPointerCapture(e.pointerId)) el.setPointerCapture(e.pointerId)
      const dx = e.clientX - p.x, dy = e.clientY - p.y
      if (down.size === 2) {
        const o = [...down.values()].find((q) => q !== p)
        const was = Math.hypot(p.x - o.x, p.y - o.y), now = Math.hypot(e.clientX - o.x, e.clientY - o.y)
        if (was > 8 && now > 8) engine.zoom(was / now)
        engine.drag(dx / 2, dy / 2, true)
      } else engine.drag(dx, dy, !!(e.buttons & 2) || e.shiftKey)
      p.x = e.clientX; p.y = e.clientY
    }
    const onUp = (e) => {
      const p = down.get(e.pointerId)
      down.delete(e.pointerId)
      if (p && !moved && e.type === 'pointerup' && e.button === 0 && engine.mode === 'mini') {
        const id = placeOf(e)
        if (id) live.current.onPick?.(id)
      }
    }
    const onDouble = (e) => {
      if (e.target.closest('.v3-tools, .v3-note')) return
      const id = engine.mode === 'mini' && placeOf(e)
      if (id) live.current.onEnter?.(id); else engine.recentre()
    }
    const onWheel = (e) => { e.preventDefault(); engine.zoom(Math.exp(clampWheel(e) * 0.0011)) }
    const onKey = (e) => {
      const step = { ArrowLeft: [30, 0], ArrowRight: [-30, 0], ArrowUp: [0, 30], ArrowDown: [0, -30] }[e.key]
      if (step) engine.drag(...step)
      else if (e.key === '+' || e.key === '=') engine.zoom(0.88)
      else if (e.key === '-') engine.zoom(1.14)
      else if (e.key === '0') engine.recentre()
      else return
      e.preventDefault()
    }
    const leave = () => { queued = null; setHover(null) }
    const noMenu = (e) => e.preventDefault()
    const on = { pointerdown: onDown, pointermove: onMove, pointerup: onUp, pointercancel: onUp, pointerleave: leave,
      dblclick: onDouble, contextmenu: noMenu, keydown: onKey }
    for (const [k, f] of Object.entries(on)) el.addEventListener(k, f)
    el.addEventListener('wheel', onWheel, { passive: false })
    return () => {
      for (const [k, f] of Object.entries(on)) el.removeEventListener(k, f)
      el.removeEventListener('wheel', onWheel)
    }
  }, [engine])

  const shownPeople = people.filter((p) => (place ? p.location === place : site?.includes(p.location)))
  const tagged = shownPeople.filter((p) => !place || !absent.includes(p.id))
  const unseen = place ? shownPeople.filter((p) => absent.includes(p.id)) : []
  const words = (p) => `${p.you ? 'You' : p.name}${p.doing ? `, ${p.doing}` : ''}`
  return (
    <div className={`view3d ${place ? 'inside' : 'mini'} ${hover ? 'over' : ''} ${scroll ? 'scroll' : ''} ${state}`} ref={box} tabIndex={0}
         role="group" aria-label={place ? `${names[place] || place} in 3D` : 'A miniature of the house'}>
      <div className="v3-names">
        {!place && state === 'ready' && site.map((id) => (
          <button key={id} ref={(el) => { nameEls.current[id] = el }} data-place={id} tabIndex={-1}
                  className={`v3-name ${id === picked ? 'on' : ''} ${id === hover ? 'over' : ''} ${id === here ? 'here' : ''}`}>
            {names[id] || id}</button>
        ))}
        {state === 'ready' && tagged.map((p) => (
          <span key={p.id} ref={(el) => { tagEls.current[p.id] = el }} title={words(p)}
                className={`v3-tag ${p.you ? 'you' : ''} ${speaking === p.id ? 'speaking' : ''}`}>
            {place ? (p.you ? 'You' : p.name) : <span className={`dot ${p.you ? 'you' : ''}`}>{initials(p.name)}</span>}
          </span>
        ))}
      </div>
      {state === 'ready' && unseen.length > 0 && (
        <div className="v3-unseen">Also here: {unseen.map((p) => (p.you ? 'you' : p.name)).join(', ')}</div>
      )}
      {state === 'loading' && (
        <div className="v3-veil"><span>{place ? `Opening ${names[place] || 'the place'}…` : 'Setting up the model…'}</span>
          {!place && <i style={{ width: `${Math.round(progress * 100)}%` }} />}</div>
      )}
      {(state === 'failed' || state === 'lost') && (
        <div className="v3-note">
          <b>{state === 'lost' ? 'The graphics card dropped the 3D view.' : 'The 3D view could not open.'}</b>
          {why && state === 'failed' && <span className="muted">{why}</span>}
          {canDraw3d() && <button onClick={() => setTries((n) => n + 1)}>Try again</button>}
        </div>
      )}
      {state === 'ready' && (
        <div className="v3-tools">
          <button onClick={() => engine.zoom(0.85)} title="Closer">+</button>
          <button onClick={() => engine.zoom(1.18)} title="Further back">−</button>
          <button onClick={() => engine.recentre()} title="Back to the first view (or double-click)">⟲</button>
        </div>
      )}
    </div>
  )
}

// Wheels report pixels, lines or pages; a page's worth in one go is plenty.
function clampWheel(e) { return Math.max(-240, Math.min(240, e.deltaY * (e.deltaMode === 1 ? 32 : 1))) }
