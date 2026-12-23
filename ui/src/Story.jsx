import React, { useEffect, useMemo, useState } from 'react'
import { api } from './api.js'
import { MediaStrip } from './Media.jsx'

// The story so far. Scenes: every scene, by day, and what was said. Journals: one character's
// diary, weekly chapters and off-screen days, newest first.

const KIND = { diary: 'Journal', story: 'Chapter', event: 'Their day' }

function Scenes({ world, names, places, players }) {
  const [list, setList] = useState([])
  const [open, setOpen] = useState(null)
  const [rows, setRows] = useState([])
  const [q, setQ] = useState('')
  useEffect(() => { api.storyScenes(world).then(setList).catch(() => {}) }, [world])
  useEffect(() => { if (open) api.storyScene(world, open).then((r) => setRows(r.rows)).catch(() => setRows([])) }, [open])
  const days = useMemo(() => {
    const by = {}
    list.filter((s) => !q || `${places[s.location] || s.location} ${(s.present || []).map((p) => names[p] || p).join(' ')} ${s.started}`.toLowerCase().includes(q.toLowerCase()))
      .forEach((s) => { const d = (s.started || '').slice(0, 10); (by[d] = by[d] || []).push(s) })
    return Object.entries(by)
  }, [list, q, names, places])
  return (
    <div className="story-body">
      <aside className="ed-list">
        <input placeholder="Search scenes" value={q} onChange={(e) => setQ(e.target.value)} />
        <div className="ed-items">
          {days.map(([d, ss]) => (
            <div key={d}>
              <div className="story-day">{d ? new Date(d + 'T12:00').toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' }) : 'Undated'}</div>
              {ss.map((s) => (
                <button key={s.id} className={`ed-item ${open === s.id ? 'on' : ''}`} onClick={() => setOpen(s.id)}>
                  <span>{places[s.location] || s.location}
                    {s.kind === 'offscreen' && <em className="muted"> · while you were away</em>}
                    {s.arc && <em className="muted"> · story</em>}</span>
                  <span className="muted">{(s.started || '').slice(11, 16)}</span>
                </button>
              ))}
            </div>
          ))}
        </div>
      </aside>
      <div className="story-read">
        {!open && <div className="muted">Pick a scene.</div>}
        {rows.map((r, i) => r.speaker === '_world'
          ? <div key={i} className="line world">{r.text}</div>
          : (
            <div key={i} className="story-line">
              <span className="who">{names[r.speaker] || r.speaker}</span>
              <span className={players.has(r.speaker) ? 'you-text' : 'voice'}>{r.text}</span>
            </div>
          ))}
      </div>
    </div>
  )
}

function Journals({ world, chars }) {
  const keepers = chars.filter((c) => !c.controlled_by && c.own_time !== 'off')
  const [who, setWho] = useState(keepers.find((c) => c.own_time === 'full')?.id || keepers[0]?.id || '')
  const [entries, setEntries] = useState([])
  const [kind, setKind] = useState('')
  useEffect(() => { if (!who && keepers.length) setWho(keepers.find((c) => c.own_time === 'full')?.id || keepers[0].id) }, [keepers.length])
  useEffect(() => { if (who) api.journal(world, who).then((r) => setEntries(r.entries)).catch(() => setEntries([])) }, [world, who])
  const shown = entries.filter((e) => !kind || e.kind === kind)
  return (
    <div className="journal-body">
      <div className="mem-tools">
        <select value={who} onChange={(e) => setWho(e.target.value)}>
          {keepers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <select value={kind} onChange={(e) => setKind(e.target.value)}>
          <option value="">Everything</option>
          <option value="diary">Journal</option>
          <option value="story">Chapters</option>
          <option value="event">Their days</option>
        </select>
        <span className="muted">{shown.length} entries</span>
      </div>
      <div className="mem-list">
        {shown.length === 0 && <div className="muted">Nothing yet. Journals are written after 10 pm, world time, when the room is quiet.</div>}
        {shown.map((e) => (
          <article key={e.id} className={`entry k-${e.kind}`}>
            <div className="entry-head">
              <span className="chip">{KIND[e.kind] || e.kind}</span>
              <span className="muted">{(e.journal || e.chapter || e.at || '').slice(0, 10)}{e.how === 'imported' ? ' · from Kairos' : ''}</span>
            </div>
            <div className="entry-text">{e.text}</div>
          </article>
        ))}
      </div>
    </div>
  )
}

function Arcs({ world, chars, onPlay, onEdit }) {
  const [data, setData] = useState(null)
  const [form, setForm] = useState(null)
  const [err, setErr] = useState('')
  const load = () => api.arcs(world).then(setData).catch((e) => setErr(e.message))
  useEffect(() => { load() }, [world])
  const run = async (fn) => { setErr(''); try { await fn(); await load() } catch (e) { setErr(e.message) } }
  const voiced = chars.filter((c) => !c.controlled_by)
  return (
    <div className="journal-body">
      <div className="mem-tools">
        <span className="muted">Arcs give a world a shape. Characters are nudged toward the next beat; beats are marked
          done when a scene makes them happen, or by you.</span>
        {!form && <button onClick={() => setForm({ template: 'man-in-a-hole', protagonist: voiced[0]?.id || '', premise: '', name: '' })}>New arc</button>}
      </div>
      {err && <div className="err" onClick={() => setErr('')}>{err}</div>}
      {form && data && (
        <div className="arc-form">
          <label>Shape
            <select value={form.template} onChange={(e) => setForm({ ...form, template: e.target.value })}>
              {data.templates.map((t) => <option key={t.id} value={t.id}>{t.name} ({t.shape})</option>)}
            </select>
          </label>
          <label>About
            <select value={form.protagonist} onChange={(e) => setForm({ ...form, protagonist: e.target.value })}>
              {voiced.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </label>
          <label>Name <input value={form.name} placeholder="optional" onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
          <label className="wide">Premise <textarea rows={2} value={form.premise} onChange={(e) => setForm({ ...form, premise: e.target.value })} /></label>
          <div className="row-inline">
            <button className="primary" onClick={() => run(async () => { await api.newArc(world, form); setForm(null) })}>Start arc</button>
            <button onClick={() => setForm(null)}>Cancel</button>
          </div>
        </div>
      )}
      <div className="mem-list">
        {data && data.arcs.length === 0 && <div className="muted">No arcs in this world yet. Make one, and press Play to watch it unfold in the chat.</div>}
        {data?.arcs.map((a) => (
          <article key={a.id} className="arc">
            <div className="entry-head">
              <b>{a.name}</b>
              <span className="chip">{data.templates.find((t) => t.id === a.template)?.name || a.template}</span>
              <span className="chip">{a.status}</span>
              {a.protagonist && <span className="muted">about {chars.find((c) => c.id === a.protagonist)?.name || a.protagonist}</span>}
              <span className="grow" />
              {onEdit && <button onClick={() => onEdit(a.id)}>Edit</button>}
              {onPlay && <button className="primary play-btn" onClick={() => onPlay(a.id)} title="Jump the chat to the start of this story and play it">▶ Play</button>}
            </div>
            {a.premise && <div className="entry-text">{a.premise}</div>}
            <ol className="beats">
              {a.beats.map((b, i) => (
                <li key={i} className={b.done ? 'done' : i === a.current ? 'now' : ''}>
                  <div><b>{b.title}</b> <span className="muted">{b.goal}</span></div>
                  <span className="beat-act">
                    {b.done && <span className="muted">{String(b.done).slice(0, 16).replace('T', ' ')}</span>}
                    {i === a.current && <button onClick={() => run(() => api.markBeat(world, a.id, i, true))}>Mark done</button>}
                    {b.done && <button onClick={() => run(() => api.markBeat(world, a.id, i, false))}>Not yet</button>}
                  </span>
                  <MediaStrip world={world} beat={`${a.id}:${i}`} small />
                </li>
              ))}
            </ol>
          </article>
        ))}
      </div>
    </div>
  )
}

export default function Story({ world, onClose, onPlay, onEdit }) {
  const [tab, setTab] = useState(new URLSearchParams(location.search).get('tab') || 'journals')
  const [chars, setChars] = useState([])
  const [locs, setLocs] = useState([])
  useEffect(() => {
    api.list(world, 'character').then(setChars).catch(() => {})
    api.list(world, 'location').then(setLocs).catch(() => {})
  }, [world])
  const names = Object.fromEntries(chars.map((c) => [c.id, c.name]))
  const places = Object.fromEntries(locs.map((l) => [l.id, l.name]))
  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="win app-win ed-win">
        <div className="win-title">
          Story
          <span className="crumbs">
            <button className={tab === 'journals' ? 'on' : ''} onClick={() => setTab('journals')}>Journals and chapters</button>
            <button className={tab === 'scenes' ? 'on' : ''} onClick={() => setTab('scenes')}>Scenes</button>
            <button className={tab === 'arcs' ? 'on' : ''} onClick={() => setTab('arcs')}>Arcs</button>
          </span>
          <button className="x" onClick={onClose} title="Close">×</button>
        </div>
        {tab === 'arcs' && <Arcs world={world} chars={chars} onPlay={onPlay} onEdit={onEdit} />}
        {tab === 'scenes' && <Scenes world={world} names={names} places={places} players={new Set(chars.filter((c) => c.controlled_by).map((c) => c.id))} />}
        {tab === 'journals' && <Journals world={world} chars={chars} />}
      </section>
    </div>
  )
}
