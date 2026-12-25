import * as THREE from 'three'

// A person's body as a set of numbers. A pose says where the hips, hands and feet are and how
// the back and head turn; the arms and legs are then solved to reach. Because nothing depends on
// bone names or bone roll, any skinned avatar works, seats of any height fit, and feet stay put.
//
// Character space: metres for someone 1.7 m tall, y up, facing +z, their left hand at +x.

const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion()
const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1)
export const TALL = 1.7

// Bone names of the rigs in use (MakeHuman's default and game rigs, Mixamo, CMU, Rigify).
const side = (s, ...names) => names.map((n) => n.replace('@', s === 'L' ? '(?:l|left)' : '(?:r|right)'))
const NAMES = (s) => ({
  clavicle: side(s, 'clavicle[._]?@', 'clavicle_@', '@shoulder', 'shoulder[._]?@'),
  upperArm: side(s, 'upperarm01[._]?@', 'upperarm[._]?@', '@arm', 'upper_arm[._]?@'),
  foreArm: side(s, 'lowerarm01[._]?@', 'lowerarm[._]?@', '@forearm', 'forearm[._]?@'),
  hand: side(s, 'wrist[._]?@', 'hand[._]?@', '@hand'),
  thigh: side(s, 'upperleg01[._]?@', 'thigh[._]?@', '@upleg', 'upleg[._]?@'),
  shin: side(s, 'lowerleg01[._]?@', 'calf[._]?@', 'shin[._]?@', '@leg'),
  foot: side(s, 'foot[._]?@', '@foot'),
})
const FINGER = /(finger\d|index|middle|ring|pinky|thumb)/i

function find(bones, patterns) {
  for (const p of patterns) {
    const re = new RegExp(`^(?:mixamorig:?|def-|org-)?${p}$`, 'i')
    const b = bones.find((x) => re.test(x.name))
    if (b) return b
  }
  return null
}

export const REST = {
  hipX: 0, hipY: 0, hipZ: 0, hipYaw: 0, hipPitch: 0, hipRoll: 0,
  spP: 0, spY: 0, spR: 0, hdP: 0, hdY: 0, hdR: 0,
  shL: 0, shR: 0,                                   // shrug
  hLx: 0.24, hLy: 0.80, hLz: 0.06, hRx: -0.24, hRy: 0.80, hRz: 0.06,  // wrists
  eL: 0.25, eR: 0.25,                               // elbows out (1 = straight sideways)
  round: 0,                                         // lips, while the mouth is open
  tL: 0, tR: 0, bL: 0, bR: 0,                       // hand twist and bend
  cL: 0.28, cR: 0.28,                               // finger curl
  fLx: 0.1, fLy: 0, fLz: 0, fRx: -0.1, fRy: 0, fRz: 0, pL: 0, pR: 0,  // feet, and toe pitch
  yL: 0.12, yR: -0.12, kL: 0.08, kR: 0.08,          // toes out, knees out
  roll: 0, pitch: 0, lift: 0,                       // the whole body (lying, swimming)
  up: 0, spin: 0, goX: 0, goZ: 0,                   // the whole person: off the floor, turned round, stepped aside
  smile: 0, brow: 0, mouth: 0, blink: 0,
}
export const pose = (over) => ({ ...REST, ...over })

// Single joints. A pose may also turn any of these by itself with `<joint>.x|y|z`, in radians, on top of
// where the numbers above put it: x bends it, y twists it along its length, z takes it sideways. A
// movement of the left side is the same on the right with y and z turned over.
const FINGERS = ['thumb', 'index', 'middle', 'ring', 'little']
export const JOINTS = ['waist', 'back', 'chest', 'neck', 'head',
  ...['L', 'R'].flatMap((s) => ['collar', 'shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle', 'toes', ...FINGERS.flatMap((f) => [1, 2, 3].map((n) => f + n))].map((j) => j + s))]
const LIMB = { collar: 'clavicle', shoulder: 'upperArm', elbow: 'foreArm', wrist: 'hand', hip: 'thigh', knee: 'shin', ankle: 'foot' }

export function mix(out, a, b, w) { for (const k in REST) out[k] = a[k] + (b[k] - a[k]) * w; return out }
/** Add `b`'s difference from standing at rest to `out`, scaled by w: for gestures over any posture. */
export function add(out, b, w) { for (const k in b) out[k] += b[k] * w; return out }

