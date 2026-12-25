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
const SHARED = { kwA: { value: null }, kwB: { value: null }, kwTime: { value: 0 }, kwDrip: { value: 1 } }
export const tick = (t) => { SHARED.kwTime.value = t }
/** How hard rain rings in what is wet. */
export const drip = (k) => { SHARED.kwDrip.value = k }

const V3 = (x = 0, y = x, z = x) => ({ value: new THREE.Vector3(x, y, z) }), many = (n, make) => ({ value: Array.from({ length: n }, make) })
export const PANES = 4, EXTRA = 6
/** What a place tells its materials: its walls (so reflections line up), how wet the ground is, and what
 *  the hour, the weather and the lamps do to light that was painted for one evening (outlook.js sets it):
 *  kwDay the sky's light from all round; kwPane* windows ([where, half its width, half its height, into the
 *  room]) that let in kwSky; kwFill what bounces of it; kwSun [to the sun, how strong] and its colour;
 *  kwLamp how bright and what colour the lamps are; kwAdd* small lights brought in later [where, reach];
 *  kwSnow; kwDry how far the sun has dried the ground; and kwTop how high the first thing under the sky is, for shade and snow, over kwTopAt. */
export function roomUniforms() {
  const v3 = () => new THREE.Vector3(), v4 = () => new THREE.Vector4(0, 0, 0, 0)
  return { kwMin: V3(-1), kwMax: V3(1), kwEye: V3(), kwBox: { value: 0 }, kwWet: { value: 0 }, kwDay: V3(), kwLamp: V3(1), kwSky: V3(), kwFill: V3(), kwPanes: { value: 0 }, kwPaneC: many(PANES, v3), kwPaneU: many(PANES, v3), kwPaneV: many(PANES, v3), kwPaneN: many(PANES, v3),
    kwSun: { value: v4() }, kwSunC: V3(1), kwAdds: { value: 0 }, kwAddP: many(EXTRA, v4), kwAddC: many(EXTRA, v3), kwSnow: { value: 0 }, kwDry: { value: 0 }, kwTop: { value: null }, kwTopAt: { value: v4() } }
}
const NOWHERE = roomUniforms()
// What one material alone is told: a new colour (dyes.js), and how much of a picture of the outside still shows.
const own = new WeakMap()
/** The dye of a material: rgb and how much of it, `by` what the texture's own brightness is on average, the pattern and its size. */
export function dyeOf(mat) { if (!own.has(mat)) own.set(mat, { kwDye: { value: new THREE.Vector4(0, 0, 0, 0) }, kwDyeBy: { value: 0.2 }, kwMark: { value: new THREE.Vector4(0, 0, 0, 0) }, kwCloth: { value: new THREE.Vector4(0, 1, 0, 0) } }); return own.get(mat) }
const fades = new WeakMap()
/** Let a material dissolve: returns {value}, 1 there and 0 gone. To be called before the place is dressed. */
export function fadeOf(mat) { if (!fades.has(mat)) fades.set(mat, { value: 1 }); return fades.get(mat) }

/** A material made of something. `of` is a name from SIZE. */
export function made(color, roughness = 0.85, metalness = 0, of = 'smooth', { scale = 1, bump = 1, wet = false } = {}) {
  const m = new THREE.MeshStandardMaterial({ color, roughness, metalness })
  m.userData.of = of; m.userData.scale = scale; m.userData.bump = bump
  if (wet) m.defines = { ...m.defines, KW_WET: '' }
  return m
}

