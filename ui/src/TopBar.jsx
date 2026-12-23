import React, { useState } from 'react'

export default function TopBar({ room, model, skins, skin, onSkin, users, user, onUser, playingAs, onPlayAs, canStopEngine, onShutdown, extra, job, onModel }) {
  const [asking, setAsking] = useState(false)
  const cast = room ? [...room.people, ...(room.away || [])] : []
  const light = model.state === 'ok' ? 'on' : model.state === 'down' ? 'off' : 'wait'
  const title = model.state === 'ok' ? `${model.name}: ${model.models?.join(', ') || 'answering'}`
    : model.state === 'down' ? model.error : 'checking the model'
  // While setup is still fetching the engine, the light says how far it has got.
  const pct = job?.total_bytes ? Math.floor((job.done_bytes / job.total_bytes) * 100) : 0
  const label = !job ? ({ 'my-engine': 'Engine', 'my-server': 'Model server' }[model.name] || model.name || 'model')
    : { downloading: `Downloading ${pct}%`, paused: `Download paused, ${pct}%`, unpacking: 'Unpacking', converting: 'Converting',
        starting: 'Engine starting', failed: 'Setup stopped' }[job.stage]
  return (
    <header className="topbar">
      <div className="tb-left">
        <span className="tb-world">{room?.world?.name || 'Kairos-World'}</span>
        {room && <span className="tb-place">{room.location.name}</span>}
      </div>
      <div className="tb-centre">
        {room && <span className="tb-time" title={room.now}>{room.time}</span>}
      </div>
      <div className="tb-right">
        {extra}
        <button className={`tb-light ${job ? (job.stage === 'failed' ? 'off' : 'wait') : light}`} title={job?.error || title} onClick={onModel}>{label}</button>
        {cast.length > 1 && onPlayAs && (
          <select value={playingAs || ''} onChange={(e) => onPlayAs(e.target.value)}
                  title="Who you play. Switch any time: the scene carries on and the one you leave remembers what you did as them.">
            {cast.map((c) => <option key={c.id} value={c.id}>as {c.name}</option>)}
          </select>
        )}
        {users.length > 1 && (
          <select value={user} onChange={(e) => onUser(e.target.value)} title="Who is playing">
            {users.map((u) => <option key={u.name} value={u.name}>{u.display_name}</option>)}
          </select>
        )}
        <select value={skin} onChange={(e) => onSkin(e.target.value)} title="Skin">
          {skins.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
        {onShutdown && (
          <span className="tb-shut">
            <button className="ghost" onClick={() => setAsking(!asking)} title="Shut down">⏻ Shut down</button>
            {asking && (
              <div className="tb-shut-menu">
                <div className="muted">Everything is saved as it happens.</div>
                {canStopEngine && <button className="primary" onClick={() => { setAsking(false); onShutdown(true) }}>The world and its engine</button>}
                <button className={canStopEngine ? '' : 'primary'} onClick={() => { setAsking(false); onShutdown(false) }}>
                  {canStopEngine ? 'Only the world' : 'Shut the world down'}</button>
                <button className="ghost" onClick={() => setAsking(false)}>Cancel</button>
              </div>
            )}
          </span>
        )}
      </div>
    </header>
  )
}
