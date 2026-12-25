import * as THREE from 'three'
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js'
import { FULL_V } from './glsl.js'
import * as F from './passes.js'
import { tick as surfaceTick } from './surfaces.js'

// From the scene to the screen. The place is drawn in linear HDR light with a second picture beside it
// (normals, roughness, metal). Then: how each pixel moved, shade in corners and under things,
// reflections, haze round the lamps, one steady sharp picture out of many jittered ones (which also
// lets the scene be drawn smaller than the screen), motion blur, glow, and film-like colour.
//
// `level` picks what runs; `scale` is how much smaller than the screen the scene is drawn. With
// level 'auto' both follow the time the graphics card really takes, so it gives way to anything
// else running there, such as the chat model.

export const LEVELS = {
  low: { ao: 1, ssr: 0, contact: 0, shadow: 512, lamps: 1, scale: 0.6, blur: 0, far: 0, bloom: 4 },
  medium: { ao: 2, ssr: 14, contact: 6, shadow: 1024, lamps: 2, scale: 0.72, blur: 6, far: 1, bloom: 5 },
  high: { ao: 3, ssr: 24, contact: 10, shadow: 1024, lamps: 3, scale: 0.85, blur: 8, far: 1, bloom: 6 },
  ultra: { ao: 4, ssr: 40, contact: 14, shadow: 2048, lamps: 4, scale: 1, blur: 12, far: 1, bloom: 6 },
}
const STEPS = [['medium', 0.5], ['medium', 0.6], ['medium', 0.72], ['high', 0.72], ['high', 0.85], ['high', 1]]
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b) } return r }
const MAX_LIGHTS = 8

