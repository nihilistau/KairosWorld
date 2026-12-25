import React, { useState } from 'react'

// Who does a movement, and what brings it up in the 3D world (library.js reads these).

const WHEN = [['arrive', 'They come in'], ['you-arrive', 'You come in'], ['leave', 'They leave'], ['talking', 'While they talk'], ['listening', 'While you talk'], ['idle', 'Now and then, with nothing on'], ['mood', 'Their mood turns to one of those below']]
const MOODS = ['bright', 'calm', 'soft', 'smirk', 'sharp', 'wide', 'down']

function Words({ label, hint, value, onChange, placeholder }) {
  const [text, setText] = useState(null)
  const cut = (s) => s.split(',').map((x) => x.trim()).filter(Boolean)
  return <label className="ed-field"><span>{label}</span><input value={text ?? (value || []).join(', ')} placeholder={placeholder} onChange={(e) => setText(e.target.value)} onBlur={() => { if (text !== null && cut(text).join() !== (value || []).join()) onChange(cut(text)); setText(null) }} onKeyDown={(e) => e.key === 'Enter' && e.target.blur()} />{hint && <small className="muted">{hint}</small>}</label>
}
function Chips({ options, value = [], onChange }) {
  return <div className="chips-pick">{options.map(([v, l]) => <label key={v} className={value.includes(v) ? 'on' : ''}><input type="checkbox" checked={value.includes(v)} onChange={() => onChange(value.includes(v) ? value.filter((x) => x !== v) : [...value, v])} />{l}</label>)}</div>
}

export default function Use({ move, builtin, people, places, onChange }) {
  const set = (k, v) => onChange({ ...move, [k]: v })
  const all = !move.who?.length, does = (id) => !move.off && (all || move.who.includes(id))
  const toggle = (id) => {
    const now = people.filter((p) => does(p.id)).map((p) => p.id), next = now.includes(id) ? now.filter((x) => x !== id) : [...now, id]
    onChange({ ...move, off: !next.length, who: next.length === people.length ? [] : next.length ? next : [] })
  }
  const main = move.keywords?.[0]
  return (
    <>
      <div className="ed-field"><span>Who does it</span>
        <div className="chips-pick">
          <label className={!move.off && all ? 'on' : ''}><input type="checkbox" checked={!move.off && all} onChange={() => onChange({ ...move, off: !move.off && all, who: [] })} />Everyone</label>
          {people.map((p) => <label key={p.id} className={does(p.id) ? 'on' : ''}><input type="checkbox" checked={does(p.id)} onChange={() => toggle(p.id)} />{p.name}</label>)}
        </div>
        {move.off && <small className="muted">Nobody does it for now.</small>}
      </div>
      {!move.builtin && <label className="ed-field"><span>Done instead of</span>
        <select value={move.replaces || ''} onChange={(e) => set('replaces', e.target.value || null)}><option value="">Nothing, it's a new one</option>{builtin.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</select></label>}
      <Words label="When they say or do" value={move.keywords} onChange={(v) => set('keywords', v)} placeholder="twirls, spins around" hint={!move.builtin && main && move.tell !== false ? `They know they can do this, and write *${main}* to do it.` : 'Words in their reply, with commas between.'} />
      <Words label="When you say" value={move.heard} onChange={(v) => set('heard', v)} placeholder="give me a twirl" hint="Name someone to ask only them." />
      <div className="ed-field"><span>By itself</span><Chips options={WHEN} value={move.when} onChange={(v) => set('when', v)} /></div>
      {move.loop && <Words label="For as long as they are" value={move.doing} onChange={(v) => set('doing', v)} placeholder="painting, at the easel" hint="Words from their schedule or what they are up to." />}
      <div className="ed-field"><span>Only in these moods</span><Chips options={MOODS.map((m) => [m, m])} value={move.moods} onChange={(v) => set('moods', v)} /></div>
      <div className="ed-field"><span>Only in these places</span>
        <select value="" onChange={(e) => e.target.value && set('places', [...(move.places || []), e.target.value])}><option value="">{move.places?.length ? 'Add another' : 'Anywhere'}</option>{places.filter((p) => !move.places?.includes(p.id)).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select>
        {move.places?.length > 0 && <div className="chips-pick">{move.places.map((id) => <button key={id} onClick={() => set('places', move.places.filter((x) => x !== id))} title="Take it off">{places.find((p) => p.id === id)?.name || id} ×</button>)}</div>}
      </div>
      <label className="ed-field"><span>How often, when it comes up: {Math.round((move.chance ?? 1) * 100)}%</span><input type="range" min="0.05" max="1" step="0.05" value={move.chance ?? 1} onChange={(e) => set('chance', +e.target.value)} /></label>
      {!move.builtin && !move.loop && <label className="ed-field"><span>Times over</span><input type="number" min="1" max="50" value={move.rounds || 1} onChange={(e) => set('rounds', Math.max(1, Math.min(50, Math.round(+e.target.value) || 1)))} /></label>}
      <label className="mv-check"><input type="checkbox" checked={!!move.menu} onChange={(e) => set('menu', e.target.checked)} />A button when you click them</label>
      {!move.builtin && <label className="mv-check"><input type="checkbox" checked={move.tell !== false} onChange={(e) => set('tell', e.target.checked)} />They know they can do it</label>}
      <p className="muted">People move like this in the 3D world (2.0). In the original interface they keep their usual poses.</p>
    </>
  )
}