export class Body {
  constructor(root) {
    this.root = root
    root.updateMatrixWorld(true)
    const bones = []
    root.traverse((o) => { if (o.isBone) bones.push(o) })
    this.bones = bones
    this.morphs = []
    root.traverse((o) => { if (o.morphTargetDictionary) this.morphs.push(o) })
    this.ok = bones.length > 0
    if (!this.ok) return
    const inv = root.matrixWorld.clone().invert()
    const at = (b) => V().setFromMatrixPosition(b.matrixWorld).applyMatrix4(inv)
    const rq = Q().setFromRotationMatrix(new THREE.Matrix4().extractRotation(inv))
    const rot = (b) => rq.clone().multiply(b.getWorldQuaternion(Q()))
    this.hips = find(bones, ['pelvis', 'hips', 'root', 'spine05']) || bones[0]
    this.L = {}; this.R = {}
    for (const s of ['L', 'R']) for (const [k, p] of Object.entries(NAMES(s))) this[s][k] = find(bones, p)
    this.head = find(bones, ['head'])
    // The back is every bone from the hips to the head that carries the shoulders; the neck the rest.
    const up = []
    for (let b = this.head?.parent; b && b !== this.hips && b.isBone; b = b.parent) up.unshift(b)
    const carries = (b, x) => { for (let p = x; p; p = p.parent) if (p === b) return true; return false }
    this.back = up.filter((b) => carries(b, this.L.upperArm))
    this.neck = up.filter((b) => !carries(b, this.L.upperArm))
    this.fingers = { L: [], R: [] }
    for (const s of ['L', 'R']) this[s].hand?.traverse((b) => { if (b !== this[s].hand && b.isBone && !/thumb|finger1/i.test(b.name) && FINGER.test(b.name)) this.fingers[s].push(b) })

    this.joints = {}             // joint name -> bone; a rig without fingers or toes just has fewer
    if (this.back.length) Object.assign(this.joints, { waist: this.back[0], back: this.back[this.back.length >> 1], chest: this.back[this.back.length - 1] })
    if (this.neck.length) this.joints.neck = this.neck[0]
    if (this.head) this.joints.head = this.head
    for (const s of ['L', 'R']) {
      for (const [j, k] of Object.entries(LIMB)) if (this[s][k]) this.joints[j + s] = this[s][k]
      this[s].foot?.traverse((b) => { if (b.isBone && /toe/i.test(b.name) && !this.joints[`toes${s}`]) this.joints[`toes${s}`] = b })
      this[s].hand?.traverse((b) => {
        const m = b.isBone && /(?:finger(\d)-?|(thumb)|(index)|(middle)|(ring)|(pinky|little))_?0?(\d)/i.exec(b.name)
        if (m && !/metacarpal/i.test(b.name) && +m[7] <= 3) this.joints[(m[1] ? FINGERS[m[1] - 1] : FINGERS[m.slice(2, 7).findIndex(Boolean)]) + m[7] + s] ||= b
      })
    }
    this.frames = {}

    this.rest = new Map(bones.map((b) => [b, { q: rot(b), p: at(b), lq: b.quaternion.clone(), lp: b.position.clone() }]))
    for (const s of ['L', 'R']) {
      const l = this[s]
      l.a1 = this.pos(l.upperArm).distanceTo(this.pos(l.foreArm)); l.a2 = this.pos(l.foreArm).distanceTo(this.pos(l.hand))
      l.l1 = this.pos(l.thigh).distanceTo(this.pos(l.shin)); l.l2 = this.pos(l.shin).distanceTo(this.pos(l.foot))
      l.ankle = this.pos(l.foot).y
      l.palm = V().subVectors(this.fingers[s][0] ? this.pos(this.fingers[s][0]) : this.pos(l.hand), this.pos(l.hand)).normalize()
    }
    this.height = new THREE.Box3().setFromObject(root).getSize(V()).y / root.getWorldScale(V()).y
    this.k = this.pos(this.head).y / (this.pos(this.head).y > 0 ? 1.49 : 1)     // size against the 1.7 m figure
    this.hipH = this.pos(this.hips).y
    this.d = new Map()           // each bone's turn from rest, in character space
    this.wq = new Map()
    this.p = pose()
  }
  pos(b) { return this.rest?.get(b)?.p || V() }

