import * as THREE from 'three'
import { activity, cue, gestureFor, spoken, takeSentences } from './acting.js'
import { Sound, voiceFor } from './audio.js'
import { Controls } from './controls.js'
import { clipNear, through } from './doors.js'
import { Library, postureOf } from './library.js'
import { heightAt, nearest } from './nav.js'
import { Person, standNear } from './people.js'
import { heard } from './weather.js'

// The playable world: the place you are in, the people there, the doors between places, what
// can be used, and the loop that runs it. The engine on the server still decides who is where;
// this acts it out. The interface around it is Play.jsx, which listens through `on`.

const V = () => new THREE.Vector3()

export class Game {
  constructor(canvas, source, on = {}) {
    this.source = source; this.on = on; this.canvas = canvas
    this.places = new Map()             // id -> Promise<Place>
    this.ready = new Map()              // id -> Place
    this.people = new Map()             // id -> Person
    this.where = new Map()              // id -> place id: what is shown right now
    this.truth = new Map()              // id -> {place, doing, mood, outfit}: what the engine says
    this.here = null; this.me = null
    this.moves = new Library()          // the world's own movements; see setMoves
    this.camera = new THREE.PerspectiveCamera(62, 1, 0.025, 400)
    this.virtual = new THREE.PerspectiveCamera(); this.virtual.matrixAutoUpdate = false
    this.sound = new Sound()
    this.ray = new THREE.Raycaster(); this.ray.near = 0.05
    this.clock = 0; this.running = false
    this.controls = new Controls(canvas, this.camera, {
      wake: () => this.sound.wake(), click: (p, e) => this.click(p, e), hover: (e) => this.hover(e),
      key: (e) => this.key(e), lock: (v) => this.on.lock?.(v), step: () => this.footstep(),
      seat: (s) => this.on.seat?.(s), drag: (v) => { this.dragging = v },
    })
    this.follow = new Set(); this.talkUntil = 0; this.buffers = new Map()
    source.strike = (after) => this.sound.shot('thunder', null, { delay: after, far: Math.min(1, after / 3), level: this.here?.walls ? 0.5 : 0.9 })
    // Nothing asked for may shut you in where you stand.
    source.from = (p) => (p === this.here && !this.controls.seat && !this.controls.free ? [this.controls.x, this.controls.z] : null)
    this.renderer = source.renderer(canvas)
    this.rts = [0, 1].map(() => new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }))
    this.tmp = { m: new THREE.Matrix4(), v: V(), w: V(), q: new THREE.Quaternion() }
    this.resize = this.resize.bind(this)
    this.ro = new ResizeObserver(this.resize); this.ro.observe(canvas.parentElement || canvas)
    this.resize()
  }

  resize() {
    const box = (this.canvas.parentElement || this.canvas).getBoundingClientRect()
    const w = Math.max(2, Math.round(box.width)), h = Math.max(2, Math.round(box.height))
    this.size = { w, h }
    // Never more pixels than a 1440p screen: beyond that the eye gains little and the card pays a lot.
    const pr = Math.min(window.devicePixelRatio || 1, 2, Math.sqrt(3.7e6 / Math.max(1, w * h)))
    this.renderer.setPixelRatio(pr); this.renderer.setSize(w, h, false)
    this.canvas.style.width = '100%'; this.canvas.style.height = '100%'
    this.camera.aspect = w / h; this.camera.updateProjectionMatrix()
    this.source.resize?.(w, h, pr)
  }

  /** What the menu says about the picture: {picture: level, blur: 0..1, calm: hold to 30 frames}. */
  setPicture({ picture = 'auto', blur = 0.5, calm = false }) { this.calm = calm; const p = this.source.pipe; if (p) { p.setLevel(picture); p.motion = blur; p.calm = calm } }

  // -- places --------------------------------------------------------------------------------------

  place(id) {
    if (!this.places.has(id)) {
      const job = this.source.place(id).then((p) => { this.ready.set(id, p); this.fill(p); return p })
      job.catch(() => this.places.delete(id))
      this.places.set(id, job)
    }
    return this.places.get(id)
  }

  /** Be in a place at once (starting, map travel). `from` is where you came from, for the door. */
  async enter(id, { from = null } = {}) {
    const p = await this.place(id)
    const door = from && p.exits.find((e) => e.to === from)
    const [x, z] = door ? nearest(p.grid, ...door.inside) || door.inside : p.spawn.at
    this.controls.put(x, z, door ? door.at.yaw + Math.PI : p.spawn.yaw)
    this.controls.free = false
    this.source.jumped?.()
    this.arrive(p)
    if (door) { door.push(0.9); door.open = 1; door.show() }
    return p
  }

  arrive(p) {
    const old = this.here
    this.here = p
    if (old) this.stopLoops(old)
    this.startLoops(p)
    this.airing = null; this.airs()
    this.source.enter?.(p, old)
    this.controls.y = heightAt(p.grid, this.controls.x, this.controls.z)
    // Have the rooms beyond each door ready, and let go of far ones.
    const keep = new Set([p.id, ...p.exits.map((e) => e.to)])
    for (const e of p.exits) if (this.source.has(e.to) && e.travel < 5) this.place(e.to).catch(() => {})
    for (const [id, q] of this.ready) if (!keep.has(id) && this.ready.size > 7) { this.drop(id, q); if (this.ready.size <= 7) break }
    if (old) for (const w of this.at(p.id)) if (!this.follow.has(w.id)) this.moment(w, 'you-arrive', 0.7)
    this.on.place?.(p, old)
    this.settleIn = this.clock
  }
  /** The sounds of the place in the weather there is now. */
  airs() {
    const p = this.here, { air, outside, asked } = this.source.weather?.(p) || {}
    if (!air) { if (!this.airing) this.sound.place(p.bed); this.airing = '-'; return }
    const loops = heard(p.bed.loops, air, outside, asked), key = Object.entries(loops).map(([k, v]) => k + v.toFixed(2)).join()
    if (key !== this.airing) { this.airing = key; this.sound.place({ ...p.bed, loops }) }
  }
  /** After things asked for have come or gone: let go of what isn't there any more. */
  changed() {
    for (const p of this.ready.values()) {
      for (const t of p.gone || []) if (t.loop) this.sound.thing(t.id, t.loop, t.at, false)
      p.gone = []
      for (const w of this.at(p.id)) if (w.spot && !p.spots.includes(w.spot)) { this.freeSpot(w); if (w.seat) w.rise(p.grid); this.busy(w, true) }
    }
    const c = this.controls
    if (c.seat?.brought && !this.here?.spots.includes(c.seat)) c.stand(this.here.grid)
  }
  drop(id, p) {
    for (const [who, at] of this.where) if (at === id) { this.source.parted?.(this.people.get(who)?.model); this.people.get(who)?.dispose(); this.people.delete(who); this.where.delete(who) }
    this.places.delete(id); this.ready.delete(id)
    this.source.free?.(p)
  }

  /** Step from here through a door to the next room, keeping position and heading. */
  cross(exit) {
    const next = this.ready.get(exit.to), back = next?.exits.find((e) => e.to === this.here.id)
    if (!next || !back) return false
    this.controls.tell('door')
    const m = through(exit, back, this.tmp.m), c = this.controls
    const p = V().set(c.x, 0, c.z).applyMatrix4(m), turn = back.at.yaw + Math.PI - exit.at.yaw
    const loc = p.clone().applyMatrix4(back.inv); loc.z = Math.max(loc.z, 0.07)
    p.copy(loc).applyMatrix4(back.frame)
    c.x = p.x; c.z = p.z; c.yaw += turn
    const v = V().set(c.vx, 0, c.vz).applyAxisAngle(new THREE.Vector3(0, 1, 0), turn); c.vx = v.x; c.vz = v.z
    if (c.free) c.cam.applyMatrix4(m)
    c.aimAt = null
    const walking = !!c.path || this.auto === exit
    c.path = null; c.after = null
    this.auto = null
    const from = this.here
    back.open = Math.max(back.open, exit.open); back.push(1.1); back.show()
    exit.hold = 0; exit.open = 0; exit.want = 0; exit.show()
    this.source.crossed?.(m)
    this.arrive(next)
    if (walking) c.goTo(next.grid, ...back.inside)
    // Whoever follows comes through the same door after you.
    let n = 0
    for (const id of this.follow) {
      const who = this.people.get(id)
      if (!who || this.where.get(id) !== from.id) continue
      this.truth.set(id, { ...this.truth.get(id), place: next.id })
      setTimeout(() => this.pass(id, from, next), 500 + 900 * n++)
    }
    return true
  }

  /** Go out by a door: walk to it, it opens, walk on. */
  leaveBy(exit) {
    const c = this.controls
    if (c.free) this.setFree(false)
    if (exit.travel >= 5 || !this.source.has(exit.to)) { this.approach(exit, () => { this.openDoor(exit, 2.2); this.on.travel?.(exit) }); return }
    this.place(exit.to).catch(() => {})
    this.approach(exit, () => {
      this.openDoor(exit, 4)
      this.auto = exit
    })
  }
  approach(exit, then) {
    const [x, z] = nearest(this.here.grid, ...exit.inside) || exit.inside
    this.controls.goTo(this.here.grid, x, z, { look: exit.centre, watch: exit.centre, then: () => { this.controls.lookTo(exit.centre, 0.35); then() } })
  }
  openDoor(exit, hold) {
    if (exit.push(hold) && exit.open < 0.1) this.doorSound(exit, false)
  }
  doorSound(e, closing) {
    const k = { hinge: 'hinge', bi: 'hinge', gate: 'hinge', slide: 'slide', lift: 'lift' }[e.kind]
    if (k) this.sound.shot(k, e.centre, { closing })
  }

  // -- people --------------------------------------------------------------------------------------

  /** What the engine says now: [{id, name, build, place, doing, mood, outfit, you}]. */
  async sync(list) {
    const jobs = []
    for (const p of list) {
      if (p.you) this.me = p.id
      const was = this.truth.get(p.id)
      this.truth.set(p.id, p)
      const who = this.people.get(p.id)
      if (who) { this.feel(who, p.mood); who.name = p.name }
      if (p.you) continue
      const shown = this.where.get(p.id)
      if (shown && shown !== p.place) this.leave(p.id, p.place)
      else if (!shown && this.ready.has(p.place)) jobs.push(this.bring(p.id, was && was.place !== p.place && p.place === this.here?.id ? was.place : null))
      else if (who && was && was.doing !== p.doing) this.busy(who, true)
      if (who && was && was.outfit !== p.outfit) jobs.push(this.redress(p))
    }
    await Promise.all(jobs)
  }
  /** Put everyone who belongs in a freshly loaded place into it. */
  fill(place) { for (const [id, t] of this.truth) if (!t.you && t.place === place.id && !this.where.has(id)) this.bring(id, null) }

  async bring(id, from) {
    const t = this.truth.get(id)
    this.where.set(id, t.place)
    let who = this.people.get(id)
    if (!who) {
      const model = await this.source.person(id, t)
      if (this.people.has(id)) return
      who = new Person(id, model, { name: t.name, build: t.build })
      who.lib = this.moves; who.mood = t.mood || 'calm'; who.voice = voiceFor(id, t.build)
      this.people.set(id, who)
    }
    const place = this.ready.get(this.truth.get(id).place)
    if (!place) { this.people.delete(id); this.where.delete(id); return }
    this.where.set(id, place.id)
    place.root.add(who.root)
    const door = from && place.exits.find((e) => e.to === from) || (from && place.exits[0])
    if (door) {
      who.put(...door.near, door.at.yaw)
      this.openDoor(door, 1.6)
      const s = this.greetSpot(who, place)
      who.goTo(place.grid, ...s, { then: () => this.busy(who) })
      if (place === this.here && !this.moment(who, 'arrive', 0.9)) who.gesture('wave', 0.9)
    } else this.busy(who, false, true)
    who.sync()
  }
  greetSpot(who, place) {
    if (place === this.here) return standNear(place.grid, this.controls.x, this.controls.z, [who.x, who.z], this.at(place.id), 1.4) || [who.x, who.z]
    return nearest(place.grid, ...place.spawn.at) || place.spawn.at
  }
  async redress(t) {
    const old = this.people.get(t.id)
    const model = await this.source.person(t.id, t).catch(() => null)
    if (!model || !old || this.people.get(t.id) !== old) return
    const who = new Person(t.id, model, { name: t.name, build: t.build })
    who.lib = this.moves
    this.source.parted?.(old.model); Object.assign(who, { x: old.x, z: old.z, y: old.y, yaw: old.yaw, posture: old.posture, seat: old.seat, slideTo: old.slideTo, mood: old.mood, voice: old.voice, cur: old.cur })
    if (old.doing) who.setDoing(old.doing)
    old.root.parent?.add(who.root); old.dispose()
    this.people.set(t.id, who)
  }

  at(placeId) { const out = []; for (const [id, w] of this.people) if (this.where.get(id) === placeId) out.push(w); return out }

  /** Someone goes to another place: out by the door that leads there. */
  leave(id, to) {
    const place = this.ready.get(this.where.get(id)), who = this.people.get(id)
    if (!place || !who) { this.where.delete(id); return this.ready.has(to) ? this.bring(id, null) : null }
    const next = this.ready.get(to)
    const door = this.doorToward(place, to)
    if (!door || place !== this.here) {   // out of sight: no need to act it out
      this.freeSpot(who); who.root.removeFromParent(); this.where.delete(id)
      if (next) return this.bring(id, next === this.here ? place.id : null)
      return null
    }
    const last = who.leavingTo; who.leavingTo = to
    if (last === to) return null
    this.freeSpot(who)
    this.moment(who, 'leave')
    who.goTo(place.grid, ...door.inside, { yaw: door.at.yaw + Math.PI, then: () => { this.openDoor(door, 1.9); setTimeout(() => this.pass(id, place, this.ready.get(door.to), door), 700) } })
    return null
  }
  // The step through a doorway for anyone but you.
  pass(id, from, to, door = from.exits.find((e) => e.to === to?.id)) {
    const who = this.people.get(id)
    if (!who || this.where.get(id) !== from.id) return
    who.leavingTo = null
    if (from !== this.here && to === this.here) {   // following you in
      const back = to.exits.find((e) => e.to === from.id) || to.exits[0]
      this.freeSpot(who)
      if (who.seat) who.rise()
      to.root.add(who.root); this.where.set(id, to.id)
      if (back) { who.put(...back.near, back.at.yaw); this.openDoor(back, 1.4) }
      const s = this.greetSpot(who, to)
      who.goTo(to.grid, ...s, { then: () => { who.idleUntil = this.clock + 6 } })
      return
    }
    const real = this.truth.get(id)?.place
    if (door) who.path = [door.local(0, -0.35)]
    setTimeout(() => {
      who.root.removeFromParent(); who.stop(); this.where.delete(id)
      const next = this.ready.get(real)
      if (next) this.bring(id, next === this.here ? from.id : null)
    }, 650)
  }
  doorToward(place, to) {
    const direct = place.exits.find((e) => e.to === to)
    if (direct) return direct
    const hop = this.source.nextHop?.(place.id, to)
    return place.exits.find((e) => e.to === hop) || place.exits[0]
  }

  // -- what people get up to ------------------------------------------------------------------------

  freeSpot(who) { if (who.spot) { who.spot.by = null; if (who.spot.starts) this.useQuietly(who, who.spot, false); who.spot = null } who.setDoing(null) }

  /** Find something fitting to do here: their own plan first, then what the room is for. */
  busy(who, change = false, at = false) {
    const place = this.ready.get(this.where.get(who.id))
    if (!place) return
    const t = this.truth.get(who.id) || {}
    const want = activity(t.doing)
    const free = place.spots.filter((s) => !s.by && s !== who.lastSpot && !(this.controls.seat && place === this.here && this.controls.seat === s))
    if (!free.length) return
    const score = (s) => (want && s.does?.includes(want) ? 5 : 0) + (s.at ? 0 : 0.4) + Math.random() * 1.6 + (s.weight || 0) - (place === this.here && Math.hypot(s.x - this.controls.x, s.z - this.controls.z) < 0.7 ? 6 : 0)
    const spot = free.map((s) => [score(s), s]).sort((a, b) => b[0] - a[0])[0][1]
    this.freeSpot(who)
    this.take(who, spot, want, at)
    void change
  }
  take(who, spot, want, at) {
    const place = this.ready.get(this.where.get(who.id))
    spot.by = who.id; who.spot = spot; who.lastSpot = spot
    const settle = () => {
      if (who.spot !== spot) return
      if (spot.kind !== 'stand') who.settle(spot, Math.floor(Math.random() * 3))
      else who.turnTo = spot.yaw
      const can = spot.does?.filter((x) => who.clip(x)) || [], own = this.moves.doing(who.id, this.truth.get(who.id)?.doing, this.about(who))
      const d = own || (can.includes(want) ? want : can[Math.floor(Math.random() * can.length)])
      who.setDoing(d || null); who.doingUntil = 0
      if (spot.starts) this.useQuietly(who, spot, true)
      who.idleUntil = this.clock + 45 + Math.random() * 90
    }
    const [x, z] = spot.from || [spot.x, spot.z]
    if (at) {
      if (who.seat) who.rise()
      const p = nearest(place.grid, x, z) || [x, z]
      who.put(...p, spot.yaw); settle()
      if (who.slideTo) { Object.assign(who, { x: spot.x, z: spot.z, y: spot.y || 0, yaw: spot.yaw }) }
      who.cur = who.target()
    } else who.goTo(place.grid, x, z, { yaw: spot.yaw, then: (ok) => ok !== false && settle() })
    who.idleUntil = this.clock + 60 + Math.random() * 80
  }
  // -- the world's own movements ---------------------------------------------------------------------

  /** The movements made in the editor (as the server lists them) and what each place is in. */
  setMoves(saved, inside) {
    this.moves = new Library(saved, inside)
    for (const w of [...this.people.values(), this.self]) if (w) { w.lib = this.moves; if (w.doing) w.setDoing(w.doing) }
  }
  about(who) { return { place: this.where.get(who.id), mood: who.mood } }
  /** Something they do of their own accord in a situation. */
  moment(who, what, delay = 0) { const m = this.moves.when(who.id, what, this.about(who)); return !!m && this.doMove(who, m, { delay }) }
  feel(who, mood) {
    if (!mood || mood === who.mood) return
    who.mood = mood
    this.moment(who, 'mood', 0.2)
  }
  /** Begin a movement. Asked for it, they get up for it if it needs that; else they do what they can from where they are. */
  doMove(who, name, { delay = 0, asked = false } = {}) {
    const clip = who.clip(name)
    if (!clip) return false
    const place = this.ready.get(this.where.get(who.id)), posture = postureOf(who.posture.name)
    const need = clip.saved ? (clip.lower ? clip.posture : posture) : clip.stand ? 'stand' : posture
    if (need !== posture && asked && place) {
      if (need === 'stand') { this.freeSpot(who); who.rise(place.grid) } else {
        const spot = place.spots.filter((s) => !s.by && postureOf(s.kind) === need && s !== this.controls.seat).sort((a, b) => Math.hypot(a.x - who.x, a.z - who.z) - Math.hypot(b.x - who.x, b.z - who.z))[0]
        if (!spot) return false
        this.freeSpot(who); this.take(who, spot, ''); who.next = { name, by: this.clock + 20 }
        return true
      }
    } else if (need !== posture && !clip.saved) return false
    if (asked && who.path) who.stop()
    if (asked && place === this.here && !who.seated && !this.controls.free) {      // it is for you: they turn to you first
      const to = Math.atan2(this.controls.x - who.x, this.controls.z - who.z), off = Math.abs(Math.atan2(Math.sin(to - who.yaw), Math.cos(to - who.yaw)))
      if (off > 0.4) { who.turnTo = to; delay += off / 3.2 }
    }
    who.idleUntil = Math.max(who.idleUntil || 0, this.clock + 6)
    if (clip.loop || !clip.len) {      // goes on for a while: longer when you asked for it
      if (who.spot && who.spot.kind === 'stand') this.freeSpot(who)
      who.setDoing(name)
      const long = asked ? 45 : clip.saved ? Math.max(4, clip.len) : 12
      who.doingUntil = this.clock + long; who.idleUntil = Math.max(who.idleUntil, this.clock + long + 2)
      return true
    }
    who.idleUntil = Math.max(who.idleUntil, this.clock + delay + clip.len + 2)
    return who.gesture(name, delay)
  }
  /** Have someone here do a movement now (a built-in name or a saved one's id); null stops what they are doing. */
  perform(id, name, delay = 0) {
    const who = this.people.get(id)
    if (!who || this.where.get(id) !== this.here?.id) return false
    who.next = null
    if (!name) { who.gestures = []; who.doingUntil = 0; who.setDoing(null); return true }
    who.attention = this.clock + 12
    return this.doMove(who, name, { asked: true, delay })
  }
  /** Several asked for at once, [{who, move}]: each person's come one after the other. Returns the names of those who couldn't. */
  performAll(list) {
    const busy = {}, no = []
    list.forEach(({ who, move }, i) => {
      const name = this.truth.get(who)?.name || 'They', clip = this.people.get(who)?.clip(move)
      if (!this.perform(who, move, busy[who] || 0)) { if (!no.includes(name)) no.push(name); return }
      if (!i) this.controls.lookTo(this.people.get(who).headAt(), 1.5)
      busy[who] = (busy[who] || 0) + (clip?.loop ? 0 : (clip?.len || 0) * 0.95)
    })
    return no
  }

  /** Someone turns a thing on or off themselves; heard only where you are. */
  useQuietly(who, spot, on) {
    const place = this.ready.get(this.where.get(who.id)), t = place?.things.find((x) => x.id === spot.starts)
    if (!t || t.on === on) return
    if (place === this.here) this.use(t, on, true)
    else if (t.toggle) t.on = on
  }

  // -- talk -------------------------------------------------------------------------------------------

  /** Pieces of a reply as they stream in; final when it is over. */
  hear(id, text, { mood, final = false } = {}) {
    const who = this.people.get(id)
    let b = this.buffers.get(id)
    if (!b) { b = { used: 0, rest: '' }; this.buffers.set(id, b); if (who) this.attend(who) }
    const fresh = text.slice(b.used); b.used = text.length
    const { ready, rest } = takeSentences(b.rest + fresh, final)
    b.rest = rest
    if (who && mood) this.feel(who, mood)
    for (const s of ready) this.line(who, s)
    if (final) this.buffers.delete(id)
    this.talkUntil = this.clock + 25
  }
  line(who, s) {
    if (!who) return
    const words = spoken(s)
    const w = this.sound.talking.get(who.id), wait = w ? Math.max(0, w.until - performance.now() / 1000) : 0
    const own = this.moves.said(who.id, s, this.about(who)) || (!cue(s) && this.moves.when(who.id, 'talking', this.about(who)))
    if (!own || !this.doMove(who, own, { delay: wait })) who.gesture(gestureFor(s), wait)
    if (words) this.sound.say(who.id, words, who.voice, who.mood, who.headAt())
  }
  /** Turn to you, and come over if you are across the room. */
  attend(who) {
    const place = this.ready.get(this.where.get(who.id))
    if (!place || place !== this.here) return
    const c = this.controls
    const d = Math.hypot(who.x - c.x, who.z - c.z)
    if (!who.seated && d > 3.2 && !who.path) {
      const s = standNear(place.grid, c.x, c.z, [who.x, who.z], this.at(place.id), 1.6)
      if (s) { this.freeSpot(who); who.goTo(place.grid, ...s, {}) }
    } else if (!who.seated) who.face(c.x, c.z)
    who.attention = this.clock + 25
  }
  /** Look round to whoever starts talking, when they are out of view and you aren't busy looking. */
  turnToSpeaker(id) {
    const who = this.people.get(id), c = this.controls
    if (!who || this.where.get(id) !== this.here?.id || c.free || c.drag || c.locked || c.path) return
    const s = this.screen(who.headAt())
    if (!s.ok || s.x < this.size.w * 0.12 || s.x > this.size.w * 0.88 || s.y < 0 || s.y > this.size.h) c.lookTo(who.headAt(), 1.3)
  }
  /** Everyone here looks up when you speak. */
  spoke(text) {
    this.controls.tell('talk')
    this.talkUntil = this.clock + 25
    for (const w of this.at(this.here?.id)) { w.attention = this.clock + 20; if (!w.seated && !w.path && !w.doing) w.face(this.controls.x, this.controls.z) }
    // Words that bring up a movement: for whoever is named, or everyone here when nobody is.
    const here = this.at(this.here?.id), low = (text || '').toLowerCase(), named = here.filter((w) => w.name && low.includes(w.name.toLowerCase()))
    for (const w of named.length ? named : here) {
      const m = this.moves.heard(w.id, text, this.about(w))
      if (m) this.doMove(w, m, { asked: true, delay: 0.3 }); else this.moment(w, 'listening', 0.4)
    }
  }

  /** Something between you and someone: wave, hug, sit together, come along. */
  async act(kind, id) {
    const who = this.people.get(id)
    if (!who || this.where.get(id) !== this.here?.id) return
    const c = this.controls
    if (kind === 'wave') { who.attention = this.clock + 15; who.gesture('wave', 0.5); c.lookTo(who.headAt(), 0.8); return }
    if (kind === 'hug' || kind === 'kiss') {
      this.freeSpot(who)
      const s = standNear(this.here.grid, c.x, c.z, [who.x, who.z], [], 0.62)
      if (who.seat) who.rise(this.here.grid)
      who.goTo(this.here.grid, ...(s || [who.x, who.z]), { then: () => { who.turnTo = Math.atan2(c.x - who.x, c.z - who.z); who.attention = this.clock + 12; who.gesture(kind, 0.25); c.lookTo(who.headAt(), 3); this.sound.shot('fabric', who.headAt(), { delay: 0.4 }) } })
      return
    }
    if (kind === 'follow') {
      if (this.follow.has(id)) this.follow.delete(id)
      else { this.follow.add(id); this.freeSpot(who); const s = standNear(this.here.grid, c.x, c.z, [who.x, who.z], this.at(this.here.id), 1.3); if (s) who.goTo(this.here.grid, ...s); who.gesture('nod', 0.3) }
      this.on.follow?.([...this.follow])
      return
    }
    if (kind === 'sit') {
      const seats = this.here.spots.filter((s) => !s.by && /sit|stool/.test(s.kind)).sort((a, b) => Math.hypot(a.x - c.x, a.z - c.z) - Math.hypot(b.x - c.x, b.z - c.z))
      const mine = seats[0]
      if (!mine) return
      const other = seats.slice(1).sort((a, b) => Math.hypot(a.x - mine.x, a.z - mine.z) - Math.hypot(b.x - mine.x, b.z - mine.z))[0]
      this.sit(mine)
      if (other) { this.freeSpot(who); this.take(who, other, ''); }
    }
  }

  // -- things to use ----------------------------------------------------------------------------------

  things() { return this.here?.things || [] }
  use(t, on = !t.on, quiet = false) {
    if (!t.toggle) on = true
    t.on = on
    t.set?.(on)
    if (t.toggle && this.here) this.source.changed?.(this.here)
    if (t.shot) this.sound.shot(on ? t.shot : t.shotOff || t.shot, t.at, { closing: !on })
    if (t.loop) this.sound.thing(t.id, t.loop, t.at, on, t.level ?? 1)
    if (!t.toggle) t.on = false
    if (!quiet) this.on.used?.(t, on)
  }
  startLoops(p) { for (const t of p.things) if (t.loop && t.on) this.sound.thing(t.id, t.loop, t.at, true, t.level ?? 1) }
  stopLoops(p) { for (const t of p.things) if (t.loop) this.sound.thing(t.id, t.loop, t.at, false) }

  sit(spot) {
    const c = this.controls
    if (c.free) this.setFree(false)
    const [x, z] = spot.from || [spot.x, spot.z]
    c.goTo(this.here.grid, x, z, { then: () => { c.sit(spot); const f = V().set(spot.x + Math.sin(spot.yaw) * 3, (spot.h || 0.45) + (spot.kind === 'lie' ? 1.2 : 0.6), spot.z + Math.cos(spot.yaw) * 3); c.lookTo(f, 1.1); this.sound.shot('fabric', null, { level: 0.6 }) } })
  }

  // -- input --------------------------------------------------------------------------------------------

  pick(e) {
    if (!this.here) return null
    const r = this.canvas.getBoundingClientRect()
    const p = e ? new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1) : new THREE.Vector2(0, 0)
    this.camera.updateMatrixWorld()
    this.ray.setFromCamera(p, this.camera)
    // People first: a generous capsule around each, so a click near them counts.
    let best = null
    const wall = this.hitWorld()
    const far = wall ? wall.distance + 0.25 : Infinity
    for (const w of this.at(this.here.id)) {
      const low = V().set(w.x, w.y + 0.2, w.z), high = w.headAt(V())
      const a = V(), b = V()
      const d2 = this.ray.ray.distanceSqToSegment(low, high, a, b)
      const d = this.ray.ray.origin.distanceTo(a)
      if (d2 < 0.055 && d < far + 0.3 && (!best || d < best.d)) best = { d, person: w }
    }
    for (const t of this.things()) {
      const a = V(); this.ray.ray.closestPointToPoint(t.at, a)
      const d = this.ray.ray.origin.distanceTo(a), r2 = (t.r || 0.22) ** 2
      if (a.distanceToSquared(t.at) < r2 && d < far + (t.r || 0.22) && (!best || d < best.d)) best = { d, thing: t }
    }
    for (const x of this.here.exits) {
      const h = this.ray.intersectObject(x.hit, false)[0]
      if (h && h.distance < far + 0.4 && (!best || h.distance < best.d)) best = { d: h.distance, exit: x }
    }
    if (!best && wall) {
      best = { d: wall.distance, point: wall.point }
      const s = this.here.spots.filter((q) => q.kind !== 'stand' && !q.by).map((q) => [Math.hypot(q.x - wall.point.x, q.z - wall.point.z) + Math.abs((q.h || 0.45) - wall.point.y) * 0.7, q]).sort((a, b) => a[0] - b[0])[0]
      if (s && s[0] < 0.5 && wall.point.y > 0.2) best = { d: wall.distance, seat: s[1] }
    }
    return best
  }
  hitWorld() {
    const { origin: o, direction: d } = this.ray.ray, distance = this.here.sight.distance(o, d, this.ray.near, this.ray.far)
    return distance < Infinity ? { distance, point: V().copy(d).multiplyScalar(distance).add(o) } : null
  }

  click(p) {
    const hit = this.pick(p)
    if (!hit) return
    if (hit.person) { this.on.person?.(hit.person, p); return }
    if (hit.exit) { this.leaveBy(hit.exit); return }
    if (hit.thing) { this.reach(hit.thing); return }
    if (hit.seat) { this.sit(hit.seat); return }
    if (this.controls.free) return
    if (hit.point) {
      const g = this.here.grid, n = hit.point.y < 0.35 ? nearest(g, hit.point.x, hit.point.z, 0.9) : null
      if (n) { this.controls.goTo(g, ...n); this.on.marker?.(V().set(n[0], 0.02, n[1])) }
    }
  }
  /** Use a thing, walking up to it first when it is out of reach. */
  reach(t) {
    const c = this.controls, d = Math.hypot(t.at.x - c.x, t.at.z - c.z)
    if (c.free || c.seat || d < 1.7) { this.use(t); return }
    const n = nearest(this.here.grid, t.at.x, t.at.z, 2.5)
    if (n) c.goTo(this.here.grid, ...n, { look: t.at, then: () => this.use(t) })
    else this.use(t)
  }
  hover(e) {
    const now = performance.now()
    if (now - (this.hovered || 0) < 60) return
    this.hovered = now
    this.over = this.pick(e)
    this.canvas.style.cursor = this.over && !this.over.point ? 'pointer' : 'grab'
  }
  /** What E would do: the thing, door, seat or person you are facing and near. */
  facing() {
    if (this.controls.free || !this.here) return null
    const f = V(); this.camera.getWorldDirection(f)
    const o = this.camera.position
    let best = null
    const test = (at, reach, r, val, bias = 0) => {
      const d = V().subVectors(at, o), l = d.length()
      if (Math.hypot(d.x, d.z) > reach) return
      const a = d.normalize().dot(f)
      const s = a + bias - l * 0.05
      if (a > r && (!best || s > best.s)) best = { s, ...val }
    }
    for (const t of this.things()) test(t.at, 1.9, 0.86, { thing: t })
    for (const x of this.here.exits) test(x.centre, 2.0, 0.8, { exit: x }, -0.06)
    for (const w of this.at(this.here.id)) test(w.headAt(V()), 2.4, 0.86, { person: w }, 0.05)
    if (!this.controls.seat) for (const s of this.here.spots) if (s.kind !== 'stand' && !s.by) test(V().set(s.x, s.h || 0.45, s.z), 1.9, 0.86, { seat: s }, -0.08)
    return best
  }
  key(e) {
    if (e.code === 'KeyE' && !this.controls.free) {
      const f = this.facing()
      if (f?.thing) this.use(f.thing)
      else if (f?.exit) this.leaveBy(f.exit)
      else if (f?.person) this.on.person?.(f.person, null)
      else if (f?.seat) this.sit(f.seat)
      else if (this.controls.seat) this.controls.stand(this.here.grid)
    } else if (e.code === 'KeyF') this.setFree(!this.controls.free)
    else this.on.key?.(e)
  }
  setFree(v) { this.controls.setFree(v); if (v) this.controls.tell('free-camera'); this.on.free?.(v); this.selfShown(v) }
  /** Your own body, seen only from the free camera. */
  async selfShown(v) {
    const id = this.me
    if (!v) { if (this.self) { this.self.root.removeFromParent() } return }
    if (!this.self || this.self.id !== id) {
      const t = this.truth.get(id) || { id, build: 'male' }
      const model = await this.source.person(id, t).catch(() => null)
      if (!model) return
      this.self = new Person(id, model, { name: t.name, build: t.build }); this.self.lib = this.moves
    }
    if (!this.controls.free) return
    this.here.root.add(this.self.root)
    const s = this.controls.seat
    this.self.put(this.controls.x, this.controls.z, this.controls.yaw + Math.PI)
    if (s) { this.self.settle(s); Object.assign(this.self, { x: s.x, z: s.z, y: s.y || 0, yaw: s.yaw }) } else { this.self.posture = { name: 'stand', h: 0, v: 0 }; this.self.slideTo = null; this.self.seat = null; this.self.y = 0 }
  }
  footstep() { if (this.here) this.sound.shot('step', null, { ...this.source.underfoot?.(this.here) || { surface: this.here.surface, wet: this.here.wet }, level: 0.55 }) }

  // -- the loop ------------------------------------------------------------------------------------------

  start() {
    if (this.running) return
    this.running = true
    let last = performance.now()
    const loop = (now) => {
      if (!this.running) return
      this.raf = requestAnimationFrame(loop)
      if (this.calm && now - last < 30) return
      const dt = Math.min(0.05, (now - last) / 1000); last = now
      this.step(dt); this.render(dt)
    }
    this.raf = requestAnimationFrame(loop)
  }
  stop() { this.running = false; cancelAnimationFrame(this.raf) }

  step(dt) {
    this.clock += dt
    const p = this.here
    if (!p) return
    const c = this.controls
    this.steer(dt)
    c.update(dt, p.grid)
    this.doors(dt)
    this.lives(dt)
    const f = V(); this.camera.getWorldDirection(f)
    this.sound.listen(this.camera.position, f)
    for (const t of p.things) t.tick?.(dt, this.clock)
    for (const e of p.exits) if (e.open > 0) for (const t of this.ready.get(e.to)?.things || []) t.tick?.(dt, this.clock)
    this.source.tick?.(dt, this.clock, p)
    if ((this.aired = (this.aired || 0) + dt) > 0.4) { this.aired = 0; this.airs() }
    this.on.frame?.(this)
  }

  // Walking on through a door that was opened for you.
  steer() {
    const e = this.auto
    if (!e) return
    if (!e.passable) { e.push(1.5); return }
    if (!this.ready.has(e.to)) return
    const c = this.controls
    if (!c.path) { c.path = [e.local(e.passX || 0, -0.4)]; c.yaw += 0; this.through = e }
  }

  doors(dt) {
    const p = this.here, c = this.controls
    // Doors in the next rooms only need closing.
    for (const q of this.ready.values()) for (const e of q.exits) if (e.open > 0 || e.want) { if (e.update(dt) === 'close' && q === p) this.doorSound(e, true) }
    const pos = c.free ? c.cam : this.tmp.v.set(c.x, 1, c.z)
    for (const e of p.exits) {
      const l = this.tmp.w.copy(pos).applyMatrix4(e.inv)
      const inLine = Math.abs(l.x - (e.passX || 0)) < (e.passW || e.w) / 2
      if (e.kind === 'open' || e.kind === 'path') { if (l.z < 2.2 && l.z > -0.3 && Math.abs(l.x) < e.w * 0.8 && this.ready.has(e.to) && e.travel < 5) e.push(0.3) }
      else if (e.open > 0.3 && l.z < 1.1 && l.z > -0.3 && Math.abs(l.x) < e.w) e.push(0.6)
      if (inLine && l.z < 0.06 && l.z > -0.7 && e.open > 0.3 && l.y < e.h && l.y > -0.2) { if (this.cross(e)) return }
    }
  }

  lives(dt) {
    const c = this.controls, here = this.here, eye = this.camera.position
    const talking = this.clock < this.talkUntil
    for (const [id, w] of this.people) {
      const place = this.ready.get(this.where.get(id))
      if (!place) continue
      const seen = place === here || here.exits.some((e) => e.open > 0 && e.to === place.id)
      if (!seen && Math.random() > 0.1) { w.tick(dt); continue }
      w.talking = this.sound.isTalking(id); w.mouth = this.sound.mouth(id); w.round = this.sound.round(id)
      if (w.talking) this.sound.moveVoice(id, w.headAt(this.tmp.v))
      w.at = place.id
      if (w.doingUntil && this.clock > w.doingUntil) { w.doingUntil = 0; w.setDoing(null) }
      if (w.next && !w.path && w.seat && !w.gestures.length) { const n = w.next; w.next = null; if (this.clock < n.by) this.doMove(w, n.name) }
      const near = place === here ? Math.hypot(w.x - c.x, w.z - c.z) : 99
      const heed = place === here && !c.free && (w.attention > this.clock || w.talking || near < 1.5)
      if (heed) w.look = (w.lookV ||= V()).copy(eye)
      else {
        const other = this.at(place.id).find((o) => o !== w && (o.talking || Math.hypot(o.x - w.x, o.z - w.z) < 1.8))
        w.look = other ? other.headAt(w.lookV ||= V()) : null
      }
      w.lookSoft = !(w.attention > this.clock || w.talking)
      w.update(dt, { grid: place.grid, others: [...this.at(place.id), ...(place === here && !c.free ? [c] : [])] })
      w.tick(dt)
      if (w.speed > 0.3 && place === here) { const s = Math.floor(w.phase * 2); if (s !== w.lastStep) { w.lastStep = s; this.sound.shot('step', w.root.position, { surface: here.surface, wet: here.wet, level: 0.5 }) } }
      // Someone coming along keeps near you; everyone else finds something to do now and then.
      if (this.follow.has(id) && place === here) {
        if (!w.path && near > 2.6 && this.clock > (w.nextFollow || 0)) {
          w.nextFollow = this.clock + 0.8
          const s = standNear(here.grid, c.x, c.z, [w.x, w.z], this.at(here.id), 1.3)
          if (s) { this.freeSpot(w); w.goTo(here.grid, ...s) }
        }
      } else if (!w.path && !w.leavingTo && this.clock > (w.idleUntil || 0) && !(talking && place === here) && !w.talking) this.busy(w, true)
    }
    if (c.free && this.self?.root.parent === here.root) { this.self.look = null; this.self.update(dt, { grid: here.grid }); this.self.tick(dt) }
  }

  render(dt) {
    const p = this.here, r = this.renderer
    if (!p) return
    this.source.begin?.(dt)
    // The two nearest open doorways in front of you show the next place, if it is there. Another door shows
    // the dark, another gateway just what stands behind it.
    const eye = this.camera.position, ahead = this.camera.getWorldDirection(V()), hidden = [], free = this.rts.slice()
    const open = p.exits.filter((e) => e.portal.visible).map((e) => [V().subVectors(e.centre, eye), e]).map(([d, e]) => [d.length() * (d.dot(ahead) > -e.w ? 1 : 9), e]).sort((a, b) => a[0] - b[0])
    for (const [, e] of open) {
      const next = free.length ? this.ready.get(e.to) : null, back = next?.exits.find((x) => x.to === p.id)
      if (!back) { e.portalMat.uniforms.show.value = 0; if (e.fades) { e.portal.visible = false; hidden.push(e) } continue }
      const rt = free.shift(); e.show()
      const v = this.virtual, cam = this.camera
      v.projectionMatrix.copy(cam.projectionMatrix)
      v.matrixWorld.multiplyMatrices(through(e, back, this.tmp.m), cam.matrixWorld)
      v.matrix.copy(v.matrixWorld); v.matrixWorldInverse.copy(v.matrixWorld).invert()
      const point = V().set(0, 0, 0.05).applyMatrix4(back.frame), normal = V().set(0, 0, 1).transformDirection(back.frame)
      if (V().setFromMatrixPosition(v.matrixWorld).sub(point).dot(normal) < -0.01) clipNear(v, point, normal)
      else v.projectionMatrixInverse.copy(cam.projectionMatrixInverse)
      const was = back.group.visible; back.group.visible = false
      this.source.draw(next, v, rt, dt, true)
      back.group.visible = was
      e.portalMat.uniforms.map.value = rt.texture
    }
    this.source.draw(p, this.camera, null, dt, false)
    for (const e of hidden) e.portal.visible = true
    void r
  }

  /** Where a world point is on screen: {x, y, ok, d}. */
  screen(v) {
    const p = this.tmp.w.copy(v).project(this.camera)
    return { x: (p.x + 1) / 2 * this.size.w, y: (1 - p.y) / 2 * this.size.h, ok: p.z < 1 && p.z > -1, d: this.camera.position.distanceTo(v) }
  }
  /** Is a point hidden behind something? (checked now and then, not every frame) */
  hidden(v) {
    const o = this.camera.position, d = V().subVectors(v, o), l = d.length()
    this.ray.set(o, d.normalize()); this.ray.far = l - 0.3
    const h = this.hitWorld(); this.ray.far = Infinity
    return !!h
  }

  dispose() {
    this.stop(); this.controls.dispose(); this.ro.disconnect(); this.sound.dispose()
    this.rts.forEach((t) => t.dispose()); this.source.dispose?.()
  }
}
