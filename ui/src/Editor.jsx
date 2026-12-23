import React, { useEffect, useMemo, useRef, useState } from 'react'
import { api, slug } from './api.js'
import { MediaStrip } from './Media.jsx'

// One editor for every kind of entity. A spec (below) says which fields a kind has and how to
// edit each; the server checks everything again when it saves, so the form never has to be
// clever. Each editor lists the kind on the left and edits one on the right, with New, Save,
// Delete (asks first), Export (a .kwpack) and Import.

const DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']

export const SPECS = {
  character: {
    title: 'Characters', one: 'character',
    fields: [
      { k: 'name', t: 'text', label: 'Name' },
      { k: 'aliases', t: 'list', label: 'Also called' },
      { k: 'pronouns', t: 'text', label: 'Pronouns' },
      { k: 'age', t: 'number', label: 'Age' },
      { k: 'role', t: 'select', label: 'Role', options: ['companion', 'user', 'cast', 'npc'] },
      { k: 'summary', t: 'area', label: 'Summary', rows: 2 },
      { k: 'traits', t: 'list', label: 'Traits' },
      { k: 'likes', t: 'list', label: 'Likes' },
      { k: 'dislikes', t: 'list', label: 'Dislikes' },
      { k: 'appearance', t: 'area', label: 'Looks', rows: 2 },
      { k: 'home', t: 'ref', of: 'location', label: 'Home' },
      { k: 'location', t: 'ref', of: 'location', label: 'Usually at' },
      { k: 'own_time', t: 'select', label: 'Own time', options: ['full', 'light', 'off'] },
      { k: 'autonomy', t: 'bool', label: 'Moves around on their own', dflt: true },
      { k: 'schedule', t: 'schedule', label: 'Schedule' },
      { k: 'notes', t: 'area', label: 'Notes', rows: 2 },
    ],
  },
  location: {
    title: 'Locations', one: 'place',
    fields: [
      { k: 'name', t: 'text', label: 'Name' },
      { k: 'aliases', t: 'list', label: 'Also called' },
      { k: 'kind', t: 'select', label: 'Kind', options: ['region', 'area', 'building', 'room', 'outdoor'] },
      { k: 'parent', t: 'ref', of: 'location', label: 'Inside' },
      { k: 'description', t: 'area', label: 'Description', rows: 3 },
      { k: 'connections', t: 'refs', of: 'location', label: 'Leads to' },
      { k: 'travel_minutes', t: 'travel', label: 'Travel minutes' },
      { k: 'map', t: 'map', label: 'Map spot' },
      { k: 'affords', t: 'list', label: 'What you can do here (sleep, eat, cook, wash, bath, swim, read, relax, outdoors, massage, chores, tinker, shop, study)' },
      { k: 'notes', t: 'area', label: 'Notes', rows: 2 },
    ],
  },
  item: {
    title: 'Objects', one: 'object',
    fields: [
      { k: 'name', t: 'text', label: 'Name' },
      { k: 'aliases', t: 'list', label: 'Also called' },
      { k: 'description', t: 'area', label: 'Description', rows: 3 },
      { k: 'at', t: 'ref', of: 'location', label: 'Where it is' },
      { k: 'held_by', t: 'ref', of: 'character', label: 'Who has it' },
      { k: 'notes', t: 'area', label: 'Notes', rows: 2 },
    ],
  },
  event: {
    title: 'Events', one: 'event',
    fields: [
      { k: 'name', t: 'text', label: 'Name' },
      { k: 'when', t: 'datetime', label: 'When' },
      { k: 'until', t: 'datetime', label: 'Until' },
      { k: 'where', t: 'ref', of: 'location', label: 'Where' },
      { k: 'who', t: 'refs', of: 'character', label: 'Who' },
      { k: 'status', t: 'select', label: 'Status', options: ['planned', 'happening', 'done', 'cancelled'] },
      { k: 'description', t: 'area', label: 'What happens', rows: 3 },
    ],
  },
  arc: {
    title: 'Arcs', one: 'arc',
    fields: [
      { k: 'name', t: 'text', label: 'Name' },
      { k: 'template', t: 'select', label: 'Shape', options: ['rags-to-riches', 'riches-to-rags', 'man-in-a-hole', 'double-man-in-a-hole', 'icarus', 'cinderella', 'oedipus'] },
      { k: 'status', t: 'select', label: 'Status', options: ['planned', 'running', 'done'] },
      { k: 'protagonist', t: 'ref', of: 'character', label: 'About' },
      { k: 'cast', t: 'refs', of: 'character', label: 'Cast' },
      { k: 'premise', t: 'area', label: 'Premise', rows: 3 },
      { k: 'start', t: 'ref', of: 'location', label: 'Starts at' },
      { k: 'start_time', t: 'text', label: 'Start time (HH:MM, moves the clock on)' },
      { k: 'opening', t: 'area', label: 'Opening narration', rows: 3 },
      { k: 'beats', t: 'beats', label: 'Beats' },
    ],
  },
  group: {
    title: 'Groups', one: 'group',
    fields: [
      { k: 'name', t: 'text', label: 'Name' },
      { k: 'kind', t: 'text', label: 'Kind (household, couple, friends...)' },
      { k: 'members', t: 'refs', of: 'character', label: 'Members' },
      { k: 'home', t: 'ref', of: 'location', label: 'Home' },
      { k: 'description', t: 'area', label: 'Description', rows: 3 },
    ],
  },
}

