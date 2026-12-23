import React, { useEffect, useMemo, useRef, useState } from 'react'
import { api } from './api.js'

// The world's pictures and videos. Drop files in, then say what each belongs to: characters
// (their portrait for a mood), places (the room's backdrop), objects, events and arc beats
// (shown when they happen), and keywords (shown when someone says them).

const KINDS = [['character', 'Characters'], ['location', 'Places'], ['item', 'Objects'], ['event', 'Events'],
  ['arc', 'Arcs'], ['group', 'Groups']]
const MOODS = ['bright', 'calm', 'soft', 'smirk', 'sharp', 'wide', 'down']
const SHOW = { auto: 'Wherever it fits', portrait: "A character's portrait", backdrop: "A place's backdrop",
  popup: 'Pops up when it happens', inline: 'In the chat' }

export function Thumb({ world, m, big, onClick }) {
  const url = m.url || api.mediaUrl(world, m.id)
  return m.type === 'video'
    ? <video className={big ? 'media-big' : 'media-thumb'} src={url} muted={!big} controls={big} playsInline
             preload="metadata" onClick={onClick} />
    : <img className={big ? 'media-big' : 'media-thumb'} src={url} alt={m.name} loading="lazy" onClick={onClick} />
}

// Upload button that links what you upload to `link` (used by the editors too).
export function Uploader({ world, link, onDone, label = 'Add pictures or videos', extra }) {
  const ref = useRef(null)
  const [busy, setBusy] = useState('')
  const [err, setErr] = useState('')
  const send = async (files) => {
    setErr('')
    for (const f of files) {
      setBusy(`Uploading ${f.name}…`)
      try { await api.mediaUpload(world, f, { links: link ? [link] : [], ...(extra || {}) }) } catch (e) { setErr(`${f.name}: ${e.message}`) }
    }
    setBusy('')
    if (ref.current) ref.current.value = ''
    onDone?.()
  }
  return (
    <span className="uploader"
          onDragOver={(e) => { e.preventDefault(); e.currentTarget.classList.add('drag') }}
          onDragLeave={(e) => e.currentTarget.classList.remove('drag')}
          onDrop={(e) => { e.preventDefault(); e.currentTarget.classList.remove('drag'); send([...e.dataTransfer.files]) }}>
      <button type="button" onClick={() => ref.current?.click()} disabled={!!busy}>{busy || label}</button>
      <input ref={ref} type="file" multiple accept="image/*,video/*" hidden onChange={(e) => send([...e.target.files])} />
      {err && <span className="err-inline">{err}</span>}
    </span>
  )
}

// The pictures and videos linked to one thing, for the editors. With `beat` ("arc:index") it
// is one beat of an arc instead: shown when that beat happens, like an event's.
export function MediaStrip({ world, id, beat, small, onClick, onChanged }) {
  const [list, setList] = useState([])
  const load = () => (beat ? api.mediaList(world, null, beat) : api.mediaList(world, id))
    .then((r) => setList(r.media)).catch(() => {})
  useEffect(() => { load() }, [world, id, beat])
  const done = () => { load(); onChanged?.() }
  return (
    <div className={`media-strip ${small ? 'small' : ''}`}>
      {list.map((m) => <Thumb key={m.id} world={world} m={m} onClick={onClick && (() => onClick(m))} />)}
      <Uploader world={world} link={beat ? null : id} extra={beat ? { beats: [beat] } : undefined} onDone={done}
                label={small ? '+ picture or video' : list.length ? 'Add more' : 'Add pictures or videos'} />
    </div>
  )
}

