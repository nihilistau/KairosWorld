import * as THREE from 'three'
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js'
import { FULL_V, NOISE } from './glsl.js'

// The world outside as one wide HDR picture: a rainy sky over a city, out of focus. It lights every
// outdoor place, is what windows look out on, and is what wet ground and glass reflect. It is painted
// again when the world's clock moves on, so there is no image file and dusk is really dusk.

const PAINT = `precision highp float; in vec2 uv0; out vec4 o; uniform float day, gold; const float TAU=6.28318531;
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
  // Two rows of buildings, the nearer one darker and taller, with soft edges.
  for(int k=0;k<2;k++){ float n=k==0?90.:46., x=az*n, id=mod(floor(x),n), h=(k==0?2.2:1.2)+pow(h1(vec2(id,float(k)*9.+2.)),2.2)*(k==0?9.:7.5), f=fract(x), side=smoothstep(0.,.06,f)*smoothstep(0.,.06,1.-f);
    float in_=smoothstep(h+.25,h-.25,e)*mix(.86,1.,side); vec3 b=mix(k==0?vec3(.030,.028,.042):vec3(.016,.015,.023),k==0?vec3(.30,.31,.36):vec3(.17,.175,.21),day)*(1.+.3*h1(vec2(id,4.)));
    vec2 w=vec2(f*(k==0?5.:7.),e*(k==0?2.6:1.9)); vec2 wi=floor(w), wf=fract(w); float lit=step(.74,h1(wi+id*3.1+float(k)*17.)); b+=lit*warm(h1(wi*1.7+id)*.85)*smoothstep(.12,.3,wf.x)*smoothstep(.88,.7,wf.x)*smoothstep(.15,.35,wf.y)*smoothstep(.85,.65,wf.y)*step(.2,e)*(k==0?.16:.24)*dark;
    col=mix(col,b,in_); }
  // The ground: a wet street that carries the lights down with it.
  if(e<0.){ vec3 g=mix(vec3(.020,.018,.028),vec3(.17,.17,.19),day)*(1.+.5*fbm(vec2(az*40.,e*1.2),vec2(40,64))); col=mix(col,g,smoothstep(0.,-1.2,e)); }
  // Lights out of focus: discs, thicker near the horizon, each with a long reflection below it.
  for(int k=0;k<4;k++){ float n=k==0?210.:k==1?130.:k==2?80.:44.; vec2 g=vec2(az*n,e*n/360.+50.); vec2 gi=floor(g), gf=fract(g); for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 q=gi+vec2(x,y), id=vec2(mod(q.x,n),q.y); vec2 r=h2(id+float(k)*31.); float ee=(q.y+r.y-50.)*360./n; if(h1(id*1.3+float(k)*7.)>.34*exp(-abs(ee-1.5)*.34)) continue;
      vec2 d=(vec2(x,y)+r-gf)*360./n; float R=(k==0?.28:k==1?.42:k==2?.62:.95)*(.7+.5*r.x), l=length(d), disc=smoothstep(R,R*.82,l)*(.72+.5*smoothstep(.55*R,R,l)); vec3 t=warm(h1(id*2.1+5.)); col+=t*disc*(k==3?.42:.75)*dark*(ee<0.?.4:1.);
    } }
  { float n=70., x=az*n, id=floor(x); float r=h1(vec2(id,71.)); if(e<.5) col+=warm(h1(vec2(id,17.)))*step(.45,r)*exp(-pow((fract(x)-.5)*5.,2.))*exp(e*.16)*(.35+.65*vn(vec2(az*n,e*2.2),vec2(n,512.)))*.22*dark; }
  // A few signs.
  for(int i=0;i<9;i++){ float r=h1(vec2(float(i),5.)), a=(float(i)+.2+.6*r)/9., w=.42+.5*h1(vec2(float(i),8.)), h=1.6+2.2*h1(vec2(float(i),9.)), y=3.2+3.*h1(vec2(float(i),6.)); vec2 d=vec2((abs(fract(az-a+.5)-.5))*360.,e-y); vec3 t=i%3==2?vec3(.45,.65,1.):vec3(1.,.28,.78); float m=smoothstep(w+.18,w-.1,d.x)*smoothstep(h+.2,h-.1,abs(d.y)); col+=t*(m*(.75+.35*sin(d.y*6.))*1.9+exp(-length(d*vec2(1.,.5))*1.15)*.24)*dark; if(e<0.) col+=t*exp(-pow(d.x/w,2.))*exp(e*.2)*.4*dark; }
  o=vec4(max(col,0.),1.); }`

