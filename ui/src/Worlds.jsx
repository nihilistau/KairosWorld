import React, { useEffect, useRef, useState } from 'react'
import { api, slug } from './api.js'

// Worlds and the people who play them. Make, export and import worlds; see a world's recent
// changes and undo the last one; add or edit user profiles (who plays which character, on which
// model) and switch who is playing.

function ProfileForm({ initial, worlds, models, onSaved, onCancel }) {
  const [p, setP] = useState(initial)
  const [chars, setChars] = useState([])
  const [err, setErr] = useState('')
  useEffect(() => {
    if (p.world) api.list(p.world, 'character').then(setChars).catch(() => setChars([]))
  }, [p.world])
  const save = async () => {
    try {
      const name = initial.name || slug(p.display_name)
      if (!name) throw new Error('Give the profile a name.')
      await api.putProfile(name, { ...p, name })
      onSaved(name)
    } catch (e) { setErr(e.message) }
  }
  return (
    <div className="prof-form">
      {err && <div className="err" onClick={() => setErr('')}>{err}</div>}
      <label>Name <input value={p.display_name || ''} onChange={(e) => setP({ ...p, display_name: e.target.value })} /></label>
      <label>World
        <select value={p.world || ''} onChange={(e) => setP({ ...p, world: e.target.value, character: '' })}>
          <option value="">(pick)</option>
          {worlds.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
        </select>
      </label>
      <label>Plays
        <select value={p.character || ''} onChange={(e) => setP({ ...p, character: e.target.value })}>
          <option value="">(pick)</option>
          {chars.map((c) => <option key={c.id} value={c.id}>{c.name}{c.controlled_by && c.controlled_by !== initial.name ? ` (played by ${c.controlled_by})` : ''}</option>)}
        </select>
      </label>
      <label>Model
        <select value={p.model || 'local'} onChange={(e) => setP({ ...p, model: e.target.value })}>
          {models.map((m) => <option key={m} value={m}>{m}</option>)}
        </select>
      </label>
      <div className="row-inline">
        <button className="primary" onClick={save}>Save profile</button>
        <button onClick={onCancel}>Cancel</button>
      </div>
      <div className="muted">The character a profile plays is never voiced by the model.</div>
    </div>
  )
}

export default function Worlds({ world, user, onClose, onUser, onChanged }) {
  const [worlds, setWorlds] = useState([])
  const [profiles, setProfiles] = useState(null)
  const [hist, setHist] = useState([])
  const [editing, setEditing] = useState(null)
  const [nw, setNw] = useState('')
  const [err, setErr] = useState('')
  const [msg, setMsg] = useState('')
  const worldFile = useRef(null)
  const packFile = useRef(null)

  const load = () => Promise.all([api.worlds(), api.profiles(), world ? api.history(world) : []])
    .then(([w, p, h]) => { setWorlds(w); setProfiles(p); setHist(h) }).catch((e) => setErr(e.message))
  useEffect(() => { load() }, [world])

  const run = async (fn) => { setErr(''); setMsg(''); try { await fn(); await load(); onChanged?.() } catch (e) { setErr(e.message) } }

  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="win app-win ed-win">
        <div className="win-title">
          Worlds and profiles
          <button className="x" onClick={onClose} title="Close">×</button>
        </div>
        {err && <div className="err" onClick={() => setErr('')}>{err}</div>}
        {msg && <div className="ok-note">{msg}</div>}
        <div className="worlds-body">
          <section>
            <h3>Worlds</h3>
            {worlds.map((w) => (
              <div key={w.id} className={`world-row ${w.id === world ? 'on' : ''}`}>
                <div>
                  <b>{w.name}</b> <span className="muted">{w.id}</span>
                  <div className="muted">{Object.entries(w.counts || {}).map(([k, v]) => `${v} ${k}`).join(', ')}{w.ok ? '' : ' (has problems)'}</div>
                </div>
                <a className="btn" href={api.exportWorldUrl(w.id)} download>Export</a>
              </div>
            ))}
            <div className="row-inline">
              <input value={nw} placeholder="New world's name" onChange={(e) => setNw(e.target.value)} />
              <button disabled={!nw} onClick={() => run(async () => { const r = await api.newWorld(slug(nw), nw); setNw(''); setMsg(`Made ${r.world}. Add places and people in the editors, and a profile to play it.`) })}>Make world</button>
            </div>
            <div className="row-inline">
              <button onClick={() => worldFile.current?.click()}>Import a world…</button>
              <input ref={worldFile} type="file" accept=".kwpack,.zip" hidden
                     onChange={(e) => e.target.files[0] && run(async () => { const r = await api.importWorld(e.target.files[0]); setMsg(`Imported as ${r.world} (${r.files} files).`) })} />
              {world && <button onClick={() => packFile.current?.click()}>Import a pack into this world…</button>}
              <input ref={packFile} type="file" accept=".kwpack,.zip" hidden
                     onChange={(e) => e.target.files[0] && run(async () => {
                       const r = await api.importPack(world, e.target.files[0])
                       setMsg(`Added ${r.added.map((a) => a.id).join(', ')}.${Object.keys(r.renamed).length ? ` Renamed: ${Object.entries(r.renamed).map(([a, b]) => `${a} to ${b}`).join(', ')}.` : ''}${r.dropped.length ? ` Left out ${r.dropped.length} link(s).` : ''}`)
                     })} />
            </div>
          </section>

          <section>
            <h3>Who's playing</h3>
            {profiles?.users?.map((u) => (
              <div key={u.name} className={`world-row ${u.name === user ? 'on' : ''}`}>
                <div>
                  <b>{u.display_name}</b> <span className="muted">plays {u.character} in {u.world}, on {u.model}</span>
                </div>
                <span className="row-inline">
                  {u.name !== user && <button onClick={() => onUser(u.name)}>Play</button>}
                  <button onClick={() => setEditing(u)}>Edit</button>
                </span>
              </div>
            ))}
            {!editing && <button onClick={() => setEditing({ display_name: '', world: world, character: '', model: 'local' })}>Add a profile</button>}
            {editing && (
              <ProfileForm initial={editing} worlds={worlds} models={profiles?.models || ['local']}
                           onSaved={(name) => { setEditing(null); setMsg(`Saved profile ${name}.`); load(); onChanged?.() }}
                           onCancel={() => setEditing(null)} />
            )}
          </section>

          {world && (
            <section className="wide">
              <h3>Recent changes in this world</h3>
              <button onClick={() => run(async () => { const r = await api.undo(world); setMsg(`Undid: ${r.undone.op} ${r.undone.kind} ${r.undone.id}.`) })}>Undo the last change</button>
              <div className="hist">
                {hist.map((h, i) => (
                  <div key={i} className="hist-row">
                    <span className="muted">{(h.at || '').replace('T', ' ').slice(0, 16)}</span>
                    <span>{h.op} {h.kind} <b>{h.id}</b></span>
                    <span className="muted">by {h.by}</span>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      </section>
    </div>
  )
}
