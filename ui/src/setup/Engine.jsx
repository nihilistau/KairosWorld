import React, { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'

const gb = (b) => `${(b / 2 ** 30).toFixed(b < 2 ** 30 ? 2 : 1)} GB`

// How far the engine and model have got. Polled only while something is moving.
export function useJob(initial) {
  const [job, setJob] = useState(initial || null)
  const moving = ['downloading', 'unpacking', 'converting', 'starting'].includes(job?.stage)
  const load = () => api.setupStatus().then(setJob).catch(() => {})
  useEffect(() => { if (!initial) load() }, [])
  useEffect(() => {
    if (!moving) return
    const t = setInterval(load, 1500)
    return () => clearInterval(t)
  }, [moving])
  return [job, setJob, moving]
}

// How long is left, from the last half minute or so. Nothing until there is enough to go on.
function useLeft(job) {
  const seen = useRef([])
  if (job?.stage !== 'downloading') { seen.current = []; return '' }
  const s = seen.current
  const last = s[s.length - 1]
  if (!last || job.done_bytes !== last.b) s.push({ t: Date.now(), b: job.done_bytes })
  while (s.length > 20) s.shift()
  const [a, z] = [s[0], s[s.length - 1]]
  if (z.t - a.t < 8000 || z.b <= a.b) return ''
  const min = ((job.total_bytes - z.b) / ((z.b - a.b) / (z.t - a.t))) / 60000
  return min < 1.5 ? 'about a minute left' : min < 90 ? `about ${Math.round(min)} minutes left` : `about ${Math.round(min / 60)} hours left`
}

const WORDS = { downloading: 'Downloading', unpacking: 'Unpacking', converting: 'Converting', starting: 'Starting', paused: 'Paused', failed: 'Stopped', ready: 'Ready' }

export function JobBar({ job, setJob, small }) {
  const [err, setErr] = useState('')
  const left = useLeft(job)
  if (!job || job.stage === 'idle') return null
  const part = job.stage === 'downloading' || job.stage === 'paused'
  const pct = !job.total_bytes ? 0 : part ? Math.min(100, (job.done_bytes / job.total_bytes) * 100) : 100
  const act = (f) => { setErr(''); f().then(setJob).catch((e) => setErr(e.message)) }
  const what = job.stage === 'converting' ? `${job.model} for the Kairos engine. This takes a few minutes`
    : job.stage === 'starting' ? 'the engine. The first load can take a few minutes'
      : job.stage === 'ready' ? `: ${job.model} on ${job.engine}` : job.stage === 'unpacking' ? job.engine : job.model
  return (
    <div className={`job ${small ? 'small' : ''} ${job.stage}`} role="status">
      <div className="job-line">
        <span><b>{WORDS[job.stage]}</b>{job.stage === 'ready' ? '' : ' '}{what}</span>
        {part && <span className="muted">{gb(job.done_bytes)} of {gb(job.total_bytes)}{left && `, ${left}`}</span>}
        {job.stage === 'downloading' && <button onClick={() => act(api.setupPause)}>Pause</button>}
        {(job.stage === 'paused' || job.stage === 'failed') && <button className="primary" onClick={() => act(() => api.setupStart(true))}>{job.stage === 'paused' ? 'Carry on' : 'Try again'}</button>}
      </div>
      {job.stage !== 'ready' && <div className={`job-bar ${part ? '' : 'busy'}`}><i style={{ width: `${pct}%` }} /></div>}
      {(err || job.error) && <div className="job-err">{err || job.error}</div>}
    </div>
  )
}

export function Checks({ info, onAgain, all }) {
  const [open, setOpen] = useState(!!all)
  const [busy, setBusy] = useState(false)
  const webgl = useRef(null)
  if (webgl.current === null) {
    try { webgl.current = !!document.createElement('canvas').getContext('webgl2') } catch { webgl.current = false }
  }
  const rows = [...info.checks.filter((r) => !all || r.id !== 'server'), webgl.current
    ? { id: '3d', title: '3D world', state: 'ok', detail: 'This browser can show it.' }
    : { id: '3d', title: '3D world', state: 'warn', detail: "This browser can't show it. The original interface works, or try Chrome or Edge with hardware acceleration on." }]
  const bad = rows.filter((r) => r.state !== 'ok' && (all || r.id !== 'server'))
  const again = async () => { setBusy(true); try { await onAgain() } finally { setBusy(false) } }
  return (
    <div className="checks">
      {(open ? rows : bad).map((r) => (
        <div key={r.id} className={`check ${r.state}`}>
          <i aria-hidden="true">{r.state === 'ok' ? '✓' : '!'}</i>
          <div><b>{r.title}</b> <span>{r.detail}</span></div>
          {r.link && <a className="btn" href={r.link} target="_blank" rel="noreferrer">Get it</a>}
        </div>
      ))}
      <div className="row-inline">
        {!all && <button className="link" onClick={() => setOpen(!open)}>{open ? 'Show less' : `Show everything checked (${rows.length})`}</button>}
        <button className="link" onClick={again} disabled={busy}>{busy ? 'Checking…' : 'Check again'}</button>
      </div>
    </div>
  )
}

// Pick where the characters' words come from. onChosen(profile name) runs once it is settled:
// 'my-engine' as soon as the download begins, since it can finish while you do other things.
export default function Engine({ info, onRefresh, job, setJob, onChosen, allowLater = true }) {
  const up = info.servers.filter((s) => s.state === 'ok' || s.state === 'needs_key')
  const under = job && !['idle', 'ready'].includes(job.stage)
  const [way, setWay] = useState(up.length ? 'mine' : 'get')
  const [engine, setEngine] = useState(info.suggest.engine)
  const [model, setModel] = useState(info.suggest.model)
  const [dest, setDest] = useState(info.dest)
  const [have, setHave] = useState('')
  const [more, setMore] = useState(false)
  const [plan, setPlan] = useState(null)
  const [agreed, setAgreed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [srv, setSrv] = useState(() => (up[0] ? { ...up[0], model: up[0].models[0] || '', key: '' } : { base_url: 'http://127.0.0.1:1234', dialect: 'generic', model: '', key: '', models: [] }))
  const asked = useRef(0)

  const m = info.models.find((x) => x.id === model)
  const e = info.engines.find((x) => x.id === engine)

  const look = async () => {
    const n = ++asked.current
    setPlan(null); setAgreed(false); setErr(''); setBusy(true)
    try {
      const p = await api.setupPlan({ engine, model, dest, have })
      if (n === asked.current) setPlan(p)
    } catch (x) { if (n === asked.current) setErr(x.message) } finally { if (n === asked.current) setBusy(false) }
  }
  useEffect(() => {
    if (way !== 'get' || under) return
    const t = setTimeout(look, 500)
    return () => clearTimeout(t)
  }, [way, engine, model, dest, have])

  const fetchIt = async () => {
    setErr(''); setBusy(true)
    try { setJob(await api.setupStart(true)); onChosen('my-engine') } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  const useMine = async () => {
    setErr(''); setBusy(true)
    try { const r = await api.setupServer(srv); onChosen(r.profile, r.model) } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  if (under) {
    return (
      <div className="eng">
        <JobBar job={job} setJob={setJob} />
        <p className="muted">You can carry on while this runs, and close the window too. If the computer is turned off it picks up where it stopped.</p>
      </div>
    )
  }
  return (
    <div className="eng">
      <div className="ways" role="radiogroup" aria-label="Where the words come from">
        {[['get', 'Set one up for me', 'Downloads an engine and a model that suit this computer.'],
          ['mine', up.length ? `Use ${up[0].title}` : 'Use one I run', up.length ? 'It is already running here.' : 'LM Studio, Ollama, another computer, or a service with a key.'],
          ...(allowLater ? [['later', 'Later', 'Look around first. Nobody can talk until there is one.']] : [])].map(([id, t, d]) => (
            <button key={id} role="radio" aria-checked={way === id} className={`way ${way === id ? 'on' : ''}`} onClick={() => { setWay(id); setErr('') }}>
              <b>{t}</b><span>{d}</span>
            </button>
        ))}
      </div>

      {way === 'get' && (
        <>
          <p>{info.suggest.why}</p>
          <div className="picked">
            <div><span className="muted">Model</span><b>{m?.title}</b></div>
            <div><span className="muted">Engine</span><b>{e?.title}</b></div>
            <button onClick={() => setMore(!more)} aria-expanded={more}>{more ? 'Done' : 'Change'}</button>
          </div>
          {more && (
            <div className="opts">
              <h4>Model</h4>
              {info.models.map((x) => (
                <label key={x.id} className={`opt ${model === x.id ? 'on' : ''}`}>
                  <input type="radio" name="model" checked={model === x.id} onChange={() => setModel(x.id)} />
                  <div><b>{x.title}</b>{x.id === info.suggest.model && <em>suggested</em>}
                    <span>{x.about} About {x.approx_gb} GB{x.min_vram_gb ? `, wants a ${x.min_vram_gb} GB card and ${x.min_ram_gb} GB of memory` : ''}.</span></div>
                </label>
              ))}
              <h4>Engine</h4>
              {info.engines.map((x) => (
                <label key={x.id} className={`opt ${engine === x.id ? 'on' : ''}`}>
                  <input type="radio" name="engine" checked={engine === x.id} onChange={() => setEngine(x.id)} />
                  <div><b>{x.title}</b>{x.id === info.suggest.engine && <em>suggested</em>}<span>{x.about}</span></div>
                </label>
              ))}
              <h4>Folders</h4>
              <label className="fld">Keep the downloads in<input value={dest} onChange={(x) => setDest(x.target.value)} spellCheck="false" /></label>
              <label className="fld">Look for models I already have in<input value={have} placeholder="Leave empty if you don't have any" onChange={(x) => setHave(x.target.value)} spellCheck="false" /></label>
            </div>
          )}
          {m?.uncensored && <div className="warnbox">{info.warning}</div>}
          {!plan && !err && <p className="muted">Looking up the latest release and sizes…</p>}
          {plan && (
            <div className="plan">
              <p>{plan.need_bytes ? <>Downloads <b>{gb(plan.need_bytes)}</b> into {plan.dest}. {gb(plan.free_bytes)} free there.</> : 'Everything is already here.'}
                {plan.items.some((i) => i.reuse) && ' It will use the model you already have.'}</p>
              {!plan.fits && <div className="warnbox">That isn't enough room. Press Change and choose a folder on a bigger drive, or a smaller model.</div>}
              <label className="set-check"><input type="checkbox" checked={agreed} onChange={(x) => setAgreed(x.target.checked)} />
                <span>I accept the model's licence (<a href={plan.licence.url} target="_blank" rel="noreferrer">{plan.licence.name}</a>), and Kairos-World may run {plan.engine_title}, release {plan.release}, from <a href={`https://github.com/${plan.publisher}`} target="_blank" rel="noreferrer">{plan.publisher}</a>.</span></label>
              <button className="primary big" disabled={!agreed || !plan.fits || busy} onClick={fetchIt}>{plan.need_bytes ? 'Download and set up' : 'Set up'}</button>
            </div>
          )}
        </>
      )}

      {way === 'mine' && (
        <div className="mine">
          {up.length > 1 && (
            <label className="fld">Which one
              <select value={srv.base_url} onChange={(x) => { const s = up.find((y) => y.base_url === x.target.value); setSrv({ ...s, model: s.models[0] || '', key: '' }) }}>
                {up.map((s) => <option key={s.base_url} value={s.base_url}>{s.title}</option>)}
              </select></label>
          )}
          <label className="fld">Address<input value={srv.base_url} spellCheck="false" onChange={(x) => setSrv({ ...srv, base_url: x.target.value, models: [], model: '' })} /></label>
          <label className="fld">Model
            {srv.models?.length
              ? <select value={srv.model} onChange={(x) => setSrv({ ...srv, model: x.target.value })}>{srv.models.map((x) => <option key={x}>{x}</option>)}</select>
              : <input value={srv.model} placeholder="Leave empty to use the one it has loaded" onChange={(x) => setSrv({ ...srv, model: x.target.value })} spellCheck="false" />}
          </label>
          <label className="fld">Key<input type="password" autoComplete="off" value={srv.key} placeholder="Only if it asks for one. Kept in a file on this computer" onChange={(x) => setSrv({ ...srv, key: x.target.value })} /></label>
          <button className="primary big" disabled={busy} onClick={useMine}>{busy ? 'Trying it…' : 'Connect'}</button>
          {!up.length && <p className="muted">Don't have one? {info.links.filter((l) => ['lmstudio', 'ollama'].includes(l.id)).map((l, i) => <React.Fragment key={l.id}>{i ? ' or ' : ''}<a href={l.url} target="_blank" rel="noreferrer">{l.title}</a></React.Fragment>)} both work. Start it, load a model, then press Check again.</p>}
        </div>
      )}

      {way === 'later' && <button className="primary big" onClick={() => onChosen('')}>Carry on without one</button>}
      {err && <div className="err" role="alert">{err}</div>}
      <Checks info={info} onAgain={() => onRefresh()} />
    </div>
  )
}
