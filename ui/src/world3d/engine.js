import * as THREE from 'three'
import { loadPlace, disposePlace } from './place.js'
import { Post } from './post.js'
import { People } from './people.js'
import { castPlace } from './cast.js'
import { WALL, cutter, deskLamp, floorOf, makeBase } from './miniature.js'

// The 3D world, in two separate views: a place at full size, seen from where the painter stood
// (the location view), and a miniature of the whole house on a plinth (the Map).
// It knows nothing about React; World3DView.jsx drives it.

const D2R = Math.PI / 180
const clamp = (x, a, b) => Math.min(b, Math.max(a, x))
const FOV = 20                // of the miniature: a long lens, so it looks small and the far rooms stay readable
const MINI_GAIN = 3.0         // cast.js paints for this much light
const MINI_PITCH = 47
const MAX_PIXELS = 2.2e6      // the graphics card is shared with the language model

export class World3D {
  constructor(canvas, { base = '', onFrame = null, still = false, pixelRatio = null, fps = 60, idleFps = 30 } = {}) {
    this.base = base
    this.onFrame = onFrame
    this.still = still            // no idle sway: for renders that are compared with the paintings
    this.fps = fps; this.idleFps = idleFps
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' })
    this.renderer.autoClear = true
    this.renderer.outputColorSpace = THREE.LinearSRGBColorSpace   // the finish pass writes sRGB itself
    this.renderer.toneMapping = THREE.NoToneMapping
    this.renderer.shadowMap.enabled = true; this.renderer.shadowMap.autoUpdate = false      // the miniature's desk lamp only
    this.pixelRatio = pixelRatio  // null: as sharp as the screen, within MAX_PIXELS
    this.scene = new THREE.Scene()
    this.scene.background = new THREE.Color('#08080b')
    this.camera = new THREE.PerspectiveCamera(45, 16 / 9, 0.05, 120)
    this.post = new Post(this.renderer)
    this.look = { ...this.post.settings }     // every place starts from this, not from the last one
    this.time = { value: 0 }
    this.people = new People(this)
    this.mode = null
    this.view = { yaw: 0, pitch: 0, zoom: 1, tx: 0, tz: 0, lift: 0 }     // lift: how far the picture slides down to fit people's heads
    this.goal = { ...this.view }
    this.places = {}
    this.ray = new THREE.Raycaster()
    this.reflect = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter })
    this.pmrem = new THREE.PMREMGenerator(this.renderer)
    this.lights = new THREE.Group(); this.scene.add(this.lights)
    this.ground = new THREE.Group(); this.scene.add(this.ground)
    this.running = false
  }

  // -- what to show ------------------------------------------------------------------------------

  async showPlace(id, info) {
    const job = (this.job = Symbol(id))
    const p = await loadPlace(`${this.base}${info.glb}`, info, { time: this.time })
    if (this.job !== job) { disposePlace(p); return false }
    this.clear()
    this.mode = 'place'; this.place = p; this.places = { [id]: p }
    this.scene.add(p.group)
    Object.assign(this.view, { yaw: 0, pitch: 0, zoom: 1, tx: 0, tz: 0, lift: 0 }); Object.assign(this.goal, this.view)
    this.post.settings = { ...this.look, ink: 0.5, bloom: 0.55, vignette: 0.32, ...(info.look || {}) }
    this.lightPeople(p)
    this.people.uniforms.uPersonGain.value = 1
    this.hero = info.hero ? { ...info.hero, limits: info.limits || info.hero.limits } : { at: [0, 1.5, 3], look: [0, 1, 0], fov: 45, shift: [0, 0] }
    this.probe(p)
    await this.people.settle()
    this.view.lift = this.goal.lift
    return true
  }

  async showMini(manifest, onProgress) {
    const job = (this.job = Symbol('mini'))
    const todo = Object.values(manifest.places).filter((x) => x.plan), cuts = Object.fromEntries(todo.map((x) => [x.id, cutter(x, todo)]))
    let done = 0
    const got = await Promise.all(todo.map((info) => loadPlace(`${this.base}${info.lite || info.glb}`, info, { lite: true, time: this.time, trim: (name, fx) => cuts[info.id](name, fx) && [] })
      .then((p) => { onProgress?.(++done / todo.length); return p }, (e) => { console.warn(e.message); return null })))
    if (this.job !== job) { got.forEach((p) => p && disposePlace(p)); return false }
    this.clear()
    this.mode = 'mini'
    for (const p of got) {
      if (!p) continue
      const { at, rot = 0 } = p.info.plan
      p.group.position.set(at[0], at[2] ?? 0, at[1])
      p.group.rotation.y = rot * D2R
      p.group.updateMatrixWorld(true)
      castPlace(p, floorOf(p.info), cuts[p.info.id])
      this.places[p.info.id] = p
      this.scene.add(p.group)
    }
    this.mini = { pitch: MINI_PITCH, yaw: manifest.yaw || 0 }
    const { parts, box } = makeBase(Object.values(this.places), this.scene.background)
    this.ground.add(...parts); this.bounds = box
    this.fit()
    Object.assign(this.view, { yaw: 0, pitch: 0, zoom: 1, tx: 0, tz: 0 }); Object.assign(this.goal, this.view)
    this.post.settings = { ...this.look, ink: 0.25, bloom: 0.3, brush: 0.12, vignette: 0.12, grain: 0.01, saturation: 1.12, tilt: [0.74, 1.15, 4] }
    this.lights.clear(); this.lights.add(...deskLamp(box))
    this.people.uniforms.uPersonGain.value = 1.7
    await this.people.settle()
    return true
  }

  clear() {
    this.people.leave()
    Object.values(this.places).forEach(disposePlace)
    this.places = {}; this.place = null; this.hovered = this.marked = null
    this.lights.children.forEach((l) => l.dispose?.()); this.lights.clear()
    this.ground.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose() } })
    this.ground.clear(); this.ring = null
    this.envRT?.dispose(); this.envRT = null; this.scene.environment = null
  }

  // Stand back just far enough that the whole model is in the picture, whatever the window's shape.
  fit() {
    const H = this.mini, b = this.bounds, a = this.w / this.h, tan = Math.tan(FOV * D2R / 2)
    const yaw = H.yaw * D2R, pitch = H.pitch * D2R
    const back = new THREE.Vector3(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch))
    const right = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw)), up = new THREE.Vector3().crossVectors(back, right)
    const ahead = new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw))
    const corners = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => new THREE.Vector3(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z))
    const t = b.getCenter(new THREE.Vector3()).setY(0), q = new THREE.Vector3()
    let dist = 10
    for (let n = 0; n < 8; n++) {
      const seen = corners.map((c) => { q.copy(c).sub(t); return [q.dot(right), q.dot(up), q.dot(back)] })
      dist = Math.max(...seen.map(([x, y, z]) => z + Math.max(Math.abs(x) / (tan * a), Math.abs(y) / tan) * 1.03))
      const xs = seen.map(([x, , z]) => x / (dist - z)), ys = seen.map(([, y, z]) => y / (dist - z))
      t.addScaledVector(right, (Math.max(...xs) + Math.min(...xs)) / 2 * dist)
      t.addScaledVector(ahead, (Math.max(...ys) + Math.min(...ys)) / 2 * dist / Math.sin(pitch))
    }
    H.dist = dist; H.at = t; H.fitted = a
  }

  setPeople(list) { return this.people.set(list) }

  // People are lit by the same lamps the bake used, plus what the room throws back (the probe).
  lightPeople(p) {
    this.lights.clear()
    const strong = [...(p.info.lights || [])].filter((l) => l.type !== 'area').sort((a, b) => b.watts - a.watts).slice(0, 4)
    for (const l of strong) {
      const c = new THREE.Color(...l.color), power = l.watts / (4 * Math.PI)
      const q = l.dir ? new THREE.SpotLight(c, power, 0, Math.min(l.cone / 2, 1.5), l.soft, 2) : new THREE.PointLight(c, power, 0, 2)
      q.position.set(...l.at); this.lights.add(q)
      if (l.dir) { q.target.position.set(...l.at).add(new THREE.Vector3(...l.dir)); this.lights.add(q.target) }
    }
    const rim = p.info.rim || { from: [4, 2.6, -2], color: '#8f86d8', power: 0.7 }
    const d = new THREE.DirectionalLight(rim.color, rim.power); d.position.set(...rim.from); this.lights.add(d)
    // The painters keep a face readable in the darkest room: a warm key from beside the eye, on people only
    // (everything else carries its own baked light). `key` in the place's info changes it.
    const key = { color: '#ffd9b8', power: 1.0, side: -1, ...(p.info.key || {}) }, h = p.info.hero
    if (h) {
      const to = new THREE.Vector3(...h.at).sub(new THREE.Vector3(...h.look)).setY(0).normalize()
      const k = new THREE.DirectionalLight(key.color, key.power)
      k.position.copy(to).applyAxisAngle(new THREE.Vector3(0, 1, 0), key.side * 0.8).setY(0.55); this.lights.add(k)
    }
    if (!p.info.fill) this.lights.add(new THREE.HemisphereLight('#a79db4', '#4c4246', 0.7))
    if (p.info.fill) { const h = new THREE.HemisphereLight(p.info.fill.sky || '#8a86a0', p.info.fill.ground || '#40383c', p.info.fill.power ?? 0.5); this.lights.add(h) }
  }

  // Photograph the lit room from the inside once, and use that for every reflection in it.
  probe(p) {
    const at = p.info.probe || [0, 1.25, 0]
    const rt = new THREE.WebGLCubeRenderTarget(128, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter })
    const cam = new THREE.CubeCamera(0.05, 60, rt)
    cam.position.set(...at)
    const hide = [...p.wet]; hide.forEach((o) => { o.userData.was = o.visible; o.visible = false })
    this.people.group.visible = false
    this.scene.updateMatrixWorld(true)
    cam.update(this.renderer, this.scene)
    hide.forEach((o) => { o.visible = o.userData.was })
    this.people.group.visible = true
    this.envRT = this.pmrem.fromCubemap(rt.texture)
    this.scene.environment = this.envRT.texture
    rt.dispose()
  }

  // -- camera ------------------------------------------------------------------------------------

  aim() {
    const v = this.view, c = this.camera, a = this.w / this.h
    if (this.mode === 'place') {
      const h = this.hero
      const at = new THREE.Vector3(...h.at), look = new THREE.Vector3(...h.look)
      const pivot = h.pivot ? new THREE.Vector3(...h.pivot) : look.clone()
      const lim = h.limits || {}
      v.yaw = clamp(v.yaw, -(lim.left ?? lim.yaw ?? 0.42), lim.yaw ?? 0.42); v.pitch = clamp(v.pitch, -(lim.down ?? 0.10), lim.up ?? 0.30)
      const off = at.clone().sub(pivot), ldir = look.clone().sub(at)
      const right = new THREE.Vector3().crossVectors(ldir, new THREE.Vector3(0, 1, 0)).normalize()
      const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), v.yaw)
        .multiply(new THREE.Quaternion().setFromAxisAngle(right, -v.pitch))
      c.position.copy(pivot).add(off.applyQuaternion(q).multiplyScalar(v.zoom))
      c.up.set(0, 1, 0).applyQuaternion(new THREE.Quaternion().setFromAxisAngle(ldir.clone().normalize(), (h.roll || 0) * D2R))
      c.lookAt(c.position.clone().add(ldir.applyQuaternion(q)))
      const want = 16 / 9
      let fov = h.fov
      if (a < want) {   // a taller window keeps most of the painting's width
        const t = Math.tan(h.fov * D2R / 2) * Math.pow(want / a, 0.75)
        fov = 2 * Math.atan(t) / D2R
      }
      c.fov = fov; c.aspect = a; c.near = 0.03; c.far = h.far || 120
      c.updateProjectionMatrix()
      const [sx, sy] = h.shift || [0, 0]
      if (sx || sy || v.lift) {
        c.projectionMatrix.elements[8] += 2 * sx * want / a
        c.projectionMatrix.elements[9] += 2 * sy * want + v.lift
        c.projectionMatrixInverse.copy(c.projectionMatrix).invert()
      }
    } else if (this.mode === 'mini') {
      const H = this.mini
      if (H.fitted !== a) this.fit()
      const yaw = (H.yaw * D2R) + v.yaw, pitch = clamp(H.pitch * D2R + v.pitch, 0.45, 1.45)
      const dist = H.dist * v.zoom
      const t = new THREE.Vector3(H.at.x + v.tx, 0, H.at.z + v.tz)
      c.up.set(0, 1, 0)
      c.position.set(t.x + Math.sin(yaw) * Math.cos(pitch) * dist, Math.sin(pitch) * dist, t.z + Math.cos(yaw) * Math.cos(pitch) * dist)
      c.lookAt(t); c.fov = FOV; c.aspect = a; c.near = dist * 0.15; c.far = dist * 2 + 40
      c.updateProjectionMatrix()
    }
    c.updateMatrixWorld()
  }

  // The painter left no room above for people. When a head (or its name) would be cut off, slide the
  // picture down a little, like a shift lens: the room keeps its perspective.
  makeRoom() {
    if (this.mode !== 'place' || !this.w) return
    const now = { ...this.view }
    Object.assign(this.view, { yaw: 0, pitch: 0, zoom: 1, lift: 0 }); this.aim()
    this.scene.updateMatrixWorld(true)
    const tops = this.people.tags().filter((t) => t.ok && t.x > 0 && t.x < this.w).map((t) => 1 - (2 * (t.y - 28)) / this.h)
    this.goal.lift = clamp(Math.max(0, ...tops) - 1, 0, 0.4)
    Object.assign(this.view, now); this.aim()
  }

  drag(dx, dy, pan = false) {
    const g = this.goal
    if (this.mode === 'mini') {
      if (pan) {
        const s = this.mini.dist * this.view.zoom * 0.0011, y = this.mini.yaw * D2R + this.view.yaw
        g.tx = clamp(g.tx - (dx * Math.cos(y) + dy * Math.sin(y)) * s, -16, 16)
        g.tz = clamp(g.tz - (dy * Math.cos(y) - dx * Math.sin(y)) * s, -16, 16)
      } else { g.yaw -= dx * 0.005; g.pitch = clamp(g.pitch + dy * 0.004, -0.4, 0.5) }
    } else {
      const lim = this.hero?.limits || {}
      g.yaw = clamp(g.yaw - dx * 0.0022, -(lim.left ?? lim.yaw ?? 0.42), lim.yaw ?? 0.42)
      g.pitch = clamp(g.pitch + dy * 0.0018, -(lim.down ?? 0.10), lim.up ?? 0.30)
    }
  }

  zoom(k) { this.goal.zoom = clamp(this.goal.zoom * k, this.mode === 'mini' ? 0.3 : (this.hero?.limits?.near ?? 0.55), this.mode === 'mini' ? 1.35 : (this.hero?.limits?.far ?? 1.12)) }
  recentre() { Object.assign(this.goal, { yaw: 0, pitch: 0, zoom: 1, tx: 0, tz: 0 }) }

  // Which place (in the miniature) or person is under the pointer. x, y in -1..1.
  hit(x, y) {
    this.ray.setFromCamera(new THREE.Vector2(x, y), this.camera)
    const who = this.people.hit(this.ray)
    if (who) return { person: who }
    if (this.mode !== 'mini') return null
    const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), at = new THREE.Vector3()
    if (!this.ray.ray.intersectPlane(plane, at)) return null
    for (const [id, p] of Object.entries(this.places)) {
      const f = p.floor
      if (at.x >= f.x0 && at.x <= f.x1 && at.z >= f.z0 && at.z <= f.z1) return { place: id }
    }
    return null
  }

  // Light up the place under the pointer (null: none), and keep an outline on the picked one.
  hover(id) { this.hovered = id }

  mark(id) {
    if (this.marked === id) return
    this.marked = id
    if (this.ring) { this.ring.geometry.dispose(); this.ring.material.dispose(); this.ring.removeFromParent(); this.ring = null }
    const p = this.mode === 'mini' && this.places[id]
    if (!p) return
    const f = p.floor, t = 0.16, wx = (f.x1 - f.x0) / 2, wz = (f.z1 - f.z0) / 2
    const out = new THREE.Shape([[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, y]) => new THREE.Vector2(x * (wx + t), y * (wz + t))))
    out.holes.push(new THREE.Path([[-1, -1], [-1, 1], [1, 1], [1, -1]].map(([x, y]) => new THREE.Vector2(x * (wx - 0.02), y * (wz - 0.02)))))
    this.ring = new THREE.Mesh(new THREE.ShapeGeometry(out).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ color: '#ffb765', depthTest: false, transparent: true }))
    this.ring.renderOrder = 9
    this.ring.position.set((f.x0 + f.x1) / 2, p.info.plan.open ? 0.04 : WALL + 0.05, (f.z0 + f.z1) / 2)    // along the tops of its walls
    this.ground.add(this.ring)
  }

  screen(v) {
    const p = v.clone().project(this.camera)
    return { x: (p.x * 0.5 + 0.5) * this.w, y: (0.5 - p.y * 0.5) * this.h, ok: p.z < 1 && p.z > -1 }
  }

  // Where to write each place's name: on the floor, toward the edge nearest the camera.
  placeLabels() {
    const cam = this.camera.position
    return Object.entries(this.places).map(([id, p]) => {
      const f = p.floor, x = (f.x0 + f.x1) / 2, z = (f.z0 + f.z1) / 2, w = (f.x1 - f.x0) * 0.34, d = (f.z1 - f.z0) * 0.34
      const v = [[x, z + d], [x, z - d], [x + w, z], [x - w, z]].map(([a, b]) => new THREE.Vector3(a, 0, b))
        .sort((a, b) => a.distanceToSquared(cam) - b.distanceToSquared(cam))[0]
      return { id, ...this.screen(v) }
    })
  }

  // -- drawing -----------------------------------------------------------------------------------

  resize(w, h) {
    this.w = Math.max(2, w); this.h = Math.max(2, h)
    const k = this.pixelRatio ?? Math.min(window.devicePixelRatio || 1, 1.5, Math.sqrt(MAX_PIXELS / (this.w * this.h)))
    this.renderer.setPixelRatio(k)
    this.renderer.setSize(this.w, this.h, false)
    const pw = Math.round(this.w * k), ph = Math.round(this.h * k)
    this.post.setSize(pw, ph)
    this.reflect.setSize(Math.round(pw / 2), Math.round(ph / 2))
    this.makeRoom()
  }

  drawReflection() {
    const p = this.place
    if (!p?.wet.length) return
    if (p.level == null) {
      const b = new THREE.Box3(); p.wet[0].geometry.computeBoundingBox()
      b.copy(p.wet[0].geometry.boundingBox).applyMatrix4(p.wet[0].matrixWorld); p.level = p.info.waterLevel ?? b.max.y
    }
    const c = this.camera, m = this.mirror || (this.mirror = new THREE.PerspectiveCamera())
    const y = p.level
    const pos = c.position.clone(); pos.y = 2 * y - pos.y
    const dir = new THREE.Vector3(); c.getWorldDirection(dir); dir.y *= -1
    const up = new THREE.Vector3(0, 1, 0).applyQuaternion(c.quaternion); up.y *= -1; up.negate()
    m.up.copy(up).negate(); m.position.copy(pos); m.lookAt(pos.clone().add(dir))
    m.near = c.near; m.far = c.far
    m.projectionMatrix.copy(c.projectionMatrix); m.projectionMatrix.elements[8] *= -1   // a picture shifted sideways shifts the other way here
    m.updateMatrixWorld(); m.matrixWorldInverse.copy(m.matrixWorld).invert()
    // A mirrored picture is left-right flipped: sample it with the same flip.
    const vp = new THREE.Matrix4().multiplyMatrices(m.projectionMatrix, m.matrixWorldInverse)
    p.uniforms.uReflectMatrix.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(vp)
    // Clip what lies under the surface with an oblique near plane.
    const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -(y - 0.02)).applyMatrix4(m.matrixWorldInverse)
    const cp = new THREE.Vector4(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant)
    const e = m.projectionMatrix.elements
    const q = new THREE.Vector4((Math.sign(cp.x) + e[8]) / e[0], (Math.sign(cp.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14])
    cp.multiplyScalar(2 / cp.dot(q))
    e[2] = cp.x; e[6] = cp.y; e[10] = cp.z + 1; e[14] = cp.w
    p.uniforms.uReflect.value = null
    p.wet.forEach((o) => { o.visible = false })
    this.renderer.setRenderTarget(this.reflect); this.renderer.clear(); this.renderer.render(this.scene, m)
    p.wet.forEach((o) => { o.visible = true })
    p.uniforms.uReflect.value = this.reflect.texture
  }

  frame(dt) {
    if (!this.mode || !this.w) return
    this.time.value += dt
    const k = this.still ? 1 : 1 - Math.exp(-dt * 7)
    let left = 0
    for (const n of Object.keys(this.view)) { const d = this.goal[n] - this.view[n]; this.view[n] += d * k; left = Math.max(left, Math.abs(d)) }
    for (const [id, p] of Object.entries(this.places)) {
      const g = p.uniforms.uGain, d = (this.mode === 'mini' ? MINI_GAIN : 1) * (this.hovered === id ? 1.3 : 1) - g.value; g.value += d * k; left = Math.max(left, Math.abs(d) * 0.1)
    }
    this.moving = left > 0.002
    this.aim()
    this.people.update(dt)
    this.scene.updateMatrixWorld(true)
    if (this.mode === 'place') this.drawReflection()
    this.post.render(this.scene, this.camera, this.still ? 0 : this.time.value)
    this.onFrame?.(this)
  }

  start() {
    if (this.running) return
    this.running = true
    let last = performance.now()
    const tick = (now) => {
      if (!this.running) return
      this.raf = requestAnimationFrame(tick)
      const dt = (now - last) / 1000
      if (dt < 1 / (this.moving ? this.fps : this.idleFps) - 0.002 || document.hidden) return
      last = now
      this.frame(Math.min(dt, 0.1))
    }
    this.raf = requestAnimationFrame(tick)
  }

  stop() { this.running = false; cancelAnimationFrame(this.raf) }

  dispose() {
    this.stop(); this.job = null
    this.clear(); this.people.dispose(); this.post.dispose(); this.reflect.dispose(); this.pmrem.dispose()
    this.renderer.dispose(); this.renderer.forceContextLoss()
  }
}
