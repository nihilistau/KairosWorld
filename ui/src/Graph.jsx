import React, { useEffect, useMemo, useState } from 'react'
import { api } from './api.js'

// The world's truth, as facts: subject, relation, object. Filter to what one character knows,
// and see how they know it (common knowledge, saw it, were told). Click a name to focus on it.

const KNOWN = { common: 'everyone knows', saw: 'saw it', told: 'was told' }

export default function Graph({ world, people, onClose }) {
  const [data, setData] = useState(null)
  const [who, setWho] = useState('')
  const [focus, setFocus] = useState('')
  const [q, setQ] = useState('')
  const [chars, setChars] = useState([])
  const [err, setErr] = useState('')

  useEffect(() => { api.list(world, 'character').then(setChars).catch(() => {}) }, [world])
  useEffect(() => { api.graph(world, who).then(setData).catch((e) => setErr(e.message)) }, [world, who])

  const name = (id) => data?.names?.[id] || id
  const facts = useMemo(() => (data?.facts || []).filter((f) =>
    (!focus || f.s === focus || f.o === focus) &&
    (!q || `${name(f.s)} ${f.p} ${name(f.o)} ${f.text || ''}`.toLowerCase().includes(q.toLowerCase()))), [data, focus, q])

  const Ref = ({ id }) => data?.kinds?.[id]
    ? <button className={`kg-ref k-${data.kinds[id]}`} onClick={() => setFocus(id === focus ? '' : id)}>{name(id)}</button>
    : <span className="kg-val">{id}</span>

  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="win app-win">
        <div className="win-title">
          Knowledge graph
          <select value={who} onChange={(e) => setWho(e.target.value)}>
            <option value="">Everything that's true</option>
            {chars.filter((c) => !c.controlled_by).map((c) => <option key={c.id} value={c.id}>What {c.name} knows</option>)}
          </select>
          <span className="muted">{facts.length} facts</span>
          <button className="x" onClick={onClose} title="Close">×</button>
        </div>
        <div className="mem-tools">
          <input placeholder="Search facts" value={q} onChange={(e) => setQ(e.target.value)} />
          {focus && <button onClick={() => setFocus('')}>About {name(focus)} ×</button>}
        </div>
        {err && <div className="err">{err}</div>}
        <div className="mem-list">
          {facts.length === 0 && <div className="muted">No facts yet. They're written as scenes are read in the background.</div>}
          {facts.map((f) => (
            <div key={f.id} className="kg-fact">
              <div className="kg-triple"><Ref id={f.s} /> <span className="kg-p">{String(f.p).replace(/_/g, ' ')}</span> <Ref id={f.o} /></div>
              <div className="mem-meta">
                {f.text && <span>{f.text}</span>}
                {f.known && <span className="chip">{KNOWN[f.known]}</span>}
                {f.since && <span>{String(f.since).slice(0, 10)}</span>}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