export class Pipeline {
  constructor(renderer) {
    this.r = renderer
    renderer.toneMapping = THREE.NoToneMapping; renderer.outputColorSpace = THREE.LinearSRGBColorSpace
    renderer.setClearColor(0x000000, 0); renderer.info.autoReset = false
    this.level = 'auto'; this.auto = 3; this.motion = 0.5; this.exposure = 1.2
    this.frame = 0; this.time = 0; this.fresh = true
    this.prev = new THREE.Matrix4(); this.vp = new THREE.Matrix4(); this.jit = new THREE.Vector2()
    this.quad = new FullScreenQuad()
    this.black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); this.black.needsUpdate = true
    this.white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); this.white.needsUpdate = true
    const u = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, { value: v }]))
    const cam = { proj: new THREE.Matrix4(), inv: new THREE.Matrix4(), size: new THREE.Vector2(), jit: this.jit, frame: 0 }
    const pass = (frag, uniforms, defines = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: FULL_V, fragmentShader: frag, uniforms: u({ ...uniforms }), defines, depthTest: false, depthWrite: false })
    this.cam = u(cam)
    const withCam = (m) => { Object.assign(m.uniforms, this.cam); return m }
    this.P = {
      velocity: withCam(pass(F.VELOCITY, { depth: null, now: new THREE.Matrix4(), then: new THREE.Matrix4() })),
      ao: withCam(pass(F.AO, { depth: null, g: null, nLights: 0, L: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector4()), C: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector3()), sun: new THREE.Vector4() }, { SLICES: 2, CONTACT: 8 })),
      blur: withCam(pass(F.AO_BLUR, { map: null, dir: new THREE.Vector2() })),
      ssr: withCam(pass(F.SSR, { depth: null, g: null, color: null }, { STEPS: 24 })),
      calm: withCam(pass(F.SSR_BLUR, { map: null, depth: null, g: null })),
      light: withCam(pass(F.COMBINE, { color: null, depth: null, g: null, ao: null, ssr: null, half_: new THREE.Vector2(), eye: new THREE.Vector3(), world: new THREE.Matrix4(), nLights: 0, L: this.lightsW = Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector4()), C: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector3()), haze: new THREE.Vector4(), far: new THREE.Vector3(), rain: 0, t: 0, show: 0 }, { SSR: 1 })),
      taa: withCam(pass(F.TAA, { color: null, depth: null, vel: null, hist: null, out_: new THREE.Vector2(), fresh: 1 })),
      far: withCam(pass(F.FAR, { color: null, depth: null, keep: null, out_: new THREE.Vector2(), blur: new THREE.Vector3() }, { TAPS: 24 })),
      tiles: pass(F.TILES, { vel: null, size: new THREE.Vector2() }),
      motion: pass(F.MOTION, { color: null, vel: null, tiles: null, amount: 0, out_: new THREE.Vector2(), frame: 0 }, { TAPS: 8 }),
      down: pass(F.DOWN, { map: null, px: new THREE.Vector2(), first: 0 }), up: pass(F.UP, { map: null, px: new THREE.Vector2() }),
      eye: pass(F.EYE, { map: null, was: null, rate: 0 }),
      film: pass(F.FILM, { color: null, bloom: null, eye: null, exposure: 1, t: 0, px: new THREE.Vector2(), sharp: 0.7, tint: new THREE.Vector3(0.965, 1, 1.06), depth: null, world: new THREE.Matrix4(), inv: new THREE.Matrix4(), eyeAt: new THREE.Vector3(), rain: 0, snow: 0, top: null, topAt: new THREE.Vector4(), inMin: new THREE.Vector3(), inMax: new THREE.Vector3() }),
      copy: pass(F.COPY, { map: null }),
    }
    this.P.up.blending = THREE.CustomBlending; this.P.up.blendSrc = THREE.OneFactor; this.P.up.blendDst = THREE.OneFactor; this.P.up.transparent = true
    this.mover = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: F.MOVER_V, fragmentShader: F.MOVER_F, depthWrite: false, side: THREE.DoubleSide, uniforms: { ...u({ was: new THREE.Matrix4(), wasBones: null, boneSize: 0, nowVP: new THREE.Matrix4(), thenVP: new THREE.Matrix4() }), jit: this.cam.jit } })
    this.keeper = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: F.KEEP_V, fragmentShader: F.KEEP_F, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, uniforms: u({ map: null, at: new THREE.Matrix3(), some: 1 }) })
    this.timer = renderer.getContext().getExtension('EXT_disjoint_timer_query_webgl2'); this.queries = []; this.ms = 0
  }

  get set() { return this.level === 'auto' ? { ...LEVELS[STEPS[this.auto][0]], scale: STEPS[this.auto][1] } : LEVELS[this.level] }

  size(w, h) { if (w !== this.ow || h !== this.oh) { this.ow = w; this.oh = h; this.alloc() } }
  alloc() {
    const s = this.set, H = THREE.HalfFloatType, N = THREE.NearestFilter, L = THREE.LinearFilter, { ow, oh } = this
    const w = this.w = Math.max(2, Math.round(ow * s.scale)), h = this.h = Math.max(2, Math.round(oh * s.scale)), hw = Math.max(1, w >> 1), hh = Math.max(1, h >> 1)
    this.key = `${ow},${oh},${w},${h},${s.bloom}`
    const rt = (W, HH, o = {}) => new THREE.WebGLRenderTarget(W, HH, { type: H, minFilter: L, magFilter: L, depthBuffer: false, ...o })
    this.free()
    const depth = new THREE.DepthTexture(w, h, THREE.UnsignedIntType); depth.minFilter = depth.magFilter = N
    const T = this.T = {
      scene: rt(w, h, { count: 2, depthBuffer: true, depthTexture: depth }), lit: rt(w, h), vel: rt(w, h, { format: THREE.RGFormat, minFilter: N, magFilter: N, depthBuffer: true, depthTexture: depth }),
      ao: rt(hw, hh, { type: THREE.HalfFloatType, format: THREE.RGBAFormat }), ao2: rt(hw, hh, { type: THREE.HalfFloatType }), ssr: rt(hw, hh), ssr2: rt(hw, hh),
      a: rt(ow, oh), b: rt(ow, oh), moved: rt(ow, oh), far: rt(ow, oh), keep: rt(w, h, { type: THREE.UnsignedByteType, depthBuffer: true, depthTexture: depth }), tiles: rt(Math.ceil(w / 16), Math.ceil(h / 16), { format: THREE.RGFormat, minFilter: N, magFilter: N }),
      eye: this.T?.eye || rt(1, 1, { format: THREE.RedFormat }), eye2: this.T?.eye2 || rt(1, 1, { format: THREE.RedFormat }), mips: [],
    }
    T.scene.textures[1].minFilter = T.scene.textures[1].magFilter = N
    for (let i = 0, x = ow >> 1, y = oh >> 1; i < s.bloom && x > 3 && y > 3; i++, x >>= 1, y >>= 1) T.mips.push([rt(x, y), rt(x, y)])
    this.fresh = true; this.depth = depth
    const D = this.P
    D.ao.defines.SLICES = s.ao; D.ao.defines.CONTACT = s.contact; D.ao.needsUpdate = true
    D.ssr.defines.STEPS = Math.max(1, s.ssr); D.ssr.needsUpdate = true
    D.light.defines.SSR = s.ssr ? 1 : 0; D.light.needsUpdate = true
    D.motion.defines.TAPS = Math.max(2, s.blur); D.motion.needsUpdate = true
  }
  free() { if (!this.T) return; for (const [k, t] of Object.entries(this.T)) if (k === 'mips') t.flat().forEach((m) => m.dispose()); else if (!/^eye/.test(k)) t.dispose(); this.depth?.dispose() }

  /** The level or automatic step changed. */
  setLevel(level) { if (level !== this.level) { this.level = level; if (this.ow) this.alloc(); this.onLevel?.(this.set) } }
  tune(dt) {
    // What the frame cost: the card's own clock if the browser gives it, else the time between frames.
    const gl = this.r.getContext()
    for (const q of this.queries.slice()) if (gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE)) { this.queries.splice(this.queries.indexOf(q), 1); if (!gl.getParameter(this.timer.GPU_DISJOINT_EXT)) { const ms = gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6; this.ms += (ms - this.ms) * 0.1 } gl.deleteQuery(q) }
    const gap = Math.min(200, dt * 1000); this.gap = (this.gap || 16) + (gap - (this.gap || 16)) * 0.06
    if (this.level !== 'auto') return
    this.wait = (this.wait ?? 2.5) - dt
    if (this.wait > 0) return
    const calm = this.calm, slow = this.gap > (calm ? 42 : 24) || (this.timer && this.ms > (calm ? 20 : 13.5)), quick = this.gap < (calm ? 37 : 18.5) && (this.timer ? this.ms > 0 && this.ms < 7 : this.gap < 9)
    if (slow && this.auto > 0) { this.auto--; this.wait = 1.5; this.held = (this.held || 0) + 1 } else if (quick && this.auto < STEPS.length - 1 && (this.held || 0) < 4) { this.auto++; this.wait = 6 } else { this.wait = 0.5; return }
    this.alloc(); this.onLevel?.(this.set)
  }

  draw(mat, to, { lod } = {}) { void lod; this.quad.material = mat; this.r.setRenderTarget(to); this.quad.render(this.r) }

  jitter(cam) { cam.projectionMatrix.elements[8] -= this.jit.x; cam.projectionMatrix.elements[9] -= this.jit.y; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert() }
  unjitter(cam) { cam.projectionMatrix.elements[8] += this.jit.x; cam.projectionMatrix.elements[9] += this.jit.y; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert() }
  begin(dt) {
    const i = this.frame % 16 + 1; this.time += dt
    this.jit.set((halton(i, 2) - 0.5) * 2 / this.w, (halton(i, 3) - 0.5) * 2 / this.h)
    surfaceTick(this.time)
  }

  /** A next room, for its doorway. Plain HDR light; the doorway is finished with the rest. */
  portal(p, cam, rt) {
    if (rt.width !== this.w || rt.height !== this.h) rt.setSize(this.w, this.h)
    this.jitter(cam); this.r.setRenderTarget(rt); this.r.clear(); this.r.render(p.scene, cam); this.unjitter(cam)
    this.r.setRenderTarget(null)
  }

  /** What was seen last frame, moved into the next room with you. */
  rebase(m) { this.prev.multiply(m.clone().invert()) }

  render(p, cam, dt) {
    const r = this.r, T = this.T, P = this.P, s = this.set, C = this.cam, gl = r.getContext(), scene = p.scene
    this.tune(dt)
    if (this.T !== T) return this.render(p, cam, 0)
    const q = this.timer && this.queries.length < 4 && dt > 0 ? gl.createQuery() : null
    if (q) gl.beginQuery(this.timer.TIME_ELAPSED_EXT, q)
    cam.updateMatrixWorld()
    this.vp.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)
    if (this.fresh) this.prev.copy(this.vp)
    C.proj.value.copy(cam.projectionMatrix); C.inv.value.copy(cam.projectionMatrixInverse); C.size.value.set(this.w, this.h); C.frame.value = this.frame % 64

    // 1. The place.
    this.jitter(cam); r.setRenderTarget(T.scene); r.clear(); r.render(scene, cam); this.unjitter(cam)

    // 2. How far each pixel moved: the camera for everything, then people and doors on top.
    const nowInv = this.vp.clone().invert()
    P.velocity.uniforms.depth.value = this.depth; P.velocity.uniforms.now.value = nowInv; P.velocity.uniforms.then.value = this.prev
    this.draw(P.velocity, T.blank ||= T.lit)
    this.moved(p, cam, T)

    // 3. Shade where things meet, and small shadows from whichever lamp is strongest there.
    const lights = this.lights(p, cam)
    const A = P.ao.uniforms; A.depth.value = this.depth; A.g.value = T.scene.textures[1]; A.nLights.value = lights.length
    lights.forEach((l, i) => { A.L.value[i].set(...l.view, l.reach); A.C.value[i].setScalar(l.lum) }); A.sun.value.copy(this.sun)
    this.draw(P.ao, T.ao)
    P.blur.uniforms.map.value = T.ao.texture; P.blur.uniforms.dir.value.set(1 / T.ao.width, 0); this.draw(P.blur, T.ao2)
    P.blur.uniforms.map.value = T.ao2.texture; P.blur.uniforms.dir.value.set(0, 1 / T.ao.height); this.draw(P.blur, T.ao)

    // 4. Reflections of what is on screen; elsewhere the room's own picture already stands in.
    if (s.ssr) { const S = P.ssr.uniforms; S.depth.value = this.depth; S.g.value = T.scene.textures[1]; S.color.value = T.scene.textures[0]; this.draw(P.ssr, T.ssr2); const K = P.calm.uniforms; K.map.value = T.ssr2.texture; K.depth.value = this.depth; K.g.value = T.scene.textures[1]; this.draw(P.calm, T.ssr) }

    // 5. Together, with the air in the room.
    const L = P.light.uniforms, air = p.air || {}
    L.color.value = T.scene.textures[0]; L.depth.value = this.depth; L.g.value = T.scene.textures[1]; L.ao.value = T.ao.texture; L.ssr.value = T.ssr.texture; L.half_.value.set(T.ao.width, T.ao.height)
    L.eye.value.setFromMatrixPosition(cam.matrixWorld); L.world.value.copy(cam.matrixWorld); L.nLights.value = lights.length; L.t.value = this.time
    lights.forEach((l, i) => { L.L.value[i].set(l.at.x, l.at.y, l.at.z, l.reach); L.C.value[i].setFromColor(l.color) })
    L.haze.value.set(air.lamp ?? 0.02, air.fog ?? 0, air.fall ?? 0.2, air.start ?? 0); if (air.color) L.far.value.setFromColor(air.color); else L.far.value.setScalar(0); L.show.value = this.show || 0
    this.draw(P.light, T.lit)

    // 6. One steady picture at full size.
    const X = P.taa.uniforms, out = this.frame & 1 ? T.a : T.b, was = this.frame & 1 ? T.b : T.a
    X.color.value = T.lit.texture; X.depth.value = this.depth; X.vel.value = T.vel.texture; X.hist.value = was.texture; X.out_.value.set(this.ow, this.oh); X.fresh.value = this.fresh ? 1 : 0
    this.draw(P.taa, out)
    let img = out.texture

    // A place can ask for a soft distance, look.blur = {from, to, max}: sharp up to `from` metres, softest past
    // `to`, by `max` of the picture's height. Materials with userData.sharp stay sharp. It eases in and out from one place to the next.
    const far = s.far ? p.look?.blur : null
    if (far) this.farBlur = far
    this.farOn = (this.farOn || 0) + ((far ? 1 : 0) - (this.farOn || 0)) * (this.fresh ? 1 : 1 - Math.exp(-dt * 4))
    if (this.farOn > 0.01) { const B = P.far.uniforms, { from, to, max } = this.farBlur; B.color.value = img; B.depth.value = this.depth; B.keep.value = this.kept(p, cam, T); B.out_.value.set(this.ow, this.oh); B.blur.value.set(from, Math.max(to, from + 0.01), max * this.oh * this.farOn); this.draw(P.far, T.far); img = T.far.texture }

    // 7. Motion blur, on whatever really moves on screen.
    if (s.blur && this.motion > 0 && dt > 0) {
      P.tiles.uniforms.vel.value = T.vel.texture; P.tiles.uniforms.size.value.set(this.w, this.h); this.draw(P.tiles, T.tiles)
      const M = P.motion.uniforms; M.color.value = img; M.vel.value = T.vel.texture; M.tiles.value = T.tiles.texture; M.out_.value.set(this.ow, this.oh); M.frame.value = this.frame % 64
      M.amount.value = this.motion * Math.min(1.5, (1 / 60) / Math.max(dt, 1 / 240)); this.draw(P.motion, T.moved); img = T.moved.texture
    }

    // 8. Glow, and eyes that adjust a little.
    let src = img
    T.mips.forEach(([d], i) => { P.down.uniforms.map.value = src; P.down.uniforms.px.value.set(1 / (i ? T.mips[i - 1][0].width : this.ow), 1 / (i ? T.mips[i - 1][0].height : this.oh)); P.down.uniforms.first.value = i ? 0 : 1; this.draw(P.down, d); src = d.texture })
    r.autoClear = false
    for (let i = T.mips.length - 2; i >= 0; i--) { P.up.uniforms.map.value = T.mips[i + 1][0].texture; P.up.uniforms.px.value.set(1 / T.mips[i + 1][0].width, 1 / T.mips[i + 1][0].height); this.draw(P.up, T.mips[i][0]) }
    r.autoClear = true
    P.eye.uniforms.map.value = T.mips.at(-1)[0].texture; P.eye.uniforms.was.value = T.eye.texture; P.eye.uniforms.rate.value = this.fresh || !this.eyed ? 1 : 1 - Math.exp(-dt * 1.6); this.draw(P.eye, T.eye2); [T.eye, T.eye2] = [T.eye2, T.eye]; this.eyed = true

    // 9. Film.
    const O = P.film.uniforms
    O.color.value = img; O.bloom.value = T.mips[0][0].texture; O.eye.value = T.eye.texture; O.exposure.value = this.exposure * (p.look?.exposure || 1); O.t.value = this.time; O.px.value.set(1 / this.ow, 1 / this.oh)
    O.depth.value = this.depth; O.world.value.copy(cam.matrixWorld); O.inv.value.copy(cam.projectionMatrixInverse); O.eyeAt.value.setFromMatrixPosition(cam.matrixWorld); O.rain.value = air.rain || 0; O.snow.value = air.snow || 0
    O.top.value = p.cover?.map || this.black; if (p.cover) O.topAt.value.copy(p.cover.at); else O.topAt.value.set(0, 0, 0, 0)
    if (p.walls) { O.inMin.value.set(...p.walls.min).addScalar(-0.15); O.inMax.value.set(...p.walls.max).addScalar(0.15) } else { O.inMin.value.setScalar(0); O.inMax.value.setScalar(0) }
    this.draw(P.film, null)
    if (q) { gl.endQuery(this.timer.TIME_ELAPSED_EXT); this.queries.push(q) }
    this.prev.copy(this.vp); this.fresh = false; this.frame++
    this.calls = r.info.render.calls; r.info.reset()
  }

  /** Where something see-through that stays sharp is (material.userData.sharp), by how solid it is there. */
  kept(p, cam, T) {
    if (!p.sharp) { p.sharp = []; p.scene.traverse((o) => { if (o.isMesh && o.material.userData?.sharp) { o.layers.enable(2); p.sharp.push(o) } }) }
    if (!p.sharp.length) return this.black
    const r = this.r, K = this.keeper, U = K.uniforms, was = p.scene.overrideMaterial, bg = p.scene.background, shadows = r.shadowMap.autoUpdate, mask = cam.layers.mask
    K.onBeforeRender = (a, b, c, d, o) => { const m = o.material.map; U.map.value = m || this.white; if (m) { m.updateMatrix(); U.at.value.copy(m.matrix) } else U.at.value.identity(); U.some.value = o.material.opacity; K.uniformsNeedUpdate = true }
    p.scene.overrideMaterial = K; p.scene.background = null; r.shadowMap.autoUpdate = false; cam.layers.set(2)
    r.setRenderTarget(T.keep); r.autoClear = false; r.clearColor(); r.render(p.scene, cam); r.autoClear = true
    p.scene.overrideMaterial = was; p.scene.background = bg; r.shadowMap.autoUpdate = shadows; cam.layers.mask = mask
    return T.keep.texture
  }

  // People, doors and anything else on layer 1: where each was last frame, bones and all.
  moved(p, cam, T) {
    const r = this.r, U = this.mover.uniforms, list = []
    p.scene.traverseVisible((o) => { if (o.isMesh && o.layers.isEnabled(1) && !o.userData.ghost) list.push(o) })
    this.P.copy.uniforms.map.value = T.blank.texture; r.autoClear = false; this.draw(this.P.copy, T.vel)
    U.nowVP.value.copy(this.vp); U.thenVP.value.copy(this.prev)
    for (const o of list) {
      const m = o.userData.was ||= { m: o.matrixWorld.clone(), at: -9 }
      if (m.at !== this.frame - 1) { m.m.copy(o.matrixWorld); if (m.bones) m.bones.image.data.set(o.skeleton.boneTexture.image.data) }
      if (o.isSkinnedMesh && o.skeleton.boneTexture && !m.bones) { const b = o.skeleton.boneTexture; m.bones = new THREE.DataTexture(b.image.data.slice(), b.image.width, b.image.height, b.format, b.type); m.bones.needsUpdate = true }
    }
    if (list.length) {
      const was = p.scene.overrideMaterial, bg = p.scene.background, shadows = r.shadowMap.autoUpdate, hook = this.mover
      hook.onBeforeRender = (a, b, c, d, o) => { const m = o.userData.was; if (!m) return; U.was.value = m.m; U.wasBones.value = m.bones || this.black; U.boneSize.value = m.bones ? m.bones.image.width : 0; hook.uniformsNeedUpdate = true }
      p.scene.overrideMaterial = this.mover; p.scene.background = null; r.shadowMap.autoUpdate = false
      const mask = cam.layers.mask; cam.layers.set(1); this.jitter(cam); r.setRenderTarget(T.vel); r.render(p.scene, cam); this.unjitter(cam); cam.layers.mask = mask
      p.scene.overrideMaterial = was; p.scene.background = bg; r.shadowMap.autoUpdate = shadows
    }
    r.autoClear = true
    for (const o of list) { const m = o.userData.was; m.m.copy(o.matrixWorld); m.at = this.frame; if (m.bones) { m.bones.image.data.set(o.skeleton.boneTexture.image.data); m.bones.needsUpdate = true } }
  }

  // The lamps that are on, nearest and brightest first, in the camera's space and the world's.
  lights(p, cam) {
    const out = [], v = new THREE.Vector3(), eye = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld)
    this.sun ||= new THREE.Vector4(); this.sun.set(0, 0, 0, 0)
    for (const l of p.lamps || []) {
      if (l.intensity < 0.01 || !l.parent) continue
      const at = l.getWorldPosition(new THREE.Vector3())
      if (l.isDirectionalLight) { v.copy(at).sub(l.target.getWorldPosition(new THREE.Vector3())).normalize().transformDirection(cam.matrixWorldInverse); this.sun.set(v.x, v.y, v.z, l.intensity * 0.6); continue }
      const color = l.color.clone().multiplyScalar(l.intensity), lum = color.r * 0.3 + color.g * 0.6 + color.b * 0.1
      const w = at.clone().applyMatrix4(cam.matrixWorldInverse)
      out.push({ at, view: [w.x, w.y, w.z], reach: l.distance || 20, color, lum, rank: lum / (1 + at.distanceToSquared(eye) * 0.2) })
    }
    return out.sort((a, b) => b.rank - a.rank).slice(0, MAX_LIGHTS)
  }
  dispose() { this.free(); this.T?.eye.dispose(); this.T?.eye2.dispose(); for (const m of Object.values(this.P)) m.dispose(); this.mover.dispose(); this.keeper.dispose(); this.quad.dispose() }
}
