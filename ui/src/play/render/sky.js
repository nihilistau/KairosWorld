import * as THREE from 'three'
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js'
import { FULL_V, NOISE } from './glsl.js'

// The world outside as one wide HDR picture: a rainy sky over a city, out of focus. It lights every
// outdoor place, is what windows look out on, and is what wet ground and glass reflect. It is painted
// again when the world's clock moves on, so there is no image file and dusk is really dusk.

const PAINT = `precision highp float; in vec2 uv0; out vec4 o; uniform float day, gold, clear, snow, fog; uniform vec2 sun; const float TAU=6.28318531;
${NOISE}
vec3 warm(float h){ return h<.62?vec3(1.,.62,.3):h<.8?vec3(1.,.82,.6):h<.9?vec3(.6,.72,1.):vec3(1.,.36,.72); }
void main(){
  float az=uv0.x, el=(uv0.y-.5)*3.14159265, e=el*57.29578; vec2 cp=vec2(az*16.,max(el,0.)*9.);
  float c=fbm(cp+vec2(0.,fbm(cp*1.,vec2(16))*1.4),vec2(16)), c2=fbm(cp*2.+3.,vec2(32));
  float up=clamp(e/70.,0.,1.);
  vec3 night=mix(vec3(.075,.066,.098),vec3(.016,.017,.030),pow(up,.45)); night*=.55+c*1.05; night+=vec3(.05,.03,.055)*exp(-max(e,0.)*.09)*(.6+c2*.8);
  vec3 grey=mix(vec3(.62,.62,.68),vec3(.30,.33,.41),pow(up,.5))*(.62+c*.75);
  vec3 dusk=mix(vec3(.62,.33,.30),vec3(.12,.11,.20),pow(up,.4))*(.5+c*1.);
  vec3 col=mix(mix(night,grey,day),dusk,gold*.75);
  float dark=1.-day*.93;
  // No clouds: stars and a moon, or blue with the sun in it, or a sunset. (sun: how far round, and how high in degrees.)
  if(clear>0.){
    vec3 n=mix(vec3(.040,.046,.092),vec3(.005,.008,.024),pow(up,.5))+vec3(.05,.035,.05)*exp(-max(e,0.)*.13);
    for(int k=0;k<2;k++){ float N=k==0?150.:260.; vec2 g=vec2(az*N*2.,e*N/180.); vec2 id=floor(g), f=fract(g)-.5; float r=h1(id+float(k)*51.); vec2 o=(h2(id+3.)-.5)*.6; float s=step(.955,r)*smoothstep(.2,.02,length((f-o)*vec2(max(cos(el),.12),1.))); n+=mix(vec3(.75,.85,1.),vec3(1.,.86,.7),h1(id+9.))*s*(k==0?1.1:.5)*(.3+.9*h1(id+5.))*smoothstep(3.,16.,e); }
    vec2 m=vec2((abs(fract(az-.68+.5)-.5))*360.*cos(el),e-27.); float md=length(m); n+=vec3(.9,.93,1.)*(smoothstep(1.35,1.2,md)*(1.7-.7*fbm(m*.6+20.,vec2(64)))+exp(-md*.35)*.10);
    float w=smoothstep(.56,.80,c*.7+c2*.3)*smoothstep(2.,20.,e);
    vec2 q=vec2((abs(fract(az-sun.x+.5)-.5))*360.*cos(el),e-sun.y); float sd=length(q);
    vec3 d=mix(vec3(.60,.76,.98),vec3(.10,.25,.66),pow(up,.5)); d=mix(d,vec3(.92,.94,.98)*(.72+.4*c2),w*.85)+vec3(1.,.93,.8)*(smoothstep(1.6,1.1,sd)*14.+exp(-sd*.22)*.9+exp(-sd*.05)*.10);
    vec3 s=mix(vec3(1.25,.50,.20),vec3(.16,.20,.44),pow(up,.36)); s=mix(s,vec3(1.1,.42,.34)*(.4+.9*c2),w*.8)+vec3(1.,.55,.22)*exp(-sd*.07)*.8+vec3(1.,.72,.4)*smoothstep(2.1,1.5,sd)*9.;
    col=mix(col,mix(mix(n,d,day),s,gold*.8),clear); }
  col=mix(col,mix(vec3(.105,.098,.125),vec3(.60,.62,.67),day)*(.8+.4*c),snow*.8);
  // Two rows of buildings, the nearer one darker and taller, with soft edges.
  for(int k=0;k<2;k++){ float n=k==0?90.:46., x=az*n, id=mod(floor(x),n), h=(k==0?2.2:1.2)+pow(h1(vec2(id,float(k)*9.+2.)),2.2)*(k==0?9.:7.5), f=fract(x), side=smoothstep(0.,.06,f)*smoothstep(0.,.06,1.-f);
    float in_=smoothstep(h+.25,h-.25,e)*mix(.86,1.,side); vec3 b=mix(k==0?vec3(.030,.028,.042):vec3(.016,.015,.023),k==0?vec3(.30,.31,.36):vec3(.17,.175,.21),day)*(1.+.3*h1(vec2(id,4.)));
    vec2 w=vec2(f*(k==0?5.:7.),e*(k==0?2.6:1.9)); vec2 wi=floor(w), wf=fract(w); float lit=step(.74,h1(wi+id*3.1+float(k)*17.)); b+=lit*warm(h1(wi*1.7+id)*.85)*smoothstep(.12,.3,wf.x)*smoothstep(.88,.7,wf.x)*smoothstep(.15,.35,wf.y)*smoothstep(.85,.65,wf.y)*step(.2,e)*(k==0?.16:.24)*dark;
    col=mix(col,b,in_); }
  // The ground: a wet street that carries the lights down with it.
  if(e<0.){ vec3 g=mix(vec3(.020,.018,.028),vec3(.17,.17,.19),day)*(1.+.5*fbm(vec2(az*40.,e*1.2),vec2(40,64))); g=mix(g,mix(vec3(.10,.10,.14),vec3(.62,.65,.72),day),snow*.85); col=mix(col,g,smoothstep(0.,-1.2,e));
    // By day the wet lights below are gone, and there are roofs, streets and trees down there.
    if(day>.02){ vec3 low=mix(vec3(.21,.22,.23),vec3(.17,.20,.14),c); for(int j=0;j<5;j++){ float J=float(j), n=84.-J*13., x=az*n+J*3.7, id=floor(x), f=x-id, r=h1(vec2(id,J*5.+41.)), hi=-.6-J*2.7-J*J*.55+(r-.35)*(1.6+J*.5), deep=1.7+J*.8; id=mod(id,n);
        float tree=hi-.5+1.5*fbm(vec2(az*n*5.,J*3.+2.),vec2(n*5.,64.)), roof=smoothstep(hi+.12,hi-.12,e)*smoothstep(0.,.05,f)*smoothstep(0.,.05,1.-f); low=mix(low,mix(vec3(.11,.15,.09),vec3(.20,.24,.14),fbm(vec2(az*n*16.,e*5.),vec2(n*16.,64.))),smoothstep(tree+.25,tree-.15,e));
        vec3 wall=mix(mix(vec3(.40,.38,.36),vec3(.33,.25,.21),step(.55,r)),vec3(.50,.50,.52),step(.82,r)), top=mix(vec3(.30,.31,.34),vec3(.34,.21,.17),step(.5,h1(vec2(id,J+3.)))); vec2 q=fract(vec2(f*(4.+J),(e-hi)*1.5)); float pane=smoothstep(.2,.3,q.x)*smoothstep(.8,.7,q.x)*smoothstep(.25,.35,q.y)*smoothstep(.85,.75,q.y); low=mix(low,mix(mix(wall,vec3(.14,.16,.20),pane*.8),top,smoothstep(hi-deep*.42,hi-deep*.36,e)),roof*step(.28,h1(vec2(id,J+9.)))); }
      low=mix(low,vec3(.52,.54,.58),exp(e*.16)*.55); low=mix(low,vec3(.66,.69,.75),snow*.7); col=mix(col,low*mix(1.,1.35,clear)*mix(vec3(1.),vec3(1.1,.72,.55),gold*.8),smoothstep(0.,-.5,e)*day); } }
  // Lights out of focus: discs, thicker near the horizon, each with a long reflection below it.
  for(int k=0;k<4;k++){ float n=k==0?210.:k==1?130.:k==2?80.:44.; vec2 g=vec2(az*n,e*n/360.+50.); vec2 gi=floor(g), gf=fract(g); for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 q=gi+vec2(x,y), id=vec2(mod(q.x,n),q.y); vec2 r=h2(id+float(k)*31.); float ee=(q.y+r.y-50.)*360./n; if(h1(id*1.3+float(k)*7.)>.34*exp(-abs(ee-1.5)*.34)) continue;
      vec2 d=(vec2(x,y)+r-gf)*360./n; float R=(k==0?.28:k==1?.42:k==2?.62:.95)*(.7+.5*r.x), l=length(d), disc=smoothstep(R,R*.82,l)*(.72+.5*smoothstep(.55*R,R,l)); vec3 t=warm(h1(id*2.1+5.)); col+=t*disc*(k==3?.42:.75)*dark*(ee<0.?.4:1.);
    } }
  { float n=70., x=az*n, id=floor(x); float r=h1(vec2(id,71.)); if(e<.5) col+=warm(h1(vec2(id,17.)))*step(.45,r)*exp(-pow((fract(x)-.5)*5.,2.))*exp(e*.16)*(.35+.65*vn(vec2(az*n,e*2.2),vec2(n,512.)))*.22*dark; }
  // A few signs.
  for(int i=0;i<9;i++){ float r=h1(vec2(float(i),5.)), a=(float(i)+.2+.6*r)/9., w=.42+.5*h1(vec2(float(i),8.)), h=1.6+2.2*h1(vec2(float(i),9.)), y=3.2+3.*h1(vec2(float(i),6.)); vec2 d=vec2((abs(fract(az-a+.5)-.5))*360.,e-y); vec3 t=i%3==2?vec3(.45,.65,1.):vec3(1.,.28,.78); float m=smoothstep(w+.18,w-.1,d.x)*smoothstep(h+.2,h-.1,abs(d.y)); col+=t*(m*(.75+.35*sin(d.y*6.))*1.9+exp(-length(d*vec2(1.,.5))*1.15)*.24)*dark; if(e<0.) col+=t*exp(-pow(d.x/w,2.))*exp(e*.2)*.4*dark; }
  // Fog: thick along the ground, thin overhead; lights only just come through.
  col=mix(col,mix(vec3(.052,.048,.064),mix(vec3(.55,.56,.59),vec3(.52,.40,.36),gold*.6),day)*(.92+.16*c),clamp(fog*(1.02*exp(-abs(e)*.018)),0.,.985));
  o=vec4(max(col,0.),1.); }`

