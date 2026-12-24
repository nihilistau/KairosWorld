import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import plan from './neighbourhood.json'
import { surface } from './surface.js'

// The neighbourhood as a small model you can turn and zoom: all the blocks, one block, then one building.
// It knows nothing of the app: it is told who is where and calls back when a place or a zoom level is picked.

export { plan }
export const LEVELS = ['world', 'block', 'place']
const TW = plan.block.w + plan.street.w
const TD = plan.block.d + plan.street.w
const spotOf = Object.fromEntries(plan.spots.map((s) => [s.place, s]))
const blockOf = Object.fromEntries(plan.blocks.map((b) => [b.id, b]))
const middle = (b) => new THREE.Vector3((b.col - 1) * TW, 0, (b.row - 1) * TD)
const WHOLE = { target: new THREE.Vector3(-8, 0, 23), dist: 470, tilt: 0.86, turn: 0.3 }
const NEAR = 34
const FAR = 520

export function placePoint(place) {
  const s = spotOf[place]
  return s && middle(blockOf[s.block]).add(new THREE.Vector3(s.x, 0, -s.y))
}

export class BlockMapEngine {
  constructor(el, { base, onPick, onGo, onLevel } = {}) {
    Object.assign(this, { el, onPick, onGo, onLevel, tiles: {}, people: [], names: {}, labels: {}, level: 'world', at: null, here: null, picked: null })
    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' })
    this.renderer.toneMapping = THREE.AgXToneMapping
    this.renderer.toneMappingExposure = 1.6
    this.renderer.setClearColor(0x17171d)
    el.appendChild(this.renderer.domElement)
    this.over = document.createElement('div')
    this.over.className = 'bm-labels'
    el.appendChild(this.over)
    this.scene = new THREE.Scene()
    this.world = new THREE.Group()
    this.scene.add(this.world)
    this.camera = new THREE.PerspectiveCamera(32, 1, 2, 2000)
    this.view = { ...WHOLE, target: WHOLE.target.clone() }
    this.want = { ...WHOLE, target: WHOLE.target.clone() }
    this.mirror = new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType })
    this.shared = { uMirror: { value: this.mirror.texture }, uSize: { value: new THREE.Vector2() }, uFlip: { value: 0 }, uTime: { value: 0 },
      uFocus: { value: new THREE.Vector4(0, 0, plan.block.w / 2, plan.block.d / 2) }, uDim: { value: 0 }, uNear: { value: 0 },
      uEdge: { value: new THREE.Vector3((TW * 3 + 3) / 2, (TD * 3 + 3) / 2, 9) } }
    this.addBase()
    this.rain = rain(this.shared)
    this.scene.add(this.rain)
    this.figures = new THREE.Group()
    this.scene.add(this.figures)
    this.scene.add(new THREE.HemisphereLight(0xb8bfe0, 0x40352f, 2.2))
    const sun = new THREE.DirectionalLight(0xcfd6ff, 1.6)
    sun.position.set(-1, 2, 1)
    this.scene.add(sun)
    this.makeLabels()
    this.listen()
    this.ready = this.load(base)
    if (window.__bmStill) window.__bm = this              // a test page steps the frames itself
    this.resize()
    this.watch = new ResizeObserver(() => this.resize())
    this.watch.observe(el)
    this.clock = new THREE.Timer()
    const loop = () => { this.frame = requestAnimationFrame(loop); this.clock.update(); this.tick(Math.min(this.clock.getDelta(), 0.1)) }
    if (!window.__bmStill) loop()
  }

  // building ------------------------------------------------------------------------------------------------------
  addBase() {
    const w = TW * 3 + 3, d = TD * 3 + 3, r = 9
    const s = new THREE.Shape()
    s.moveTo(-w / 2 + r, -d / 2)
    for (const [cx, cy, a] of [[w / 2 - r, -d / 2 + r, -0.5], [w / 2 - r, d / 2 - r, 0], [-w / 2 + r, d / 2 - r, 0.5], [-w / 2 + r, -d / 2 + r, 1]]) {
      s.absarc(cx, cy, r, a * Math.PI, (a + 0.5) * Math.PI)
    }
    const g = new THREE.ExtrudeGeometry(s, { depth: 7, bevelEnabled: true, bevelSize: 0.8, bevelThickness: 0.8, bevelSegments: 3, curveSegments: 10 })
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0x2b2224, roughness: 0.75 }))
    m.rotation.x = Math.PI / 2
    m.position.y = -1.2
    this.scene.add(m)
    // dark ground just under the roads, so nothing shines through where two blocks meet
    const under = new THREE.Mesh(new THREE.PlaneGeometry(TW * 3 - 1, TD * 3 - 1), new THREE.MeshBasicMaterial({ color: 0x12131b, toneMapped: false }))
    under.rotation.x = -Math.PI / 2
    under.position.y = -0.22
    this.scene.add(under)
    // a soft shadow under it all
    const c = document.createElement('canvas')
    c.width = c.height = 128
    const x = c.getContext('2d')
    const grad = x.createRadialGradient(64, 64, 26, 64, 64, 64)
    grad.addColorStop(0, 'rgba(0,0,0,.75)'); grad.addColorStop(1, 'rgba(0,0,0,0)')
    x.fillStyle = grad; x.fillRect(0, 0, 128, 128)
    const sh = new THREE.Mesh(new THREE.PlaneGeometry(w * 1.55, d * 1.55), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false }))
    sh.rotation.x = -Math.PI / 2
    sh.position.y = -10
    this.scene.add(sh)
  }

  async load(base) {
    const gltf = new GLTFLoader(), tex = new THREE.TextureLoader()
    const glow = this.glow = halo()
    await Promise.all(plan.blocks.map(async (b) => {
      const [g, light] = await Promise.all([gltf.loadAsync(`${base}${b.id}.glb`), tex.loadAsync(`${base}${b.id}.webp`)])
      if (this.gone) return
      const group = new THREE.Group()
      group.position.copy(middle(b))
      const mat = surface(light, this.shared)
      const lamps = []
      g.scene.traverse((o) => { if (o.isMesh) o.material = mat; if (o.userData.lamps) lamps.push(...o.userData.lamps) })
      group.add(g.scene)
      if (lamps.length) {
        const pts = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(lamps.flat(), 3))
        group.add(new THREE.Points(pts, glow))
      }
      this.world.add(group)
      this.tiles[b.id] = group
    }))
    if (window.__bmStill) return
    this.el.classList.add('bm-ready')
  }

  makeLabels() {
    for (const s of plan.spots) {
      const b = document.createElement('button')
      b.className = 'bm-label'
      const name = document.createElement('span')
      name.textContent = s.place
      const who = document.createElement('i')
      b.append(name, who)
      b.addEventListener('click', () => this.pick(s.place, true))
      b.addEventListener('dblclick', () => this.onGo?.(s.place))
      this.over.appendChild(b)
      this.labels[s.place] = { b, name, who, p: placePoint(s.place).setY(s.h), far: s.far && middle(blockOf[s.block]).add(new THREE.Vector3(s.far[0], s.far[2], -s.far[1])), main: blockOf[s.block].place === s.place }
    }
  }

  // what it shows ---------------------------------------------------------------------------------------------------
  setNames(names) { for (const [id, l] of Object.entries(this.labels)) { l.name.textContent = names[id] || id; l.b.hidden = !names[id] } }

  setHere(place) { this.here = place; for (const [id, l] of Object.entries(this.labels)) l.b.classList.toggle('here', id === place) }

  // [{ id, name, place, you, colour }], where place is one with a spot on the map
  setPeople(people) {
    this.people = people
    this.figures.clear()
    const seen = {}
    for (const p of people) {
      const at = placePoint(p.place)
      if (!at) continue
      const i = seen[p.place] = (seen[p.place] ?? -1) + 1
      const f = figure(p)
      const s = spotOf[p.place]
      const c = Math.cos(s.turn), n = Math.sin(s.turn)      // side by side as seen from the front
      const row = ((i % 4) - 1) * 1.1, back = -Math.floor(i / 4) * 1.2
      f.userData.home = middle(blockOf[s.block]).add(new THREE.Vector3(s.peg[0], s.peg[2], -s.peg[1]))
      f.userData.step = new THREE.Vector3(row * c + back * n, 0, back * c - row * n)
      this.figures.add(f)
    }
    this.nameWho()
  }

  // From far out a block's one name also carries the people in the places inside it.
  nameWho() {
    for (const [id, l] of Object.entries(this.labels)) {
      const all = this.level === 'world' && l.main
      l.who.textContent = this.people.filter((p) => p.place === id || (all && spotOf[p.place].block === spotOf[id].block)).map((p) => p.name).join(', ')
    }
  }

  pick(place, fly) {
    this.picked = place
    for (const [id, l] of Object.entries(this.labels)) l.b.classList.toggle('picked', id === place)
    this.onPick?.(place)
    if (fly && place) this.zoomTo(this.level === 'world' && this.labels[place].main ? 'block' : 'place', place)
  }

  // zoom to 'world', to the 'block' a place or block id is on, or to one 'place'
  zoomTo(level, id) {
    const w = this.want
    const face = (turn) => { w.turn = turn + Math.round((w.turn - turn) / (2 * Math.PI)) * 2 * Math.PI }
    if (level === 'world') { Object.assign(w, { dist: WHOLE.dist * this.fit, tilt: WHOLE.tilt }); face(WHOLE.turn); w.target.copy(WHOLE.target) }
    else if (level === 'block') {
      const b = blockOf[id] || blockOf[spotOf[id]?.block]
      if (!b) return
      w.target.copy(middle(b)); w.dist = 150 * this.fit; w.tilt = 0.72; face(0.32)
    } else {
      const s = spotOf[id]
      if (!s) return
      w.target.copy(placePoint(id)).setY(s.h * 0.3); w.dist = Math.max(NEAR, s.r * 2.9) * this.fit; w.tilt = s.tilt ?? 0.56
      face(s.turn ?? 0.3)
    }
  }

  // moving about ----------------------------------------------------------------------------------------------------
  listen() {
    const c = this.renderer.domElement
    const held = new Map()
    let moved = 0, pinch = 0
    const on = (n, f, o) => c.addEventListener(n, f, o)
    on('contextmenu', (e) => e.preventDefault())
    on('pointerdown', (e) => { c.setPointerCapture(e.pointerId); held.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; pinch = 0 })
    on('pointermove', (e) => {
      const was = held.get(e.pointerId)
      if (!was) return
      const dx = e.clientX - was[0], dy = e.clientY - was[1]
      held.set(e.pointerId, [e.clientX, e.clientY])
      moved += Math.abs(dx) + Math.abs(dy)
      if (held.size === 2) {
        const [a, b] = [...held.values()]
        const gap = Math.hypot(a[0] - b[0], a[1] - b[1])
        if (pinch) this.dolly(pinch / gap)
        pinch = gap
        this.slide(dx / 2, dy / 2)
      } else if (e.buttons & 2 || e.shiftKey) {
        this.want.turn -= dx * 0.006
        this.want.tilt = THREE.MathUtils.clamp(this.want.tilt + dy * 0.005, 0.3, 1.45)
      } else this.slide(dx, dy)
    })
    const up = (e) => {
      const was = held.delete(e.pointerId)
      if (was && moved < 6 && e.type === 'pointerup') this.tap(e)
    }
    on('pointerup', up); on('pointercancel', up)
    on('wheel', (e) => { e.preventDefault(); this.dolly(Math.exp(THREE.MathUtils.clamp(e.deltaY, -120, 120) * 0.0018), e) }, { passive: false })
  }

  slide(dx, dy) {
    const k = this.view.dist * 0.00135 * (700 / this.h), { turn, tilt } = this.want
    const c = Math.cos(turn), s = Math.sin(turn), up = dy / Math.max(0.35, Math.sin(tilt))
    this.want.target.x -= (dx * c + up * s) * k
    this.want.target.z -= (up * c - dx * s) * k
    this.want.target.x = THREE.MathUtils.clamp(this.want.target.x, -TW * 1.4, TW * 1.4)
    this.want.target.z = THREE.MathUtils.clamp(this.want.target.z, -TD * 1.4, TD * 1.4)
  }

  // Zooming in heads for whatever is under the pointer; zooming out drifts back to the middle.
  dolly(k, e) {
    const w = this.want, was = w.dist
    w.dist = THREE.MathUtils.clamp(w.dist * k, NEAR, FAR * this.fit)
    const f = w.dist / was
    if (f < 1 && e) {
      const p = this.under(e)
      if (p) w.target.lerp(p, 1 - f)
    } else if (f > 1) w.target.lerp(WHOLE.target, Math.min(1, (f - 1) * w.dist / (WHOLE.dist * this.fit)))
    const t = THREE.MathUtils.clamp(Math.log(w.dist / NEAR) / Math.log(WHOLE.dist * this.fit / NEAR), 0, 1)
    if (f !== 1) w.tilt += (THREE.MathUtils.lerp(0.5, WHOLE.tilt, t) - w.tilt) * 0.2
  }

  under(e) {
    const r = this.renderer.domElement.getBoundingClientRect()
    const ray = new THREE.Raycaster()
    ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2), this.camera)
    return ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), new THREE.Vector3())
  }

  tap(e) {
    const p = this.under(e)
    const b = p && plan.blocks.find((q) => Math.abs(p.x - middle(q).x) < TW / 2 && Math.abs(p.z - middle(q).z) < TD / 2)
    if (!b) return this.zoomTo('world')
    if (this.level === 'world') { this.zoomTo('block', b.id); if (b.place) this.pick(b.place); return }
    const near = plan.spots.filter((s) => s.block === b.id).map((s) => [placePoint(s.place).distanceTo(p) / s.r, s.place]).sort((x, y) => x[0] - y[0])[0]
    if (near && near[0] < 1.1) this.pick(near[1], true)
    else this.zoomTo('block', b.id)
  }

  // each frame ------------------------------------------------------------------------------------------------------
  resize() {
    this.w = Math.max(2, this.el.clientWidth); this.h = Math.max(2, this.el.clientHeight)
    const ratio = Math.min(window.devicePixelRatio || 1, 2)
    this.renderer.setPixelRatio(ratio)
    this.renderer.setSize(this.w, this.h)
    this.mirror.setSize(this.w * ratio / 2, this.h * ratio / 2)
    this.shared.uSize.value.set(this.w * ratio, this.h * ratio)
    const first = !this.fit
    this.camera.aspect = this.w / this.h
    this.fit = Math.max(1, 1.62 / this.camera.aspect)      // a narrow window stands further back
    this.camera.updateProjectionMatrix()
    if (first) { this.view.dist = 520 * this.fit; this.want.dist = WHOLE.dist * this.fit }
    if (window.__bmStill) this.tick(0)
  }

  tick(dt) {
    const v = this.view, w = this.want, k = dt ? 1 - Math.exp(-dt * 5) : 1
    v.target.lerp(w.target, k)
    v.dist *= Math.pow(w.dist / v.dist, k)
    v.tilt += (w.tilt - v.tilt) * k
    v.turn += (w.turn - v.turn) * k
    const flat = Math.cos(v.tilt) * v.dist
    this.camera.position.set(v.target.x + Math.sin(v.turn) * flat, v.target.y + Math.sin(v.tilt) * v.dist, v.target.z + Math.cos(v.turn) * flat)
    this.camera.lookAt(v.target)
    this.camera.near = Math.max(2, v.dist * 0.1)             // further out needs no depth steps close by, and surfaces a few cm apart need them all
    this.camera.updateProjectionMatrix()
    this.camera.updateMatrixWorld()
    this.shared.uTime.value += dt
    this.setLevel()
    const { uDim, uFocus, uNear } = this.shared              // the block you are on stands out from the rest
    if (this.at) { const m = middle(blockOf[this.at]); if (uDim.value < 0.02) { uFocus.value.x = m.x; uFocus.value.y = m.z } uFocus.value.x += (m.x - uFocus.value.x) * k; uFocus.value.y += (m.z - uFocus.value.y) * k }
    uDim.value += ((this.at ? 0.75 : 0) - uDim.value) * k
    uNear.value = this.level === 'world' ? 0 : v.dist * 0.56
    const far = v.dist / this.fit                            // rain close by, none over the whole map, where it would only blur it
    this.rain.material.uniforms.uBox.value.set(v.dist * 1.3, v.dist * 0.62, v.dist * 1.3)
    this.rain.material.uniforms.uAt.value.copy(v.target)
    this.rain.material.uniforms.uOn.value = 0.2 * (1 - THREE.MathUtils.smoothstep(far, 130, 235))
    const big = THREE.MathUtils.clamp(v.dist / 42, 1, 6.5)
    for (const f of this.figures.children) {
      f.scale.setScalar(big)
      f.position.copy(f.userData.home).addScaledVector(f.userData.step, big)
    }
    this.draw()
    this.placeLabels()
  }

  draw() {
    const r = this.renderer
    const shown = this.scene.children.filter((o) => o.visible)
    for (const o of shown) o.visible = o === this.world
    r.setClearColor(0x1d1e2a)
    this.world.scale.y = -1                                 // the same view upside down, for the wet ground to show
    this.shared.uFlip.value = 1
    if (this.glow) this.glow.opacity = 0.15
    this.shared.uMirror.value = null                        // a picture cannot be drawn and read at once
    r.setRenderTarget(this.mirror)
    const tone = r.toneMapping
    r.toneMapping = THREE.NoToneMapping
    r.render(this.scene, this.camera)
    r.setRenderTarget(null)
    r.toneMapping = tone
    if (this.glow) this.glow.opacity = 1
    this.world.scale.y = 1
    this.shared.uFlip.value = 0
    this.shared.uMirror.value = this.mirror.texture
    for (const o of shown) o.visible = true
    r.setClearColor(0x17171d)
    r.render(this.scene, this.camera)
  }

  setLevel() {
    const d = this.view.dist / this.fit
    const level = d > 235 ? 'world' : d > 100 ? 'block' : 'place'
    const p = this.view.target
    const b = plan.blocks.find((q) => Math.abs(p.x - middle(q).x) <= TW / 2 && Math.abs(p.z - middle(q).z) <= TD / 2)
    const at = level === 'world' ? null : b?.id || null
    if (level === this.level && at === this.at) return
    this.level = level; this.at = at
    this.nameWho()
    this.onLevel?.(level, at)
  }

  placeLabels() {
    const v = new THREE.Vector3()
    const taken = []
    for (const [id, l] of Object.entries(this.labels)) {
      const s = spotOf[id]
      const show = !l.b.hidden && (this.level === 'world' ? l.main : s.block === this.at)
      v.copy(this.level === 'world' && l.far ? l.far : l.p)
      if (this.level === 'world' && !l.far) v.y += 22
      v.project(this.camera)
      const x = (v.x * 0.5 + 0.5) * this.w
      let y = (0.5 - v.y * 0.5) * this.h
      const wide = Math.max(l.name.textContent.length * 7.4, l.who.textContent.length * 6.4) + 30, high = l.who.textContent ? 46 : 32
      while (show && taken.some((t) => Math.abs(t[0] - x) < (t[2] + wide) / 2 && y > t[1] - t[3] - 4 && y - high - 4 < t[1])) y -= 6
      if (show) taken.push([x, y, wide, high])
      l.b.classList.toggle('off', !show || v.z > 1)
      l.b.style.transform = `translate(-50%, -100%) translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`
    }
  }

  dispose() {
    this.gone = true
    cancelAnimationFrame(this.frame)
    this.watch.disconnect()
    this.scene.traverse((o) => { o.geometry?.dispose(); o.material?.map?.dispose?.(); o.material?.uniforms?.uLight?.value?.dispose?.(); o.material?.dispose?.() })
    this.mirror.dispose()
    this.renderer.dispose()
    this.el.replaceChildren()
  }
}

