import { useEffect, useState } from 'react'
import { api } from './api.js'

// Which places and people of a world have a 3D model. Small on purpose: three.js itself only
// loads when a 3D view opens (World3DView.jsx).

const NONE = { yaw: 0, places: {}, people: {} }

// The list for this world; asked for again whenever `again` changes. The same list keeps the same
// object, so an open view doesn't reload for nothing.
export function useScene3d(world, again) {
  const [got, setGot] = useState({ world: null, scene: NONE, text: '' })
  useEffect(() => {
    if (!world) return
    let gone = false
    api.scene3d(world).then((scene) => {
      const text = JSON.stringify(scene)
      if (!gone) setGot((g) => (g.world === world && g.text === text ? g : { world, scene, text }))
    }).catch((e) => console.warn(`3D: ${e.message}`))   // pictures and the flat map still work
    return () => { gone = true }
  }, [world, again])
  return got.world === world ? got.scene : NONE
}

let webgl = null
export function canDraw3d() {
  if (webgl === null) {
    const gl = document.createElement('canvas').getContext('webgl2')
    webgl = !!gl
    gl?.getExtension('WEBGL_lose_context')?.loseContext()
  }
  return webgl
}