// Strip empty values so the saved YAML stays tidy, and so an emptied field goes back to its default.
function clean(obj) {
  const out = {}
  for (const [k, v] of Object.entries(obj)) {
    if (v === '' || v === null || v === undefined) continue
    if (Array.isArray(v) && v.length === 0) continue
    if (typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length === 0) continue
    out[k] = v
  }
  return out
}

function Field({ f, value, set, refs, draft, world, saved }) {
  const opts = (of) => refs[of] || []
  switch (f.t) {
    case 'text':
      return <input value={value || ''} onChange={(e) => set(e.target.value)} />
    case 'number':
      return <input type="number" value={value ?? ''} onChange={(e) => set(e.target.value === '' ? null : Number(e.target.value))} />
    case 'area':
      return <textarea rows={f.rows || 3} value={value || ''} onChange={(e) => set(e.target.value)} />
    case 'list':
      return <input value={(value || []).join(', ')} placeholder="comma, separated"
                    onChange={(e) => set(e.target.value.split(',').map((s) => s.trim()).filter(Boolean))} />
    case 'select':
      return (
        <select value={value || ''} onChange={(e) => set(e.target.value)}>
          <option value="">(default)</option>
          {f.options.map((o) => <option key={o} value={o}>{o}</option>)}
        </select>
      )
    case 'ref':
      return (
        <select value={value || ''} onChange={(e) => set(e.target.value || null)}>
          <option value="">(none)</option>
          {opts(f.of).filter((o) => o.id !== draft.id).map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
        </select>
      )
    case 'refs': {
      const cur = new Set(value || [])
      return (
        <div className="chips-pick">
          {opts(f.of).filter((o) => o.id !== draft.id).map((o) => (
            <label key={o.id} className={cur.has(o.id) ? 'on' : ''}>
              <input type="checkbox" checked={cur.has(o.id)}
                     onChange={(e) => set(e.target.checked ? [...cur, o.id] : [...cur].filter((x) => x !== o.id))} />
              {o.name}
            </label>
          ))}
        </div>
      )
    }
    case 'bool':
      return (
        <select value={value === undefined || value === null ? String(f.dflt) : String(value)} onChange={(e) => set(e.target.value === 'true')}>
          <option value="true">yes</option><option value="false">no</option>
        </select>
      )
    case 'beats': {
      const rows = value || []
      const upd = (i, patch) => set(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)))
      return (
        <div className="sched">
          {rows.map((r, i) => (
            <div key={i} className="sched-row beat-row">
              <b>{i + 1}</b>
              <input value={r.title || ''} placeholder="title" onChange={(e) => upd(i, { title: e.target.value })} />
              <input className="grow" value={r.goal || ''} placeholder="what should happen" onChange={(e) => upd(i, { goal: e.target.value })} />
              <select value={r.where || ''} onChange={(e) => upd(i, { where: e.target.value || null })} title="Moves everyone here when played">
                <option value="">(stay)</option>
                {opts('location').map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
              </select>
              {r.done && <span className="muted">done</span>}
              <button type="button" onClick={() => set(rows.filter((_, j) => j !== i))} title="Remove">×</button>
              {world && saved && draft?.id && <MediaStrip world={world} beat={`${draft.id}:${i}`} small />}
            </div>
          ))}
          <button type="button" onClick={() => set([...rows, { title: '', goal: '' }])}>Add a beat</button>
        </div>
      )
    }
    case 'datetime':
      return <input type="datetime-local" value={(value || '').slice(0, 16)} onChange={(e) => set(e.target.value || null)} />
    case 'map':
      return (
        <div className="row-inline">
          x <input type="number" min="0" max="100" value={value?.x ?? ''} onChange={(e) => set(e.target.value === '' ? null : { x: Number(e.target.value), y: value?.y ?? 50 })} />
          y <input type="number" min="0" max="100" value={value?.y ?? ''} onChange={(e) => set(e.target.value === '' ? null : { x: value?.x ?? 50, y: Number(e.target.value) })} />
          <span className="muted">percent across and down its parent's map</span>
        </div>
      )
    case 'travel': {
      const conns = draft.connections || []
      if (!conns.length) return <span className="muted">Add places it leads to first. Missing means one minute.</span>
      const names = Object.fromEntries(opts('location').map((o) => [o.id, o.name]))
      return (
        <div className="row-inline wrap">
          {conns.map((c) => (
            <label key={c}>{names[c] || c}
              <input type="number" min="0" value={value?.[c] ?? ''} placeholder="1"
                     onChange={(e) => {
                       const v = { ...(value || {}) }
                       if (e.target.value === '') delete v[c]; else v[c] = Number(e.target.value)
                       set(v)
                     }} />
            </label>
          ))}
        </div>
      )
    }
    case 'schedule': {
      const rows = value || []
      const upd = (i, patch) => set(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)))
      return (
        <div className="sched">
          {rows.map((r, i) => (
            <div key={i} className="sched-row">
              <span className="days">
                {DAYS.map((d) => (
                  <button key={d} type="button" className={r.days?.includes(d) ? 'on' : ''}
                          onClick={() => upd(i, { days: r.days?.includes(d) ? r.days.filter((x) => x !== d) : [...(r.days || []), d] })}>
                    {d.slice(0, 2)}
                  </button>
                ))}
              </span>
              <input type="time" value={r.start} onChange={(e) => upd(i, { start: e.target.value })} />
              <span>to</span>
              <input type="time" value={r.end} onChange={(e) => upd(i, { end: e.target.value })} />
              <select value={r.at} onChange={(e) => upd(i, { at: e.target.value })}>
                {opts('location').map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
              </select>
              <input value={r.doing || ''} placeholder="doing what" onChange={(e) => upd(i, { doing: e.target.value })} />
              <button type="button" onClick={() => set(rows.filter((_, j) => j !== i))} title="Remove">×</button>
            </div>
          ))}
          <button type="button" onClick={() => set([...rows, { days: ['mon', 'tue', 'wed', 'thu', 'fri'], start: '09:00', end: '17:00', at: opts('location')[0]?.id || '', doing: '' }])}>
            Add a block
          </button>
        </div>
      )
    }
    default:
      return null
  }
}

