import * as THREE from 'three'
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js'
import { NOISE, OCT } from './glsl.js'

// What things are made of. Every surface (plaster, floorboards, cloth, stone ...) is painted once on
// the graphics card into two stacks of pictures that all materials share: colour variation, and
// normal + roughness + shade in the cracks. A material picks its layer; its own colour, roughness and
// metalness stay as set. No image files.
//
// Every material also writes a second picture beside the colour (kwG: normal, roughness, metal),
// which reflections and contact shadows read. Materials of a loaded model get that part as well.

const NAMES = ['smooth', 'plaster', 'wood', 'planks', 'deck', 'tile', 'concrete', 'carpet', 'fabric', 'leather', 'stone', 'steel', 'grass', 'leaf', 'bark', 'soil']
// Metres one repeat covers, and how deep the relief reads.
const SIZE = { smooth: [1, 0], plaster: [1.7, 0.26], wood: [1.3, 0.22], planks: [1.44, 0.5], deck: [1.4, 0.8], tile: [1.2, 0.8], concrete: [2.4, 0.7], carpet: [0.5, 1], fabric: [0.2, 0.7], leather: [0.35, 0.6], stone: [1.3, 0.25], steel: [0.6, 0.18], grass: [1.1, 1], leaf: [0.7, 1], bark: [0.7, 1], soil: [0.8, 1] }

