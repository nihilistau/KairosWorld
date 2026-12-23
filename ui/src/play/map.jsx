import React, { useState } from 'react'
import BlockMap from '../blockmap/BlockMap.jsx'

// The map inside 2.0: the miniature street blocks, with the rooms of the building you are in (or
// opened) listed beside it, each saying who is there. Picking either takes you there.
export default function PlayMap({ map, here, onGo, onClose }) {
  const places = map?.places || []
  const by = Object.fromEntries(places.map((p) => [p.id, p]))
  const [site, setSite] = useState(by[here]?.site || map?.site)
  const rooms = places.filter((p) => p.site === site && p.id !== site)
  const mins = by[site]?.minutes
  return (
    <section className="pl-map-in">
      <div className="pl-map-blocks"><BlockMap places={places} here={here} onGo={onGo} onOpen={setSite} onPick={(id) => id && setSite(by[id]?.site || id)} /></div>
      <aside>
        <header><h2>{by[site]?.name}</h2><button onClick={onClose} title="Close the map (M)">Close</button></header>
        {by[here]?.site !== site && mins > 0 && <p>{mins} minutes from here. The clock moves on.</p>}
        <div>
          {[by[site], ...rooms].filter(Boolean).map((p) => (
            <button key={p.id} className={p.id === here ? 'here' : ''} onClick={() => (p.id === here ? onClose() : onGo(p.id))}>
              <b>{p.id === site && rooms.length ? `${p.name}, outside` : p.name}</b>
              <span>{p.id === here ? 'You are here' : p.people.filter((x) => !x.you).map((x) => x.name).join(', ')}</span>
            </button>
          ))}
        </div>
      </aside>
    </section>
  )
}