export default function Media({ world, onClose }) {
  const [list, setList] = useState([])
  const [ents, setEnts] = useState({})
  const [sel, setSel] = useState(null)
  const [draft, setDraft] = useState(null)
  const [filter, setFilter] = useState('')
  const [typ, setTyp] = useState('')
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [confirm, setConfirm] = useState(false)

  const load = () => api.mediaList(world).then((r) => setList(r.media)).catch((e) => setErr(e.message))
  useEffect(() => {
    load()
    Promise.all(KINDS.map(([k]) => api.list(world, k).catch(() => [])))
      .then((lists) => setEnts(Object.fromEntries(KINDS.map(([k], i) => [k, lists[i]]))))
  }, [world])
  useEffect(() => {
    const m = list.find((x) => x.id === sel)
    setDraft(m ? { links: [], beats: [], keywords: [], show: 'auto', ...m } : null)
    setConfirm(false)
  }, [sel, list])

  const names = useMemo(() => Object.fromEntries(Object.values(ents).flat().map((e) => [e.id, e.name])), [ents])
  const shown = list.filter((m) => (!typ || m.type === typ) && (!filter || m.links?.includes(filter)
    || m.beats?.some((b) => b.startsWith(filter + ':'))))

  const save = async () => {
    setErr(''); setMsg('')
    const { url, ...data } = draft
    try {
      await api.put(world, 'media', draft.id, data)
      setMsg('Saved.')
      await load()
    } catch (e) { setErr(e.message) }
  }
  const remove = async () => {
    try { await api.del(world, 'media', draft.id); setSel(null); await load(); setMsg('Removed. Undo in the Worlds app brings it back.') } catch (e) { setErr(e.message) }
  }
  const toggle = (k, id) => setDraft((d) => ({ ...d, [k]: d[k]?.includes(id) ? d[k].filter((x) => x !== id) : [...(d[k] || []), id] }))

  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="win app-win ed-win">
        <div className="win-title">
          Pictures and videos <span className="muted">{list.length}</span>
          <button className="x" onClick={onClose} title="Close">×</button>
        </div>
        <div className="ed-body">
          <aside className="ed-list media-list">
            <Uploader world={world} link={filter} onDone={load} label="Upload (or drop files here)" />
            <div className="row-inline">
              <select value={typ} onChange={(e) => setTyp(e.target.value)}>
                <option value="">all</option><option value="image">pictures</option><option value="video">videos</option>
              </select>
              <select value={filter} onChange={(e) => setFilter(e.target.value)} title="Linked to">
                <option value="">linked to anything</option>
                {KINDS.map(([k, label]) => (
                  <optgroup key={k} label={label}>
                    {(ents[k] || []).map((e) => <option key={e.id} value={e.id}>{e.name}</option>)}
                  </optgroup>
                ))}
              </select>
            </div>
            <div className="media-grid">
              {shown.map((m) => (
                <button key={m.id} className={`media-cell ${sel === m.id ? 'on' : ''}`} onClick={() => setSel(m.id)} title={m.name}>
                  <Thumb world={world} m={m} />
                  <span>{m.type === 'video' ? '▶ ' : ''}{m.name}</span>
                </button>
              ))}
              {shown.length === 0 && <div className="muted">Nothing yet. Upload pictures of Shannon for each mood, the rooms, or a video for an event.</div>}
            </div>
          </aside>
          <div className="ed-form">
            {err && <div className="err" onClick={() => setErr('')}>{err}</div>}
            {msg && <div className="ok-note">{msg}</div>}
            {!draft && <div className="muted">Pick one to say what it belongs to.</div>}
            {draft && (
              <>
                <Thumb world={world} m={draft} big />
                <div className="ed-fields">
                  <label className="ed-field"><span>Name</span>
                    <input value={draft.name || ''} onChange={(e) => setDraft({ ...draft, name: e.target.value })} /></label>
                  <label className="ed-field"><span>Shown as</span>
                    <select value={draft.show} onChange={(e) => setDraft({ ...draft, show: e.target.value })}>
                      {Object.entries(SHOW).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                    </select></label>
                  <label className="ed-field wide"><span>Description</span>
                    <textarea rows={2} value={draft.description || ''} onChange={(e) => setDraft({ ...draft, description: e.target.value })} /></label>
                  <label className="ed-field wide"><span>Keywords (shown when someone says one)</span>
                    <input value={(draft.keywords || []).join(', ')} placeholder="pool party, fireworks"
                           onChange={(e) => setDraft({ ...draft, keywords: e.target.value.split(',').map((x) => x.trim()).filter(Boolean) })} /></label>
                  <label className="ed-field"><span>Mood (for a portrait)</span>
                    <select value={draft.mood || ''} onChange={(e) => setDraft({ ...draft, mood: e.target.value || null })}>
                      <option value="">(any)</option>{MOODS.map((m) => <option key={m}>{m}</option>)}
                    </select></label>
                  <label className="ed-field"><span>Outfit (for a portrait)</span>
                    <input value={draft.outfit || ''} onChange={(e) => setDraft({ ...draft, outfit: e.target.value || null })} /></label>
                  {KINDS.map(([k, label]) => (ents[k] || []).length > 0 && (
                    <label key={k} className="ed-field wide"><span>{label}</span>
                      <div className="chips-pick">
                        {(ents[k] || []).map((e) => (
                          <label key={e.id} className={draft.links?.includes(e.id) ? 'on' : ''}>
                            <input type="checkbox" checked={!!draft.links?.includes(e.id)} onChange={() => toggle('links', e.id)} />
                            {e.name}
                          </label>
                        ))}
                      </div>
                    </label>
                  ))}
                  {(ents.arc || []).length > 0 && (
                    <label className="ed-field wide"><span>Story beats (shown when the beat is reached)</span>
                      <div className="chips-pick">
                        {(ents.arc || []).flatMap((a) => [
                          <label key={`${a.id}:start`} className={draft.beats?.includes(`${a.id}:start`) ? 'on' : ''}>
                            <input type="checkbox" checked={!!draft.beats?.includes(`${a.id}:start`)} onChange={() => toggle('beats', `${a.id}:start`)} />
                            {a.name}: opening
                          </label>,
                          ...(a.beats || []).map((b, i) => (
                            <label key={`${a.id}:${i}`} className={draft.beats?.includes(`${a.id}:${i}`) ? 'on' : ''}>
                              <input type="checkbox" checked={!!draft.beats?.includes(`${a.id}:${i}`)} onChange={() => toggle('beats', `${a.id}:${i}`)} />
                              {a.name}: {b.title}
                            </label>
                          )),
                        ])}
                      </div>
                    </label>
                  )}
                </div>
                <div className="ed-actions">
                  <button className="primary" onClick={save}>Save</button>
                  <span className="muted">{(draft.links || []).map((l) => names[l] || l).join(', ')}</span>
                  <span className="grow" />
                  {!confirm && <button className="danger" onClick={() => setConfirm(true)}>Remove</button>}
                  {confirm && <span className="confirm">Remove {draft.name}? <button className="danger" onClick={remove}>Yes</button>
                    <button onClick={() => setConfirm(false)}>Keep</button></span>}
                </div>
              </>
            )}
          </div>
        </div>
      </section>
    </div>
  )
}