const PAINT = `precision highp float; in vec2 uv0; out vec4 o; uniform int layer, part;
${NOISE}
// height 0..1, colour (1 = as is), roughness change, shade
struct S { float h; vec3 a; float r; float s; };
float line(float x, float w){ x=abs(fract(x)-.5)*2.; return smoothstep(1.-w,1.-w*.35,x); }
S surf(vec2 u){
  S s=S(.5,vec3(1),0.,1.);
  if(layer==1){ float a=fbm(u*3.,vec2(3)), b=fbm(u*22.,vec2(22)), c=fbm(u*70.+a,vec2(70)); s.h=.5+(b-.5)*.35+(c-.5)*.3; s.a=vec3(1.+(a-.5)*.38+(b-.5)*.12); s.r=(b-.5)*.2; }
  else if(layer==2){ float w=fbm(u*vec2(2,5),vec2(2,5)), g=fbm(vec2(u.x*3.,u.y*46.+w*2.),vec2(3,46)), ring=.5+.5*sin((u.y*5.+w*2.4)*6.2832), p=smoothstep(.62,.8,fbm(vec2(u.x*9.,u.y*150.),vec2(9,150)));
    s.h=.6+(g-.5)*.3-p*.35; s.a=vec3(.74+g*.42+ring*.12)*mix(vec3(1.05,1.,.93),vec3(.96,1.,1.04),w); s.a*=1.-p*.25; s.r=(g-.5)*.26+p*.15; }
  else if(layer==3||layer==4){ float n=layer==3?8.:10., row=floor(u.y*n), off=h1(vec2(row,3.)), x=u.x+off, bd=floor(x), id=h1(vec2(row,mod(bd,1.)+11.)), y=fract(u.y*n);
    vec2 q=vec2(x*2.,row*7.+y*5.); float w=fbm(vec2(u.x*2.,u.y*n),vec2(2,n)), g=fbm(vec2(u.x*3.,u.y*n*7.+w*2.),vec2(3,n*7.)), pr=smoothstep(.6,.8,fbm(vec2(u.x*8.,u.y*n*22.),vec2(8,n*22.)));
    float e=layer==3?.02:.055, gap=smoothstep(0.,e,y)*smoothstep(0.,e,1.-y); float end=layer==3?smoothstep(0.,.0025,fract(x))*smoothstep(0.,.0025,1.-fract(x)):1.; gap*=end; float round_=layer==3?1.:sqrt(max(0.,1.-pow(abs(y-.5)*2.,8.)));
    s.h=(.55+(g-.5)*.2-pr*.12)*round_*gap; s.a=vec3(.62+g*.4+id*.32)*mix(vec3(1.06,1.,.92),vec3(.95,.99,1.05),id)*(1.-pr*.2)*mix(.25,1.,gap); s.r=(g-.5)*.24+(id-.5)*.08+pr*.1; s.s=mix(.35,1.,gap); }
  else if(layer==5){ vec2 t=u*2., f=fract(t), id=floor(t); float e=.012, m=smoothstep(0.,e,f.x)*smoothstep(0.,e,1.-f.x)*smoothstep(0.,e,f.y)*smoothstep(0.,e,1.-f.y), a=fbm(u*5.,vec2(5)), b=fbm(u*36.,vec2(36)); s.h=m*.6+(b-.5)*.05; s.a=vec3(.86+a*.22+h1(mod(id,2.)+5.)*.1+(b-.5)*.1)*mix(.55,1.,m); s.r=mix(.4,(a-.5)*.22,m); s.s=mix(.55,1.,m); }
  else if(layer==6){ float a=fbm(u*4.,vec2(4)), b=fbm(u*26.,vec2(26)), c=smoothstep(.12,.03,worley(u*24.,vec2(24)).x)*step(.7,h1(floor(u*24.))); s.h=.6+(b-.5)*.3-c*.4; s.a=vec3(.78+a*.42+(b-.5)*.18-c*.15); s.r=(a-.5)*.4+(b-.5)*.1; }
  else if(layer==7){ vec3 w=worley(u*46.,vec2(46)); float a=fbm(u*6.,vec2(6)), f=fbm(u*110.,vec2(110)); s.h=(1.-w.x)*.7+f*.35; s.a=vec3(.62+(1.-w.x)*.42+(f-.5)*.3+(a-.5)*.25); s.s=.55+.45*(1.-w.x); }
  else if(layer==8){ vec2 t=u*56.; float sl=fbm(u*vec2(7,60),vec2(7,60)), x=sin(t.x*3.14159), y=sin(t.y*3.14159), over=step(.5,fract((floor(t.x)+floor(t.y))*.5)); float a=abs(x)*(over>.5?1.:.55), b=abs(y)*(over>.5?.55:1.), h=max(a,b); s.h=h*.7+(sl-.5)*.25; s.a=vec3(.68+h*.36+(sl-.5)*.3); s.s=.6+.4*h; s.r=.02; }
  else if(layer==9){ vec3 w=worley(u*26.,vec2(26)), v=worley(u*61.,vec2(61)); float e=smoothstep(0.,.22,w.y-w.x), f=smoothstep(0.,.3,v.y-v.x), a=fbm(u*4.,vec2(4)); s.h=e*.5+f*.18; s.a=vec3(.8+e*.18+(a-.5)*.2); s.r=(1.-e)*.16+(a-.5)*.14; s.s=.7+.3*e; }
  else if(layer==10){ float a=fbm(u*3.,vec2(3)), v=abs(fbm(u*4.+a*2.,vec2(4))-.5)*2., b=fbm(u*50.,vec2(50)); float vein=smoothstep(.1,.0,v); s.h=.5+(b-.5)*.06; s.a=vec3(.8+a*.36+(b-.5)*.26+vein*.22); s.r=(b-.5)*.12+vein*.05; }
  else if(layer==11){ float g=vn(vec2(u.x*3.,u.y*300.),vec2(3,300)), a=fbm(u*5.,vec2(5)); s.h=.5+(g-.5)*.3; s.a=vec3(.96+g*.08); s.r=(g-.5)*.1+(a-.5)*.07; }
  else if(layer==12){ float a=fbm(u*5.,vec2(5)), b=fbm(vec2(u.x*90.+a*6.,u.y*26.),vec2(90,26)), c=fbm(vec2(u.x*28.,u.y*96.+a*5.),vec2(28,96)), h=max(b,c); s.h=h; s.a=vec3(.35+h*1.05)*mix(vec3(.9,1.05,.85),vec3(1.12,1.,.8),a); s.s=smoothstep(.3,.75,h)*.75+.25; s.r=.0; }
  else if(layer==13){ vec3 w=worley(u*vec2(13,17),vec2(13,17)), v=worley(u*vec2(31,24)+.4,vec2(31,24)); float l=smoothstep(0.,.3,w.y-w.x), m=smoothstep(0.,.3,v.y-v.x); s.h=l*(.4+w.z*.6)*.8+m*.2; s.a=vec3(.25+l*(.4+w.z*.75)+m*v.z*.25)*mix(vec3(.85,1.05,.9),vec3(1.15,1.05,.7),w.z); s.s=.2+.8*l*(.5+.5*w.z); s.r=-.12*w.z; }
  else if(layer==14){ float a=fbm(u*vec2(4,3),vec2(4,3)), r=fbm(vec2(u.x*18.+a*4.,u.y*4.),vec2(18,4)); s.h=smoothstep(.25,.75,r); s.a=vec3(.5+s.h*.65); s.s=.4+.6*s.h; }
  else if(layer==15){ vec3 w=worley(u*22.,vec2(22)); float a=fbm(u*9.,vec2(9)); s.h=(1.-w.x)*.6+a*.4; s.a=vec3(.55+(1.-w.x)*.4+a*.3); s.s=.5+.5*(1.-w.x); }
  return s; }
void main(){ S s=surf(uv0);
  if(part==0){ o=vec4(s.a*.5,s.h); return; }
  float e=1./512.; float x=surf(uv0+vec2(e,0)).h-surf(uv0-vec2(e,0)).h, y=surf(uv0+vec2(0,e)).h-surf(uv0-vec2(0,e)).h;
  vec3 n=normalize(vec3(-x*2.2,-y*2.2,1.)); o=vec4(n.xy*.5+.5,s.r+.5,s.s); }`

