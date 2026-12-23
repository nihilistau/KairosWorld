import React, { useEffect, useMemo, useState } from 'react'
import { api } from '../api.js'
import Engine, { Checks, JobBar, useJob } from './Engine.jsx'
import People, { Pronouns, swap } from './People.jsx'
import { LessonList } from '../Tutorials.jsx'
import './setup.css'

// First-time setup: four short steps over whichever interface comes after it. Nothing is made
// until the last one, and what you have typed survives a reload. App.jsx shows it only when the
// gateway says this copy is fresh.

const DRAFT = 'kw-setup-draft'
const STEPS = [['you', 'You'], ['engine', 'Their voice'], ['people', 'The people'], ['look', 'The look']]
const readDraft = () => { try { return JSON.parse(localStorage.getItem(DRAFT)) || {} } catch { return {} } }

export default function Setup({ skins, skin, onSkin }) {
  const [info, setInfo] = useState(null)
  const [d, setD] = useState(() => ({ step: 0, you: { name: '', pronouns: 'they/them', summary: '' }, people: {}, model: null, style: 'original', ...readDraft() }))
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [job, setJob, moving] = useJob()
  const upd = (patch) => setD((x) => ({ ...x, ...patch }))
  useEffect(() => { localStorage.setItem(DRAFT, JSON.stringify(d)) }, [d])
  const load = (refresh) => api.setup(refresh).then((i) => { setInfo(i); setJob(i.job) }).catch((e) => setErr(e.message))
  useEffect(() => { load() }, [])

  const starter = info?.starters.find((s) => s.id === d.starter) || info?.starters[0]
  const names = useMemo(() => {
    if (!starter) return {}
    return { [starter.you.name]: d.you.name.trim(), ...Object.fromEntries(starter.people.map((p) => [p.name, (d.people[p.id]?.name || '').trim()])) }
  }, [starter, d.you.name, d.people])

  const finish = async (over = {}) => {
    setBusy(true); setErr('')
    try {
      const people = Object.fromEntries(Object.entries(d.people).filter(([id]) => starter?.people.some((p) => p.id === id)))
      const r = await api.setupCreate({
        starter: starter?.id, world_name: d.world_name, you: d.you, people, model: d.model || '',
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone, ...over })
      localStorage.removeItem(DRAFT)
      localStorage.setItem('kw-user', r.user)
      localStorage.setItem('kw-style', d.style)
      location.href = location.pathname
    } catch (e) { setErr(e.message); setBusy(false) }
  }

  const go = (n) => { setErr(''); upd({ step: n }); document.querySelector('.set-main')?.scrollTo(0, 0) }
  const step = STEPS[d.step][0]
  const you = d.you.name.trim()
  const bar = step !== 'engine' && job && job.stage !== 'idle' && d.model === 'my-engine'

  return (
    <div className={`set ${bar ? 'has-job' : ''}`}>
      <nav className="set-rail" aria-label="Steps">
        <div className="set-brand">Kairos-World</div>
        <ol>
          {STEPS.map(([id, label], i) => (
            <li key={id} className={i === d.step ? 'on' : i < d.step ? 'done' : ''}>
              <button disabled={i > d.step} onClick={() => go(i)} aria-current={i === d.step ? 'step' : undefined}>{label}</button>
            </li>
          ))}
        </ol>
        <div className="grow" />
        <button className="link" disabled={busy || !info} onClick={() => finish()}>Skip the rest</button>
      </nav>

      <main className="set-main">
        {!info && !err && <p className="muted">Looking at this computer…</p>}

        {step === 'you' && info && (
          <section>
            <h1>Who are you?</h1>
            <p className="lead">There's a world here, with people in it who will get to know you. The world and everything said in it is kept on this computer.</p>
            <div className="f2">
              <label className="fld">Your name<input autoFocus value={d.you.name} maxLength={60} placeholder="What they'll call you"
                onChange={(e) => upd({ you: { ...d.you, name: e.target.value } })} onKeyDown={(e) => { if (e.key === 'Enter' && you) go(1) }} /></label>
              <label className="fld">Your pronouns<Pronouns value={d.you.pronouns} onChange={(v) => upd({ you: { ...d.you, pronouns: v } })} /></label>
            </div>
            <label className="fld">Something they'd know about you
              <textarea rows={3} value={d.you.summary} placeholder="Works nights, makes terrible puns, has a dog called Biscuit"
                onChange={(e) => upd({ you: { ...d.you, summary: e.target.value } })} /></label>
            <div className="set-next"><button className="primary big" disabled={!you} onClick={() => go(1)}>Next</button></div>
          </section>
        )}

        {step === 'engine' && info && (
          <section>
            <h1>What do they think with?</h1>
            <p className="lead">The people in your world speak through a language model that runs on your own computer.</p>
            {d.model !== null && d.model !== undefined && d.model !== '' && !moving && job?.stage !== 'failed' && job?.stage !== 'paused'
              ? <div className="settled"><b>That's settled.</b> {d.model === 'my-server' ? `Connected${d.model_name ? ` to ${d.model_name}` : ''}.` : 'The engine is set up.'} <button className="link" onClick={() => upd({ model: null })}>Choose again</button></div>
              : <Engine info={info} onRefresh={() => load(true)} job={job} setJob={setJob}
                        onChosen={(model, name) => { upd({ model, model_name: name, step: 2 }); setErr('') }} />}
            <div className="set-next"><button onClick={() => go(0)}>Back</button>
              {(d.model || moving) && <button className="primary big" onClick={() => go(2)}>Next</button>}</div>
          </section>
        )}

        {step === 'people' && starter && (
          <section>
            <h1>Meet {starter.people.map((p) => d.people[p.id]?.name || p.name).join(', ').replace(/, ([^,]*)$/, ' and $1')}</h1>
            <p className="lead">They work as they are. Change anything now, or later in Characters.</p>
            {info.starters.length > 1 && (
              <div className="ways" role="radiogroup" aria-label="World">
                {info.starters.map((s) => (
                  <button key={s.id} role="radio" aria-checked={s.id === starter.id} className={`way ${s.id === starter.id ? 'on' : ''}`} onClick={() => upd({ starter: s.id })}>
                    <b>{s.name}{s.kind === 'story' ? ', a story' : ''}</b><span>{cut(s.id === starter.id ? swap(s.description, names) : s.description, 170)}</span>
                  </button>
                ))}
              </div>
            )}
            <People key={starter.id} starter={starter} names={names} edits={d.people} setEdits={(people) => upd({ people })} traits={info.traits} relations={info.relations} />
            <div className="set-next"><button onClick={() => go(1)}>Back</button><button className="primary big" onClick={() => go(3)}>Next</button></div>
          </section>
        )}

        {step === 'look' && info && (
          <section>
            <h1>How do you want to see it?</h1>
            <p className="lead">You can switch between these at any time.</p>
            <div className="looks" role="radiogroup" aria-label="Interface">
              {[['original', 'On a desk', 'Pictures of the people and places beside a chat, with the map and editors along the bottom.'],
                ['2.0', 'From the inside', 'Walk around the house in 3D, open doors, and talk to whoever you find. Needs a graphics card.']].map(([id, t, b]) => (
                  <button key={id} role="radio" aria-checked={d.style === id} className={`look look-${id === '2.0' ? '3d' : '2d'} ${d.style === id ? 'on' : ''}`} onClick={() => upd({ style: id })}>
                    <Sketch inside={id === '2.0'} /><b>{t}</b><span>{b}</span>
                  </button>
              ))}
            </div>
            <div className="f2">
              <label className="fld">Colours<select value={skin} onChange={(e) => onSkin(e.target.value)}>{skins.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
              <label className="fld">Name your world<input value={d.world_name || ''} maxLength={80} placeholder={you ? `${you}'s world` : 'My world'} onChange={(e) => upd({ world_name: e.target.value })} /></label>
            </div>
            <div className="set-next"><button onClick={() => go(2)}>Back</button>
              <button className="primary big" disabled={busy} onClick={() => finish()}>{busy ? 'Making your world…' : 'Go in'}</button></div>
          </section>
        )}
        {err && <div className="err" role="alert" onClick={() => setErr('')}>{err}</div>}
      </main>
      {bar && <div className="set-job"><JobBar job={job} setJob={setJob} small /></div>}
    </div>
  )
}

const cut = (t, n) => (t.length > n ? `${t.slice(0, n).replace(/\s+\S*$/, '')}…` : t)

function Sketch({ inside }) {
  return inside ? (
    <svg viewBox="0 0 240 130" aria-hidden="true">
      <path d="M0 0 70 34V96L0 130M240 0 170 34V96L240 130M70 34H170M70 96H170" />
      <path className="hi" d="M104 96V52h30v44M128 75v3" /><path d="M14 122c0-26 8-34 22-34s18 10 18 28" /><path d="M188 52l30-12v26l-30 6z" />
    </svg>
  ) : (
    <svg viewBox="0 0 240 130" aria-hidden="true">
      <rect x="8" y="10" width="92" height="88" rx="5" /><rect x="110" y="10" width="122" height="88" rx="5" />
      <circle className="hi" cx="54" cy="44" r="13" /><path className="hi" d="M28 98c0-24 10-34 26-34s26 10 26 34" />
      <path d="M122 28h62M122 40h42M176 58h44M160 70h60M122 86h98" /><path d="M66 114h12M88 114h12M110 114h12M132 114h12M154 114h12" />
    </svg>
  )
}

// The same things again later: the Setup and help app, from the dock or the phone.
export function SetupApp({ user, model, onClose, onLesson, onChanged }) {
  const [info, setInfo] = useState(null)
  const [eng, setEng] = useState(null)
  const [job, setJob, moving] = useJob()
  const [change, setChange] = useState(false)
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [another, setAnother] = useState('')
  const load = (r) => Promise.all([api.setup(r).then(setInfo), api.engine(user).then(setEng)]).catch((e) => setErr(e.message))
  useEffect(() => { load() }, [])
  useEffect(() => {
    if (!eng?.starting) return
    const t = setInterval(() => api.engine(user).then(setEng).catch(() => {}), 2000)
    return () => clearInterval(t)
  }, [eng?.starting])
  const chosen = async (name) => {
    try {
      if (!info.done) { setMsg(`Saved as the model profile ${name} in ${info.dest}.`); return }
      await api.setupModel(user, name); setChange(false); setMsg('Saved.'); onChanged(); load()
    } catch (e) { setErr(e.message) }
  }
  const engine = (what) => api.engineDo(what, user).then(setEng).catch((e) => setErr(e.message))
  const ok = model.state === 'ok'
  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="win app-win ed-win">
        <div className="win-title">Setup and help<button className="x" onClick={onClose} title="Close">×</button></div>
        <div className="set-app">
          <section>
            <h3>Lessons</h3>
            <LessonList user={user} onStart={onLesson} />
          </section>
          <section>
            <h3>Their voice</h3>
            {err && <div className="err" onClick={() => setErr('')}>{err}</div>}
            {msg && <div className="ok-note">{msg}</div>}
            {moving || job?.stage === 'paused' || job?.stage === 'failed' ? <JobBar job={job} setJob={setJob} /> : null}
            {!moving && (
              <div className={`check ${ok ? 'ok' : 'warn'}`}>
                <i aria-hidden="true">{ok ? '✓' : '!'}</i>
                <div><b>{ok ? 'Working' : eng?.starting ? 'Starting' : 'Not answering'}</b> <span>{ok ? model.models?.map((x) => x.split(/[\\/]/).pop()).join(', ') : eng?.starting ? 'The first load can take a few minutes.' : eng?.error || model.error}</span></div>
                {!ok && eng?.can_start && !eng.starting && <button className="primary" onClick={() => engine('start')}>Start it</button>}
                {ok && eng?.ours && <button onClick={() => engine('stop')}>Stop it</button>}
              </div>
            )}
            {info?.done && !change && !moving && <button onClick={() => setChange(true)}>Use a different model</button>}
            {change && info && <Engine info={info} onRefresh={() => load(true)} job={job} setJob={setJob} onChosen={chosen} allowLater={false} />}
          </section>
          <section>
            <h3>This computer</h3>
            {info ? <Checks info={info} onAgain={() => load(true)} all /> : <p className="muted">Looking…</p>}
          </section>
          <section>
            {info?.done && (
              <>
                <h3>Another world from a starter</h3>
                <div className="row-inline">
                  {info.starters.map((s) => (
                    <button key={s.id} disabled={!!another} onClick={() => {
                      setAnother(s.id)
                      api.setupCreate({ another: true, starter: s.id, world_name: s.name, model: model.name, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone })
                        .then(() => { setMsg(`${s.name} is ready. Switch to it in Worlds.`); onChanged() }).catch((e) => setErr(e.message)).finally(() => setAnother(''))
                    }}>{another === s.id ? 'Making it…' : s.name}</button>
                  ))}
                </div>
              </>
            )}
            <h3>Links</h3>
            {info?.links.map((l) => <div key={l.id} className="les"><div><a href={l.url} target="_blank" rel="noreferrer">{l.title}</a><div className="muted">{l.about}</div></div></div>)}
          </section>
        </div>
      </section>
    </div>
  )
}
