import React, { Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api.js'
import { applySkin, currentSkin, listSkins } from './skins.js'
import { hueOf } from './moods.js'
import { canDraw3d, useScene3d } from './scene3d.js'
import TopBar from './TopBar.jsx'
import { Stage, WorldPanel, PeoplePanel, LayoutMenu, useLayout, usePicks } from './Panels.jsx'
import Chat from './Chat.jsx'
import Dock, { APPS } from './Dock.jsx'
import Memory from './Memory.jsx'
import MapApp from './Map.jsx'
import Editor from './Editor.jsx'
import Relationships from './Relationships.jsx'
import Graph from './Graph.jsx'
import Worlds from './Worlds.jsx'
import Story from './Story.jsx'
import Media, { Thumb } from './Media.jsx'
import Setup, { SetupApp } from './setup/Setup.jsx'
import { JobBar, useJob } from './setup/Engine.jsx'
import Tutorials from './Tutorials.jsx'
import { did } from './did.js'

// 2.0, the interface inside the 3D world, loads only when it is chosen.
const Play = React.lazy(() => import('./play/Play.jsx'))

// The movement editor brings three.js with it, so it waits until it is opened too.
const Moves = React.lazy(() => import('./moves/Moves.jsx'))

// Dock app id -> the entity kind its editor edits.
const EDITORS = { characters: 'character', locations: 'location', objects: 'item', events: 'event' }

export default function App() {
  const [profiles, setProfiles] = useState(null)
  const [user, setUser] = useState(localStorage.getItem('kw-user') || '')
  const [room, setRoom] = useState(null)
  const [error, setError] = useState('')
  const [skins, setSkins] = useState([])
  const [skin, setSkin] = useState(currentSkin())
  const [model, setModel] = useState({ state: 'checking' })
  const [busy, setBusy] = useState(false)
  const [live, setLive] = useState(null)      // the reply being streamed: {speaker, name, text}
  const [bust, setBust] = useState(0)         // portrait cache-buster after a mood change
  const [app, setApp] = useState(new URLSearchParams(location.search).get('app') || 'chat')  // which app window is open
  const [edit, setEdit] = useState(null)      // {kind, id}: an editor opened from somewhere else
  const [popup, setPopup] = useState(null)    // a picture or video brought up by the story
  const [auto, setAuto] = useState(true)      // a playing story runs on by itself
  const seenShowing = useRef(new Set())
  const [canStopEngine, setCanStopEngine] = useState(false)
  const [style, setStyleRaw] = useState(() => new URLSearchParams(location.search).get('style') || localStorage.getItem('kw-style') || 'original')  // original | 2.0
  const setStyle = (s) => { localStorage.setItem('kw-style', s); setStyleRaw(s); setApp('chat') }
  const [fresh, setFresh] = useState(null)    // a copy nobody has set up yet: first-time setup covers everything
  const [lesson, setLesson] = useState(null)  // a lesson asked for in Setup and help
  const [job, setJob] = useJob()              // an engine still downloading, from setup
  const taps = useRef(new Set())              // 2.0 listens to the reply stream too
  const onEvents = useCallback((f) => { taps.current.add(f); return () => taps.current.delete(f) }, [])
  const [down, setDown] = useState(null)      // after Shut down: what was stopped

  const profile = profiles?.users?.find((u) => u.name === user)
  const world = profile?.world
  const layout = useLayout(user)
  const [picks, setPick] = usePicks(world)
  const scene = useScene3d(world, app === 'map')     // places and people with a 3D model
  const [moments, setMoments] = useState({})  // story pictures in the panels: {world: m, <person id>: m}

  // Profiles and skins, once.
  useEffect(() => {
    api.setupNeeded().then((r) => setFresh(r.needed)).catch(() => setFresh(false))
    api.profiles().then((p) => {
      setProfiles(p)
      if (!p.users.some((u) => u.name === user)) setUser(p.default_user || p.users[0]?.name || '')
    }).catch((e) => setError(`The gateway isn't answering: ${e.message}`))
    api.shutdownInfo().then((r) => setCanStopEngine(!!r.engine)).catch(() => {})
    listSkins().then((list) => {
      setSkins(list)
      applySkin(list.find((s) => s.id === currentSkin()) || list[0])
    })
  }, [])

  useEffect(() => { if (user) localStorage.setItem('kw-user', user) }, [user])

  const reload = useCallback(() => {
    if (!world || !user) return
    api.room(world, user).then((r) => { setRoom(r); setError('') }).catch((e) => setError(e.message))
  }, [world, user])
  useEffect(() => { reload() }, [reload])

  // The room's clock and the model light refresh on their own.
  useEffect(() => {
    if (!world) return
    const t = setInterval(() => { if (!busy) reload() }, 60000)
    return () => clearInterval(t)
  }, [world, busy, reload])
  useEffect(() => {
    if (!profile?.model) return
    const check = () => api.pingModel(profile.model)
      .then((r) => setModel(r.ok ? { state: 'ok', name: profile.model, models: r.models } : { state: 'down', name: profile.model, error: r.error }))
      .catch((e) => setModel({ state: 'down', name: profile.model, error: e.message }))
    check()
    const t = setInterval(check, 30000)
    return () => clearInterval(t)
  }, [profile?.model])

  const focus = room?.people?.find((p) => p.id === (live?.speaker || room?.focus))
  const others = (room?.people || []).filter((p) => !p.you)
  const placeIn3d = !!scene.places[room?.location?.id] && canDraw3d()     // the place is a model: its still picture isn't used
  useEffect(() => {
    document.documentElement.style.setProperty('--mood-h', hueOf(focus?.mood))
  }, [focus?.mood])

  // A picture or video the story brings up plays in the panel of whoever it shows (or the world
  // panel), unless that panel is folded away or the layout says pop-ups.
  const roomRef = useRef(null)
  roomRef.current = room
  const layoutRef = useRef(layout)
  layoutRef.current = layout
  const showMoment = useCallback((m, quiet = false) => {
    const l = layoutRef.current
    if (!m) return
    if (l.moments === 'panels') {
      const here = (roomRef.current?.people || []).filter((p) => !p.you).map((p) => p.id)
      const who = here.find((id) => m.links?.includes(id))
      const target = who && !l.current.people.c ? who : !l.current.world.c ? 'world' : null
      if (target) {
        const url = m.url || api.mediaUrl(world, m.id)
        setMoments((x) => ({ ...x, [target]: { ...m, url } }))
        if (m.type !== 'video') setTimeout(() => setMoments((x) => (x[target]?.id === m.id ? { ...x, [target]: null } : x)), 30000)
        return
      }
    }
    if (!quiet || l.moments === 'popup') setPopup(m)
  }, [world])

  const lastActivity = useRef(Date.now())
  const busyRef = useRef(false)
  busyRef.current = busy

  // Stream a turn (or a nudge) into the room.
  const stream = async (run) => {
    setBusy(true)
    setLive(null)
    try {
      await run((ev) => {
        taps.current.forEach((f) => f(ev))
        if (ev.event === 'said') {
          setRoom((r) => r && { ...r, rows: [...r.rows, ev.row] })
          const clip = ev.row.media?.find((m) => m.type === 'video')
          if (clip) showMoment(clip, true)
        }
        else if (ev.event === 'speaker') { setLive({ speaker: ev.id, name: ev.name, text: '' }) }
        else if (ev.event === 'delta') setLive((l) => l && { ...l, text: l.text + ev.text })
        else if (ev.event === 'replace') setLive((l) => l && { ...l, text: ev.text })
        else if (ev.event === 'done') {
          setRoom((r) => r && {
            ...r, rows: [...r.rows, ev.row],
            people: r.people.map((p) => (p.id === ev.row.speaker ? { ...p, mood: ev.mood } : p)),
          })
          setLive(null)
          setBust((b) => b + 1)
          const clip = ev.row.media?.find((m) => m.type === 'video')
          if (clip) showMoment(clip, true)
        } else if (ev.event === 'beat') {
          if (ev.media?.length) showMoment(ev.media[0])
          reload()
        } else if (ev.event === 'end') {
          setAuto(false)
        } else if (ev.event === 'error') { setLive(null); setError(ev.message) }
      })
    } catch (e) {
      setError(e.message)
      setLive(null)
    } finally {
      setBusy(false)
    }
  }

  const send = async (text) => {
    if (!world || busy) return
    lastActivity.current = Date.now()
    did('said')
    await stream((on) => api.chat(world, user, text, on))
    lastActivity.current = Date.now()
  }

  // When the room has been quiet a few minutes, ask whether anyone wants to say something.
  // The server's rules decide (and usually say no); this only asks.
  useEffect(() => {
    if (!world || !user) return
    const t = setInterval(() => {
      if (busyRef.current || document.visibilityState !== 'visible') return
      if (Date.now() - lastActivity.current < 5 * 60 * 1000) return
      lastActivity.current = Date.now()
      stream((on) => api.nudge(world, user, on))
    }, 60000)
    return () => clearInterval(t)
  }, [world, user])

  // A story being played runs on by itself, a line every few seconds, until paused or over.
  const playing = room?.playing
  useEffect(() => {
    if (!playing || !auto || busy || !world) return
    const t = setTimeout(async () => {
      await stream((on) => api.playStep(world, user, on))
      lastActivity.current = Date.now()
      reload()
    }, 2500)
    return () => clearTimeout(t)
  }, [playing?.scene, playing?.beat, room?.rows?.length, auto, busy, world])

  const playArc = async (arcId) => {
    try {
      const r = await api.arcPlay(world, user, arcId)
      setApp('chat'); setAuto(true)
      if (r.media?.length) showMoment(r.media[0])
      reload()
    } catch (e) { setError(e.message) }
  }
  const beatDone = async () => {
    try {
      const r = await api.playBeatDone(world, user)
      if (r.media?.length) showMoment(r.media[0])
      if (r.ended) setAuto(false)
      reload()
    } catch (e) { setError(e.message) }
  }
  const stopPlay = async () => { try { await api.playStop(world); setAuto(false); reload() } catch (e) { setError(e.message) } }

  const playAs = async (cid) => {
    try { await api.playAs(world, user, cid); const p = await api.profiles(); setProfiles(p); reload() } catch (e) { setError(e.message) }
  }

  // Videos and pictures of an event happening where you are pop up once.
  useEffect(() => {
    const m = room?.showing?.find((x) => !seenShowing.current.has(x.id))
    if (m) { seenShowing.current.add(m.id); showMoment(m) }
  }, [room?.showing])

  const call = async (who) => {
    try { await api.call(world, user, who); reload() } catch (e) { setError(e.message) }
  }

  // The location view's doors: everyone who is with you comes along. (The Map lets you choose.)
  const goTo = async (to) => {
    try { await api.move(world, user, to, others.map((p) => p.id)); reload() } catch (e) { setError(e.message) }
  }

  const shutdown = async (engine) => {
    try {
      if (playing) await api.playStop(world).catch(() => {})
      const r = await api.shutdown(engine)
      setDown(r)
    } catch (e) { setError(`Shut down failed: ${e.message}`) }
  }

  const wear = async (cid, outfit) => {
    try { await api.setCharState(world, cid, { outfit }); setBust((b) => b + 1); reload() } catch (e) { setError(e.message) }
  }

  const pickSkin = (id) => {
    const s = skins.find((x) => x.id === id)
    if (s) { applySkin(s); setSkin(id) }
  }

  if (fresh === null) return null
  if (fresh) return <Setup skins={skins} skin={skin} onSkin={pickSkin} />

  if (down) {
    return (
      <div className="room shut-down">
        <div className="win shut-card">
          <h2>Shut down</h2>
          <p>The world has stopped{down.engine ? ', and so has its engine' : ''}. Everything is saved.</p>
          {down.engine_error && <p className="err">The engine didn't stop: {down.engine_error}</p>}
          <p className="muted">Start it again the way you did last time (kworld.bat, or its shortcut), then reload this page.</p>
        </div>
      </div>
    )
  }

  const setting = profile?.model === 'my-engine' && job && !['idle', 'ready'].includes(job.stage) ? job : null
  const in3d = style === '2.0' && world && user
  return (
    <div className={`room ${in3d ? 'in-play' : ''}`}>
      {in3d ? (
        <Suspense fallback={<div className="hint">Opening the 3D world…</div>}>
          <Play key={`${world}:${user}`} world={world} user={user} room={room} live={live} busy={busy} error={error}
                onSend={send} onDismissError={() => setError('')} onError={setError} onReload={reload} onEvents={onEvents}
                apps={APPS} app={app} onApp={setApp} playing={playing} auto={auto} onAuto={setAuto} onStop={stopPlay}
                onClassic={() => setStyle('original')} settings={{ model, controls: (
                  <>
                    {[...(room?.people || []), ...(room?.away || [])].length > 1 && (
                      <label>Play as<select value={profile?.character || ''} onChange={(e) => playAs(e.target.value)}>
                        {[...(room?.people || []), ...(room?.away || [])].map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                      </select></label>
                    )}
                    <label>Colours<select value={skin} onChange={(e) => pickSkin(e.target.value)}>
                      {skins.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
                    </select></label>
                  </>
                ) }} />
        </Suspense>
      ) : (
      <>
      <TopBar room={room} model={model} skins={skins} skin={skin} onSkin={pickSkin}
              users={profiles?.users || []} user={user} onUser={setUser} playingAs={profile?.character} onPlayAs={playAs}
              canStopEngine={canStopEngine} onShutdown={shutdown} job={setting} onModel={() => setApp('setup')}
              extra={<><button className="tb-inside" onClick={() => setStyle('2.0')} title="Play inside the 3D world">Step inside (2.0)</button><LayoutMenu layout={layout} /></>} />
      <Stage layout={layout} backdrop={placeIn3d ? null : room?.backdrop} panels={{
        world: {
          title: <>📍 {room?.location?.name || 'The world'}</>,
          body: <WorldPanel items={room?.panels?.place} location={room?.location} picks={picks} setPick={setPick}
                            scene={scene} people={room?.people} speaking={live?.speaker} onGo={goTo} paused={app !== 'chat' || !!edit || !!popup}
                            moment={moments.world} onMomentDone={() => setMoments((x) => ({ ...x, world: null }))} />,
        },
        people: {
          title: <>People here{others.length ? ` · ${others.length}` : ''}</>,
          glow: !!live,
          body: <PeoplePanel world={world} people={others} media={room?.panels?.people} bust={bust}
                             speaking={live?.speaker} picks={picks} setPick={setPick}
                             moments={moments} onWear={wear}
                             onMomentDone={(id) => setMoments((x) => ({ ...x, [id]: null }))} />,
        },
        chat: {
          title: <>Chat{room ? ` · ${room.location.name}` : ''}</>,
          body: <Chat room={room} live={live} busy={busy} error={error} onSend={send} world={world}
                      onDismissError={() => setError('')} onCall={call} onMap={() => setApp('map')}
                      onMedia={setPopup}
                      playing={playing} auto={auto} onAuto={setAuto} onStop={stopPlay}
                      onBeatDone={beatDone} onChanged={reload} />,
        },
      }} />
      </>
      )}
      {popup && world && (
        <div className="overlay popup" onClick={() => setPopup(null)}>
          <div className="popup-media" onClick={(e) => e.stopPropagation()}>
            {popup.type === 'video'
              ? <video src={popup.url || api.mediaUrl(world, popup.id)} autoPlay controls playsInline onEnded={() => setPopup(null)} />
              : <img src={popup.url || api.mediaUrl(world, popup.id)} alt="" />}
            <button className="x" onClick={() => setPopup(null)} title="Close">×</button>
          </div>
        </div>
      )}
      {!in3d && <Dock open={app} onOpen={setApp} />}
      {app === 'map' && world && (
        <MapApp world={world} user={user} scene={scene} onClose={() => setApp('chat')}
                onMoved={(close = true) => { reload(); if (close) setApp('chat') }} />
      )}
      {EDITORS[app] && world && (
        <Editor key={app} world={world} kind={EDITORS[app]} onClose={() => setApp('chat')} onChanged={reload} />
      )}
      {app === 'moves' && world && (
        <Suspense fallback={<div className="overlay"><div className="hint">Opening the studio…</div></div>}>
          <Moves key={world} world={world} inPlay={in3d} onClose={() => setApp('chat')} />
        </Suspense>
      )}
      {app === 'relationships' && world && <Relationships world={world} onClose={() => setApp('chat')} onChanged={reload} />}
      {app === 'story' && world && <Story world={world} onClose={() => setApp('chat')} onPlay={playArc}
                                          onEdit={(id) => setEdit({ kind: 'arc', id })} />}
      {app === 'media' && world && <Media world={world} onClose={() => { setApp('chat'); reload() }} />}
      {edit && world && (
        <Editor key={`${edit.kind}:${edit.id}`} world={world} kind={edit.kind} startId={edit.id}
                onClose={() => setEdit(null)} onChanged={reload} />
      )}
      {app === 'graph' && world && <Graph world={world} onClose={() => setApp('chat')} />}
      {app === 'worlds' && (
        <Worlds world={world} user={user} onClose={() => setApp('chat')}
                onUser={(u) => { setUser(u); setApp('chat') }}
                onChanged={() => { api.profiles().then(setProfiles); reload() }} />
      )}
      {app === 'setup' && (
        <SetupApp user={user} model={model} onClose={() => setApp('chat')} onChanged={() => { api.profiles().then(setProfiles); reload() }}
                  onLesson={(l) => {
                    if (l.style && l.style !== style) setStyle(l.style)     // a lesson about the other interface goes there
                    else setApp('chat')
                    setLesson(l.id)
                  }} />
      )}
      {in3d && setting && app === 'chat' && (
        <div className="engine-chip"><JobBar job={job} setJob={setJob} small /></div>
      )}
      {user && <Tutorials user={user} app={app} onApp={setApp} style={style} ask={lesson} onAsked={() => setLesson(null)} />}
      {app === 'memory' && room && (
        <Memory world={world} people={room.people} away={room.away || []} onClose={() => setApp('chat')} />
      )}
    </div>
  )
}