let pair = null
/** Paint the surface pictures (once for each renderer). */
export function paint(renderer, size = 512) {
  if (pair?.renderer === renderer) return pair
  const mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: 'out vec2 uv0; void main(){ uv0=uv; gl_Position=vec4(position.xy,0.,1.); }', fragmentShader: PAINT, uniforms: { layer: { value: 0 }, part: { value: 0 } }, depthTest: false, depthWrite: false })
  const quad = new FullScreenQuad(mat), was = renderer.getRenderTarget()
  const make = (part) => {
    const rt = new THREE.WebGLArrayRenderTarget(size, size, NAMES.length, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 8, type: THREE.UnsignedByteType })
    // Mipmaps are made after every layer that is drawn, so only the last one asks for them.
    mat.uniforms.part.value = part
    for (let i = 0; i < NAMES.length; i++) { rt.texture.generateMipmaps = i === NAMES.length - 1; mat.uniforms.layer.value = i; renderer.setRenderTarget(rt, i); quad.render(renderer) }
    return rt
  }
  pair = { renderer, a: make(0), b: make(1) }
  renderer.setRenderTarget(was); quad.dispose(); mat.dispose()
  SHARED.kwA.value = pair.a.texture; SHARED.kwB.value = pair.b.texture
  return pair
}
const SHARED = { kwA: { value: null }, kwB: { value: null }, kwTime: { value: 0 } }
export const tick = (t) => { SHARED.kwTime.value = t }

/** What a place tells its materials: its walls (so reflections line up) and how wet the ground is. */
export function roomUniforms() { return { kwMin: { value: new THREE.Vector3(-1, -1, -1) }, kwMax: { value: new THREE.Vector3(1, 1, 1) }, kwEye: { value: new THREE.Vector3() }, kwBox: { value: 0 }, kwWet: { value: 0 }, kwDay: { value: new THREE.Vector3() } } }
const NOWHERE = roomUniforms()

/** A material made of something. `of` is a name from SIZE. */
export function made(color, roughness = 0.85, metalness = 0, of = 'smooth', { scale = 1, bump = 1, wet = false } = {}) {
  const m = new THREE.MeshStandardMaterial({ color, roughness, metalness })
  m.userData.of = of; m.userData.scale = scale; m.userData.bump = bump
  if (wet) m.defines = { ...m.defines, KW_WET: '' }
  return m
}

