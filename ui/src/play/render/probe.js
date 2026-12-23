import * as THREE from 'three'

// Light from all around, taken from the place itself: the room is drawn in HDR in every direction from
// its middle and becomes the environment its own materials are lit by and reflect. Done twice, so
// light that has bounced off a wall lights the next one. Outside, the sky is most of the picture.

export class Probes {
  constructor(renderer) { this.renderer = renderer; this.pmrem = new THREE.PMREMGenerator(renderer) }
  camera(size) {
    if (this.size !== size) { this.rt?.dispose(); this.size = size; this.rt = new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.cam = new THREE.CubeCamera(0.08, 200, this.rt) }
    return this.cam
  }
  /** Light `p` ({scene, probe: [x, y, z], room}) from its own surroundings. */
  take(p, { size = 128, bounces = 2 } = {}) {
    const r = this.renderer, cam = this.camera(size), hide = []
    // People move, so they are not part of what the walls remember.
    p.scene.traverse((o) => { if (o.visible && o.userData.fleeting) { o.visible = false; hide.push(o) } })
    const was = r.getRenderTarget(), auto = r.shadowMap.autoUpdate
    cam.position.set(...p.probe)
    for (let i = 0; i < bounces; i++) {
      cam.update(r, p.scene)
      r.shadowMap.autoUpdate = false
      const next = this.pmrem.fromCubemap(this.rt.texture)
      p.env?.dispose(); p.env = next
      p.scene.environment = next.texture
    }
    r.shadowMap.autoUpdate = auto; r.setRenderTarget(was)
    hide.forEach((o) => { o.visible = true })
    p.stale = 0
  }
  dispose() { this.rt?.dispose(); this.pmrem.dispose() }
}
