import * as THREE from 'three'
import { fadeOf } from './render/surfaces.js'

// What the hour and the weather do to a place (weather.js says what they are). A modelled place has one
// evening painted into it. Here the day comes in on top: outside from the whole sky, indoors through the
// windows, which are found in the model's own panes. Pictures of the outside that hang behind a window
// show that one night, so by day they dissolve and the world's own sky is there instead.

// Pictures of what is outside, by material name.
const OUTSIDE = /^(outlook-|city-picture|garden-picture|street-picture|lane-picture|night-sky|sky-(mist|bead)|porch-night|mirror-outside|wet-(city|garden)-picture|drawn-(horizon|distance|far-trees|town)|bokeh|far-lamp)|^(sky|city|far|towers|night|quad|mall-glow|street|tower)$/
// Water on a pane, drawn once.
const WET = /^(rain|drops|streaks|rain-beads-.*|glass-beads-.*|street-rain|lit-rain|falling)$/
const PANE = /^(rain|drops)$/

/** Look through a place once, before it is drawn: its windows, its pictures of the outside, its drawn rain. */
export function outlook(p, { outside, sky = false }) {
  const panes = [], pictures = [], drops = [], runs = []
  p.root.updateMatrixWorld(true)
  p.root.traverse((o) => {
    if (!o.isMesh || !o.visible) return
    const m = o.material, fx = o.userData.tags?.fx
    if (fx === 'rainglass' || (!fx && PANE.test(m.name))) panes.push(o)
    if (fx === 'rainglass') { if (m.uniforms?.uAmount && !runs.some((r) => r.m === m)) runs.push({ m, full: m.uniforms.uAmount.value }) }
    else if (fx === 'backdrop' || OUTSIDE.test(m.name)) { m.userData.outside = true; pictures.push({ o, m, fade: fadeOf(m) }) } else if (WET.test(m.name) && !drops.some((d) => d.m === m)) drops.push({ m, full: m.opacity })
  })
  p.out = { outside, sky, windows: outside ? [] : windows(panes, p.probe || [0, 1.5, 0]), pictures, drops, runs, rain: outside ? p.air?.rain || 0 : 0, fog: p.air?.fog || 0, start: p.air?.start || 0, color: p.air?.color?.clone() || null }
  return p.out
}

/** Panes of glass as rectangles: {c, u, v, n}: the middle, half the width, half the height, and into the room. */
function windows(meshes, eye) {
  const sets = [], a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3(), axes = ['x', 'y', 'z']
  for (const o of meshes) {
    const g = o.geometry, P = g.attributes.position, ix = g.index, count = ix ? ix.count : P.count
    for (let i = 0; i < count; i += 3) {
      const [i0, i1, i2] = [0, 1, 2].map((k) => (ix ? ix.getX(i + k) : i + k))
      a.fromBufferAttribute(P, i0).applyMatrix4(o.matrixWorld); b.fromBufferAttribute(P, i1).applyMatrix4(o.matrixWorld); c.fromBufferAttribute(P, i2).applyMatrix4(o.matrixWorld)
      n.copy(b).sub(a).cross(c.clone().sub(a))
      const l = n.length(); if (l < 1e-7) continue
      const w = [Math.abs(n.x), Math.abs(n.y), Math.abs(n.z)], k = w.indexOf(Math.max(...w)); if (w[k] / l < 0.9) continue
      const at = a[axes[k]], set = sets.find((s) => s.k === k && Math.abs(s.at - at) < 0.3) || (sets.push({ k, at, box: new THREE.Box3() }), sets.at(-1))
      set.box.expandByPoint(a).expandByPoint(b).expandByPoint(c)
    }
  }
  return sets.map(({ k, box }) => {
    const mid = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3()), into = new THREE.Vector3().setComponent(k, Math.sign(eye[k] - mid.getComponent(k)) || 1), [i, j] = k === 1 ? [0, 2] : [k === 0 ? 2 : 0, 1]
    return { c: mid, u: new THREE.Vector3().setComponent(i, s.getComponent(i) / 2), v: new THREE.Vector3().setComponent(j, s.getComponent(j) / 2), n: into, area: s.getComponent(i) * s.getComponent(j) }
  }).filter((w) => w.area > 0.25).sort((p, q) => q.area - p.area).slice(0, 4)
}

/** Tell the place's materials where its windows are. */
export function fit(p) {
  const { room, out } = p, W = p.windows || out.windows
  room.kwPanes.value = W.length; out.windows = W
  W.forEach((w, i) => { room.kwPaneC.value[i].copy(w.c); room.kwPaneU.value[i].copy(w.u); room.kwPaneV.value[i].copy(w.v); room.kwPaneN.value[i].copy(w.n) })
  const [a, b] = p.walls ? [p.walls.min, p.walls.max] : [[-3, 0, -3], [3, 2.6, 3]], [x, y, z] = [0, 1, 2].map((k) => b[k] - a[k])
  // Of what comes in, how much is still about after the walls have thrown it back and forth.
  out.share = out.outside ? 0 : W.length ? Math.min(0.22, W.reduce((s, w) => s + w.area, 0) / (2 * (x * y + y * z + x * z)) * 0.9) : 0.06
}