const HEAD = `
#define KW_ROOM
varying vec2 vKwUv; varying vec3 vKwW;
uniform mediump sampler2DArray kwA, kwB; uniform float kwLayer, kwSize, kwBump, kwBox, kwWet, kwTime, kwBaked, kwLift; uniform vec3 kwMin, kwMax, kwEye, kwDay;
float kwRing(vec2 p){ vec2 c=floor(p); vec3 q=fract(vec3(c.xyx)*.1031); q+=dot(q,q.yzx+33.33); vec2 r=fract((q.xx+q.yz)*q.zy); float t=fract(kwTime*1.1+r.x*7.), d=length(fract(p)-.3-.4*r); return sin((d-t*.42)*62.)*exp(-abs(d-t*.42)*26.)*(1.-t)*(1.-t); }
`
const BOXED = `if(kwBox>.5){ vec3 q=(kwMax-vKwW)/reflectVec, w=(kwMin-vKwW)/reflectVec, m=max(q,w); reflectVec=vKwW+reflectVec*max(min(min(m.x,m.y),m.z),0.)-kwEye; }`
const G_OUT = 'layout(location = 1) out highp vec4 kwG;\n'
const MAIN = /void\s+main\s*\(\s*(void)?\s*\)\s*\{/

/** Give any shader the second output. Without it the browser refuses to draw beside kwG. */
function second(sh) {
  if (sh.fragmentShader.includes('kwG')) return
  sh.fragmentShader = G_OUT + sh.fragmentShader.replace(MAIN, '$&\n kwG = vec4(0.);')
}
// Baked light has no idea who is standing in it. The room's lamps are worked out here only for what a
// person or an open door keeps from the surface, and that much is taken off the baked light.
const LOST = THREE.ShaderChunk.lights_fragment_begin
  .replace(/directLight\.color \*= (\( directLight\.visible && receiveShadow \) \?[\s\S]*?: 1\.0);/g, 'kwLost += directLight.color*(1.-($1))*max(dot(geometryNormal,directLight.direction),0.);')
  .replace(/RE_Direct\([^;]*\);/g, '')
function standard(sh, mat, room) {
  const of = mat.userData.of || 'smooth', [size, bump] = SIZE[of]
  Object.assign(sh.uniforms, SHARED, room, { kwLayer: { value: NAMES.indexOf(of) }, kwSize: { value: size * (mat.userData.scale || 1) }, kwBump: { value: bump * (mat.userData.bump ?? 1) }, kwBaked: { value: mat.userData.baked ? 1 : 0 }, kwLift: { value: mat.userData.lift || 0 } })
  sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vKwUv; varying vec3 vKwW;')
    .replace('#include <project_vertex>', `#include <project_vertex>
      vKwUv = uv; vec4 kwp = vec4(transformed,1.);
      #ifdef USE_INSTANCING
        kwp = instanceMatrix*kwp;
      #endif
      vKwW = (modelMatrix*kwp).xyz;`)
  if (mat.userData.baked) sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_begin>', `vec3 kwLost = vec3(0.);\n${LOST}`)
    .replace('#include <lights_fragment_end>', 'irradiance = max(irradiance-kwLost,irradiance*.16);\n // The baked light is the evening\'s; outside, the sky adds the day on top.\n irradiance += kwDay*(.62+.38*dot(geometryNormal,(viewMatrix*vec4(0.,1.,0.,0.)).xyz));\n#include <lights_fragment_end>')
  sh.fragmentShader = G_OUT + sh.fragmentShader
    .replace('#include <common>', `#include <common>\n${OCT}\n${HEAD}`)
    .replace('#include <envmap_physical_pars_fragment>', THREE.ShaderChunk.envmap_physical_pars_fragment
      .replace('reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );', `$&\n${BOXED}`)
      .replace('return PI * envMapColor.rgb * envMapIntensity;', 'return PI * envMapColor.rgb * envMapIntensity * (1.-kwBaked);'))
    .replace(MAIN, '$&\n kwG = vec4(0.); vec4 kwa = vec4(.5), kwb = vec4(.5,.5,.5,1.);')
    .replace('#include <color_fragment>', `#include <color_fragment>
      vec2 kwUv = vKwUv/kwSize;
      if(kwLayer>.5){ kwa = texture(kwA,vec3(kwUv,kwLayer)); kwb = texture(kwB,vec3(kwUv,kwLayer));
        // A second, much larger look at the same picture hides the repeat.
        float far = texture(kwA,vec3(kwUv*.173+.31,1.)).r*2.; diffuseColor.rgb *= kwa.rgb*2.*mix(1.,far,.55)*mix(1.,kwb.w,.8); }`)
    .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = clamp(roughnessFactor+(kwb.z-.5),.04,1.);')
    .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      vec2 kwn = (kwb.xy*2.-1.)*kwBump;
      #ifdef KW_WET
        vec3 kwUp = (viewMatrix*vec4(0.,1.,0.,0.)).xyz;
        float kwp = texture(kwA,vec3(vKwW.xz*.055,1.)).r*2.-1.; kwp = smoothstep(-.02,.1,kwp-(kwa.a-.5)*.12);
        float kww = kwWet*smoothstep(.5,.9,dot(normal,kwUp));
        diffuseColor.rgb *= mix(1.,.5,kww); roughnessFactor = mix(roughnessFactor, mix(.34,.07,kwp), kww); kwn *= 1.-.85*kwp*kww;
        vec2 kwr = vec2(kwRing(vKwW.xz*3.1),kwRing(vKwW.zx*3.7+4.))*kwp*kww*.16;
        normal = normalize(normal+(viewMatrix*vec4(kwr.x,0.,kwr.y,0.)).xyz);
      #endif
      { vec3 p=-vViewPosition, a=dFdx(p), b=dFdy(p), c=cross(b,normal), d=cross(normal,a); vec2 u=dFdx(vKwUv), v=dFdy(vKwUv); vec3 T=c*u.x+d*v.x, B=c*u.y+d*v.y; float m=max(dot(T,T),dot(B,B)); if(m>0.) normal=normalize(normal+(T*kwn.x+B*kwn.y)*inversesqrt(m)*faceDirection); }`)
    // People get a little light from where you look, so a face with a lamp behind it can still be read.
    .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += diffuseColor.rgb*kwLift*(.3+.7*max(dot(normal,normalize(vViewPosition)),0.));')
    .replace('#include <dithering_fragment>', `#include <dithering_fragment>
      // A lamp in a wet floor can be brighter than the picture can hold; one such dot would spoil the light all round.
      gl_FragColor.rgb = min(max(gl_FragColor.rgb,vec3(0.)),vec3(120.)); if(any(isnan(gl_FragColor.rgb))) gl_FragColor.rgb = vec3(0.);
      #ifdef OPAQUE
        kwG = vec4(octIn(normalize(normal))*.5+.5, roughnessFactor, 1.+metalnessFactor);
      #endif`)
}

/** Make one material ready for the renderer. Its own onBeforeCompile, if it has one, still runs. */
export function ready(mat, room = NOWHERE) {
  if (mat.userData.kw || mat.isRawShaderMaterial || mat.glslVersion === THREE.GLSL3) return
  mat.userData.kw = true
  const own = Object.hasOwn(mat, 'onBeforeCompile') ? mat.onBeforeCompile : null, key = own ? mat.customProgramCacheKey() : ''
  const std = mat.isMeshStandardMaterial
  mat.onBeforeCompile = (sh, r) => { own?.call(mat, sh, r); if (std) standard(sh, mat, room); else second(sh) }
  mat.customProgramCacheKey = () => `kw${std ? 's' : 'o'}${mat.userData.baked ? 'b' : ''}${key}`
  mat.needsUpdate = true
}
/** Everything under `root`, now. Cheap to call again for things added later. */
export function dress(root, room) { root.traverse((o) => { if (o.material) for (const m of Array.isArray(o.material) ? o.material : [o.material]) ready(m, room) }) }

/** Texture coordinates in metres, laid flat on each side, with the grain along the longest side. */
export function metric(geo, { grain = true, seed = 0 } = {}) {
  const g = geo.index ? geo.toNonIndexed() : geo, p = g.attributes.position, n = g.attributes.normal, uv = new Float32Array(p.count * 2)
  g.computeBoundingBox(); const s = new THREE.Vector3(); g.boundingBox.getSize(s); const len = s.toArray(), long = grain ? len.indexOf(Math.max(...len)) : -1
  const P = p.array, N = n.array, off = [(seed * 7.13) % 5, (seed * 3.77) % 5]
  for (let i = 0; i < p.count; i += 3) {
    const a = [0, 1, 2].map((k) => Math.abs(N[i * 3 + k] + N[i * 3 + 3 + k] + N[i * 3 + 6 + k])), ax = a.indexOf(Math.max(...a))
    let [u, v] = ax === 0 ? [2, 1] : ax === 1 ? [0, 2] : [0, 1]
    if (v === long) [u, v] = [v, u]
    for (let j = i; j < i + 3; j++) { uv[j * 2] = P[j * 3 + u] + off[0]; uv[j * 2 + 1] = P[j * 3 + v] + off[1] }
  }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
  return g
}