export default function Editor({ world, kind, onClose, onChanged, startId }) {
  const spec = SPECS[kind]
  const [items, setItems] = useState([])
  const [refs, setRefs] = useState({})
  const [sel, setSel] = useState(startId || null)
  const [draft, setDraft] = useState(null)
  const [isNew, setIsNew] = useState(false)
  const [persona, setPersona] = useState(null)   // {text, dirty}
  const [q, setQ] = useState('')
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [confirm, setConfirm] = useState(false)
  const [withMem, setWithMem] = useState(false)
  const [everywhere, setEverywhere] = useState(true)   // a new name goes into everything written about them
  const fileRef = useRef(null)

  const loadAll = () => Promise.all([api.list(world, kind), api.list(world, 'location'), api.list(world, 'character')])
    .then(([list, locs, chars]) => {
      setItems(list)
      setRefs({ location: locs, character: chars })
      return list
    }).catch((e) => setErr(e.message))

  useEffect(() => { loadAll().then((list) => { if (!sel && list?.length) setSel(list[0].id) }) }, [world, kind])

  useEffect(() => {
    if (!sel || isNew) return
    setErr(''); setMsg(''); setConfirm(false)
    api.get(world, kind, sel).then((r) => {
      setDraft(r[kind])
      setPersona(kind === 'character' ? { text: r.persona || '', dirty: false } : null)
    }).catch((e) => setErr(e.message))
  }, [sel, isNew])

  const shown = useMemo(() => items.filter((i) => !q || `${i.name} ${i.id} ${(i.aliases || []).join(' ')}`.toLowerCase().includes(q.toLowerCase())), [items, q])

  const startNew = () => {
    setIsNew(true); setSel(null); setErr(''); setMsg(''); setConfirm(false)
    setDraft({ id: '', name: '' })
    setPersona(kind === 'character' ? { text: '', dirty: false } : null)
  }

  const save = async () => {
    setErr(''); setMsg('')
    try {
      const id = isNew ? (draft.id || slug(draft.name)) : draft.id
      if (!id) throw new Error('Give it a name first.')
      // A new name for someone goes into everything written about them, once the rest is saved.
      const old = items.find((x) => x.id === id)?.name
      const renamed = kind === 'character' && !isNew && everywhere && old && draft.name !== old
      const r = await api.put(world, kind, id, clean({ ...draft, id, name: renamed ? old : draft.name }))
      if (persona?.dirty) await api.putPersona(world, id, persona.text)
      if (renamed) await api.rename(world, id, draft.name)
      if (renamed || persona?.dirty) {
        const now = await api.get(world, kind, id)
        setDraft(now[kind])
        if (persona) setPersona({ text: now.persona || '', dirty: false })
      }
      setMsg(r.problems?.length ? `Saved. The world has ${r.problems.length} problem(s): ${r.problems[0]}` : 'Saved.')
      setIsNew(false); setSel(id)
      await loadAll(); onChanged?.()
    } catch (e) { setErr(e.message) }
  }

  const remove = async () => {
    try {
      await api.del(world, kind, draft.id)
      setConfirm(false); setDraft(null); setSel(null)
      const list = await loadAll(); onChanged?.()
      if (list?.length) setSel(list[0].id)
      setMsg(`Deleted. Undo in the Worlds app brings it back.`)
    } catch (e) { setErr(e.message) }
  }

  const doImport = async (file) => {
    if (!file) return
    try {
      const r = await api.importPack(world, file)
      const bits = [`Added ${r.added.map((a) => a.id).join(', ')}.`]
      if (Object.keys(r.renamed).length) bits.push(`Renamed: ${Object.entries(r.renamed).map(([a, b]) => `${a} to ${b}`).join(', ')}.`)
      if (r.dropped.length) bits.push(`Left out ${r.dropped.length} link(s) to things not in this world.`)
      setMsg(bits.join(' '))
      await loadAll(); onChanged?.()
      if (r.added[0]?.kind === kind) { setIsNew(false); setSel(r.added[0].id) }
    } catch (e) { setErr(e.message) }
    if (fileRef.current) fileRef.current.value = ''
  }

  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="win app-win ed-win">
        <div className="win-title">
          {spec.title}
          <span className="muted">{items.length}</span>
          <button className="x" onClick={onClose} title="Close">×</button>
        </div>
        <div className="ed-body">
          <aside className="ed-list">
            <input placeholder="Search" value={q} onChange={(e) => setQ(e.target.value)} />
            <div className="ed-tools">
              <button onClick={startNew}>New {spec.one}</button>
              <button onClick={() => fileRef.current?.click()} title="Import a .kwpack">Import</button>
              <input ref={fileRef} type="file" accept=".kwpack,.zip" hidden onChange={(e) => doImport(e.target.files[0])} />
            </div>
            <div className="ed-items">
              {shown.map((i) => (
                <button key={i.id} className={`ed-item ${sel === i.id && !isNew ? 'on' : ''}`}
                        onClick={() => { setIsNew(false); setSel(i.id) }}>
                  <span>{i.name}</span>
                  <span className="muted">{i.role || i.kind || i.status || ''}</span>
                </button>
              ))}
            </div>
          </aside>
          <div className="ed-form">
            {err && <div className="err" onClick={() => setErr('')}>{err}</div>}
            {msg && <div className="ok-note">{msg}</div>}
            {!draft && <div className="muted">Pick one on the left, or make a new {spec.one}.</div>}
            {draft && (
              <>
                <div className="ed-fields">
                  <label className="ed-field">
                    <span>Id</span>
                    {isNew
                      ? <input value={draft.id} placeholder={slug(draft.name) || 'made from the name'} onChange={(e) => setDraft({ ...draft, id: slug(e.target.value) })} />
                      : <code>{draft.id}</code>}
                  </label>
                  {spec.fields.map((f) => (
                    <label key={f.k} className={`ed-field ${['area', 'schedule', 'refs', 'travel', 'beats'].includes(f.t) ? 'wide' : ''}`}>
                      <span>{f.label}</span>
                      <Field f={f} value={draft[f.k]} draft={draft} refs={refs} world={world} saved={!isNew}
                             set={(v) => setDraft((d) => ({ ...d, [f.k]: v }))} />
                    </label>
                  ))}
                  {!isNew && draft.id && (
                    <div className="ed-field wide">
                      <span>Pictures and videos</span>
                      <MediaStrip world={world} id={draft.id} />
                    </div>
                  )}
                  {persona && (
                    <label className="ed-field wide">
                      <span>Persona {persona.dirty && <em className="muted">(changed)</em>}</span>
                      <textarea className="persona" rows={12} value={persona.text}
                                placeholder="Who they are, in their own world: voice, history, what they care about."
                                onChange={(e) => setPersona({ text: e.target.value, dirty: true })} />
                    </label>
                  )}
                </div>
                <div className="ed-actions">
                  {kind === 'character' && !isNew && draft.name && draft.name !== items.find((x) => x.id === draft.id)?.name && (
                    <label className="muted"><input type="checkbox" checked={everywhere} onChange={(e) => setEverywhere(e.target.checked)} /> use the new name everywhere it's written</label>
                  )}
                  <button className="primary" onClick={save}>{isNew ? `Create ${spec.one}` : 'Save'}</button>
                  {!isNew && (
                    <>
                      <button onClick={() => api.exportPack(world, [{ kind, id: draft.id }], withMem).catch((e) => setErr(e.message))}>Export</button>
                      {kind === 'character' && (
                        <label className="muted"><input type="checkbox" checked={withMem} onChange={(e) => setWithMem(e.target.checked)} /> with memories</label>
                      )}
                      <span className="grow" />
                      {!confirm && <button className="danger" onClick={() => setConfirm(true)}>Delete</button>}
                      {confirm && (
                        <span className="confirm">Delete {draft.name}? <button className="danger" onClick={remove}>Yes, delete</button>
                          <button onClick={() => setConfirm(false)}>Keep</button></span>
                      )}
                    </>
                  )}
                </div>
              </>
            )}
          </div>
        </div>
      </section>
    </div>
  )
}
