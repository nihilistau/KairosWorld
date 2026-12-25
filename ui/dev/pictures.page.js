import * as THREE from 'three'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import { clone } from 'three/examples/jsm/utils/SkeletonUtils.js'
import { Kit, reseed } from '../src/play/furnish.js'
import { MADE } from '../src/play/objects.js'
import { dressIn } from '../src/play/wardrobe.js'
import { loadGLB } from '../src/world3d/place.js'

// The page pictures.mjs draws in: one thing, or one person in one outfit, on nothing.

const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: true })
r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.1; r.shadowMap.enabled = true
const env = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), 0.04).texture, V = (...a) => new THREE.Vector3(...a)

function draw(root, box, from, fov, w, h, fit) {
  const s = new THREE.Scene(), c = box.getCenter(V()), R = box.getSize(V()).length() / 2, cam = new THREE.PerspectiveCamera(fov, w / h, R * 0.05, R * 40), l = new THREE.DirectionalLight('#fff1dc', 2.4)
  s.environment = env; s.environmentIntensity = 0.55; s.add(root, l, l.target)
  cam.position.copy(c).add(from.normalize().multiplyScalar(R / Math.sin(fov * Math.PI / 360) * fit)); cam.lookAt(c)
  l.position.copy(c).add(V(-0.6, 1.3, 0.9).multiplyScalar(R * 3)); l.target.position.copy(c); l.castShadow = true; l.shadow.mapSize.set(1024, 1024); l.shadow.normalBias = R * 0.01
  Object.assign(l.shadow.camera, { left: -R * 1.3, right: R * 1.3, top: R * 1.3, bottom: -R * 1.3, near: 0.01, far: R * 9 })
  r.setSize(w * 2, h * 2); r.render(s, cam)
  const o = Object.assign(document.createElement('canvas'), { width: w, height: h }), g = o.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(r.domElement, 0, 0, w, h)
  return o.toDataURL('image/webp', 0.82)
}

window.things = Object.keys(MADE)
window.thing = (key) => {
  reseed(key); const g = new THREE.Group(), k = new Kit(g, 4, 4), w = MADE[key](k, null), b = new THREE.Box3()
  k.merge(); w.tick?.(1, 1.3); g.updateMatrixWorld(true); g.traverse((o) => { if (o.isMesh && !o.userData.ghost) b.union(new THREE.Box3().setFromObject(o)) })
  return draw(g, b, V(0.5, 0.42, 0.85), 24, 180, 180, 0.93)
}
window.person = async (body, outfit) => {
  const base = await (window.bodies ||= {}, window.bodies[body] ||= loadGLB(body)), m = clone(base.scene), g = await loadGLB(outfit), root = new THREE.Group()
  if (!dressIn(m, g, 'x')) throw new Error(`${outfit} does not fit ${body}`)
  m.traverse((o) => { o.frustumCulled = false; if (o.isMesh) o.castShadow = o.receiveShadow = true })
  const mix = new THREE.AnimationMixer(m); mix.clipAction(base.animations.find((a) => a.name === 'stand')).play(); mix.setTime(0.6); root.add(m); root.rotation.y = 0.3
  const tall = 1.86; return draw(root, new THREE.Box3(V(-0.3, 0, -0.2), V(0.3, tall, 0.2)), V(0, 0.08, 1), 20, 180, 240, 1.02)
}
window.ready = true