  // Turn a bone by D (character space, on top of its parent's turn).
  turn(b, D) {
    const pq = this.wq.get(b.parent) || null
    const r = this.rest.get(b)
    const rp = this.rest.get(b.parent)
    // world(b) = parentTurn * D * rest(b);  local = parentWorld^-1 * world(b)
    const parentTurn = this.d.get(b.parent) || this.inherit(b.parent)
    const turn = parentTurn.clone().multiply(D)
    this.d.set(b, turn)
    const world = turn.clone().multiply(r.q)
    const parentWorld = pq || (rp ? parentTurn.clone().multiply(rp.q) : null)
    if (parentWorld) b.quaternion.copy(parentWorld.invert().multiply(world))
    else b.quaternion.copy(this.outer(b).invert().multiply(world))
    return turn
  }
  inherit(b) {
    for (let p = b; p && this.rest.has(p); p = p.parent) if (this.d.has(p)) return this.d.get(p)
    return Q()
  }
  // Rotation of whatever holds the skeleton (an armature node), in character space.
  outer(b) {
    const q = Q()
    for (let p = b.parent; p && p !== this.root; p = p.parent) q.premultiply(p.quaternion)
    return q
  }

  // Where a bone is now, in character space, from the turns set so far.
  now(b) {
    const chain = []
    for (let p = b; p && this.rest.has(p); p = p.parent) chain.unshift(p)
    const at = this.hipsAt.clone()
    let from = null
    for (const c of chain) {
      if (from === null) { if (c === this.hips) from = c; continue }
      const off = V().subVectors(this.pos(c), this.pos(from)).applyQuaternion(this.inherit(from))
      at.add(off); from = c
    }
    return at
  }

  /** Put the body into a pose. `reach` may hold {L, R}: character-space points a hand must be on. */
  apply(p, reach = {}) {
    if (!this.ok) return
    this.p = p
    this.d.clear(); this.wq.clear()
    const k = this.k, h = this.hips
    const e = (x, y, z) => Q().setFromEuler(new THREE.Euler(x, y, z, 'YXZ'))
    this.hipsAt = this.pos(h).clone().add(V().set(p.hipX, p.hipY + p.lift, p.hipZ).multiplyScalar(k))
    const whole = e(p.pitch, 0, p.roll)
    this.whole = whole
    // The hips bone moves in its parent's space.
    const outer = this.outer(h), off = V().subVectors(this.hipsAt, this.pos(h))
    if (h.parent && this.rest.has(h.parent)) outer.copy(this.rest.get(h.parent).q)
    const sc = this.scaleOver(h)
    h.position.copy(this.rest.get(h).lp).add(off.applyQuaternion(outer.invert()).divideScalar(sc))
    this.turn(h, whole.clone().multiply(e(p.hipPitch, p.hipYaw, p.hipRoll)))

    const nb = this.back.length || 1
    for (const b of this.back) this.turn(b, e(p.spP / nb, p.spY / nb, p.spR / nb))
    const nn = this.neck.length + 1
    for (const b of this.neck) this.turn(b, e(p.hdP / nn, p.hdY / nn, p.hdR / nn))
    if (this.head) this.turn(this.head, e(p.hdP / nn, p.hdY / nn, p.hdR / nn))

    for (const s of ['L', 'R']) { this.arm(s, p, reach[s]); this.leg(s, p) }
    this.bent = false
    for (const k in p) if (k.includes('.') && p[k]) { this.bent = true; break }
    if (this.bent) for (const [j, b] of Object.entries(this.joints)) {
      const x = p[`${j}.x`] || 0, y = p[`${j}.y`] || 0, z = p[`${j}.z`] || 0
      if (!x && !y && !z) continue
      const f = this.frame(j)
      b.quaternion.multiply(f).multiply(Q().setFromEuler(new THREE.Euler(x, y, z))).multiply(f.clone().invert())
    }
    this.face(p)
  }

