import React, { useEffect, useMemo, useState } from 'react'
import { api } from './api.js'

// Relationships run both ways: what A feels about B and what B feels about A are two records
// that can disagree. Pick a person; each row shows them and one other, both directions,
// editable. A small web at the top shows everyone, line weight by warmth.

const NUMS = ['warmth', 'trust', 'familiarity']

function Side({ rel, onChange }) {
  const r = rel || {}
  return (
    <div className="rel-side">
      <input className="rel-label" value={r.label || ''} placeholder="label (friend, partner...)"
             onChange={(e) => onChange({ ...r, label: e.target.value })} />
      {NUMS.map((n) => (
        <label key={n} className="rel-num" title={n}>
          <span>{n}</span>
          <input type="range" min="0" max="100" value={r[n] ?? 50} onChange={(e) => onChange({ ...r, [n]: Number(e.target.value) })} />
          <b>{r[n] ?? 50}</b>
        </label>
      ))}
      <textarea rows={2} value={r.view || ''} placeholder="how they see them, in a line"
                onChange={(e) => onChange({ ...r, view: e.target.value })} />
    </div>
  )
}

function Web({ chars, focus, onPick }) {
  const n = chars.length
  const pos = Object.fromEntries(chars.map((c, i) => {
    const a = (i / Math.max(1, n)) * Math.PI * 2 - Math.PI / 2
    return [c.id, { x: 50 + 38 * Math.cos(a), y: 50 + 38 * Math.sin(a) }]
  }))
  const lines = []
  chars.forEach((c) => Object.entries(c.relationships || {}).forEach(([o, r]) => {
    if (pos[o]) lines.push({ a: c.id, b: o, w: r.warmth ?? 50 })
  }))
  return (
    <svg className="rel-web" viewBox="0 0 100 100">
      {lines.map((l, i) => {
        const A = pos[l.a], B = pos[l.b]
        // Offset each direction a little, so A->B and B->A are both visible.
        const dx = (B.y - A.y) * 0.02, dy = (A.x - B.x) * 0.02
        const on = l.a === focus || l.b === focus
        return <line key={i} x1={A.x + dx} y1={A.y + dy} x2={B.x + dx} y2={B.y + dy}
                     style={{ strokeWidth: 0.15 + l.w / 110, opacity: on ? 0.85 : 0.2 }} />
      })}
      {chars.map((c) => (
        <g key={c.id} onClick={() => onPick(c.id)} style={{ cursor: 'pointer' }}>
          <circle cx={pos[c.id].x} cy={pos[c.id].y} r={c.id === focus ? 6 : 4.5} className={c.id === focus ? 'on' : ''} />
          <text x={pos[c.id].x} y={pos[c.id].y + 9.5} textAnchor="middle">{c.name}</text>
        </g>
      ))}
    </svg>
  )
}

export default function Relationships({ world, onClose, onChanged }) {
  const [chars, setChars] = useState([])
  const [focus, setFocus] = useState(null)
  const [dirty, setDirty] = useState({})     // id -> edited character
  const [err, setErr] = useState('')
  const [msg, setMsg] = useState('')

  const load = () => api.list(world, 'character').then((cs) => {
    setChars(cs); setDirty({})
    setFocus((f) => f || cs.find((c) => c.role === 'companion')?.id || cs[0]?.id)
  }).catch((e) => setErr(e.message))
  useEffect(() => { load() }, [world])

  const byId = useMemo(() => Object.fromEntries(chars.map((c) => [c.id, dirty[c.id] || c])), [chars, dirty])
  const me = byId[focus]
  const others = chars.filter((c) => c.id !== focus)

  const setRel = (from, to, rel) => {
    const c = byId[from]
    setDirty((d) => ({ ...d, [from]: { ...c, relationships: { ...(c.relationships || {}), [to]: rel } } }))
  }
  const unlink = (from, to) => {
    const c = byId[from]
    const rels = { ...(c.relationships || {}) }
    delete rels[to]
    setDirty((d) => ({ ...d, [from]: { ...c, relationships: rels } }))
  }

  const save = async () => {
    setErr(''); setMsg('')
    try {
      for (const c of Object.values(dirty)) await api.put(world, 'character', c.id, c)
      setMsg(`Saved ${Object.keys(dirty).length} change(s).`)
      await load(); onChanged?.()
    } catch (e) { setErr(e.message) }
  }

  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="win app-win ed-win">
        <div className="win-title">
          Relationships
          <select value={focus || ''} onChange={(e) => setFocus(e.target.value)}>
            {chars.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          {Object.keys(dirty).length > 0 && <button className="primary small" onClick={save}>Save changes</button>}
          <button className="x" onClick={onClose} title="Close">×</button>
        </div>
        {err && <div className="err" onClick={() => setErr('')}>{err}</div>}
        {msg && <div className="ok-note">{msg}</div>}
        <div className="rel-body">
          <Web chars={Object.values(byId)} focus={focus} onPick={setFocus} />
          <div className="rel-list">
            {me && others.map((o) => {
              const ab = me.relationships?.[o.id]
              const ba = byId[o.id]?.relationships?.[me.id]
              return (
                <div key={o.id} className="rel-row">
                  <div className="rel-head">
                    <b>{me.name}</b> and <b>{o.name}</b>
                    {!ab && !ba && <span className="muted"> haven't met</span>}
                  </div>
                  <div className="rel-pair">
                    <div>
                      <div className="rel-dir">{me.name} about {o.name}
                        {ab ? <button className="link" onClick={() => unlink(me.id, o.id)}>remove</button>
                          : <button className="link" onClick={() => setRel(me.id, o.id, { label: '', warmth: 50, trust: 50, familiarity: 10 })}>add</button>}
                      </div>
                      {ab && <Side rel={ab} onChange={(r) => setRel(me.id, o.id, r)} />}
                    </div>
                    <div>
                      <div className="rel-dir">{o.name} about {me.name}
                        {ba ? <button className="link" onClick={() => unlink(o.id, me.id)}>remove</button>
                          : <button className="link" onClick={() => setRel(o.id, me.id, { label: '', warmth: 50, trust: 50, familiarity: 10 })}>add</button>}
                      </div>
                      {ba && <Side rel={ba} onChange={(r) => setRel(o.id, me.id, r)} />}
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </section>
    </div>
  )
}
