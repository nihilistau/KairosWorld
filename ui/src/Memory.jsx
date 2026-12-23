import React, { useEffect, useMemo, useState } from 'react'
import { api } from './api.js'

const KINDS = ['fact', 'preference', 'feeling', 'event', 'relationship', 'self', 'diary', 'scene', 'story', 'quote']
const HOW = { saw: 'saw it', told: 'was told', inferred: 'worked it out', imported: 'from Kairos', user: 'you added' }

const nameOf = (id) => id ? id.charAt(0).toUpperCase() + id.slice(1).replace(/-/g, ' ') : ''

function Row({ m, onEdit, onForget, onHistory, picked, onPick, onRestore }) {
  return (
    <div className={`mem ${m.retired_by ? 'retired' : ''} ${m.faded && !m.retired_by ? 'faded' : ''}`}>
      <div className="mem-text">
        {!m.retired_by && <input type="checkbox" checked={picked} onChange={(e) => onPick(m.id, e.target.checked)} />}
        {m.summary && <b>Life so far: </b>}{m.text}
      </div>
      <div className="mem-meta">
        {m.tier === 'short' && <span className="chip today" title="Short-term: becomes long-term at 10 pm or when the gateway stops">today</span>}
        <span className="chip">{m.kind}</span>
        {!m.retired_by && m.strength !== undefined && (
          <span className="strength" title={`How strongly it's held: ${Math.round(m.strength * 100)}%${m.faded ? ' (faded: no longer comes to mind by itself)' : ''}`}>
            <i style={{ width: `${Math.round(m.strength * 100)}%` }} /></span>
        )}
        <span className="imp" title="importance">{'●'.repeat(m.importance || 2)}{'○'.repeat(5 - (m.importance || 2))}</span>
        <span>{m.how === 'told' && m.by ? `told by ${nameOf(m.by)}` : (HOW[m.how] || m.how)}</span>
        {m.about?.length > 0 && <span>about {m.about.join(', ')}</span>}
        <span>{(m.at || '').slice(0, 10)}</span>
        {m.private && <span className="chip">private</span>}
        {m.retired_by && <span className="chip">replaced</span>}
        <span className="mem-actions">
          {m.retires && <button onClick={() => onHistory(m)}>history</button>}
          {!m.retired_by && <button onClick={() => onEdit(m)}>edit</button>}
          {!m.retired_by && <button onClick={() => onForget(m)}>forget</button>}
          {m.put_away && <button onClick={() => onRestore(m)}>bring back</button>}
        </span>
      </div>
    </div>
  )
}

