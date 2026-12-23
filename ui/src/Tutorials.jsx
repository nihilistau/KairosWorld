import React, { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api.js'
import { did } from './did.js'

// The lesson cards. One step at a time, in a corner, over either interface. A step finishes when
// you do the thing it is about, or with Next. The words are in kworld/setup/tutorials.json, and
// the server keeps who has done what. App.jsx passes `ask` to start a lesson from Setup and help.

function useSpot(selector) {
  const [box, setBox] = useState(null)
  useEffect(() => {
    if (!selector) { setBox(null); return }
    const look = () => {
      const el = document.querySelector(selector)
      const r = el?.getBoundingClientRect()
      // Not when a window is open over it.
      const top = r && document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)
      const next = top && (el.contains(top) || top.closest('.tut')) && r.width && r.width * r.height < innerWidth * innerHeight * 0.4
        ? { x: Math.max(2, r.left - 5), y: Math.max(2, r.top - 5), w: Math.min(innerWidth - 4, r.width + 10), h: Math.min(innerHeight - 4, r.height + 10) } : null
      setBox((b) => (JSON.stringify(b) === JSON.stringify(next) ? b : next))
    }
    look()
    const t = setInterval(look, 300)
    return () => clearInterval(t)
  }, [selector])
  return box
}

export default function Tutorials({ user, app, onApp, style, ask, onAsked, onChange }) {
  const [view, setView] = useState(null)
  const [on, setOn] = useState(null)          // the lesson being shown
  const [folded, setFolded] = useState(false)
  const now = useRef({})
  const send = useCallback((body) => api.tutorialDo(user, body).then((v) => { setView(v); onChange?.(v); return v }).catch(() => null), [user])

  useEffect(() => { setOn(null); if (user) api.tutorials(user).then(setView).catch(() => setView(null)) }, [user])

  const fits = (l) => !l.style || l.style === style
  const start = (id) => { setOn(id); setFolded(false) }

  // Offer a lesson by itself: the first one in a new world, or the one for what was just opened.
  useEffect(() => {
    if (!view?.offer || on) return
    const l = view.lessons.find((x) => fits(x) && !view.finished.includes(x.id)
      && (x.starts === 'first' || (x.starts === '3d' && style === '2.0') || x.starts === `open:${app}`))
    if (l) start(l.id)
  }, [view, on, app, style])

  useEffect(() => {
    if (!ask) return
    send({ do: 'again', lesson: ask }).then((v) => { if (v) start(ask) })
    onAsked()
  }, [ask])

  useEffect(() => { did(`open:${app}`) }, [app])

  const lesson = on && view?.lessons.find((l) => l.id === on)
  const seen = (lesson && view.steps[lesson.id]) || []
  const step = lesson?.steps.find((s) => !seen.includes(s.id))
  const at = lesson && step ? lesson.steps.indexOf(step) : -1
  now.current = { lesson, step }

  const next = () => send({ do: 'step', lesson: lesson.id, step: step.id }).then((v) => {
    if (!v || v.finished.includes(lesson.id)) setOn(null)
  })
  const nextRef = useRef(next)
  nextRef.current = next
  const busy = useRef(false)
  useEffect(() => {
    const h = (e) => {
      const { step: s } = now.current
      if (!s?.done_when || busy.current || (s.done_when !== e.detail && s.done_when !== `did:${e.detail}`)) return
      busy.current = true
      nextRef.current().finally(() => { busy.current = false })
    }
    window.addEventListener('kw-did', h)
    return () => window.removeEventListener('kw-did', h)
  }, [])

  const box = useSpot(step && !folded ? step.spot : null)
  if (!lesson || !step || !fits(lesson) || app === 'setup') return null     // Setup and help has the list itself
  if (folded) {
    return <button className="tut tut-pill" onClick={() => setFolded(false)}>{lesson.title}: {step.title}</button>
  }
  // Bottom left, unless that would cover what the step points at.
  const left = !(box && box.x < 420 && box.y < innerHeight - 96 && box.y + box.h > innerHeight - 340)
  const away = step.open && step.open !== app && step.done_when !== `open:${app}`
  return (
    <>
      {box && <div className="tut-spot" style={{ left: box.x, top: box.y, width: box.w, height: box.h }} />}
      <aside className={`tut ${left ? 'on-left' : ''}`} aria-label={`Lesson: ${lesson.title}`} aria-live="polite">
        <div className="tut-top">
          <span>{lesson.title}</span>
          <span className="tut-dots" aria-label={`Step ${at + 1} of ${lesson.steps.length}`}>
            {lesson.steps.map((s, i) => <i key={s.id} className={i === at ? 'on' : i < at ? 'done' : ''} />)}
          </span>
          <button onClick={() => setFolded(true)} title="Fold away" aria-label="Fold away">–</button>
        </div>
        <h3>{step.title}</h3>
        <p>{step.body}</p>
        <div className="tut-row">
          {away && <button className="primary" onClick={() => onApp(step.open)}>Show me</button>}
          <button className={away ? '' : 'primary'} onClick={next}>{at === lesson.steps.length - 1 ? 'Done' : 'Next'}</button>
          <span className="grow" />
          <button className="ghost" onClick={() => send({ do: 'finish', lesson: lesson.id }).then(() => setOn(null))}>Skip</button>
          {view.offer && <button className="ghost" onClick={() => send({ do: 'off' }).then(() => setOn(null))}>No more lessons</button>}
        </div>
      </aside>
    </>
  )
}

export function LessonList({ user, onStart }) {
  const [view, setView] = useState(null)
  useEffect(() => { api.tutorials(user).then(setView).catch(() => {}) }, [user])
  if (!view) return null
  return (
    <>
      <div className="les-list">
        {view.lessons.map((l) => (
          <div key={l.id} className="les">
            <div><b>{l.title}</b><div className="muted">{l.about}</div></div>
            <button onClick={() => onStart(l)}>{view.finished.includes(l.id) ? 'Again' : 'Start'}</button>
          </div>
        ))}
      </div>
      <label className="set-check"><input type="checkbox" checked={view.offer}
        onChange={(e) => api.tutorialDo(user, { do: e.target.checked ? 'on' : 'off' }).then(setView)} />
        <span>Offer a lesson when I open something new</span></label>
    </>
  )
}