export class Sky {
  constructor(renderer) {
    this.renderer = renderer; this.key = ''
    this.rt = new THREE.WebGLRenderTarget(2048, 1024, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, anisotropy: 4 })
    this.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: FULL_V, fragmentShader: PAINT, uniforms: { day: { value: 0 }, gold: { value: 0 }, clear: { value: 0 }, snow: { value: 0 }, fog: { value: 0 }, sun: { value: new THREE.Vector2() } }, depthTest: false, depthWrite: false })
    this.quad = new FullScreenQuad(this.mat)
  }
  get texture() { return this.rt.texture }
  /** Returns true when it was painted again. */
  set({ day, gold, clear = 0, snow = 0, fog = 0, sun = null }) {
    const at = sun && clear > 0 ? [sun.round / 6.2831853 + 0.5, sun.high * 57.3] : [0, 0]
    const key = [day, gold, clear, snow, fog, at[0]].map((v) => v.toFixed(2)).join() + Math.round(at[1])
    if (key === this.key) return false
    this.key = key
    const U = this.mat.uniforms; U.day.value = day; U.gold.value = gold; U.clear.value = clear; U.snow.value = snow; U.fog.value = fog; U.sun.value.set(...at)
    const was = this.renderer.getRenderTarget()
    this.renderer.setRenderTarget(this.rt); this.quad.render(this.renderer); this.renderer.setRenderTarget(was)
    return true
  }
  dispose() { this.rt.dispose(); this.mat.dispose(); this.quad.dispose() }
}

