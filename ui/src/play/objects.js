import * as THREE from 'three'
import { Kit, reseed } from './furnish.js'
import { CELL, BODY, keepReachable, isOpen, nearest } from './nav.js'
import { made, metric } from './render/surfaces.js'
import { PI, WARM, cloth, flame, lathe, many, mesh, shine, wood } from './making.js'
import { HOME } from './things-home.js'
import { OUTSIDE } from './things-outside.js'
import { SMALL } from './things-small.js'
import { glow, makeThing } from './things.js'

// Things you ask for: "add a Christmas tree". Each is made here from simple shapes, standing on the
// origin and facing +z, and is put where the world's item says (item.look). The names are the ones the
// engine knows (OBJECTS in kworld/world/wish.py; a test holds the two lists together).
//
// What glows lights the place through a short list the materials read (kwAdd in surfaces.js), not
// through real lamps, because one more lamp would make the browser build every material again.

/** name -> make(kit, colour or null) -> {foot: [width, depth] feet walk round, light, use, ...}. Small things have no foot. */
export const MADE = {
  'christmas-tree': (k, c) => {
    k.tube(0.16, 0.24, made(0x6a2a22, 0.7, 0, 'fabric'), 0, 0, 0, 0.19); k.tube(0.045, 0.6, wood(0x3a2b22), 0, 0.2, 0)
    const tiers = [[0.42, 0.66], [0.76, 0.55], [1.08, 0.44], [1.38, 0.32], [1.65, 0.2], [1.84, 0.1]], needle = made(0x0d1a0f, 1, 0, 'leaf')
    for (const [y, r] of tiers) { k.add(mesh(metric(new THREE.ConeGeometry(r * 0.86, 0.5, 20)), needle), 0, y + 0.12, 0); k.leaves(Math.round(3400 * r), 0, y, 0, r, 0.17 + r * 0.12, r, { size: 0.013, long: 7, color: 0x1a3f26, shell: 0.6 }) }
    const on = (i, n, out = 1) => { const u = (i + 0.5) / n, y = 0.34 + 1.5 * (1 - Math.sqrt(1 - u * 0.96)) * 1.18, r = Math.max(0.05, 0.7 * (1 - (y - 0.3) / 1.66)) * out, a = i * 2.39996; return [Math.cos(a) * r, y, Math.sin(a) * r] }
    const hues = c ? [c, 0xb08a3c, c] : [0x9c1a1a, 0xb8832c, 0x9a9da6]
    k.add(many(new THREE.SphereGeometry(0.036, 18, 14), new THREE.MeshStandardMaterial({ roughness: 0.18, metalness: 0.55 }), Array.from({ length: 34 }, (_, i) => [...on(i, 34), 0.8 + (i % 3) * 0.18, hues[i % 3]])), 0, 0, 0)
    const bulbs = many(new THREE.SphereGeometry(0.0085, 8, 6), shine(0xffb25e, 14), Array.from({ length: 110 }, (_, i) => [...on(i * 1.0, 110, 1.04), 1])); bulbs.userData.ghost = true; k.root.add(bulbs)
    const star = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = i * PI / 5 + PI / 2, r = i % 2 ? 0.045 : 0.105; star[i ? 'lineTo' : 'moveTo'](Math.cos(a) * r, Math.sin(a) * r) }
    const top = shine(0xffc765, 5); k.root.add(mesh(new THREE.ExtrudeGeometry(star, { depth: 0.02, bevelSize: 0.008, bevelThickness: 0.012, bevelSegments: 1 }), top, 0, 2.03, -0.01))
    const halo = glow(WARM, 0.5); halo.position.set(0, 2.03, 0); k.root.add(halo)
    return { foot: [0.8, 0.8], light: { at: [0, 1.1, 0.55], color: 0xffb566, power: 1.5, reach: 5 }, use: { use: 'lamp', name: 'Turn on the tree lights', off: 'Turn off the tree lights', on: true, at: [0, 0.95, 0.3], hit: 0.4 }, tick: (on, t) => { bulbs.material.emissiveIntensity = on * (12 + 3 * Math.sin(t * 1.7)); top.emissiveIntensity = 0.3 + on * 5; halo.material.opacity = on * 0.2 } }
  },
  snowman: (k, c) => {
    const s = made(0xd4d8e2, 0.9, 0, 'plaster'), coal = made(0x101014, 0.6), carrot = made(0xc9641a, 0.7)
    coal.userData.lift = carrot.userData.lift = 1e-4     // snow that falls on it leaves the face showing
    k.ball(0.36, s, 0, 0.31, 0, 0.92); k.ball(0.26, s, 0, 0.82, 0, 0.94); k.ball(0.18, s, 0, 1.2, 0)
    for (const [x, y, z] of [[-0.06, 1.25, 0.165], [0.06, 1.25, 0.165], [0, 0.94, 0.235], [0, 0.82, 0.262], [0, 0.7, 0.24]]) k.ball(0.02, coal, x, y, z)
    for (let i = -2; i <= 2; i++) k.ball(0.011, coal, i * 0.032, 1.135 + Math.abs(i) * 0.012, 0.168 - Math.abs(i) * 0.006)
    const nose = k.add(mesh(new THREE.ConeGeometry(0.022, 0.17, 14).rotateX(PI / 2), carrot), 0, 1.2, 0.25); nose.castShadow = true
    for (const d of [-1, 1]) { const a = k.tube(0.012, 0.52, wood(0x3a2b22), d * 0.42, 0.72, 0, 0.007); a.rotation.z = -d * 0.95; const b = k.tube(0.007, 0.13, wood(0x3a2b22), d * 0.59, 1.06, 0, 0.004); b.rotation.z = -d * 0.2 }
    const wool = cloth(c ?? 0x8e1b22); k.add(mesh(new THREE.TorusGeometry(0.165, 0.042, 12, 36).rotateX(PI / 2), wool), 0, 1.045, 0); k.box(0.085, 0.34, 0.035, wool, 0.1, 0.72, 0.235, { yaw: 0.35, r: 0.015 })
    k.tube(0.2, 0.018, cloth(0x17161b), 0, 1.345, 0); k.tube(0.125, 0.2, cloth(0x17161b), 0, 1.35, 0, 0.12); k.tube(0.128, 0.035, wool, 0, 1.365, 0)
    return { foot: [0.62, 0.62] }
  },
  present: (k, c) => {
    const w = 0.34, h = 0.24, paper = made(c ?? 0xa3222b, 0.42, 0, 'smooth'), band = made(c && col(c).r > 0.6 && col(c).g > 0.4 ? 0x9b1c26 : 0xd8c48f, 0.35, 0.15, 'smooth')
    k.box(w, h, w, paper, 0, 0, 0, { r: 0.006 }); k.box(w + 0.014, 0.05, w + 0.014, paper, 0, h - 0.05, 0, { r: 0.006 })
    k.box(0.042, h + 0.005, w + 0.02, band, 0, 0, 0, { r: 0.002 }); k.box(w + 0.02, h + 0.005, 0.042, band, 0, 0, 0, { r: 0.002 })
    for (const a of [0.5, 2.1, 3.7, 5.2]) { const l = k.add(mesh(new THREE.TorusGeometry(0.05, 0.014, 8, 24).scale(1, 0.62, 1.9), band), Math.cos(a) * 0.05, h + 0.032, Math.sin(a) * 0.05); l.rotation.set(0, -a, 0.5) }
    k.ball(0.022, band, 0, h + 0.026, 0)
    return {}
  },
  balloons: (k, c) => {
    const hues = c ? [c, col(c, 0.75).getHex(), new THREE.Color(c).lerp(new THREE.Color(0xffffff), 0.3).getHex()] : [0xb3201f, 0x2450a8, 0xe3bf2e, 0x2f7d3b, 0xc65b7c, 0xd9691d], string = made(0xb8b2ba, 0.8), sway = []
    k.tube(0.05, 0.06, made(0x57535c, 0.5), 0, 0, 0, 0.03)
    const g = lathe([[0.001, -0.2], [0.018, -0.205], [0.012, -0.19], [0.05, -0.15], [0.115, -0.06], [0.145, 0.03], [0.13, 0.105], [0.08, 0.155], [0.001, 0.172]])
    for (const [i, [x, y, z]] of [[0, 1.75, 0], [0.24, 1.6, 0.1], [-0.22, 1.63, 0.08], [0.08, 1.52, -0.24], [-0.12, 1.92, -0.12], [0.18, 1.88, -0.06]].entries()) {
      const b = new THREE.Group(), m = new THREE.MeshPhysicalMaterial({ color: hues[i % hues.length], roughness: 0.22, clearcoat: 0.4 }); m.userData.of = 'smooth'; b.add(mesh(g, m)); b.traverse((o) => { o.castShadow = o.receiveShadow = true }); b.position.set(x, y, z); b.rotation.z = -x * 0.7; b.rotation.x = z * 0.7; b.userData.moves = true; k.root.add(b)
      const from = new THREE.Vector3(0, 0.05, 0), to = new THREE.Vector3(x, y - 0.19, z), l = from.distanceTo(to), s = mesh(new THREE.CylinderGeometry(0.0016, 0.0016, l, 5), string); s.position.lerpVectors(from, to, 0.5); s.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), to.clone().sub(from).normalize()); k.root.add(s)
      sway.push([b, x, z, i])
    }
    return { tick: (on, t) => { for (const [b, x, z, i] of sway) { b.position.x = x + Math.sin(t * 0.8 + i * 1.7) * 0.018; b.position.z = z + Math.cos(t * 0.7 + i) * 0.014 } } }
  },
  flowers: (k, c) => {
    k.add(mesh(lathe([[0.001, 0], [0.042, 0], [0.062, 0.05], [0.055, 0.12], [0.031, 0.165], [0.038, 0.19], [0.034, 0.19], [0.026, 0.165], [0.05, 0.11], [0.001, 0.02]]), Object.assign(made(0x6b7f88, 0.18, 0, 'smooth'), { side: THREE.DoubleSide })), 0, 0, 0)
    const stem = made(0x2c4a26, 0.6), petals = [], hearts = [], hue = new THREE.Color(c ?? 0xc65b7c), one = new THREE.Color()
    for (let i = 0; i < 11; i++) {
      const a = i * 2.4, r = i ? 0.035 + 0.02 * Math.sqrt(i) * 1.5 : 0, h = 0.36 - r * 0.7 + (i % 3) * 0.018, x = Math.cos(a) * r, z = Math.sin(a) * r, from = new THREE.Vector3(x * 0.1, 0.14, z * 0.1), to = new THREE.Vector3(x, h, z), l = from.distanceTo(to), s = mesh(new THREE.CylinderGeometry(0.0025, 0.003, l, 6), stem)
      s.position.lerpVectors(from, to, 0.5); s.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), to.clone().sub(from).normalize()); k.root.add(s)
      for (let j = 0; j < 14; j++) { const b = j * 2.4, q = 0.006 + 0.0065 * Math.sqrt(j), up = 0.012 - j * 0.0009; petals.push([x + Math.cos(b) * q, h + up, z + Math.sin(b) * q, 0.75 + j * 0.03, one.copy(hue).offsetHSL((i % 3 - 1) * 0.012, 0, (0.5 - j / 14) * -0.12 + (i % 2) * 0.03).getHex(), [Math.sin(b) * 0.7, 0, -Math.cos(b) * 0.7]]) }
      hearts.push([x, h + 0.014, z, 1])
    }
    k.add(many(new THREE.SphereGeometry(0.015, 10, 8).scale(1, 0.4, 1), made(0xffffff, 0.7), petals), 0, 0, 0); k.add(many(new THREE.SphereGeometry(0.007, 8, 6), made(0xd9b34a, 0.8), hearts), 0, 0, 0)
    k.leaves(46, 0, 0.25, 0, 0.085, 0.06, 0.085, { size: 0.026, color: 0x34582c })
    return {}
  },
  candles: (k, c) => {
    const wax = made(c ?? 0xd8cbb8, 0.55), f = []
    k.tube(0.13, 0.01, made(0x2b2a30, 0.4, 0.5), 0, 0, 0)
    for (const [x, z, h, r] of [[0, 0.01, 0.17, 0.032], [0.072, 0.03, 0.11, 0.027], [-0.06, 0.045, 0.08, 0.03]]) { k.tube(r, h, wax, x, 0.01, z); k.tube(0.0015, 0.012, made(0x17161b, 1), x, h + 0.01, z); f.push(flame(k, x, h + 0.045, z)) }
    return { light: { at: [0, 0.28, 0.05], color: 0xffa24e, power: 0.75, reach: 3.6, flicker: 0.08 }, use: { use: 'candle', on: true, at: [0, 0.14, 0.02], hit: 0.16 }, tick: (on, t) => { for (const q of f) q(on, t) } }
  },
  cake: (k, c) => {
    const ice = made(c ?? 0xe3cfcf, 0.45), f = []
    k.tube(0.15, 0.012, made(0xc9c6cc, 0.25), 0, 0, 0, 0.165); k.tube(0.115, 0.085, made(0x5b3420, 0.95, 0, 'soil'), 0, 0.012, 0); k.tube(0.119, 0.03, ice, 0, 0.08, 0, 0.117); k.tube(0.117, 0.02, ice, 0, 0.012, 0)
    k.add(many(new THREE.SphereGeometry(0.0125, 12, 10), ice, Array.from({ length: 18 }, (_, i) => [Math.cos(i * PI / 9) * 0.102, 0.114, Math.sin(i * PI / 9) * 0.102, 1])), 0, 0, 0); k.add(many(new THREE.SphereGeometry(0.012, 10, 8).scale(1, 1.7, 1), ice, Array.from({ length: 22 }, (_, i) => [Math.cos(i * PI / 11) * 0.114, 0.074 - (i * 7 % 5) * 0.004, Math.sin(i * PI / 11) * 0.114, 0.9])), 0, 0, 0)
    for (let i = 0; i < 5; i++) { const a = i * PI * 0.4, x = Math.cos(a) * 0.058, z = Math.sin(a) * 0.058; k.tube(0.0035, 0.055, made([0x2ea9a5, 0xdf7fa6, 0xe3bf2e][i % 3], 0.5), x, 0.11, z); f.push(flame(k, x, 0.18, z, 0.5)) }
    return { light: { at: [0, 0.24, 0], color: 0xffa24e, power: 0.35, reach: 2.4, flicker: 0.1 }, use: { use: 'candle', on: true, at: [0, 0.14, 0], hit: 0.16 }, tick: (on, t) => { for (const q of f) q(on, t) } }
  },
  mug: (k, c) => {
    const m = made(c ?? 0xb9b2aa, 0.35, 0, 'smooth'); m.side = THREE.DoubleSide
    k.add(mesh(lathe([[0.001, 0], [0.036, 0], [0.04, 0.008], [0.041, 0.09], [0.0375, 0.09], [0.0365, 0.012], [0.001, 0.01]]), m), 0, 0, 0); k.add(mesh(new THREE.TorusGeometry(0.024, 0.0055, 10, 24), m), 0.046, 0.048, 0); k.add(mesh(new THREE.CircleGeometry(0.037, 28).rotateX(-PI / 2), made(0x1d0f08, 0.15, 0, 'smooth')), 0, 0.077, 0)
    return {}
  },
  book: (k, c) => { const m = made(c ?? 0x7a2f2a, 0.6, 0, 'leather'); k.box(0.15, 0.004, 0.215, m, 0, 0, 0, { r: 0.001 }); k.box(0.143, 0.026, 0.205, made(0xbdb3a0, 0.9), 0.002, 0.004, 0, { r: 0.001 }); k.box(0.15, 0.004, 0.215, m, 0, 0.03, 0, { r: 0.001 }); k.box(0.005, 0.034, 0.215, m, -0.074, 0, 0, { r: 0.002 }); k.box(0.07, 0.0006, 0.02, made(0xc79a3a, 0.35, 0.6, 'smooth'), 0, 0.034, -0.04, { r: 0 }); return { turn: 0.35 } },
  teddy: (k, c) => {
    const fur = made(c ?? 0x7a5334, 1, 0, 'carpet'), pale = made(new THREE.Color(c ?? 0x7a5334).lerp(new THREE.Color(0xe5d9bd), 0.5), 1, 0, 'carpet'), dark = made(0x120e0d, 0.25)
    k.ball(0.09, fur, 0, 0.095, 0, 1.1); k.ball(0.062, pale, 0, 0.095, 0.04, 1.1); k.ball(0.072, fur, 0, 0.24, 0.005); k.ball(0.034, pale, 0, 0.222, 0.062, 0.8); k.ball(0.011, dark, 0, 0.234, 0.093, 0.8)
    for (const s of [-1, 1]) { k.ball(0.028, fur, s * 0.055, 0.3, 0); k.ball(0.017, pale, s * 0.056, 0.3, 0.018); k.ball(0.008, dark, s * 0.027, 0.258, 0.066); const a = k.ball(0.034, fur, s * 0.1, 0.135, 0.028, 1.9); a.rotation.set(-0.7, 0, s * 0.6); const l = k.ball(0.042, fur, s * 0.062, 0.042, 0.085, 1); l.scale.z = 1.9; k.ball(0.028, pale, s * 0.064, 0.044, 0.152, 1).scale.z = 0.5 }
    return {}
  },
  lamp: (k, c) => {
    const metal = made(0x1b1a1f, 0.4, 0.6, 'smooth'), shade = new THREE.MeshStandardMaterial({ color: c ?? 0xcbb89c, roughness: 0.95, side: THREE.DoubleSide, emissive: new THREE.Color(c ?? 0xffc98e).lerp(new THREE.Color(0xffb870), 0.35), emissiveIntensity: 0 }), bulb = shine(0xffc88c, 0)
    k.tube(0.14, 0.02, metal, 0, 0, 0, 0.13); k.tube(0.011, 1.42, metal, 0, 0.02, 0); const s = mesh(metric(new THREE.CylinderGeometry(0.16, 0.225, 0.27, 44, 1, true)), shade); shade.userData.of = 'fabric'; k.add(s, 0, 1.5, 0); s.castShadow = false; k.root.add(mesh(new THREE.SphereGeometry(0.035, 16, 12), bulb, 0, 1.48, 0))
    const halo = glow(WARM, 1); halo.position.set(0, 1.5, 0); k.root.add(halo)
    return { foot: [0.3, 0.3], light: { at: [0, 1.46, 0], color: c ? new THREE.Color(WARM).lerp(new THREE.Color(c), 0.35) : WARM, power: 2.6, reach: 7 }, use: { use: 'lamp', on: true, at: [0, 1.32, 0], hit: 0.28 }, tick: (on) => { shade.emissiveIntensity = 1.5 * on; bulb.emissiveIntensity = 26 * on; halo.material.opacity = 0.13 * on } }
  },
  plant: (k) => { k.plant(0, 0, 1.35); return { foot: [0.36, 0.36] } },
  tree: (k) => { k.tree(0, 0, 1); return { foot: [0.34, 0.34] } },
  chair: (k, c) => { k.chair(0, 0, 0, ['read', 'phone'], wood(c ?? 0x5a4031)); return { foot: [0.44, 0.44] } },
  stool: (k, c) => { k.stool(0, 0, 0, ['drink', 'phone']); if (c != null) k.tube(0.187, 0.072, made(c, 0.5, 0, 'leather'), 0, 0.6, 0, 0.177); return { foot: [0.36, 0.36] } },
  sofa: (k, c) => { k.sofa(0, 0, 0, 1.9, cloth(c ?? 0x4a5a66), ['read', 'phone', 'drink'], { rug: null }); return { foot: [1.9, 0.86] } },
  table: (k, c) => { k.table(1, 0.6, 0.46, 0, 0, wood(c ?? 0x5a4031)); return { foot: [1, 0.6], top: 0.46 } },
  bookshelf: (k) => { k.shelf(0, 0, 0.9, 1.8); return { foot: [0.92, 0.32] } },
  rug: (k, c) => { const a = c ?? 0x7a2f33; k.box(2, 0.012, 1.4, made(a, 1, 0, 'carpet'), 0, 0, 0, { r: 0.005 }); const e = made(new THREE.Color(a).lerp(new THREE.Color(0xd8cbb8), 0.6), 1, 0, 'carpet'); for (const [w, d, x, z] of [[1.8, 0.03, 0, 0.6], [1.8, 0.03, 0, -0.6], [0.03, 1.2, 0.9, 0], [0.03, 1.2, -0.9, 0]]) k.box(w, 0.0135, d, e, x, 0, z, { r: 0 }); return {} },
  cushion: (k, c) => { k.cushion(0.44, 0.17, 0.42, cloth(c ?? 0xb98a1f), 0, 0.085, 0); return {} },
  ball: (k, c) => { if (c != null) k.ball(0.15, made(c, 0.35, 0, 'smooth'), 0, 0.15, 0); else for (let i = 0; i < 6; i++) k.add(mesh(new THREE.SphereGeometry(0.15, 10, 26, i * PI / 3, PI / 3), made([0xb3201f, 0xe9e6e2, 0x2450a8, 0xe9e6e2, 0xe3bf2e, 0xe9e6e2][i], 0.35, 0, 'smooth')), 0, 0.15, 0).rotation.z = 0.35; return {} },
  box: (k, c) => { const m = made(c ?? 0x8a6a48, 0.95, 0, 'plaster'); k.box(0.46, 0.34, 0.36, m, 0, 0, 0, { r: 0.004 }); k.box(0.05, 0.341, 0.363, made(0xb39a72, 0.4), 0, 0, 0, { r: 0.001 }); k.box(0.462, 0.002, 0.004, made(0x3a2b1e, 1), 0, 0.341, 0, { r: 0 }); return { foot: [0.46, 0.36] } },
  'fire-pit': (k) => {
    const iron = made(0x1c1a1b, 0.7, 0.5, 'smooth'); iron.side = THREE.DoubleSide
    k.add(mesh(lathe([[0.001, 0.12], [0.2, 0.14], [0.34, 0.24], [0.4, 0.36], [0.42, 0.36], [0.36, 0.22], [0.2, 0.11], [0.001, 0.09]]), iron), 0, 0, 0); for (let i = 0; i < 3; i++) { const l = k.tube(0.014, 0.3, iron, Math.cos(i * 2.1) * 0.27, 0, Math.sin(i * 2.1) * 0.27); l.rotation.set(Math.sin(i * 2.1) * -0.2, 0, Math.cos(i * 2.1) * 0.2) }
    const ember = made(0x1a1210, 1, 0, 'bark'); ember.emissive = new THREE.Color(0xff4a12); for (let i = 0; i < 6; i++) { const l = k.tube(0.036, 0.46, ember, 0, 0.12 + (i % 2) * 0.05, 0, 0.03); l.rotation.set(PI / 2 - 0.25, 0, i * 1.05, 'ZXY'); l.rotation.set(1.25, i * 1.05, 0, 'YXZ') }
    return { foot: [0.84, 0.84], light: { at: [0, 0.75, 0], color: 0xff8a3c, power: 2.3, reach: 7, flicker: 0.16 }, use: { use: 'fire', on: true, at: [0, 0.4, 0], from: [0, 0.3, 0], hit: 0.42 }, tick: (on, t) => { ember.emissiveIntensity = on * (0.17 + 0.05 * Math.sin(t * 5.3) + 0.03 * Math.sin(t * 11.7)) } }
  },
  speaker: (k, c) => {
    k.box(0.19, 0.3, 0.17, c != null ? made(c, 0.5) : wood(0x4a3428), 0, 0, 0, { r: 0.012 }); k.box(0.165, 0.275, 0.006, made(0x141317, 0.95, 0, 'fabric'), 0, 0.0125, 0.084, { r: 0.002 })
    for (const [y, r] of [[0.105, 0.058], [0.222, 0.026]]) { k.add(mesh(new THREE.TorusGeometry(r, 0.005, 10, 36), made(0x8d9098, 0.3, 0.8)), 0, y, 0.088); k.add(mesh(new THREE.SphereGeometry(r * 0.92, 24, 12, 0, PI * 2, 0, PI / 2).rotateX(PI / 2).scale(1, 1, 0.18), made(0x232228, 0.7)), 0, y, 0.086) }
    return { use: { use: 'music', at: [0, 0.16, 0.05], hit: 0.18 } }
  },
  ...HOME, ...SMALL, ...OUTSIDE,
}

