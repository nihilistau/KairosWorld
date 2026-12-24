import * as THREE from 'three'

// Things in a room that do something. Each kind knows its words, its sound and what is seen:
// water runs, gas burns, steam rises, a screen lights the room. A thing is
//   {id, use, at: Vector3, name, off, toggle, on, set(on), tick(dt, t), loop|shot, said, saidOff}
// `at` is where a hand goes; `spec.from` is where the water or flame starts, when that differs.

const V = (a) => (a?.isVector3 ? a.clone() : new THREE.Vector3(...a))
const ease = (v, to, dt, k = 6) => v + (to - v) * (1 - Math.exp(-dt * k))

// How bright water and steam look here: they are not lit, so a dark room says so (spec.lum).
let lum = { value: 1 }

const WATER_V = 'varying vec2 vU; varying float vF; void main(){ vU=uv; vec3 n=normalize(normalMatrix*normal); vF=1.-abs(n.z); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }'
const WATER_F = `uniform float t, k, lum; varying vec2 vU; varying float vF;
float h(vec2 p){ return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5); }
float n(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); }
void main(){ float s=n(vec2(vU.x*9., vU.y*7.+t*9.))*.6+n(vec2(vU.x*21., vU.y*16.+t*15.))*.4;
  gl_FragColor=vec4(lum*mix(vec3(.55,.63,.78),vec3(1.),smoothstep(.55,.9,s)), k*(.22+.4*vF+.4*smoothstep(.6,.95,s))); }`

function stream(r, len) {
  const g = new THREE.CylinderGeometry(r, r * 0.72, len, 14, 12, true)
  g.translate(0, -len / 2, 0)
  const m = new THREE.ShaderMaterial({ vertexShader: WATER_V, fragmentShader: WATER_F, transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { t: { value: 0 }, k: { value: 0 }, lum } })
  return new THREE.Mesh(g, m)
}

const PUFF_V = `attribute vec4 a; uniform float t, k, size, rise, spread, grow; varying float vA; varying float vS;
void main(){ float u=fract(t*a.w+a.x); vec3 p=position+vec3((a.y-.5)*spread*(.3+u)+sin(t*1.3+a.x*20.)*.02*u, u*rise, (a.z-.5)*spread*(.3+u));
  vA=k*smoothstep(0.,.18,u)*(1.-u); vS=a.x; vec4 e=modelViewMatrix*vec4(p,1.); gl_PointSize=size*(1.+u*grow)*(700./-e.z); gl_Position=projectionMatrix*e; }`
const PUFF_F = `uniform vec3 c; uniform float hard, lum; varying float vA; void main(){ float d=length(gl_PointCoord-.5)*2.; float s=pow(max(0.,1.-d),hard); gl_FragColor=vec4(c*lum, vA*s); }`

function puffs({ n = 26, size = 0.05, rise = 0.5, spread = 0.12, grow = 2.5, color = 0xd8d4e2, speed = 0.35, hard = 1.6, add = false }) {
  const g = new THREE.BufferGeometry(), a = new Float32Array(n * 4)
  for (let i = 0; i < n; i++) { a[i * 4] = Math.random(); a[i * 4 + 1] = Math.random(); a[i * 4 + 2] = Math.random(); a[i * 4 + 3] = speed * (0.7 + Math.random() * 0.6) }
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('a', new THREE.BufferAttribute(a, 4))
  const m = new THREE.ShaderMaterial({ vertexShader: PUFF_V, fragmentShader: PUFF_F, transparent: true, depthWrite: false, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending,
    uniforms: { t: { value: 0 }, k: { value: 0 }, size: { value: size }, rise: { value: rise }, spread: { value: spread }, grow: { value: grow }, hard: { value: hard }, c: { value: new THREE.Color(color) }, lum: add ? { value: 1 } : lum } })
  const p = new THREE.Points(g, m); p.frustumCulled = false
  return p
}

const RAIN_V = `attribute vec4 a; uniform float t, k, len, r; varying float vA; void main(){ float u=fract(t*1.6*(.8+a.w*.4)+a.x); float an=a.y*6.283; float rr=sqrt(a.z)*r*(.35+u*.75);
  vec3 p=vec3(cos(an)*rr, -u*len-position.y*.07, sin(an)*rr); vA=k; gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.); }`