const HEAD = `
#define KW_ROOM
#define KW_PANES ${PANES}
#define KW_EXTRA ${EXTRA}
varying vec2 vKwUv; varying vec3 vKwW, vKwO;
uniform mediump sampler2DArray kwA, kwB; uniform float kwLayer, kwSize, kwBump, kwBox, kwWet, kwTime, kwDrip, kwBaked, kwLift; uniform vec3 kwMin, kwMax, kwEye, kwDay;
uniform vec3 kwLamp, kwSky, kwFill, kwPaneC[KW_PANES], kwPaneU[KW_PANES], kwPaneV[KW_PANES], kwPaneN[KW_PANES], kwSunC, kwAddC[KW_EXTRA]; uniform int kwPanes, kwAdds; uniform vec4 kwSun, kwAddP[KW_EXTRA], kwTopAt, kwDye, kwCloth, kwMark; uniform float kwSnow, kwDry, kwGlows, kwDyeBy; uniform sampler2D kwTop; float kwSnowed = 0.;
float kwRoof(vec2 p){ vec2 s=(p-kwTopAt.xy)*kwTopAt.zw; return kwTopAt.z<=0.||s.x<0.||s.y<0.||s.x>1.||s.y>1. ? -99. : texture2D(kwTop,s).r; }
// The day's light on a surface indoors: each window as a panel of sky, and the sun where it falls through one.
vec3 kwIn(vec3 p, vec3 n){ vec3 e=vec3(0.); for(int i=0;i<KW_PANES;i++){ if(i>=kwPanes) break; vec3 d=kwPaneC[i]-p, N=kwPaneN[i]; float s=-dot(d,N), a=length(kwPaneU[i])*length(kwPaneV[i])*4.;
    if(s<0.){ e=kwSky*(.62+.38*n.y); return e; }
    float d2=dot(d,d); vec3 l=d*inversesqrt(d2); e+=kwSky*a*max(dot(n,l)*.86+.14,0.)*max(s*inversesqrt(d2),0.)/(3.14159*d2+a);
    float c=dot(kwSun.xyz,-N), f=max(dot(n,kwSun.xyz),0.); if(kwSun.w>0.&&c>.05&&f>0.){ vec3 q=p+kwSun.xyz*(s/c)-kwPaneC[i]; vec2 u=vec2(dot(q,kwPaneU[i])/dot(kwPaneU[i],kwPaneU[i]),dot(q,kwPaneV[i])/dot(kwPaneV[i],kwPaneV[i])); float w=.03+.02*s; vec2 m=smoothstep(vec2(1.),vec2(1.-w*2.),abs(u)); e+=kwSunC*kwSun.w*f*m.x*m.y*smoothstep(.01,.02+w*.5,abs(u.x)); } }
  return e; }
// The sun outside, kept off by whatever stands between: the heights of the place, looked up along the way to it.
vec3 kwOut(vec3 p, vec3 n){ float f=max(dot(n,kwSun.xyz),0.); if(kwSun.w<=0.||f<=0.) return vec3(0.); float lit=1.; vec2 h=kwSun.xz; float up=kwSun.y/max(length(h),.01); h=normalize(h);
  if(kwTopAt.z>0.){ float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))+kwTime*7.); for(int i=0;i<16;i++){ float r=.08+pow((float(i)+j)/16.,1.6)*13.; lit=min(lit,1.-smoothstep(-.05,.18,kwRoof(p.xz+h*r)-(p.y+up*r+.06))); if(lit<.02) break; } }
  return kwSunC*kwSun.w*f*lit; }
vec3 kwBrought(vec3 p, vec3 n){ vec3 e=vec3(0.); for(int i=0;i<KW_EXTRA;i++){ if(i>=kwAdds) break; vec3 d=kwAddP[i].xyz-p; float d2=dot(d,d), r=kwAddP[i].w, w=clamp(1.-d2*d2/(r*r*r*r),0.,1.); e+=kwAddC[i]*w*w*max(dot(n,d)*inversesqrt(d2)*.88+.12,0.)/(d2+.03); } return e; }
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
  Object.assign(sh.uniforms, SHARED, room, dyeOf(mat), { kwGlows: { value: mat.userData.outside ? 0 : 1 }, kwLayer: { value: NAMES.indexOf(of) }, kwSize: { value: size * (mat.userData.scale || 1) }, kwBump: { value: bump * (mat.userData.bump ?? 1) }, kwBaked: { value: mat.userData.baked ? 1 : 0 }, kwLift: { value: mat.userData.lift || 0 } })
  sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vKwUv; varying vec3 vKwW, vKwO;')
    .replace('#include <project_vertex>', `#include <project_vertex>
      vKwUv = uv; vKwO = position; vec4 kwp = vec4(transformed,1.);
      #ifdef USE_INSTANCING
        kwp = instanceMatrix*kwp;
      #endif
      vKwW = (modelMatrix*kwp).xyz;`)
  if (mat.userData.baked) sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_begin>', `vec3 kwLost = vec3(0.);\n${LOST}`)
    .replace('#include <lights_fragment_end>', `irradiance = max(irradiance-kwLost,irradiance*.16);
      // The baked light is the evening's lamps: they can be turned down or another colour, and the day is added on top.
      { vec3 n = (vec4(geometryNormal,0.)*viewMatrix).xyz; float nook = .5+.5*smoothstep(.0,.3,dot(irradiance,vec3(.3,.6,.1))); irradiance = irradiance*kwLamp + kwDay*(.62+.38*n.y) + (kwPanes>0 ? kwIn(vKwW,n)+kwFill*nook : kwFill*nook+kwOut(vKwW,n)) + kwBrought(vKwW,n); radiance *= mix(kwLamp,vec3(1.),.3)*(1.-.9*max(kwSnowed,kwDry*n.y)); }
