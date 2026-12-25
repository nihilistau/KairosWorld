import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { api, slug } from '../api.js'
import { compile, sample, tracks } from '../play/library.js'
import { Stage } from './stage.js'
import * as E from './edit.js'
import Use from './Use.jsx'
import Timeline from './Timeline.jsx'
import './moves.css'

// The Movements app: see every movement people can make, bend any joint to make new ones, and say who
// does them and when. The motion is edited with edit.js, shown by stage.js, and saved as a `move`.

const KEPT = {}      // what was being worked on when the window was closed, per world
const POSTURES = [['stand', 'Standing'], ['sit', 'Sitting'], ['recline', 'Legs up'], ['lie', 'Lying down'], ['lean', 'Leaning'], ['float', 'In the water']]
const SETTINGS = ['off', 'who', 'keywords', 'heard', 'when', 'moods', 'places', 'doing', 'chance', 'menu']
const deg = 180 / Math.PI

/** Tell the 3D world, if it is open, that movements changed or that one should be done now. */
const tell = (what, detail) => window.dispatchEvent(new CustomEvent(what, { detail }))

export default function Moves({ world, onClose, inPlay }) {
  const canvas = useRef(null), stage = useRef(null), head = useRef(null)
  const [list, setList] = useState({ builtin: [], saved: [] })
  const [people, setPeople] = useState([]), [places, setPlaces] = useState([]), [models, setModels] = useState({})
  const kept = KEPT[world]
  const [who, setWho] = useState(kept?.who || '')
  const [move, setMoveRaw] = useState(kept?.move || null)   // the movement on the table; `builtin` set: the app's own, with its settings
  const [dirty, setDirty] = useState(!!kept?.dirty)
  const [t, setT] = useState(0), [playing, setPlaying] = useState(false), [speed, setSpeed] = useState(1)
  const [part, setPart] = useState('wristR'), [mode, setMode] = useState('pull')
  const [both, setBoth] = useState(false), [fingers, setFingers] = useState(false), [dots, setDots] = useState(true)
  const [tab, setTab] = useState('pose'), [find, setFind] = useState('')
  const [copied, setCopied] = useState(null), [tip, setTip] = useState(null)
  const [msg, setMsg] = useState(''), [err, setErr] = useState(''), [ask, setAsk] = useState(null)
  const past = useRef([]), future = useRef([]), grab = useRef(null)
  const R = useRef({}); R.current = { move, t, both, playing, dirty, who, part, tab }

  const mine = !!move && !move.builtin                       // its poses can be changed
  const clip = useMemo(() => (!move ? null : compile(move.builtin ? { ...E.fromBuiltin(move.builtin, move.name) } : move)), [move])
  const shown = useMemo(() => (!move ? null : move.builtin ? { ...E.fromBuiltin(move.builtin, move.name) } : move), [move])
  const key = mine ? E.keyAt(move, t) : -1

  // -- changing it, with undo ---------------------------------------------------------------------

  const change = useCallback((next, { from } = {}) => {
    const was = from || R.current.move
    if (next === was) return
    past.current = [...past.current.slice(-80), was]; future.current = []
    setMoveRaw(next); setDirty(true); setMsg('')
  }, [])
  const step = (a, b) => { const m = a.current.pop(); if (!m) return; b.current.push(R.current.move); setMoveRaw(m); setDirty(true); if (R.current.t > m.length) setT(m.length) }
  const undo = () => step(past, future), redo = () => step(future, past)
  const open = (m, clean = true) => { past.current = []; future.current = []; setMoveRaw(m); setDirty(!clean); setT(0); setPlaying(false); setErr(''); setMsg(''); setAsk(null) }
  /** Leave what is open for something else, asking first when it isn't saved. */
  const leave = (then) => (R.current.dirty ? setAsk({ then }) : then())

  // Numbers read off the body, or typed: into the pose at this moment.
  const pose = useCallback((changes, { live = false } = {}) => {
    const { move: m, t: at, both: sides } = R.current
    if (!m || m.builtin) return
    let c = E.asMove(m.posture, changes)
    if (sides) c = E.bothSides(c)
    const next = E.setAt(m, at, c)
    if (live) { grab.current ||= m; setMoveRaw(next); setDirty(true) } else change(next)
  }, [change])
  const settle = useCallback(() => { const from = grab.current; grab.current = null; if (from) { past.current = [...past.current.slice(-80), from]; future.current = [] } }, [])

  // -- loading and saving ----------------------------------------------------------------------------

  const load = useCallback(() => api.moves(world).then((r) => { setList(r); return r }).catch((e) => { setErr(e.message); return null }), [world])
  useEffect(() => {
    load().then((r) => { if (r && !R.current.move) openBuiltin(r.builtin[0], r) })
    api.scene3d(world).then((s) => setModels(s.people || {})).catch(() => {})
    api.list(world, 'location').then(setPlaces).catch(() => {})
    api.list(world, 'character').then((cs) => { setPeople(cs); setWho((w) => w || (cs.find((c) => c.role === 'companion') || cs[0])?.id || '') }).catch((e) => setErr(e.message))
  }, [world])
  useEffect(() => () => { const r = R.current; KEPT[world] = r.move ? { move: r.move, dirty: r.dirty, who: r.who } : null }, [world])

  const openBuiltin = (b, from = list) => {
    const s = from.saved.find((m) => m.builtin === b.id)
    open({ ...(s || {}), id: s?.id || null, name: b.name, builtin: b.id, loop: b.loop })
    setTab('use')
  }
  const openSaved = (m) => { open(E.level(m)); setTab('pose') }
  const fresh = () => { open(E.blank(), false); setTab('pose') }
  const version = () => {      // the app's own movement, as poses that can be changed
    const b = move.builtin, m = E.fromBuiltin(b, `${move.name} 2`)
    open({ ...m, replaces: b, who: who ? [who] : [] }, false); setTab('pose')
    setMsg(`Your own version. ${who ? `Once saved, ${nameOf(who)} does this one instead.` : ''}`)
  }
  const copy = () => { open({ ...move, id: null, name: `${move.name} copy`, replaces: null }, false); setMsg('A copy. Save it to keep it.') }

  const save = async () => {
    setErr('')
    const m = R.current.move
    try {
      let data
      if (m.builtin) {
        data = { id: m.id || `move-set-${slug(m.builtin)}`, name: m.name, builtin: m.builtin }
        for (const k of SETTINGS) if (m[k] !== undefined) data[k] = m[k]
      } else {
        if (!m.name?.trim()) throw new Error('Give it a name first.')
        if (!E.channels(m).length) throw new Error('It has no movement yet. Bend something first.')
        const wanted = m.id || `move-${slug(m.name) || 'new'}`, taken = new Set(list.saved.map((x) => x.id))
        let id = wanted
        for (let n = 2; !m.id && taken.has(id); n++) id = `${wanted}-${n}`
        data = { ...m, id, name: m.name.trim() }
        for (const k in data) if (data[k] === null || data[k] === '') delete data[k]
      }
      const r = await api.put(world, 'move', data.id, data)
      setMoveRaw((now) => ({ ...now, id: data.id, name: data.name })); setDirty(false)
      await load(); tell('kw-moves')
      const wrong = r.problems?.filter((p) => p.includes(data.id))
      setMsg(wrong?.length ? `Saved, but: ${wrong.join(' ')}` : 'Saved.')
      return true
    } catch (e) { setErr(`Not saved: ${e.message}`); return false }
  }
  const remove = async () => {
    const m = move
    setAsk(null)
    try {
      if (m.id) { await api.del(world, 'move', m.id); tell('kw-moves') }
      const r = await load()
      if (m.builtin) openBuiltin(r.builtin.find((b) => b.id === m.builtin), r); else openBuiltin(r.builtin[0], r)
      setMsg(m.builtin ? 'Back to how it came.' : 'Deleted. Undo in the Worlds app brings it back.')
    } catch (e) { setErr(e.message) }
  }
  const bring = async (file) => {
    if (!file) return
    try {
      const r = await api.importPack(world, file)
      const got = await load(); tell('kw-moves')
      const added = r.added?.find((x) => x.kind === 'move'), m = added && got.saved.find((x) => x.id === added.id)
      if (m) { if (m.builtin) openBuiltin(got.builtin.find((b) => b.id === m.builtin), got); else openSaved(m) }
      setMsg(added ? `Loaded.${r.dropped?.length ? ` Left out: ${r.dropped.join('; ')}.` : ''}` : 'That file has no movements in it.')
    } catch (e) { setErr(`Not loaded: ${e.message}`) }
  }
  const tryIt = async () => {
    if (dirty && !(await save())) return
    const m = R.current.move
    tell('kw-perform', { who, move: m.builtin || m.id }); onClose()
  }

  // -- the studio ------------------------------------------------------------------------------------

  useEffect(() => {
    let s
    try {
      s = stage.current = new Stage(canvas.current, {
        pick: (j) => { setPart(j); setTab('pose') }, change: (c) => pose(c, { live: true }), end: settle,
        hover: (j, x, y) => setTip(j ? { text: E.label(j), x, y } : null),
      })
    } catch (e) { setErr(`The 3D view didn't start: ${e.message}`); return }
    if (import.meta.env.DEV || new URLSearchParams(location.search).has('debug')) window.kwStage = s
    return () => { s.dispose(); stage.current = null }
  }, [pose, settle])
  const person = people.find((p) => p.id === who)
  useEffect(() => { if (person) stage.current?.person(person.id, models[person.id], /^he\b/i.test(person.pronouns || '') ? 'male' : 'female') }, [person?.id, models[who]])
  useEffect(() => { stage.current?.set({ fingers, dots, locked: !mine || playing }) }, [fingers, dots, mine, playing])
  useEffect(() => { stage.current?.pick(part === 'face' ? null : part, mode) }, [part, mode, mine])
  const show = useCallback((at) => { if (shown && clip) stage.current?.show(E.poseAt(shown, at, clip), { posture: shown.posture, prop: shown.prop }) }, [shown, clip])
  useEffect(() => { if (!playing) show(t) }, [show, t, playing])

  // While it plays only the studio and the line's marker move; React hears about it at the end.
  useEffect(() => {
    if (!playing || !shown) return
    let raf, last = performance.now(), at = t >= shown.length ? 0 : t
    const loop = (now) => {
      at += (now - last) / 1000 * speed; last = now
      if (at >= shown.length) at = at % shown.length
      show(at)
      if (head.current) head.current.style.left = `${at / shown.length * 100}%`
      raf = requestAnimationFrame(loop)
    }
    raf = requestAnimationFrame(loop)
    return () => { cancelAnimationFrame(raf); setT(E.snap(Math.min(at, shown.length))) }
  }, [playing, shown, speed, show])

  // -- keys -------------------------------------------------------------------------------------------

  const keys = (e) => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) && e.target.type !== 'range', cmd = e.ctrlKey || e.metaKey
    if (cmd && e.code === 'KeyS') { e.preventDefault(); save(); return }
    if (typing) return
    const did = () => { e.preventDefault(); e.stopPropagation() }
    if (cmd && e.code === 'KeyZ') { did(); e.shiftKey ? redo() : undo() } else if (cmd && e.code === 'KeyY') { did(); redo() }
    else if (cmd && e.code === 'KeyC' && mine) { did(); setCopied(sample(move, t)) } else if (cmd && e.code === 'KeyV' && mine && copied) { did(); change(E.paste(move, t, copied)) }
    else if (cmd) return
    else if (e.code === 'Space' && e.target.tagName !== 'BUTTON') { did(); setPlaying((p) => !p) }
    else if (e.code === 'KeyK' && mine) { did(); change(E.addKey(move, t)) }
    else if (e.code === 'Delete' && key >= 0) { did(); change(E.removeKey(move, key)) }
    else if ((e.code === 'ArrowLeft' || e.code === 'ArrowRight') && e.target.type !== 'range' && shown) { did(); setPlaying(false); setT((x) => E.snap(Math.max(0, Math.min(shown.length, x + (e.code === 'ArrowLeft' ? -1 : 1) * E.SNAP)))) }
    else if (e.code === 'KeyG') setMode('pull')
    else if (e.code === 'KeyR') setMode('turn')
  }

  // -- the page ----------------------------------------------------------------------------------------

  const nameOf = (id) => people.find((p) => p.id === id)?.name || id
  const doneBy = (m) => (!m ? true : !m.off && (!m.who?.length || m.who.includes(who)))
  const q = find.trim().toLowerCase(), hit = (m) => !q || m.name.toLowerCase().includes(q)
  const own = list.saved.filter((m) => !m.builtin && hit(m))
  const set = Object.fromEntries(list.saved.filter((m) => m.builtin).map((m) => [m.builtin, m]))
  const now = mine ? sample(move, t) : {}
  const used = mine ? new Set(E.channels(move)) : new Set()
  const read = (c) => now[c] ?? (move ? E.still(move.posture || 'stand', c) : 0)
  const dials = E.dials(part), partUsed = dials.map((d) => d.c).filter((c) => used.has(c))
  const dial = (d, v, live) => { let c = { [d.c]: v }; if (both) c = E.bothSides(c); const next = E.setAt(R.current.move, t, c); if (live) { grab.current ||= R.current.move; setMoveRaw(next); setDirty(true) } else change(next) }

  const item = (m, on, onClick, note) => (
    <button key={m.id} className={`ed-item ${on ? 'on' : ''}`} onClick={onClick}><span>{m.name}</span><span className="muted">{note}</span></button>
  )

  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="win app-win ed-win mv-win" onKeyDown={keys} tabIndex={-1}>
        <div className="win-title">
          Movements
          <select value={who} onChange={(e) => setWho(e.target.value)} aria-label="Who to show it on">{people.map((p) => <option key={p.id} value={p.id}>on {p.name}</option>)}</select>
          <button className="x" onClick={onClose} title="Close">×</button>
        </div>
        <div className="mv-body">
          <aside className="ed-list">
            <div className="ed-tools">
              <button className="primary" onClick={() => leave(fresh)}>New</button>
              <label className="btn mv-file" title="Load a movement from a file">Load<input type="file" accept=".kwpack,.zip" onChange={(e) => { const f = e.target.files[0]; e.target.value = ''; leave(() => bring(f)) }} /></label>
            </div>
            <input placeholder="Find" value={find} onChange={(e) => setFind(e.target.value)} />
            <div className="ed-items">
              <h4>Yours</h4>
              {own.map((m) => item(m, move?.id === m.id, () => leave(() => openSaved(m)), !doneBy(m) ? 'off' : m.loop ? 'loop' : ''))}
              {!own.length && <p className="muted">{q ? 'None by that name.' : 'None yet. Press New, or open one below and make your own version.'}</p>}
              <h4>Come with the app</h4>
              {list.builtin.filter(hit).map((b) => item(b, move?.builtin === b.id, () => leave(() => openBuiltin(b)), !doneBy(set[b.id]) ? 'off' : b.loop ? 'loop' : ''))}
            </div>
          </aside>

          <main className="mv-main">
            <div className="mv-stage">
              <canvas ref={canvas} aria-label="The person being posed" />
              {tip && <div className="mv-tip" style={{ left: tip.x + 14, top: tip.y - 10 }}>{tip.text}</div>}
              <div className="mv-views">
                {[['front', 'Front'], ['side', 'Side'], ['back', 'Back'], ['top', 'Above']].map(([v, l]) => <button key={v} onClick={() => stage.current?.look(v)}>{l}</button>)}
                <span />
                {[['face', 'Face'], ['left', 'Left hand'], ['right', 'Right hand'], ['feet', 'Feet']].map(([v, l]) => <button key={v} onClick={() => { stage.current?.look(null, v); if (/left|right/.test(v)) setFingers(true) }}>{l}</button>)}
              </div>
              {mine && <div className="mv-modes">
                <button className={mode === 'pull' ? 'on' : ''} onClick={() => setMode('pull')} title="Drag a hand, a foot, the hips or the whole body, and the rest follows (G)">Pull</button>
                <button className={mode === 'turn' ? 'on' : ''} onClick={() => setMode('turn')} title="Turn the joint that is picked (R)">Turn</button>
                <label title="What you do to one side happens to the other as well"><input type="checkbox" checked={both} onChange={(e) => setBoth(e.target.checked)} />Both sides</label>
                <label><input type="checkbox" checked={fingers} onChange={(e) => setFingers(e.target.checked)} />Fingers</label>
                <label><input type="checkbox" checked={dots} onChange={(e) => setDots(e.target.checked)} />Joints</label>
              </div>}
              {move?.builtin && <div className="mv-note"><span>This one comes with the app.</span><button className="primary" onClick={() => leave(version)}>Make my own version</button></div>}
            </div>
            {shown && <Timeline move={shown} mine={mine} t={t} head={head} playing={playing} speed={speed} selected={key}
                                onT={(x) => { setPlaying(false); setT(x) }} onPlay={() => setPlaying(!playing)} onSpeed={setSpeed}
                                onSlide={(i, x) => { grab.current ||= R.current.move; const r = E.moveKey(R.current.move, i, x); setMoveRaw(r.move); setDirty(true); setT(r.move.keys[r.i].t); return r.i }} onSlid={settle}
                                onAdd={() => change(E.addKey(move, t))} onRemove={() => change(E.removeKey(move, key))}
                                onEase={(ease) => change(E.setKey(move, key, { ease }))}
                                onLength={(v, stretch) => { const m = E.setLength(move, v, stretch); change(m); if (t > m.length) setT(m.length) }}
                                onLoop={(loop) => change({ ...move, loop })} />}
            {mine && <div className="mv-tools">
              <button onClick={undo} disabled={!past.current.length} title="Ctrl+Z">Undo</button>
              <button onClick={redo} disabled={!future.current.length} title="Ctrl+Y">Redo</button>
              <i />
              <button onClick={() => setCopied(sample(move, t))} title="Ctrl+C">Copy pose</button>
              <button onClick={() => change(E.paste(move, t, copied))} disabled={!copied} title="Ctrl+V">Paste pose</button>
              <button onClick={() => change(E.setAt(move, t, { ...E.flipPose(now) }))} title="Swap left and right in this pose">Flip pose</button>
              <button onClick={() => change(E.flip(move))} title="Swap left and right all the way through">Flip it all</button>
              <button onClick={() => change(E.paste(move, t, {}))} title="Put this pose back to how they were standing or sitting">Rest pose</button>
            </div>}
          </main>

          <aside className="mv-side">
            <div className="mv-tabs"><button className={tab === 'pose' ? 'on' : ''} onClick={() => setTab('pose')}>Pose</button><button className={tab === 'use' ? 'on' : ''} onClick={() => setTab('use')}>In the game</button></div>
            <div className="mv-panel">
              {err && <div className="err" onClick={() => setErr('')}>{err}</div>}
              {msg && <div className="ok-note">{msg}</div>}
              {move && tab === 'pose' && (mine ? <>
                <label className="ed-field"><span>Name</span><input value={move.name} onChange={(e) => { setMoveRaw({ ...move, name: e.target.value }); setDirty(true) }} /></label>
                <div className="ed-fields">
                  <label className="ed-field"><span>Done while</span><select value={move.posture} onChange={(e) => change({ ...move, posture: e.target.value })}>{POSTURES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
                  <label className="ed-field"><span>Holding</span><select value={move.prop || ''} onChange={(e) => change({ ...move, prop: e.target.value || null })}><option value="">Nothing</option>{['mug', 'glass', 'phone', 'book', 'spoon'].map((p) => <option key={p}>{p}</option>)}</select></label>
                </div>
                <label className="ed-field"><span>Part of the body</span>
                  <select value={part} onChange={(e) => { setPart(e.target.value); if (E.isFinger(e.target.value)) setFingers(true) }}>
                    <option value="face">Face</option>
                    {E.PARTS.filter((j) => !stage.current?.body || stage.current.has(j)).map((j) => <option key={j} value={j}>{E.label(j)}</option>)}
                  </select></label>
                <div className="mv-dials">
                  {dials.map((d) => <Dial key={d.c} d={d} value={read(d.c)} used={used.has(d.c)} onLive={(v) => dial(d, v, true)} onSet={(v) => dial(d, v)} onEnd={settle} />)}
                </div>
                <div className="mv-row">
                  <button disabled={!partUsed.length} onClick={() => change(E.setAt(move, t, Object.fromEntries(partUsed.map((c) => [c, E.still(move.posture, c)]))))}>Straighten it</button>
                  <button disabled={!partUsed.length} onClick={() => change(E.release(move, partUsed))} title="Leave this part out of the movement, so it does what it was doing anyway">Leave it out</button>
                </div>
                <p className="muted">Moves: {summary(used)}. The rest of the body carries on with whatever they were doing.</p>
              </> : <p className="muted">Play it to have a look. To bend anything, make your own version of it.</p>)}
              {move && tab === 'use' && <Use move={move} builtin={list.builtin} people={people} places={places} onChange={change} />}
            </div>
            {move && (ask ? (
              <div className="mv-ask">
                <p>{ask.remove ? (move.builtin ? 'Put this movement back to how it came?' : `Delete ${move.name}?`) : `${move.name} has changes you haven't saved.`}</p>
                {ask.remove ? <button className="danger" onClick={remove}>{move.builtin ? 'Put it back' : 'Delete'}</button> : <>
                  <button className="primary" onClick={async () => { if (await save()) { const f = ask.then; setAsk(null); f() } }}>Save them</button>
                  <button onClick={() => { const f = ask.then; setAsk(null); f() }}>Drop them</button></>}
                <button onClick={() => setAsk(null)}>Cancel</button>
              </div>
            ) : (
              <div className="mv-save">
                <button className="primary" onClick={save} disabled={!dirty}>{dirty ? 'Save' : 'Saved'}</button>
                {inPlay && <button onClick={tryIt} title={`Close this and have ${nameOf(who)} do it, if they are where you are`}>Try it in the room</button>}
                {mine && <button onClick={copy}>Copy</button>}
                {move.id && <button onClick={() => api.exportPack(world, [{ kind: 'move', id: move.id }], false).catch((e) => setErr(e.message))} disabled={dirty} title={dirty ? 'Save it first' : 'Save it as a file, to keep or to share'}>Export</button>}
                {move.id && <button className="danger" onClick={() => setAsk({ remove: true })}>{move.builtin ? 'Put it back' : 'Delete'}</button>}
              </div>
            ))}
          </aside>
        </div>
      </section>
    </div>
  )
}