function drops(n, r, len) {
  const g = new THREE.BufferGeometry(), p = new Float32Array(n * 6), a = new Float32Array(n * 8)
  for (let i = 0; i < n; i++) { const v = [Math.random(), Math.random(), Math.random(), Math.random()]; a.set(v, i * 8); a.set(v, i * 8 + 4); p[i * 6 + 4] = 1 }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('a', new THREE.BufferAttribute(a, 4))
  const m = new THREE.ShaderMaterial({ vertexShader: RAIN_V, fragmentShader: 'uniform float lum; varying float vA; void main(){ gl_FragColor=vec4(lum*vec3(.8,.86,.97),vA*.5); }', transparent: true, depthWrite: false, uniforms: { t: { value: 0 }, k: { value: 0 }, len: { value: len }, r: { value: r }, lum } })
  const l = new THREE.LineSegments(g, m); l.frustumCulled = false
  return l
}

function ring(r = 0.045, n = 18) {
  const g = new THREE.Group()
  const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { t: { value: 0 }, k: { value: 0 } },
    vertexShader: 'varying vec2 vU; void main(){ vU=uv; gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.); }',
    fragmentShader: 'uniform float t,k; varying vec2 vU; void main(){ float w=1.-abs(vU.x-.5)*2.; float f=smoothstep(0.,.5,w-vU.y*.75)*(1.-vU.y); vec3 c=mix(vec3(.12,.35,1.),vec3(.75,.5,1.),vU.y); gl_FragColor=vec4(c*1.5, f*k*(.8+.2*sin(t*31.))); }' })
  const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.018, 0.034).translate(0, 0.017, 0), mat, n), q = new THREE.Matrix4()
  for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; q.makeRotationY(a + Math.PI / 2).setPosition(Math.cos(a) * r, 0, Math.sin(a) * r); m.setMatrixAt(i, q) }
  g.add(m); g.userData.mat = mat
  return g
}

// Running effects share this: fade in and out, advance their clock, hide when off.
function effect(thing, meshes, { up = 5 } = {}) {
  thing.k = 0
  const mats = meshes.map((m) => m.userData.mat || m.material)
  meshes.forEach((m) => { m.visible = false; m.userData.ghost = true; m.traverse((o) => { o.userData.ghost = true }) })
  const more = thing.tick
  thing.tick = (dt, t) => {
    more?.(dt, t)
    thing.k = ease(thing.k, thing.on ? 1 : 0, dt, up)
    const seen = thing.k > 0.01
    meshes.forEach((m, i) => { m.visible = seen; if (seen) { mats[i].uniforms.t.value = t; mats[i].uniforms.k.value = thing.k } })
  }
}

function glow(color, size) {
  const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: soft(), color, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 }))
  m.scale.setScalar(size); m.userData.ghost = true
  m.raycast = () => {}
  return m
}
let softTex = null
function soft() {
  if (softTex) return softTex
  const c = document.createElement('canvas'); c.width = c.height = 64
  const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32)
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.35, 'rgba(255,255,255,.35)'); r.addColorStop(1, 'rgba(255,255,255,0)')
  g.fillStyle = r; g.fillRect(0, 0, 64, 64)
  return (softTex = new THREE.CanvasTexture(c))
}

