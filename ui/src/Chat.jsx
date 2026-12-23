import React, { useEffect, useRef, useState } from 'react'
import { api } from './api.js'
import { MediaStrip } from './Media.jsx'

function Line({ row, name, you, world, onMedia }) {
  if (row.speaker === '_world') return <div className="line world">{row.text}</div>
  return (
    <div className={`line ${you ? 'you' : 'them'}`}>
      {!you && <div className="who">{name}</div>}
      <div className={`bubble ${row.unprompted ? 'unprompted' : ''}`} title={row.unprompted ? 'Said without being asked' : undefined}>{row.text}</div>
      {row.media?.length > 0 && (
        <div className="line-media">
          {row.media.map((m) => m.type === 'video'
            ? <video key={m.id} src={api.mediaUrl(world, m.id)} muted playsInline preload="metadata" onClick={() => onMedia?.(m)} />
            : <img key={m.id} src={api.mediaUrl(world, m.id)} alt="" onClick={() => onMedia?.(m)} />)}
        </div>
      )}
    </div>
  )
}

function PlayBar({ playing, auto, onAuto, onStop, onBeatDone, busy, world, onMedia, onChanged }) {
  const [open, setOpen] = useState(true)
  const list = playing.beat_list || []
  return (
    <div className="playbar-wrap">
      <div className="playbar">
        <span>▶ {playing.name}</span>
        <span className="muted">{playing.beat_title} ({playing.beat + 1} of {playing.beats})</span>
        <span className="grow" />
        <button onClick={() => onAuto(!auto)}>{auto ? 'Pause' : 'Carry on'}</button>
        <button onClick={onStop}>Stop</button>
        {list.length > 0 && (
          <button className="ghost" onClick={() => setOpen(!open)} title={open ? 'Hide the beats' : 'Show the beats'}>
            {open ? '▴' : '▾'}
          </button>
        )}
      </div>
      {open && list.length > 0 && (
        <ol className="play-beats">
          {list.map((b, i) => (
            <li key={i} className={b.done ? 'done' : i === playing.beat ? 'now' : ''}>
              <div className="pb-text">
                <b>{b.title}</b> <span className="muted">{b.goal}</span>
                {i === playing.beat && !auto && <em className="muted"> · paused: what you say now is steered here</em>}
              </div>
              <span className="pb-act">
                {b.done && <span className="muted">done</span>}
                {i === playing.beat && (
                  <button disabled={busy} onClick={onBeatDone} title="This beat has happened: move the story on">Mark done</button>
                )}
              </span>
              {(i === playing.beat || b.media?.length > 0) && (
                <MediaStrip world={world} beat={`${playing.arc}:${i}`} small onClick={onMedia} onChanged={onChanged} />
              )}
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}

export default function Chat({ room, live, busy, error, onSend, onDismissError, onCall, onMap, world, onMedia, playing, auto, onAuto, onStop, onBeatDone, onChanged }) {
  const [text, setText] = useState('')
  const end = useRef(null)
  const names = Object.fromEntries((room?.people || []).map((p) => [p.id, p]))
  const me = room?.people?.find((p) => p.you)?.id

  useEffect(() => { end.current?.scrollIntoView({ block: 'end' }) }, [room?.rows?.length, live?.text])

  const submit = (e) => {
    e.preventDefault()
    if (busy) return
    onSend(text)
    setText('')
  }

  return (
    <section className="chat">
      {playing && <PlayBar playing={playing} auto={auto} onAuto={onAuto} onStop={onStop} onBeatDone={onBeatDone}
                           busy={busy} world={world} onMedia={onMedia} onChanged={onChanged} />}
      <div className="lines">
        {room && room.rows.length === 0 && !live && (
          <div className="hint">{room.location.description || 'Say hello.'}</div>
        )}
        {room?.rows.map((r, i) => (
          <Line key={i} row={r} name={names[r.speaker]?.name || r.speaker} you={r.speaker === me} world={world} onMedia={onMedia} />
        ))}
        {room && room.people.length === 1 && !live && (
          <div className="alone">
            <div>Nobody else is here.</div>
            {room.away.filter((a) => a.nearby).map((a) => (
              <div key={a.id} className="away-row">
                {a.name} is in the {a.place.toLowerCase()}{a.doing ? `, ${a.doing}` : ''}.
                <button onClick={() => onCall(a.id)}>Call {a.name} over</button>
              </div>
            ))}
            <button className="ghost" onClick={onMap}>Open the map</button>
          </div>
        )}
        {live && (
          <div className="line them">
            <div className="who">{live.name}</div>
            <div className="bubble">{live.text || <span className="typing">…</span>}</div>
          </div>
        )}
        <div ref={end} />
      </div>
      {error && <div className="err" onClick={onDismissError} title="Dismiss">{error}</div>}
      <form className="say" onSubmit={submit}>
        <textarea value={text} rows={2} placeholder={busy ? 'Waiting for a reply…' : playing && !auto ? `Paused on "${playing.beat_title}": take a turn toward it, or send nothing to let them` : 'Say something, or send nothing to let them speak'}
                  onChange={(e) => setText(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) submit(e) }} />
        <button type="submit" disabled={busy}>Send</button>
      </form>
    </section>
  )
}
