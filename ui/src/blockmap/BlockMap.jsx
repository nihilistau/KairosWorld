import React, { useEffect, useMemo, useRef, useState } from 'react'
import { BlockMapEngine, plan } from './engine.js'
import { spotFor } from './spots.js'
import './blockmap.css'

// The neighbourhood as connected street blocks. Three zoom levels: all of it, one block, one building.
//   places  the world's places as the map API gives them: [{ id, name, parent, people: [{ id, name, you }] }]
//   here    the place you are in
//   onGo    (placeId) go there; called by the Go button and by double clicking a name
//   onPick  (placeId) optional, told when a place is picked; without onGo, the page around the map shows the details
//   onOpen  (placeId) optional, open the rooms of a building

const COLOURS = ['#9a78ff', '#5fb0a5', '#d98a5b', '#c96f8f', '#7f9bd8', '#b7a45a']
export default function BlockMap({ places = [], here, onGo, onPick, onOpen, base = `${import.meta.env.BASE_URL}blockmap/`, children }) {
  const box = useRef(null)
  const map = useRef(null)
  const calls = useRef({})
  const [at, setAt] = useState({ level: 'world', block: null })
  const [pick, setPick] = useState(null)
  const [failed, setFailed] = useState('')
  calls.current = { onGo, onPick }

  const byId = useMemo(() => Object.fromEntries(places.map((p) => [p.id, p])), [places])
  const people = useMemo(() => {
    const all = places.flatMap((p) => (p.people || []).map((x) => ({ ...x, place: spotFor(p.id, byId), room: p.name }))).filter((x) => x.place)
    const ids = [...new Set(all.map((x) => x.id))].sort()
    return all.map((x) => ({ ...x, colour: x.you ? '#ffb35c' : COLOURS[ids.indexOf(x.id) % COLOURS.length] }))
  }, [places, byId])

  useEffect(() => {
    let m
    try {
      m = new BlockMapEngine(box.current, {
        base,
        onGo: (id) => calls.current.onGo?.(id),
        onPick: (id) => { setPick(id); calls.current.onPick?.(id) },
        onLevel: (level, block) => setAt({ level, block }),
      })
    } catch (e) { setFailed('This browser could not start the 3D map.'); return undefined }
    map.current = m
    m.ready.catch(() => setFailed('The street blocks could not be loaded.'))
    return () => { map.current = null; m.dispose() }
  }, [base])

  useEffect(() => { map.current?.setNames(Object.fromEntries(places.map((p) => [p.id, p.name]))) }, [places])
  useEffect(() => { map.current?.setPeople(people) }, [people])
  useEffect(() => { map.current?.setHere(spotFor(here, byId)) }, [here, byId])

  const block = plan.blocks.find((b) => b.id === at.block)
  const sel = pick && byId[pick]
  const who = people.filter((p) => p.place === pick)
  return (
    <div className="blockmap">
      <div className="bm-view" ref={box} />
      <nav className="bm-crumbs">
        <button className={at.level === 'world' ? 'on' : ''} onClick={() => { map.current?.zoomTo('world'); map.current?.pick(null) }}>Neighbourhood</button>
        {block && <button className={at.level === 'block' ? 'on' : ''} onClick={() => map.current?.zoomTo('block', block.id)}>{block.name}</button>}
        {at.level === 'place' && sel && <button className="on" onClick={() => map.current?.zoomTo('place', sel.id)}>{sel.name}</button>}
      </nav>
      {sel && (onGo || onOpen) && (
        <div className="bm-card">
          <b>{sel.name}</b>
          <span>{who.length ? who.map((p) => (p.you ? 'You' : p.name) + (p.room !== sel.name ? ` (${p.room})` : '')).join(', ') : 'Nobody is here'}</span>
          {onGo && spotFor(here, byId) !== sel.id && <button onClick={() => onGo(sel.id)}>Go</button>}
          {onOpen && places.some((p) => p.parent === sel.id) && <button onClick={() => onOpen(sel.id)}>Rooms</button>}
        </div>
      )}
      <div className="bm-help">Drag to move, right drag to turn, scroll to zoom</div>
      {failed && <div className="bm-failed">{failed}</div>}
      {children}
    </div>
  )
}