const KINDS = {
  tap: { name: 'Turn on the tap', off: 'Turn off the tap', toggle: true, loop: 'tap', said: 'turns on the tap', make(t, root, s) { const f = V(s.from || s.at), w = stream(s.r || 0.011, s.len || 0.2); w.position.copy(f); root.add(w); const p = puffs({ n: 14, size: 0.012, rise: 0.05, spread: 0.12, grow: 0.8, color: 0xdfe8fa, speed: 2.2 }); p.position.copy(f).y -= (s.len || 0.2) - 0.005; root.add(p); effect(t, [w, p], { up: 12 }) } },
  bath: { name: 'Run the bath', off: 'Turn off the bath', toggle: true, loop: 'fill', said: 'runs a bath', make(t, root, s) { KINDS.tap.make(t, root, { ...s, r: s.r || 0.018 }); const p = puffs({ n: 30, size: 0.16, rise: 0.8, spread: 0.9, grow: 2, color: 0xc9c6d6, speed: 0.12 }); p.position.copy(V(s.steam || s.from || s.at)); root.add(p); const tick = t.tick; let k = 0; p.visible = false; p.userData.ghost = true; t.tick = (dt, c) => { tick(dt, c); k = ease(k, t.on ? 0.3 : 0, dt, 0.4); p.visible = k > 0.01; p.material.uniforms.k.value = k; p.material.uniforms.t.value = c } } },
  shower: { name: 'Turn on the shower', off: 'Turn off the shower', toggle: true, loop: 'shower', said: 'turns on the shower', make(t, root, s) { const f = V(s.from || s.at), d = drops(260, s.r || 0.2, s.len || 1.95); d.position.copy(f); root.add(d); const p = puffs({ n: 34, size: 0.2, rise: 1.3, spread: 0.8, grow: 2, color: 0xc9c6d6, speed: 0.14 }); p.position.set(f.x, f.y - 1.7, f.z); root.add(p); effect(t, [d, p], { up: 2 }); const tick = t.tick; t.tick = (dt, c) => { tick(dt, c); p.material.uniforms.k.value *= 0.22 } } },
  stove: { name: 'Light the stove', off: 'Turn off the stove', toggle: true, loop: 'stove', shot: 'ignite', shotOff: 'knob', said: 'starts cooking something on the stove', saidOff: 'turns the stove off', make(t, root, s) {
    const f = V(s.from || s.at), r = ring(s.r || 0.05); r.position.copy(f); root.add(r)
    const pan = new THREE.Group(), iron = new THREE.MeshStandardMaterial({ color: 0x2c2b31, roughness: 0.45, metalness: 0.5 })
    pan.add(new THREE.Mesh(new THREE.LatheGeometry([[0, 0], [0.1, 0], [0.125, 0.045], [0.121, 0.045], [0.098, 0.005], [0, 0.005]].map(([x, y]) => new THREE.Vector2(x, y)), 36), iron))
    const h = new THREE.Mesh(new THREE.BoxGeometry(0.17, 0.014, 0.022), iron); h.position.set(0.2, 0.042, 0); pan.add(h)
    for (let i = 0; i < 16; i++) { const v = new THREE.Mesh(new THREE.SphereGeometry(0.011 + Math.random() * 0.007, 8, 6), new THREE.MeshStandardMaterial({ color: [0xa8462c, 0x6f8a3a, 0xd6a64a][i % 3], roughness: 0.6 })); const a = Math.random() * 6.3, q = Math.sqrt(Math.random()) * 0.078; v.position.set(Math.cos(a) * q, 0.013, Math.sin(a) * q); v.scale.y = 0.6; pan.add(v) }
    pan.position.copy(f).y += 0.038; pan.rotation.y = s.handle ?? 0.5; pan.visible = false; root.add(pan)
    const p = puffs({ n: 26, size: 0.055, rise: 0.55, spread: 0.13, speed: 0.4 }); p.position.copy(pan.position).y += 0.03; root.add(p)
    effect(t, [r, p], { up: 3 }); const tick = t.tick; t.tick = (dt, c) => { tick(dt, c); pan.visible = t.on || t.k > 0.2; p.material.uniforms.k.value *= 0.28 } } },
  bbq: { name: 'Light the barbecue', off: 'Turn off the barbecue', toggle: true, loop: 'bbq', shot: 'ignite', said: 'lights the barbecue', make(t, root, s) { const f = V(s.from || s.at), fl = puffs({ n: 46, size: 0.05, rise: 0.11, spread: s.r ? s.r * 2 : 0.5, grow: 0.3, color: 0xff8a3a, speed: 1.6, add: true }), p = puffs({ n: 30, size: 0.12, rise: 1.4, spread: 0.45, speed: 0.22 }); fl.position.copy(f); p.position.copy(f).y += 0.08; root.add(fl, p); effect(t, [fl, p], { up: 1.6 }); const tick = t.tick; t.tick = (dt, c) => { tick(dt, c); p.material.uniforms.k.value *= 0.2 } } },
  fire: { name: 'Light the fire', off: 'Put out the fire', toggle: true, loop: 'fire', shot: 'ignite', shotOff: 'fabric', said: 'lights the fire', saidOff: 'puts out the fire', make(t, root, s) { const f = V(s.from || s.at), a = puffs({ n: 54, size: 0.085, rise: 0.42, spread: 0.5, grow: -0.6, color: 0xff7a2a, speed: 1.1, add: true }), b = puffs({ n: 26, size: 0.05, rise: 0.26, spread: 0.34, grow: -0.5, color: 0xffd27a, speed: 1.4, add: true }); a.position.copy(f); b.position.copy(f); root.add(a, b); effect(t, [a, b], { up: 1.4 }) } },
  coffee: { name: 'Make a coffee', shot: 'coffee', said: 'makes a coffee', make(t, root, s) { const f = V(s.from || s.at), w = stream(0.0035, s.len || 0.09); w.position.copy(f); root.add(w); w.material.fragmentShader = 'uniform float k; void main(){ gl_FragColor=vec4(.16,.07,.03,k); }'; const p = puffs({ n: 16, size: 0.022, rise: 0.22, spread: 0.05, speed: 0.4 }); p.position.copy(f).y -= (s.len || 0.09); root.add(p); w.visible = p.visible = false; w.userData.ghost = p.userData.ghost = true; let c0 = -99, now = 0; t.set = () => { c0 = now }; t.tick = (dt, c) => { now = c; const e = c - c0; w.visible = e > 2.6 && e < 4.9; w.material.uniforms.k.value = 0.95; p.visible = e > 2.8 && e < 16; p.material.uniforms.t.value = c; p.material.uniforms.k.value = 0.4 * Math.min(1, (16 - e) / 5) } } },
  candle: { name: 'Light the candles', off: 'Blow out the candles', toggle: true, shot: 'ignite', shotOff: 'fabric', said: 'lights the candles', saidOff: 'blows out the candles' },
  lamp: { name: 'Turn the lamp on', off: 'Turn the lamp off', toggle: true, shot: 'click', said: 'turns the lamp on', saidOff: 'turns the lamp off' },
  washer: { name: 'Start the washing machine', off: 'Stop the washing machine', toggle: true, loop: 'washer', shot: 'knob', said: 'puts a wash on' },
  music: { name: 'Put some music on', off: 'Turn the music off', toggle: true, loop: 'music', shot: 'click', said: 'puts some music on', saidOff: 'turns the music off' },
  tv: { name: 'Turn on the TV', off: 'Turn off the TV', toggle: true, loop: 'crowd', level: 0.5, shot: 'click', said: 'turns on the TV', saidOff: 'turns off the TV' },
  open: { name: 'Open it', off: 'Close it', toggle: true, shot: 'click' },
  book: { name: 'Look at the books', shot: 'book', said: 'looks through the books' },
  glass: { name: 'Pick up the glass', shot: 'clink', said: 'has a sip of wine' },
  look: { name: 'Take a look', said: 'takes a look' },
  splash: { name: 'Splash the water', shot: 'splash', said: 'splashes the water' },
}

