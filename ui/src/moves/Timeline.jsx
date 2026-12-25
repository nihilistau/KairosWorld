import React, { useRef } from 'react'
import { SNAP, snap } from './edit.js'

// The movement as a line of time: a diamond for each pose, a marker for now. Drag the marker to look
// through it, drag a diamond to make something happen earlier or later.

const EASES = [['smooth', 'Smoothly'], ['linear', 'Evenly'], ['hold', 'Hold, then jump']]

export default function Timeline({ move, mine, t, head, playing, speed, selected, onT, onPlay, onSpeed, onSlide, onSlid, onAdd, onRemove, onEase, onLength, onLoop }) {
  const line = useRef(null), stretch = useRef(true)
  const L = move.length, at = (e) => { const r = line.current.getBoundingClientRect(); return snap(Math.max(0, Math.min(L, (e.clientX - r.left) / r.width * L))) }
  const drag = (e, onMove, onEnd) => {
    e.preventDefault(); e.stopPropagation(); line.current.focus()
    const mv = (x) => onMove(at(x)), up = () => { window.removeEventListener('pointermove', mv); window.removeEventListener('pointerup', up); window.removeEventListener('pointercancel', up); onEnd?.() }
    window.addEventListener('pointermove', mv); window.addEventListener('pointerup', up); window.addEventListener('pointercancel', up)
  }
  const every = [0.1, 0.25, 0.5, 1, 2, 5, 10].find((s) => L / s <= 12) || 10
  const marks = Array.from({ length: Math.floor(L / every + 1e-6) + 1 }, (_, i) => i * every)
  return (
    <div className="mv-time">
      <div className="mv-play">
        <button className="primary" onClick={onPlay} title="Space">{playing ? 'Stop' : 'Play'}</button>
        <select value={speed} onChange={(e) => onSpeed(+e.target.value)} aria-label="Speed">{[0.25, 0.5, 1, 2].map((s) => <option key={s} value={s}>{s === 1 ? 'Normal speed' : s < 1 ? `${s * 100}% speed` : 'Twice as fast'}</option>)}</select>
        <span className="mv-now">{t.toFixed(2)} of {L.toFixed(2)} s</span>
        {mine && <>
          <label className="mv-len">Length <input key={L} type="number" min="0.1" max="60" step="0.1" defaultValue={L} onKeyDown={(e) => e.key === 'Enter' && e.target.blur()} onBlur={(e) => { const v = +e.target.value; if (v >= 0.1 && v <= 60 && v !== L) onLength(v, stretch.current); else e.target.value = L }} /> s</label>
          <label title="Off: the poses stay where they are and only the end moves"><input type="checkbox" defaultChecked onChange={(e) => { stretch.current = e.target.checked }} />Stretch the poses</label>
          <label title="It goes round and round for as long as they are at it"><input type="checkbox" checked={!!move.loop} onChange={(e) => onLoop(e.target.checked)} />Loop</label>
        </>}
      </div>
      <div className="mv-line" ref={line} tabIndex={0} aria-label="Timeline" onPointerDown={(e) => { onT(at(e)); drag(e, onT) }}>
        {marks.map((m) => <span key={m} className="mv-tick" style={{ left: `${m / L * 100}%` }}>{+m.toFixed(2)}</span>)}
        <div className="mv-track" />
        {move.keys.map((k, i) => (
          <button key={i} className={`mv-key ${i === selected ? 'on' : ''} ${k.ease}`} style={{ left: `${k.t / L * 100}%` }} title={`Pose at ${k.t.toFixed(2)} s`} disabled={!mine}
                  onClick={() => onT(k.t)}
                  onPointerDown={(e) => { if (e.button) return; onT(k.t); let n = i, from = e.clientX, moved = false; drag(e, (x) => { moved ||= Math.abs(x - k.t) > SNAP / 2; if (moved) n = onSlide(n, x) }, () => moved && onSlid()); void from }} />
        ))}
        <div className="mv-head" ref={head} style={{ left: `${t / L * 100}%` }} />
      </div>
      {mine && <div className="mv-keys">
        <button onClick={onAdd} disabled={selected >= 0} title="Hold the body as it is at this moment (K)">Add a pose here</button>
        <button onClick={onRemove} disabled={selected < 0 || move.keys.length < 2} title="Delete">Remove this pose</button>
        <label>On to the next pose <select value={move.keys[selected]?.ease || 'smooth'} disabled={selected < 0} onChange={(e) => onEase(e.target.value)}>{EASES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <span className="muted">{selected < 0 ? 'Bending anything here makes a new pose.' : `Pose ${selected + 1} of ${move.keys.length}`}</span>
      </div>}
    </div>
  )
}