#include <lights_fragment_end>`)
  else sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_end>', `
      { vec3 n = (vec4(geometryNormal,0.)*viewMatrix).xyz; irradiance += (kwPanes>0 ? kwIn(vKwW,n)*.6 : kwOut(vKwW,n)) + kwBrought(vKwW,n); radiance *= 1.-.9*max(kwSnowed,kwDry*n.y); reflectedLight.directDiffuse *= kwLamp; reflectedLight.directSpecular *= kwLamp; }
#include <lights_fragment_end>`)
  // Wet ground under snow no longer mirrors (world3d/materials.js draws the mirror).
  sh.fragmentShader = sh.fragmentShader.replace('float k = clamp( fr * uWet', 'float k = ( 1.0 - max( kwSnowed, kwDry ) ) * clamp( fr * uWet').replace('* sliver * uGain;', '* sliver * uGain * ( 1.0 - max( kwSnowed, kwDry ) );')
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
    .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = clamp(roughnessFactor+(kwb.z-.5),.04,1.);\n' + `
      // A new colour keeps the light and dark of what it covers.
      if(kwDye.w>0.){ float l = dot(diffuseColor.rgb,vec3(.3,.6,.1))/kwDyeBy; vec3 c = kwDye.rgb;
        if(kwCloth.x>.5){ vec2 q; if(kwCloth.w>.5) q = vKwO.xy*kwCloth.y; else { vec3 a = abs(cross(dFdx(vKwW),dFdy(vKwW))); q = (a.y>a.x&&a.y>a.z?vKwW.xz:a.x>a.z?vKwW.zy:vKwW.xy)*kwCloth.y; }
          float g = dot(c,vec3(.3,.6,.1)); vec3 pale = g>.32 ? c*.22 : mix(c,vec3(.72,.70,.67),.88); vec2 w = max(fwidth(q),vec2(1e-4)), tri = abs(fract(q)-.5)*2., on = smoothstep(.5-w*2.,.5+w*2.,tri);
          float m = kwCloth.x<1.5 ? (kwCloth.w>.5?on.y:on.x) : kwCloth.x<2.5 ? (on.x+on.y)*.5 : smoothstep(.36,.30,length(fract(q+vec2(step(1.,mod(q.y,2.))*.5,0.))-.5)); m = mix(m,.5,smoothstep(.35,.8,max(w.x,w.y))*step(kwCloth.x,2.5)); c = mix(c,kwMark.w>.5?kwMark.rgb:pale,m); }
        diffuseColor.rgb = mix(diffuseColor.rgb,c*clamp(l,.25,2.2),kwDye.w); }
      // Velvet is deep where you look straight at it and bright along its edges.
      if(kwCloth.z>.5){ float e = 1.-abs(dot(normalize(vNormal),normalize(vViewPosition))); diffuseColor.rgb *= .5+2.4*e*e; }`)
    .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      vec2 kwn = (kwb.xy*2.-1.)*kwBump;
      #ifdef KW_WET
        vec3 kwUp = (viewMatrix*vec4(0.,1.,0.,0.)).xyz;
        float kwp = texture(kwA,vec3(vKwW.xz*.055,1.)).r*2.-1.; kwp = smoothstep(-.02,.1,kwp-(kwa.a-.5)*.12);
        float kww = kwWet*(1.-kwDry)*smoothstep(.5,.9,dot(normal,kwUp));
        diffuseColor.rgb *= mix(1.,.5,kww); roughnessFactor = mix(roughnessFactor, mix(.34,.07,kwp), kww); kwn *= 1.-.85*kwp*kww;
        vec2 kwr = vec2(kwRing(vKwW.xz*3.1),kwRing(vKwW.zx*3.7+4.))*kwp*kww*.16*kwDrip;
        normal = normalize(normal+(viewMatrix*vec4(kwr.x,0.,kwr.y,0.)).xyz);
      #endif
      { vec3 p=-vViewPosition, a=dFdx(p), b=dFdy(p), c=cross(b,normal), d=cross(normal,a); vec2 u=dFdx(vKwUv), v=dFdy(vKwUv); vec3 T=c*u.x+d*v.x, B=c*u.y+d*v.y; float m=max(dot(T,T),dot(B,B)); if(m>0.) normal=normalize(normal+(T*kwn.x+B*kwn.y)*inversesqrt(m)*faceDirection); }
      #ifdef KW_MIRROR
        diffuseColor.rgb *= 1.+1.7*kwDry;   // painted wet, and stone dries lighter
      #endif
      if(kwSnow>0.&&kwLift<=0.){ float up = dot(normal,(viewMatrix*vec4(0.,1.,0.,0.)).xyz), open = smoothstep(-.4,-.14,vKwW.y-kwRoof(vKwW.xz)), n = texture(kwA,vec3(vKwW.xz*.21,1.)).r;
        // It lies over the front edges of roof tiles, which are what is seen from the ground.
        if(vKwW.y>2.4&&kwTopAt.z>0.) up = max(up,smoothstep(-.22,-.08,vKwW.y-kwRoof(vKwW.xz))*step(-50.,kwRoof(vKwW.xz))); kwSnowed = smoothstep(.30,.62,smoothstep(.25,.85,up)*open*kwSnow*1.25-(1.-n)*.34*step(kwSnow,.999)-(1.-kwSnow)*.3);
        diffuseColor.rgb = mix(diffuseColor.rgb,vec3(.80,.83,.90)*(.86+.28*n),kwSnowed); roughnessFactor = mix(roughnessFactor,.88,kwSnowed); }`)
    // People get a little light from where you look, so a face with a lamp behind it can still be read.
    .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance *= mix(vec3(1.),kwLamp,kwGlows); totalEmissiveRadiance += diffuseColor.rgb*kwLift*(.3+.7*max(dot(normal,normalize(vViewPosition)),0.));')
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
  const std = mat.isMeshStandardMaterial, fade = fades.get(mat), lit = (mat.isMeshBasicMaterial || mat.isSpriteMaterial) && !mat.userData.outside
  mat.onBeforeCompile = (sh, r) => { own?.call(mat, sh, r); if (std) standard(sh, mat, room); else second(sh)
    // What is painted as glowing or already lit goes with the lamps too.
    if (lit) { sh.uniforms.kwLamp = room.kwLamp; sh.fragmentShader = `uniform vec3 kwLamp;\n${sh.fragmentShader.replace('#include <opaque_fragment>', '#include <opaque_fragment>\n gl_FragColor.rgb *= kwLamp;')}` }
    if (fade) { sh.uniforms.kwFade = fade; sh.uniforms.kwTime = SHARED.kwTime; sh.fragmentShader = `uniform float kwFade;${std ? '' : ' uniform float kwTime;'}\n${sh.fragmentShader.replace(MAIN, '$&\n if(kwFade<.999 && fract(52.9829189*fract(dot(gl_FragCoord.xy+fract(kwTime*3.7)*vec2(47.,17.),vec2(.06711056,.00583715))))>=kwFade) discard;')}` } }
  mat.customProgramCacheKey = () => `kw${std ? 's' : lit ? 'l' : 'o'}${mat.userData.baked ? 'b' : ''}${fade ? 'f' : ''}${key}`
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