/** spec: {use, at, from?, len?, r?, name?, off?, part?, on?, id?}. Adds what is seen to `root`. */
export function makeThing(root, spec, i = 0) {
  const k = KINDS[spec.use]
  if (!k) return null
  const t = { id: spec.id || `${spec.use}-${i}`, use: spec.use, at: V(spec.at), r: spec.hit || 0.2, on: !!spec.on, toggle: k.toggle, loop: k.loop, shot: spec.shot || k.shot, shotOff: k.shotOff, level: spec.level ?? k.level,
    name: spec.name || k.name, off: spec.off || k.off, said: spec.said ?? k.said, saidOff: spec.saidOff ?? k.saidOff }
  lum = spec.lum || { value: 1 }
  k.make?.(t, root, spec)
  if (spec.part) { let u = t.on ? 1 : 0; if (u) spec.part.set(1); const tick = t.tick; t.tick = (dt, c) => { tick?.(dt, c); const n = ease(u, t.on ? 1 : 0, dt, 5); if (Math.abs(n - u) > 1e-5) { u = n; spec.part.set(u) } } }
  // A machine's door is opened and shut again to load it.
  if (spec.load) { let was = t.on, left = 0; const tick = t.tick; t.tick = (dt, c) => { tick?.(dt, c); if (t.on !== was) { was = t.on; left = 2.4 } if (left > 0) { left = Math.max(0, left - dt); spec.load.set(Math.min(1, 1.6 * Math.sin(Math.PI * left / 2.4))) } } }
  if (spec.tick) { const tick = t.tick; t.tick = (dt, c) => { tick?.(dt, c); spec.tick(t, dt, c) } }
  return t
}
export { glow, puffs, stream }
