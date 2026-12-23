import React, { useState } from 'react'

// Whole words, exactly as written, all at once (the server does the same when it makes the world).
export function swap(text, names) {
  const pairs = Object.entries(names).filter(([a, b]) => a && b && a !== b)
  if (!pairs.length || !text) return text || ''
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const map = Object.fromEntries(pairs)
  const rx = new RegExp(`(?<![\\p{L}\\p{N}_])(${pairs.map(([a]) => esc(a)).sort((a, b) => b.length - a.length).join('|')})(?![\\p{L}\\p{N}_])`, 'gu')
  return text.replace(rx, (m) => map[m])
}

const PRONOUNS = ['she/her', 'he/him', 'they/them']

export function Pronouns({ value, onChange }) {
  const own = value && !PRONOUNS.includes(value)
  const [free, setFree] = useState(own)
  return free
    ? <input value={value} placeholder="xe/xem" onChange={(e) => onChange(e.target.value)} />
    : (
      <select value={value} onChange={(e) => { if (e.target.value === '+') { setFree(true); onChange('') } else onChange(e.target.value) }}>
        {PRONOUNS.map((p) => <option key={p}>{p}</option>)}
        <option value="+">Something else</option>
      </select>
    )
}

function Words({ value, onChange, placeholder, id }) {
  const [t, setT] = useState('')
  const add = () => { const v = t.trim().replace(/,$/, ''); if (v && !value.includes(v)) onChange([...value, v]); setT('') }
  return (
    <div className="words">
      {value.map((v) => <button key={v} type="button" onClick={() => onChange(value.filter((x) => x !== v))} title="Take it out">{v} <span aria-hidden="true">×</span></button>)}
      <input id={id} value={t} placeholder={placeholder} onChange={(e) => setT(e.target.value)} onBlur={add}
             onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); add() } }} />
    </div>
  )
}

export default function People({ starter, names, edits, setEdits, traits, relations }) {
  const [on, setOn] = useState(starter.people[0]?.id)
  const p = starter.people.find((x) => x.id === on) || starter.people[0]
  if (!p) return null
  const mine = edits[p.id] || {}
  // Someone who is no longer your partner shouldn't still be introduced as one.
  const newBond = mine.relation && mine.relation !== p.relation
    ? (mine.relation === 'someone new' ? `Someone ${names[starter.you.name] || starter.you.name} has only just met.` : `${names[starter.you.name] || starter.you.name}'s ${mine.relation}.`) : ''
  const val = (k) => k === 'summary' && newBond && !('summary' in mine) ? newBond :  (k in mine ? mine[k] : Array.isArray(p[k]) ? p[k].map((x) => swap(x, names)) : typeof p[k] === 'string' ? swap(p[k], names) : p[k])
  const set = (k, v) => setEdits({ ...edits, [p.id]: { ...mine, [k]: v } })
  const you = names[starter.you.name] || starter.you.name
  const has = val('traits') || []
  const offer = traits.filter((t) => !has.includes(t))
  const rel = val('relation')
  return (
    <div className="ppl">
      <div className="ppl-tabs" role="tablist">
        {starter.people.map((x) => (
          <button key={x.id} role="tab" aria-selected={x.id === p.id} className={x.id === p.id ? 'on' : ''} onClick={() => setOn(x.id)}>
            {x.portrait ? <img src={`/v1/setup/portrait/${starter.id}/${x.id}`} alt="" /> : <span className="ini">{(edits[x.id]?.name || x.name)[0]}</span>}
            <b>{edits[x.id]?.name || x.name}</b>
            <span className="muted">{edits[x.id] && Object.keys(edits[x.id]).length ? 'yours' : 'as they come'}</span>
          </button>
        ))}
      </div>
      <div className="ppl-form" key={p.id}>
        <div className="f3">
          <label className="fld">Name<input value={'name' in mine ? mine.name : p.name} onChange={(e) => set('name', e.target.value)} maxLength={60} /></label>
          <label className="fld">Pronouns<Pronouns value={val('pronouns')} onChange={(v) => set('pronouns', v)} /></label>
          <label className="fld">Age<input type="number" min="18" max="120" value={val('age') ?? ''} onChange={(e) => set('age', e.target.value)} /></label>
        </div>
        <label className="fld">Who they are to {you}
          <select value={rel} onChange={(e) => set('relation', e.target.value)}>
            {[...new Set([p.relation, ...relations])].filter(Boolean).map((r) => <option key={r}>{r}</option>)}
          </select></label>
        <label className="fld">In a line<input value={val('summary')} onChange={(e) => set('summary', e.target.value)} /></label>
        <div className="fld">
          <label htmlFor={`tr-${p.id}`}>What they're like</label>
          <Words id={`tr-${p.id}`} value={has} onChange={(v) => set('traits', v)} placeholder="Add a word" />
          <div className="offer">{offer.map((t) => <button key={t} type="button" onClick={() => set('traits', [...has, t])}>+ {t}</button>)}</div>
        </div>
        <div className="f2">
          <div className="fld"><label htmlFor={`li-${p.id}`}>Likes</label><Words id={`li-${p.id}`} value={val('likes') || []} onChange={(v) => set('likes', v)} placeholder="Add one" /></div>
          <div className="fld"><label htmlFor={`wo-${p.id}`}>Won't do</label><Words id={`wo-${p.id}`} value={val('wont') || []} onChange={(v) => set('wont', v)} placeholder="Add one" /></div>
        </div>
        <label className="fld">Anything else about them
          <textarea rows={2} value={mine.more || ''} onChange={(e) => set('more', e.target.value)} placeholder="How you met, how they talk, what they never shut up about" /></label>
        <details>
          <summary>Read and rewrite their whole personality</summary>
          <p className="muted">This is what they are told about themselves, so "you" means them. Limits says how far they go.</p>
          <textarea className="persona" rows={14} value={val('persona')} onChange={(e) => set('persona', e.target.value)} aria-label="Personality" />
        </details>
        {Object.keys(mine).length > 0 && <button className="link" onClick={() => { const n = { ...edits }; delete n[p.id]; setEdits(n) }}>Put {p.name} back as they came</button>}
      </div>
    </div>
  )
}