function summary(used) {
  const parts = []
  for (const [name, re] of [['face', /^(smile|brow|mouth|round|blink)$/], ['head', /^(hd|head|neck)/], ['back', /^(sp|waist|back|chest)/], ['left arm', /^([hetbc]L|shL|(collar|shoulder|elbow|wrist|thumb|index|middle|ring|little)\d?L)/], ['right arm', /^([hetbc]R|shR|(collar|shoulder|elbow|wrist|thumb|index|middle|ring|little)\d?R)/],
    ['hips', /^hip[XYZPR]|^hipYaw/], ['left leg', /^([fpyk]L|(hip|knee|ankle|toes)L\.)/], ['right leg', /^([fpyk]R|(hip|knee|ankle|toes)R\.)/], ['whole body', /^(up|spin|goX|goZ|pitch|roll|lift)$/]]) if ([...used].some((c) => re.test(c) && !(name === 'hips' && /\./.test(c)))) parts.push(name)
  return parts.length ? parts.join(', ') : 'nothing yet'
}

// One number: a slider and the figure itself, in degrees, centimetres or parts of a hundred.
function Dial({ d, value, used, onLive, onSet, onEnd }) {
  const k = (d.kind === 'angle' ? deg : 100) * d.sign, unit = d.kind === 'angle' ? '°' : d.kind === 'length' ? 'cm' : '%'
  const [text, setText] = useState(null), lo = Math.min(d.min * k, d.max * k), hi = Math.max(d.min * k, d.max * k), v = value * k
  const commit = () => { if (text !== null && text.trim() !== '' && Number.isFinite(+text)) onSet(Math.max(lo, Math.min(hi, +text)) / k); setText(null) }
  return (
    <label className={`mv-dial ${used ? 'used' : ''}`}>
      <span>{d.name}</span>
      <input type="range" min={lo} max={hi} step="1" value={Math.round(v)} onChange={(e) => onLive(+e.target.value / k)} onPointerUp={onEnd} onKeyUp={onEnd} onDoubleClick={() => onSet(0)} aria-label={d.name} />
      <span className="mv-num"><input value={text ?? Math.round(v)} onChange={(e) => setText(e.target.value)} onBlur={commit} onKeyDown={(e) => e.key === 'Enter' && commit()} aria-label={`${d.name}, ${unit}`} />{unit}</span>
    </label>
  )
}