/** Lightning lights every sky and window at once, and how hard it rains runs down every window. */
export const AIR = { flash: { value: 0 }, rain: { value: 1 } }

export const SKY_AT = 'vec3 skyAt(sampler2D s, vec3 d, float lod){ vec2 u=vec2(atan(d.z,d.x)*.159154943+.5, asin(clamp(d.y,-1.,1.))*.318309886+.5); return textureLod(s,u,lod).rgb; }'

/** The sky all round an outdoor place. */
export function skyDome(sky) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(150, 32, 20), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { sky: { value: sky }, flash: AIR.flash },
    vertexShader: 'varying vec3 d; void main(){ d=(modelMatrix*vec4(position,1.)).xyz-cameraPosition; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `uniform sampler2D sky; uniform float flash; varying vec3 d; ${SKY_AT} void main(){ vec3 v=normalize(d), c=skyAt(sky,v,0.); gl_FragColor=vec4(c+vec3(.75,.8,1.)*flash*(.35+2.*dot(c,vec3(.33)))*smoothstep(-.02,.1,v.y),1.); }` }))
  m.userData.ghost = true; m.frustumCulled = false; m.renderOrder = -1
  return m
}

/** Window glass: the city beyond, rain running down the pane, and a surface for the room to reflect in. */
export function rainGlass(sky, w, h) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.ShaderMaterial({ uniforms: { sky: { value: sky }, t: { value: 0 }, size: { value: new THREE.Vector2(w, h) }, flash: AIR.flash, rain: AIR.rain },
    vertexShader: 'varying vec2 u; varying vec3 W, N, VN; void main(){ u=uv; W=(modelMatrix*vec4(position,1.)).xyz; N=normalize(mat3(modelMatrix)*normal); VN=normalize(normalMatrix*normal); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `layout(location = 1) out highp vec4 kwG; uniform sampler2D sky; uniform float t, flash, rain; uniform vec2 size; varying vec2 u; varying vec3 W, N, VN; ${SKY_AT}
      float h1(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
      vec2 oct(vec3 n){ n/=abs(n.x)+abs(n.y)+abs(n.z); return n.z>=0.?n.xy:(1.-abs(n.yx))*vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.); }
      // Drops that sit, and drops that run: an offset for what is seen through them.
      vec3 drops(vec2 p){ vec2 q=p*34., i=floor(q), f=fract(q)-.5; float r=h1(i); vec2 c=(vec2(h1(i+3.),h1(i+9.))-.5)*.6; float R=.10+.16*r, d=length((f-c)*vec2(1.,.8)); vec3 o=vec3((f-c)/R,1.)*smoothstep(R,R*.6,d)*step(.5,r);
        q=vec2(p.x*13.,p.y*1.6); i=floor(q); f=fract(q); float s=h1(vec2(i.x,1.)), y=fract(q.y*.5+t*(.10+.16*s)+s*9.), x=f.x-.5-.22*sin(p.y*9.+s*20.)-.1*sin(p.y*23.); float run=smoothstep(.09,.03,abs(x))*smoothstep(.0,.05,y)*smoothstep(1.,.2,y)*step(.42,s), head=smoothstep(.13,.05,length(vec2(x,(y-.04)*.9)))*step(.42,s);
        return o+vec3(x*9.,.4,1.)*(run*.4+head); }
      void main(){ vec3 v=normalize(W-cameraPosition), d=drops(u*size)*min(rain*1.4,1.); vec3 T=normalize(cross(vec3(0.,1.,0.),N)); vec3 a=normalize(v-T*d.x*.05*d.z+vec3(0.,-d.y*.06*d.z,0.));
        vec3 c=skyAt(sky,a,.6)*(1.-.18*min(d.z,1.)); c+=skyAt(sky,normalize(v+vec3(0.,.35,0.)),4.)*min(d.z,1.)*.22;
        // Rain falling outside, between here and the lights.
        float az=atan(a.z,a.x)*30.; for(int k=0;k<3;k++){ float s=pow(1.7,float(k)); vec2 q=vec2(az*s*2.2,a.y*3.*s+t*(3.2+float(k)*.5)); vec2 i=floor(q), f=fract(q); float r=h1(i+float(k)*13.); c+=vec3(.42,.42,.55)*smoothstep(.10,.0,abs(f.x-.2-.6*r))*smoothstep(0.,.3,f.y)*smoothstep(.95,.5,f.y)*step(.55,r)*(.05+.35*dot(skyAt(sky,a,3.),vec3(.33)))*min(rain,1.6); }
        c+=vec3(.75,.8,1.)*flash*(.3+2.*dot(c,vec3(.33)));
        float F=.04+.96*pow(1.-abs(dot(v,N)),5.); gl_FragColor=vec4(c*(1.-F),1.); kwG=vec4(oct(normalize(VN+vec3(d.xy*.05*d.z,0.)))*.5+.5,.06,1.); }` }))
  m.userData.ghost = true
  return { mesh: m, tick: (t) => { m.material.uniforms.t.value = t } }
}