  /** The axes a joint turns about, as seen from its bone: x bends, y runs along it, z is sideways. */
  frame(j) {
    if (this.frames[j]) return this.frames[j].clone()
    const b = this.joints[j], s = j.at(-1), l = this[s], rest = this.rest.get(b), kind = j.replace(/\d?[LR]$/, '')
    const axes = (x, y) => { const z = V().crossVectors(x, y).normalize(); return Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V().crossVectors(y, z).normalize(), y, z)) }
    if (kind === 'elbow' || kind === 'knee') {      // a hinge: it bends the way it is bent right now
      const h = l[kind], x = V().crossVectors(h[0], h[1])
      if (x.lengthSq() > 1e-8) return this.d.get(b).clone().multiply(rest.q).invert().multiply(axes(x.normalize(), h[1].clone()))
    }
    let f = Q()                                      // the body's own axes
    if (l && (kind === 'shoulder' || kind === 'elbow')) { const d = V().subVectors(this.pos(kind === 'shoulder' ? l.foreArm : l.hand), rest.p).normalize(); f = axes(V().crossVectors(d, Z).normalize(), d) }
    else if (l && kind === 'hip') { const d = V().subVectors(this.pos(l.shin), rest.p).normalize(); f = axes(V().crossVectors(d, Z).normalize(), d) }
    else if (l && kind === 'wrist') f = axes(V().crossVectors(l.palm, this.palmNormal(s)).normalize(), l.palm.clone())
    else if (l && FINGERS.includes(kind)) {
      const next = b.children.find((c) => c.isBone), d = next ? V().subVectors(this.pos(next), rest.p).normalize() : V().subVectors(rest.p, this.pos(b.parent)).normalize()
      f = axes(V().crossVectors(d, this.palmNormal(s)).normalize(), d)
    }
    f = rest.q.clone().invert().multiply(f)
    if (kind !== 'elbow' && kind !== 'knee') this.frames[j] = f
    return f.clone()
  }

  /** Where a bone really is, with every joint's own turn: {p, q} in character space, q its turn from rest. */
  real(b) {
    b.updateWorldMatrix(true, false); this.root.updateWorldMatrix(true, false)
    const m = this.root.matrixWorld.clone().invert().multiply(b.matrixWorld), p = V(), q = Q(), s = V()
    m.decompose(p, q, s)
    return { p, q: q.multiply(this.rest.get(b).q.clone().invert()) }
  }
  scaleOver(b) { let s = 1; for (let q = b.parent; q && q !== this.root; q = q.parent) s *= q.scale.x; return s || 1 }

  arm(s, p, reach) {
    const l = this[s], sx = s === 'L' ? 1 : -1, k = this.k
    if (!l.upperArm) return
    if (l.clavicle) this.turn(l.clavicle, Q().setFromAxisAngle(Z, sx * p[`sh${s}`] * 0.45))
    const chest = this.inherit(this.back[this.back.length - 1] || this.hips)
    const from = this.now(l.upperArm)
    // The wrist target rides with the chest: it is given for someone standing straight.
    let to
    if (reach) to = reach.clone()
    else {
      const restShoulder = this.pos(l.upperArm)
      to = V().set(p[`h${s}x`], p[`h${s}y`], p[`h${s}z`]).multiplyScalar(k).sub(restShoulder).applyQuaternion(chest).add(from)
    }
    const out = V().set(sx * p[`e${s}`], -0.55, -0.8 + p[`e${s}`] * 0.5).normalize().applyQuaternion(chest)
    const [mid, end] = this.solve(from, to, l.a1, l.a2, out)
    l.elbow = [V().subVectors(mid, from).normalize(), V().subVectors(end, mid).normalize()]
    this.aim(l.upperArm, this.pos(l.upperArm), this.pos(l.foreArm), from, mid)
    this.aim(l.foreArm, this.pos(l.foreArm), this.pos(l.hand), mid, end)
    const along = V().subVectors(end, mid).normalize()
    // Hand: follow the forearm, then twist about it and bend at the wrist.
    const fore = this.d.get(l.foreArm)
    const twist = Q().setFromAxisAngle(along, sx * p[`t${s}`])
    const palmDir = l.palm.clone().applyQuaternion(fore)
    const bendAxis = V().crossVectors(along, Y).normalize()
    if (bendAxis.lengthSq() < 0.01) bendAxis.copy(X)
    const bend = Q().setFromAxisAngle(bendAxis, p[`b${s}`])
    void palmDir
    const want = bend.multiply(twist).multiply(fore)
    this.turn(l.hand, fore.clone().invert().multiply(want))
    const curl = p[`c${s}`]
    if (this.fingers[s].length) {
      // Fingers close towards the palm: about the axis across the hand.
      const handRest = this.rest.get(l.hand)
      const across = V().crossVectors(l.palm, this.palmNormal(s)).normalize()
      void handRest
      for (const f of this.fingers[s]) this.turn(f, Q().setFromAxisAngle(across, 0.12 + curl * 0.95))
    }
  }
  // Out of the palm, at rest: down for a T or A pose with palms to the floor or the thighs.
  palmNormal(s) {
    const l = this[s]
    if (!l.normal) {
      const sx = s === 'L' ? 1 : -1, n = V().set(-sx * 0.7, -0.7, 0)
      n.addScaledVector(l.palm, -n.dot(l.palm)).normalize()
      l.normal = n
    }
    return l.normal
  }

  leg(s, p) {
    const l = this[s], sx = s === 'L' ? 1 : -1, k = this.k
    if (!l.thigh) return
    const from = this.now(l.thigh)
    const to = V().set(p[`f${s}x`] * k, p[`f${s}y`] * k + l.ankle + p.lift * k * 0, p[`f${s}z`] * k)
    if (p.pitch || p.roll) { const o = this.pos(this.hips); to.sub(o).applyQuaternion(this.whole).add(this.hipsAt) }
    const front = V().set(sx * p[`k${s}`], 0.05, 1).normalize().applyQuaternion(this.whole)
    const [mid, end] = this.solve(from, to, l.l1, l.l2, front)
    l.knee = [V().subVectors(mid, from).normalize(), V().subVectors(end, mid).normalize()]
    this.aim(l.thigh, this.pos(l.thigh), this.pos(l.shin), from, mid)
    this.aim(l.shin, this.pos(l.shin), this.pos(l.foot), mid, end)
    const want = this.whole.clone().multiply(Q().setFromEuler(new THREE.Euler(p[`p${s}`], p[`y${s}`] - 0.12 * sx, 0, 'YXZ')))
    this.turn(l.foot, this.d.get(l.shin).clone().invert().multiply(want))
  }

  solve(a, t, l1, l2, pole) {
    const dir = V().subVectors(t, a)
    const far = l1 + l2 - 0.002, d = Math.min(Math.max(dir.length(), Math.abs(l1 - l2) + 0.02), far)
    dir.normalize()
    const c = (l1 * l1 + d * d - l2 * l2) / (2 * d), h = Math.sqrt(Math.max(0, l1 * l1 - c * c))
    const perp = pole.clone().addScaledVector(dir, -pole.dot(dir))
    if (perp.lengthSq() < 1e-6) perp.copy(Z).addScaledVector(dir, -dir.z)
    perp.normalize()
    return [a.clone().addScaledVector(dir, c).addScaledVector(perp, h), a.clone().addScaledVector(dir, d)]
  }
  // Turn a bone so its rest direction (p0->p1) points along (a->b), taking the shortest way.
  aim(b, p0, p1, a, c) {
    const parent = this.inherit(b.parent)
    const have = V().subVectors(p1, p0).normalize().applyQuaternion(parent)
    const want = V().subVectors(c, a).normalize()
    const world = Q().setFromUnitVectors(have, want).multiply(parent)
    this.turn(b, parent.clone().invert().multiply(world))
  }

  /** Clothes have a shape of their own for some postures ('sit', 'lie' ...). w is 0 to 1. */
  fit(name, w) { for (const m of this.morphs) { const i = m.morphTargetDictionary[`fit-${name}`]; if (i !== undefined) m.morphTargetInfluences[i] = w } }

  face(p) {
    for (const m of this.morphs) {
      const d = m.morphTargetDictionary, w = m.morphTargetInfluences
      const set = (names, v) => { for (const n of names) if (d[n] !== undefined) { w[d[n]] = Math.max(0, Math.min(1, v)); return } }
      set(['open', 'mouthOpen', 'mouth_open', 'jawOpen'], p.mouth * (0.8 - 0.5 * (p.round || 0))); set(['round'], p.mouth * 0.9 * (p.round || 0)); set(['smile', 'mouthSmile'], p.smile * (1 - 0.5 * p.mouth))
      set(['blink', 'eyesClosed', 'eyeBlink'], p.blink); set(['brows', 'browUp', 'brow_up'], p.brow); set(['browDown', 'frown'], -p.brow)
    }
  }
}