function figure(p) {
  const g = new THREE.Group()
  const body = new THREE.MeshStandardMaterial({ color: p.colour || 0x9a78ff, roughness: 0.45 })
  const skin = new THREE.MeshStandardMaterial({ color: 0xe3b795, roughness: 0.6 })
  const cone = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.42, 1.25, 20), body)
  cone.position.y = 0.72
  const neck = new THREE.Mesh(new THREE.SphereGeometry(0.24, 16, 10), body)
  neck.position.y = 1.34
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.29, 20, 14), skin)
  head.position.y = 1.72
  const ring = new THREE.Mesh(new THREE.CylinderGeometry(0.75, 0.8, 0.12, 32), new THREE.MeshBasicMaterial({ color: p.you ? 0xffc46b : 0xb59cff }))
  ring.position.y = 0.06
  g.add(cone, neck, head, ring)
  return g
}

// Thin streaks in a box round what you look at. They stay put over the ground while the view slides.
function rain(shared, n = 1500) {
  const seed = new Float32Array(n * 6), end = new Float32Array(n * 2)
  for (let i = 0; i < n; i++) {
    const p = [Math.random(), Math.random(), Math.random()]
    seed.set([...p, ...p], i * 6); end[i * 2 + 1] = 1
  }
  const g = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(seed, 3)).setAttribute('end', new THREE.BufferAttribute(end, 1))
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false,
    uniforms: { uTime: shared.uTime, uBox: { value: new THREE.Vector3(1, 1, 1) }, uAt: { value: new THREE.Vector3() }, uOn: { value: 0 } },
    vertexShader: `
      attribute float end; uniform vec3 uBox, uAt; uniform float uTime; varying float vA;
      void main() {
        float fall = uTime * (1.1 + .5 * position.x);
        vec3 p = fract(vec3(position.x, position.y - fall, position.z) - uAt / uBox * vec3(1., 0., 1.));
        vA = (1. - end) * smoothstep(0., .08, p.y) * smoothstep(1., .85, p.y) * (.5 + .5 * position.z);
        vec3 w = vec3((p.x - .5) * uBox.x + uAt.x, p.y * uBox.y, (p.z - .5) * uBox.z + uAt.z);
        w += vec3(.06, 1., .02) * end * uBox.y * (.035 + .03 * position.z);
        gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.);
      }`,
    fragmentShader: 'uniform float uOn; varying float vA; void main() { gl_FragColor = vec4(.68, .72, .86, vA * uOn); }',
  })
  const o = new THREE.LineSegments(g, m)
  o.frustumCulled = false
  o.visible = !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  return o
}

function halo() {
  const c = document.createElement('canvas')
  c.width = c.height = 64
  const x = c.getContext('2d')
  const g = x.createRadialGradient(32, 32, 0, 32, 32, 32)
  g.addColorStop(0, 'rgba(255,196,120,.75)'); g.addColorStop(0.1, 'rgba(255,164,78,.5)'); g.addColorStop(0.35, 'rgba(255,140,56,.17)'); g.addColorStop(1, 'rgba(255,130,50,0)')
  x.fillStyle = g; x.fillRect(0, 0, 64, 64)
  return new THREE.PointsMaterial({ map: new THREE.CanvasTexture(c), size: 11, sizeAttenuation: true, toneMapped: false, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })
}
