import React, { useEffect, useMemo, useState } from 'react'
import { api } from '../api.js'

// Everything there is to add to a place, and what the people here can change into, as pictures to
// click. A click only asks in words, exactly as if they had been typed, so it is checked and can be
// taken back like anything else.

const COLOURS = [['', 'As it is'], ['white', '#e9e6e2'], ['black', '#17161a'], ['grey', '#77757a'], ['red', '#b3201f'], ['burgundy', '#5b1426'], ['pink', '#df7fa6'], ['orange', '#d9691d'], ['yellow', '#e3bf2e'], ['sage', '#8f9f82'], ['green', '#2f7d3b'], ['teal', '#17716f'], ['sky blue', '#79b3dd'], ['navy', '#17223f'], ['purple', '#6a2f95'], ['cream', '#e5d9bd'], ['brown', '#5f3f2a']]
const an = (s) => (/^[aeiou]/i.test(s) ? 'an ' : 'a ') + s

/** "a hairbrush" in red is "a red hairbrush"; "candles" are "red candles". */
export function tinted(what, ...words) {
  const w = words.filter(Boolean).join(' '), m = /^(?:an? )(.*)$/.exec(what)
  if (!w) return what
  if (what === 'a little black dress') return words[0] && words[0] !== 'black' ? `a little ${w} dress` : `a little black ${words[1] ? words[1] + ' ' : ''}dress`
  return m ? an(`${w} ${m[1]}`) : `${w} ${what}`
}

export function Browse({ world, here, look, asking, onAsk, onClose }) {
  const [list, setList] = useState(null), [shelf, setShelf] = useState('furniture'), [colour, setColour] = useState(''), [fabric, setFabric] = useState(''), [find, setFind] = useState(''), [error, setError] = useState('')
  useEffect(() => { api.wishList(world).then(setList).catch((e) => setError(e.message)) }, [world])
  const people = here.filter((p) => list?.outfits[p.id]?.length)
  const who = shelf.startsWith('wear:') && people.find((p) => `wear:${p.id}` === shelf)
  const q = find.trim().toLowerCase()
  const things = useMemo(() => {
    if (!list) return []
    const all = list.things.flatMap((g) => g.things.map((t) => ({ ...t, group: g.name })))
    return q ? all.filter((t) => `${t.name} ${t.group}`.toLowerCase().includes(q)) : list.things.find((g) => g.id === shelf)?.things || []
  }, [list, shelf, q])
  useEffect(() => { if (shelf.startsWith('wear:') && list && !who) setShelf('furniture') }, [who, shelf, list])
  return (
    <aside className="pl-browse" aria-label="Browse" onKeyDown={(e) => { if (e.key === 'Escape') onClose() }}>
      <header>
        <input value={find} onChange={(e) => setFind(e.target.value)} placeholder="Find a thing" aria-label="Find a thing" />
        <button className="x" onClick={onClose} title="Close (B)">×</button>
      </header>
      {error && <p className="none">{error}</p>}
      {list && <nav>
        {people.map((p) => <button key={p.id} className={!q && shelf === `wear:${p.id}` ? 'on' : ''} onClick={() => { setFind(''); setShelf(`wear:${p.id}`) }}>{p.you ? 'Your clothes' : `${p.name}’s clothes`}</button>)}
        {list.things.map((g) => <button key={g.id} className={!q && shelf === g.id ? 'on' : ''} onClick={() => { setFind(''); setShelf(g.id) }}>{g.name}</button>)}
      </nav>}
      <div className="swatches" role="group" aria-label="Colour">
        {COLOURS.map(([n, c]) => <button key={n} aria-pressed={colour === n} className={n ? '' : 'own'} style={n ? { background: c } : undefined} title={n || c} aria-label={n || c} onClick={() => setColour(n)} />)}
      </div>
      {who && !q && <div className="fabrics" role="group" aria-label="Fabric">{['', ...list.fabrics].map((f) => <button key={f} aria-pressed={fabric === f} onClick={() => setFabric(f)}>{f || 'its own cloth'}</button>)}</div>}
      <div className={`grid ${who && !q ? 'wear' : ''} ${asking ? 'busy' : ''}`}>
        {who && !q ? <>
          <button disabled={asking} onClick={() => onAsk(`put ${who.you ? 'me' : who.name} back in ${who.you ? 'my' : 'their'} own clothes`)}><span className="back">↺</span><small>own clothes</small></button>
          {list.outfits[who.id].map((o) => <button key={o.id} disabled={asking} className={look?.outfits?.[who.id]?.outfit === o.id ? 'on' : ''} onClick={() => onAsk(`put ${who.you ? 'me' : who.name} in ${tinted(o.ask, colour, fabric)}`)}>
            {o.picture ? <img src={o.picture} alt="" loading="lazy" /> : <span className="back" />}<small>{o.name}</small></button>)}
        </> : things.map((t) => <button key={t.id} disabled={asking} title={`Put ${t.ask.slice(4)} here`} onClick={() => onAsk(`add ${tinted(t.ask.slice(4), colour)}`)}>
          <img src={`${import.meta.env.BASE_URL}things/${t.id}.webp`} alt="" loading="lazy" onError={(e) => { e.target.style.visibility = 'hidden' }} /><small>{t.name}</small></button>)}
        {list && !who && !things.length && <p className="none">Nothing by that name.</p>}
      </div>
    </aside>
  )
}