/** How high the first thing under the open sky is, everywhere in an outdoor place: for shade and for where snow lies. */
export function cover(p, n = 160) {
  if (p.cover !== undefined) return p.cover
  if (!p.out.outside || !p.sight) return (p.cover = null)
  const { minX, maxX, minZ, maxZ } = p.bounds, x0 = minX - 4, z0 = minZ - 4, w = maxX - minX + 8, d = maxZ - minZ + 8, data = new Uint16Array(n * n), H = THREE.DataUtils.toHalfFloat, o = { x: 0, y: 13, z: 0 }, down = { x: 0, y: -1, z: 0 }
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { o.x = x0 + (i + 0.5) / n * w; o.z = z0 + (j + 0.5) / n * d; const l = p.sight.distance(o, down, 0, 40); data[j * n + i] = H(l < 40 ? 13 - l : -20) }
  const map = new THREE.DataTexture(data, n, n, THREE.RedFormat, THREE.HalfFloatType); map.minFilter = map.magFilter = THREE.LinearFilter; map.needsUpdate = true
  p.cover = { map, at: new THREE.Vector4(x0, z0, 1 / w, 1 / d) }
  p.room.kwTop.value = map; p.room.kwTopAt.value.copy(p.cover.at)
  return p.cover
}

const mix = (night, day, gold, d, g) => new THREE.Color(night).lerp(new THREE.Color(day), d).lerp(new THREE.Color(gold), g)

/** The place as it is at this hour in this weather. `lamp` is how the lights were asked to be. */
export function light(p, A, lamp = null) {
  const { room, out } = p, { day, gold, clear, snow, fog, flash } = A, bolt = flash * 5
  if (snow > 0 || (clear > 0 && day > 0)) cover(p)
  // The sky's own light: grey, golden at both ends of the day, bluer and stronger without clouds.
  const c = mix(0xdfe4ee, 0xdfe4ee, 0xe0a78c, 1, gold * 0.6).lerp(new THREE.Color(0xbcd2ff), clear * (1 - gold) * 0.45).multiplyScalar(day * (out.outside ? 4.4 * (p.sunlit ?? 1) : 3) * (1 - 0.17 * fog + 0.12 * snow) + clear * (1 - day) * 0.05)
  const b = new THREE.Color(0xbfccff).multiplyScalar(bolt)
  c.add(b)
  if (out.outside) room.kwDay.value.set(c.r, c.g, c.b).multiplyScalar(p.baked === false ? 0 : 1)
  else { const k = p.baked === false ? 0 : 8.5; room.kwSky.value.set(c.r, c.g, c.b).multiplyScalar(k); room.kwFill.value.copy(room.kwSky.value).multiplyScalar(out.share) }
  // The sun itself. Indoors it always finds a window: rooms here don't know which way they face.
  const S = room.kwSun.value, up = Math.min(1, day * 1.4) * clear
  if (up > 0.001) {
    let { round, high } = A.sun
    if (!out.outside && out.windows.length) { const n = out.windows[0].n; if (Math.abs(n.y) < 0.5) { round = Math.atan2(-n.z, -n.x) + (A.hour - 13) * 0.11 + 0.25; high = 0.35 + high * 0.45 } }
    S.set(Math.cos(round) * Math.cos(high), Math.sin(high), Math.sin(round) * Math.cos(high), up * (out.outside ? 14 : 24) * (p.sunny ?? p.sunlit ?? 1))
    const q = mix(0xfff1dc, 0xfff1dc, 0xff9a4e, 1, Math.min(1, gold * 1.2)); room.kwSunC.value.set(q.r, q.g, q.b)
  } else S.set(0, 1, 0, 0)
  room.kwSnow.value = out.outside ? snow : 0; room.kwDry.value = out.outside ? clear * Math.min(1, day * 1.5) * 0.9 * (1 - Math.min(1, A.rain * 3)) : 0
  // Lamps matter less by day. People leave them on.
  const l = new THREE.Color(lamp?.color || 0xffffff), top = Math.max(0.3 * l.r + 0.6 * l.g + 0.1 * l.b, 0.12), k = (lamp?.level ?? 1) * (out.outside ? 1 : 1 - 0.35 * day)
  if (lamp?.color) l.multiplyScalar(0.62 / Math.max(top, 0.2)).lerp(new THREE.Color(0xffffff), 0.06)
  room.kwLamp.value.set(l.r * k, l.g * k, l.b * k)
  // The air: what distance fades into, and how soon.
  if (p.air) {
    if (out.outside) {
      p.air.color = mix(0x15131c, 0x7d818c, 0x5a3d42, day, gold * 0.7).lerp(mix(0x34323c, 0xbfc1c6, 0x9a7f76, day, gold * 0.6), Math.max(fog, snow * 0.6)).lerp(mix(0x0c1024, 0x9db8dc, 0xc07a5a, day, gold * 0.7), clear * 0.8)
      p.air.fog = out.fog * (1 - clear * 0.7) + fog * 0.11 + snow * 0.015; p.air.start = out.start * (1 - fog)
    }
    p.air.rain = out.rain * A.rain; p.air.snow = snow
  }
  // Behind the windows, and on them.
  const night = Math.max(0, 1 - day * 2.2) * (1 - clear) * (1 - fog * 0.9) * (1 - snow * 0.75)
  const show = out.outside && !out.sky ? null : night
  if (show !== null) for (const q of out.pictures) { q.fade.value = show; q.o.visible = show > 0.004; q.m.depthWrite = show > 0.99 }
  const wet = Math.min(1, A.rain * 1.3)
  for (const d of out.drops) { d.m.opacity = d.full * wet; d.m.visible = wet > 0.01 }
  for (const r of out.runs) r.m.uniforms.uAmount.value = r.full * wet
  if (p.model?.uniforms?.uRain) p.model.uniforms.uRain.value = (p.model.info?.rain ? 1 : 0) * wet
  p.clock?.(A)
}