export class Sky {
  constructor(renderer) {
    this.renderer = renderer; this.key = ''
    this.rt = new THREE.WebGLRenderTarget(2048, 1024, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, anisotropy: 4 })
    this.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: FULL_V, fragmentShader: PAINT, uniforms: { day: { value: 0 }, gold: { value: 0 } }, depthTest: false, depthWrite: false })
    this.quad = new FullScreenQuad(this.mat)
  }
  get texture() { return this.rt.texture }
  /** Returns true when it was painted again. */
  set({ day, gold }) {
    const key = `${day.toFixed(2)},${gold.toFixed(2)}`
    if (key === this.key) return false
    this.key = key
    this.mat.uniforms.day.value = day; this.mat.uniforms.gold.value = gold
    const was = this.renderer.getRenderTarget()
    this.renderer.setRenderTarget(this.rt); this.quad.render(this.renderer); this.renderer.setRenderTarget(was)
    return true
  }
  dispose() { this.rt.dispose(); this.mat.dispose(); this.quad.dispose() }
}

export const SKY_AT = 'vec3 skyAt(sampler2D s, vec3 d, float lod){ vec2 u=vec2(atan(d.z,d.x)*.159154943+.5, asin(clamp(d.y,-1.,1.))*.318309886+.5); return textureLod(s,u,lod).rgb; }'

/** The sky all round an outdoor place. */
export function skyDome(sky) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(150, 32, 20), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { sky: { value: sky } },
    vertexShader: 'varying vec3 d; void main(){ d=(modelMatrix*vec4(position,1.)).xyz-cameraPosition; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `uniform sampler2D sky; varying vec3 d; ${SKY_AT} void main(){ gl_FragColor=vec4(skyAt(sky,normalize(d),0.),1.); }` }))
  m.userData.ghost = true; m.frustumCulled = false; m.renderOrder = -1
  return m
}

/** Window glass: the city beyond, rain running down the pane, and a surface for the room to reflect in. */
export function rainGlass(sky, w, h) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.ShaderMaterial({ uniforms: { sky: { value: sky }, t: { value: 0 }, size: { value: new THREE.Vector2(w, h) } },
    vertexShader: 'varying vec2 u; varying vec3 W, N, VN; void main(){ u=uv; W=(modelMatrix*vec4(position,1.)).xyz; N=normalize(mat3(modelMatrix)*normal); VN=normalize(normalMatrix*normal); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `layout(location = 1) out highp vec4 kwG; uniform sampler2D sky; uniform float t; uniform vec2 size; varying vec2 u; varying vec3 W, N, VN; ${SKY_AT}
      float h1(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
      vec2 oct(vec3 n){ n/=abs(n.x)+abs(n.y)+abs(n.z); return n.z>=0.?n.xy:(1.-abs(n.yx))*vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.); }
      // Drops that sit, and drops that run: an offset for what is seen through them.
      vec3 drops(vec2 p){ vec2 q=p*34., i=floor(q), f=fract(q)-.5; float r=h1(i); vec2 c=(vec2(h1(i+3.),h1(i+9.))-.5)*.6; float R=.10+.16*r, d=length((f-c)*vec2(1.,.8)); vec3 o=vec3((f-c)/R,1.)*smoothstep(R,R*.6,d)*step(.5,r);
        q=vec2(p.x*13.,p.y*1.6); i=floor(q); f=fract(q); float s=h1(vec2(i.x,1.)), y=fract(q.y*.5+t*(.10+.16*s)+s*9.), x=f.x-.5-.22*sin(p.y*9.+s*20.)-.1*sin(p.y*23.); float run=smoothstep(.09,.03,abs(x))*smoothstep(.0,.05,y)*smoothstep(1.,.2,y)*step(.42,s), head=smoothstep(.13,.05,length(vec2(x,(y-.04)*.9)))*step(.42,s);
        return o+vec3(x*9.,.4,1.)*(run*.4+head); }
      void main(){ vec3 v=normalize(W-cameraPosition), d=drops(u*size); vec3 T=normalize(cross(vec3(0.,1.,0.),N)); vec3 a=normalize(v-T*d.x*.05*d.z+vec3(0.,-d.y*.06*d.z,0.));
        vec3 c=skyAt(sky,a,.6)*(1.-.18*min(d.z,1.)); c+=skyAt(sky,normalize(v+vec3(0.,.35,0.)),4.)*min(d.z,1.)*.22;
        // Rain falling outside, between here and the lights.
        float az=atan(a.z,a.x)*30.; for(int k=0;k<3;k++){ float s=pow(1.7,float(k)); vec2 q=vec2(az*s*2.2,a.y*3.*s+t*(3.2+float(k)*.5)); vec2 i=floor(q), f=fract(q); float r=h1(i+float(k)*13.); c+=vec3(.42,.42,.55)*smoothstep(.10,.0,abs(f.x-.2-.6*r))*smoothstep(0.,.3,f.y)*smoothstep(.95,.5,f.y)*step(.55,r)*(.05+.35*dot(skyAt(sky,a,3.),vec3(.33))); }
        float F=.04+.96*pow(1.-abs(dot(v,N)),5.); gl_FragColor=vec4(c*(1.-F),1.); kwG=vec4(oct(normalize(VN+vec3(d.xy*.05*d.z,0.)))*.5+.5,.06,1.); }` }))
  m.userData.ghost = true
  return { mesh: m, tick: (t) => { m.material.uniforms.t.value = t } }
}