/** One thing, made and put where it belongs: {group, spots, light, foot, tick, thing}. */
export function bring(p, item) {
  const { look } = item, make = MADE[look.model]
  if (!make) return null
  reseed(item.id)
  const root = new THREE.Group(), kit = new Kit(root, 4, 4)
  const what = make(kit, look.color ? new THREE.Color(look.color).getHex() : null), yaw = look.yaw + (what.turn || 0)
  kit.merge()
  root.position.set(look.x, look.y, look.z); root.rotation.y = yaw; root.scale.setScalar(look.size); root.userData.brought = item.id; root.updateMatrixWorld(true)
  const at = (a) => new THREE.Vector3(...a).applyMatrix4(root.matrix), out = { item, root, what, k: what.use ? (what.use.on ? 1 : 0) : 1, spots: [], thing: null, blocked: [] }
  out.spots = kit.spots.map((s) => { const [x, , z] = at([s.x, 0, s.z]).toArray(); return { ...s, x, z, yaw: s.yaw + yaw, h: (s.h || 0) * look.size, y: look.y || undefined, brought: item.id } })
  if (what.use) {
    // Flames and the like are part of the thing, but a hand reaches for it in the place's own space.
    out.thing = makeThing(root, { ...what.use, id: item.id }); out.thing.at.applyMatrix4(root.matrix); out.thing.r *= Math.min(1.6, look.size); out.thing.brought = item.id
  }
  if (what.light) out.light = { at: at(what.light.at), color: new THREE.Color(what.light.color), power: what.light.power * look.size, reach: what.light.reach * Math.sqrt(look.size), flicker: what.light.flicker || 0 }
  if (what.foot) out.foot = what.foot.map((v) => v * look.size)
  return out
}