export default function Memory({ world, people, away = [], onClose }) {
  // Everyone's memories, not just who is here: the people with you first.
  const voiced = [...people.filter((p) => !p.you), ...away]
  const [who, setWho] = useState(voiced[0]?.id || '')
  const [data, setData] = useState(null)
  const [q, setQ] = useState('')
  const [kind, setKind] = useState('')
  const [retired, setRetired] = useState(false)
  const [editing, setEditing] = useState(null)   // {id?, text, kind, importance}
  const [history, setHistory] = useState(null)
  const [status, setStatus] = useState(null)
  const [err, setErr] = useState('')
  const [picked, setPicked] = useState(new Set())
  const [todayOnly, setTodayOnly] = useState(false)
  const [note, setNote] = useState('')

  const load = () => who && api.memories(world, who, retired).then(setData).catch((e) => setErr(e.message))
  useEffect(() => { load(); setPicked(new Set()) }, [world, who, retired])
  useEffect(() => { api.memoryStatus(world).then(setStatus).catch(() => {}) }, [world, data])

  const shown = useMemo(() => {
    const words = q.toLowerCase().split(/\s+/).filter(Boolean)
    return (data?.memories || []).filter((m) =>
      (!kind || m.kind === kind) && (!todayOnly || m.tier === 'short') && words.every((w) => m.text.toLowerCase().includes(w)))
  }, [data, q, kind, todayOnly])

  const bulk = async (body, done) => {
    setErr('')
    try {
      const r = await api.memoriesBulk(world, who, body)
      setPicked(new Set()); setNote(`${done} ${r.done}.`); load()
    } catch (e) { setErr(e.message) }
  }
  const sleepOnIt = async () => {
    setErr(''); setNote('Sleeping on it… (the model sums up today)')
    try {
      const r = await api.consolidate(world, localStorage.getItem('kw-user') || '')
      const mine = r.done?.[who]
      setNote(mine ? `Today's ${mine.from} notes became ${mine.kept} long-term memories.` : 'Nothing from today to sleep on.')
      load()
    } catch (e) { setErr(e.message); setNote('') }
  }

  const save = async () => {
    try {
      if (editing.id) await api.reviseMemory(world, who, editing.id, { text: editing.text, importance: Number(editing.importance) })
      else await api.addMemory(world, who, { text: editing.text, kind: editing.kind, importance: Number(editing.importance) })
      setEditing(null)
      load()
    } catch (e) { setErr(e.message) }
  }
  const forget = async (m) => {
    const reason = window.prompt('Forget this memory? It stays in her history. Why (optional):', '')
    if (reason === null) return
    try { await api.forgetMemory(world, who, m.id, reason); load() } catch (e) { setErr(e.message) }
  }
  const showHistory = async (m) => {
    try { setHistory((await api.memoryHistory(world, who, m.id)).history) } catch (e) { setErr(e.message) }
  }

  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="win app-win">
        <div className="win-title">
          <span>Memory</span>
          <select value={who} onChange={(e) => setWho(e.target.value)}>
            {voiced.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
          {data && <span className="muted">{data.live} memories</span>}
          {status && status.pending_lines > 0 && (
            <span className="muted" title="Scenes the background reader hasn't read yet">
              · {status.pending_lines} lines still to read
            </span>
          )}
          <button className="x" onClick={onClose} title="Close">×</button>
        </div>
        <div className="mem-tools">
          <input placeholder="Search" value={q} onChange={(e) => setQ(e.target.value)} />
          <select value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="">every kind</option>
            {KINDS.map((k) => <option key={k} value={k}>{k}</option>)}
          </select>
          <label><input type="checkbox" checked={retired} onChange={(e) => setRetired(e.target.checked)} /> show replaced</label>
          <label><input type="checkbox" checked={todayOnly} onChange={(e) => setTodayOnly(e.target.checked)} /> today only</label>
          <button onClick={() => setEditing({ text: '', kind: 'fact', importance: 3 })}>Add</button>
        </div>
        <div className="mem-tools">
          {data && <span className="muted">{data.short || 0} from today · {data.faded || 0} faded</span>}
          <button onClick={sleepOnIt} title="Turn today's notes into long-term memories now (it also happens at 10 pm and when the gateway stops)">Sleep on it</button>
          {data?.faded > 0 && <button onClick={() => bulk({ action: 'forget', faded: true, reason: 'faded' }, 'Put away')}>Put away faded ({data.faded})</button>}
          {picked.size > 0 && <button onClick={() => bulk({ action: 'forget', ids: [...picked], reason: 'put away' }, 'Put away')}>Put away selected ({picked.size})</button>}
          {picked.size > 0 && <button onClick={() => setPicked(new Set())}>Clear selection</button>}
          {shown.length > 0 && <button onClick={() => setPicked(new Set(shown.filter((m) => !m.retired_by).map((m) => m.id)))}>Select shown</button>}
          {note && <span className="ok-inline">{note}</span>}
        </div>
        {err && <div className="err" onClick={() => setErr('')}>{err}</div>}
        {editing && (
          <div className="mem-edit">
            <textarea rows={3} value={editing.text} onChange={(e) => setEditing({ ...editing, text: e.target.value })} />
            {!editing.id && (
              <select value={editing.kind} onChange={(e) => setEditing({ ...editing, kind: e.target.value })}>
                {KINDS.map((k) => <option key={k} value={k}>{k}</option>)}
              </select>
            )}
            <label>importance <input type="number" min="1" max="5" value={editing.importance}
                   onChange={(e) => setEditing({ ...editing, importance: e.target.value })} /></label>
            <button onClick={save} disabled={!editing.text.trim()}>Save</button>
            <button onClick={() => setEditing(null)}>Cancel</button>
          </div>
        )}
        {history && (
          <div className="mem-history">
            <div className="muted">How this memory changed, newest first <button onClick={() => setHistory(null)}>close</button></div>
            {history.map((h) => <div key={h.id} className="mem-h"><b>{(h.at || '').slice(0, 10)}</b> {h.text}</div>)}
          </div>
        )}
        <div className="mem-list">
          {shown.map((m) => <Row key={m.id} m={m} onHistory={showHistory} onForget={forget}
                                 picked={picked.has(m.id)}
                                 onPick={(id, on) => setPicked((s) => { const n = new Set(s); on ? n.add(id) : n.delete(id); return n })}
                                 onRestore={(x) => bulk({ action: 'restore', ids: [x.id] }, 'Brought back')}
                                 onEdit={(x) => setEditing({ id: x.id, text: x.text, importance: x.importance || 2 })} />)}
          {data && shown.length === 0 && <div className="hint">Nothing here yet.</div>}
        </div>
      </section>
    </div>
  )
}