/** Feet go round something big, unless that would shut someone in. Returns what to undo. */
export function block(p, b, from) {
  if (!b.foot) return
  const g = p.grid, { x, z } = b.root.position, c = Math.cos(b.root.rotation.y), s = Math.sin(b.root.rotation.y), [w, d] = b.foot.map((v) => v / 2 + BODY * 0.8), r = Math.hypot(w, d), cells = []
  for (let j = Math.max(0, Math.floor((z - r - g.z) / CELL)); j < Math.min(g.h, (z + r - g.z) / CELL); j++) for (let i = Math.max(0, Math.floor((x - r - g.x) / CELL)); i < Math.min(g.w, (x + r - g.x) / CELL); i++) {
    const dx = g.x + (i + 0.5) * CELL - x, dz = g.z + (j + 0.5) * CELL - z
    if (Math.abs(dx * c - dz * s) < w && Math.abs(dx * s + dz * c) < d && g.open[j * g.w + i]) cells.push(j * g.w + i)
  }
  // Every way out that could be walked to before still can be.
  const ways = p.exits.map((e) => nearest(g, ...e.inside, 1.2)).filter(Boolean), seed = from || ways[0], flood = () => keepReachable({ ...g, open: g.open.slice() }, [seed])
  if (!seed) return
  const open = flood(), could = ways.filter((w) => isOpen(open, ...w))
  for (const i of cells) g.open[i] = 0
  const left = flood()
  if ((from && !isOpen(g, ...from)) || could.some((w) => !isOpen(left, ...w))) { for (const i of cells) g.open[i] = 1; return }
  b.blocked = cells
}

/** Bring a place in line with the world's items: make what is new, take away what is gone. True when anything changed. */
export function furnish(p, items, from = null) {
  const have = p.brought ||= new Map(), want = new Map(items.filter((i) => i.at === p.id && i.look).map((i) => [i.id, i]))
  let changed = false
  for (const [id, b] of have) {
    if (JSON.stringify(want.get(id)?.look) === b.key) continue
    changed = true; have.delete(id); b.root.removeFromParent(); b.root.traverse((o) => { if (o.isMesh) o.geometry.dispose() })
    for (const i of b.blocked) p.grid.open[i] = 1
    for (const list of [p.spots, p.things]) for (let i = list.length; i--;) if (list[i].brought === id) { list[i].on = false; list.splice(i, 1) }
    p.gone = [...(p.gone || []), ...(b.thing ? [b.thing] : [])]
  }
  for (const [id, item] of want) {
    if (have.has(id)) continue
    const b = bring(p, item)
    if (!b) continue
    changed = true; b.key = JSON.stringify(item.look); have.set(id, b); p.root.add(b.root)
    block(p, b, from)
    for (const s of b.spots) p.spots.push(s)
    if (b.thing) p.things.push(b.thing)
  }
  return changed
}

/** Lights that burn, flicker and go out, told to the place's materials: the six that matter most. */
export function burn(p, dt, t) {
  if (!p.brought) return
  const U = p.room, lit = []
  for (const b of p.brought.values()) {
    const to = b.thing?.toggle ? (b.thing.on ? 1 : 0) : 1
    b.k += (to - b.k) * (1 - Math.exp(-dt * 6)); if (Math.abs(to - b.k) < 0.002) b.k = to
    b.what.tick?.(b.k, t)
    // On the water it rides the small waves.
    if (b.item.look.y < -0.02 && b.what.floats) { const o = b.root.position.x * 3 + b.root.position.z; b.root.position.y = b.item.look.y - 0.02 + 0.012 * Math.sin(t * 1.3 + o); b.root.rotation.set(0.018 * Math.sin(t * 1.1 + o), b.root.rotation.y, 0.02 * Math.sin(t * 0.9 + o * 2)); b.root.traverse((q) => { q.matrixWorldNeedsUpdate = true }) }
    if (b.light && b.k > 0.01) lit.push([b.light, b.k * (1 - b.light.flicker * (0.5 + 0.5 * Math.sin(t * 13 + b.root.position.x * 9)) * (0.6 + 0.4 * Math.sin(t * 7.3)))])
  }
  lit.sort((a, b) => b[0].power - a[0].power)
  U.kwAdds.value = Math.min(U.kwAddP.value.length, lit.length)
  for (let i = 0; i < U.kwAdds.value; i++) { const [l, k] = lit[i], q = 0.3 * l.color.r + 0.6 * l.color.g + 0.1 * l.color.b; U.kwAddP.value[i].set(l.at.x, l.at.y, l.at.z, l.reach); U.kwAddC.value[i].set(l.color.r, l.color.g, l.color.b).multiplyScalar(l.power * k / Math.max(0.3, q)) }
}
