import { OCT } from './glsl.js'

// The full-screen steps, in the order pipeline.js runs them.

// Read at full size, always: the pictures here have no smaller copies, and Windows' shader compiler
// is slow to accept loops that would otherwise have to work out which copy to use.
const TX = '#define TX(s,u) textureLod(s,u,0.)\n'
const CAM = `${TX}precision highp float; precision highp sampler2D; in vec2 uv0; uniform mat4 proj, inv; uniform vec2 size, jit; uniform float frame; ${OCT}
// A pixel's place in front of the camera. The picture was drawn shifted by jit; undo that here.
vec3 at(vec2 uv, float z){ vec4 p=inv*vec4(uv*2.-1.+vec2(0.),z*2.-1.,1.); return p.xyz/p.w; }
float ign(vec2 p){ p+=5.588238*frame; return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
vec3 toLin(vec3 c){ return c; }
`
export const COPY = 'precision highp float; in vec2 uv0; out vec4 o; uniform sampler2D map; void main(){ o=texture(map,uv0); }'

export const VELOCITY = `${CAM} out vec4 o; uniform sampler2D depth; uniform mat4 now, then;
void main(){ vec2 n=uv0*2.-1.-jit*0.; float z=TX(depth,uv0).r; vec4 w=now*vec4(n,z*2.-1.,1.); vec4 q=then*vec4(w.xyz/w.w,1.); vec2 v=(n-q.xy/q.w)*.5; o=vec4(q.w>0.?v:vec2(0.),0.,1.); }`

export const MOVER_V = `#include <common>
#include <skinning_pars_vertex>
uniform mat4 was, nowVP, thenVP; uniform highp sampler2D wasBones; uniform float boneSize; uniform vec2 jit; out vec4 A, B;
#ifdef USE_SKINNING
mat4 wasBone(float i){ int s=int(boneSize), j=int(i)*4, x=j%s, y=j/s; return mat4(texelFetch(wasBones,ivec2(x,y),0),texelFetch(wasBones,ivec2(x+1,y),0),texelFetch(wasBones,ivec2(x+2,y),0),texelFetch(wasBones,ivec2(x+3,y),0)); }
#endif
void main(){
  #include <skinbase_vertex>
  #include <begin_vertex>
  vec4 old=vec4(transformed,1.);
  #ifdef USE_SKINNING
    vec4 b=bindMatrix*vec4(transformed,1.); old=vec4(0.); for(int i=0;i<4;i++) old+=wasBone(skinIndex[i])*b*skinWeight[i]; old=bindMatrixInverse*old; old.w=1.;
  #endif
  #include <skinning_vertex>
  #include <project_vertex>
  A=nowVP*modelMatrix*vec4(transformed,1.); B=thenVP*was*old; gl_Position.z-=2e-4*gl_Position.w; }`
export const MOVER_F = 'in vec4 A, B; out vec4 o; void main(){ o=vec4((A.xy/A.w-B.xy/B.w)*.5,0.,1.); }'

// Horizon-based shade (after Jimenez et al., "Practical real-time strategies for accurate indirect
// occlusion") and a short walk toward the strongest lamp for the shadow right where things touch.
export const AO = `${CAM} out vec4 o; uniform sampler2D depth, g; uniform int nLights; uniform vec4 L[8]; uniform vec3 C[8]; uniform vec4 sun;
vec3 P(vec2 uv){ return at(uv,TX(depth,uv).r); }
void main(){ vec2 px=1./size; vec2 uv=(floor(uv0*size)+.5)*px; float z=TX(depth,uv).r; if(z>=1.){ o=vec4(1.,1.,1e4,1.); return; }
  vec3 p=at(uv,z), n; vec4 G=TX(g,uv);
  if(G.w>0.) n=octOut(G.xy*2.-1.); else { vec3 r=P(uv+vec2(px.x,0.))-p, l=p-P(uv-vec2(px.x,0.)), u=P(uv+vec2(0.,px.y))-p, d=p-P(uv-vec2(0.,px.y)); n=normalize(cross(abs(l.z)<abs(r.z)?l:r,abs(d.z)<abs(u.z)?d:u)); }
  p+=n*.004*max(1.,-p.z*.4);
  vec3 v=normalize(-p); float R=.75, rad=clamp(R*proj[1][1]*.5/-p.z,4.*px.y,.22), nz=ign(gl_FragCoord.xy), nz2=fract(nz*7.13+.37), vis=0.;
  for(int s=0;s<SLICES;s++){ float phi=(float(s)+nz)*3.14159265/float(SLICES); vec2 om=vec2(cos(phi),sin(phi)); vec3 D=vec3(om,0.), od=D-dot(D,v)*v, ax=cross(D,v), pn=n-ax*dot(n,ax); float len=length(pn), sg=sign(dot(od,pn)), cn=clamp(dot(pn,v)/max(len,1e-4),-1.,1.), nn=sg*acos(cn);
    for(int side=0;side<2;side++){ float c=-1.; for(int i=0;i<5;i++){ float t=(float(i)+nz2)/5.; t=t*t+.012; vec2 q=uv+(side==0?-1.:1.)*om*vec2(size.y/size.x,1.)*t*rad; if(q.x<0.||q.y<0.||q.x>1.||q.y>1.) break; vec3 w=P(q)-p; float d2=dot(w,w), d=sqrt(d2); c=mix(c,max(c,dot(w/d,v)),clamp(1.4-d2/(R*R)*1.4,0.,1.)); }
      float h=nn+clamp((side==0?-1.:1.)*acos(clamp(c,-1.,1.))-nn,-1.5707963,1.5707963); vis+=len*(cn+2.*h*sin(nn)-cos(2.*h-nn))*.25; } }
  vis=clamp(vis/float(SLICES),0.,1.);
  float con=1.;
  #if CONTACT > 0
  { float best=0., all=1e-4; vec3 to=vec3(0.); float reach=.32; if(sun.w>0.){ float e=max(dot(n,sun.xyz),0.)*sun.w; all+=e; best=e; to=sun.xyz; }
    for(int i=0;i<nLights;i++){ vec3 l=L[i].xyz-p; float d2=dot(l,l), d=sqrt(d2), e=C[i].x*max(dot(n,l/d),0.)/max(d2,.02); all+=e; if(e>best){ best=e; to=l/d; reach=min(.32,d*.8); } }
    if(best>0.){ float hit=0.; for(int i=0;i<CONTACT;i++){ float t=(float(i)+nz)/float(CONTACT); vec3 q=p+to*(t*t*reach+.006); vec4 c=proj*vec4(q,1.); vec2 s=c.xy/c.w*.5+.5; if(s.x<0.||s.y<0.||s.x>1.||s.y>1.) break; float dz=P(s).z-q.z; if(dz>.006+.004*-p.z&&dz<.14){ hit=1.-t*.75; break; } } con=1.-hit*best/all*.85; } }
  #endif
  o=vec4(vis,con,-p.z,1.); }`
export const AO_BLUR = `${CAM} out vec4 o; uniform sampler2D map; uniform vec2 dir;
void main(){ vec4 c=TX(map,uv0); vec3 s=vec3(c.xy,1.); for(int i=-3;i<=3;i++){ if(i==0) continue; vec4 q=TX(map,uv0+dir*float(i)); float w=exp(-float(i*i)*.16)*max(0.,1.-abs(q.z-c.z)/(.03*c.z+.01)); s+=vec3(q.xy,1.)*w; } o=vec4(s.xy/s.z,c.z,1.); }`

// Reflections: one ray for each pixel, spread by roughness, walked across the depth picture.
export const SSR = `${CAM} out vec4 o; uniform sampler2D depth, g, color;
void main(){ vec2 px=1./size, uv=(floor(uv0*size)+.5)*px; float z=TX(depth,uv).r; vec4 G=TX(g,uv); if(z>=1.||G.w<.5||G.z>.46){ o=vec4(0.); return; }
  vec3 p=at(uv,z), n=octOut(G.xy*2.-1.), v=normalize(p); float a=G.z*G.z, r1=ign(gl_FragCoord.xy), r2=fract(r1*17.31+.618*frame);
  // A direction from the bumps too small to see (GGX), kept a little tighter than life for a calm picture.
  float ct=sqrt((1.-r1*.8)/(1.+(a*a-1.)*r1*.8)), st=sqrt(max(0.,1.-ct*ct)), ph=6.2831853*r2; vec3 t=normalize(abs(n.y)<.99?cross(n,vec3(0.,1.,0.)):vec3(1.,0.,0.)), b=cross(n,t), h=normalize(t*cos(ph)*st+b*sin(ph)*st+n*ct), d=reflect(v,h);
  if(dot(d,n)<=0.) d=reflect(v,n);
  float len=min(9.,d.z>0.?(-p.z-.05)/d.z:9.); p+=n*.008; vec4 A=proj*vec4(p,1.), B=proj*vec4(p+d*len,1.); vec3 a0=A.xyz/A.w, b0=B.xyz/B.w; float ka=1./A.w, kb=1./B.w; vec2 s0=a0.xy*.5+.5, s1=b0.xy*.5+.5;
  // Stop the walk at the edge of the picture.
  vec2 e=s1-s0; float m=1.; if(s1.x>1.) m=min(m,(1.-s0.x)/e.x); if(s1.x<0.) m=min(m,-s0.x/e.x); if(s1.y>1.) m=min(m,(1.-s0.y)/e.y); if(s1.y<0.) m=min(m,-s0.y/e.y);
  float jitter=ign(gl_FragCoord.yx+31.), last=0., f=-1.; for(int i=0;i<STEPS;i++){ float q=(float(i)+jitter)/float(STEPS); q*=q*.5+.5; q*=m; vec2 s=mix(s0,s1,q); float zz=1./mix(ka,kb,q), sz=-at(s,TX(depth,s).r).z; float thick=.12+zz*.05+(q-last)*len*.6; if(zz>sz+.01&&zz-sz<thick){ f=q; break; } last=q; }
  if(f<0.){ o=vec4(0.); return; }
  float lo=last, hi=f; for(int i=0;i<5;i++){ float q=(lo+hi)*.5; vec2 s=mix(s0,s1,q); if(1./mix(ka,kb,q)>-at(s,TX(depth,s).r).z) hi=q; else lo=q; }
  vec2 s=mix(s0,s1,hi); vec2 ed=smoothstep(vec2(0.),vec2(.09),s)*smoothstep(vec2(0.),vec2(.09),1.-s); float fade=ed.x*ed.y*smoothstep(.46,.28,G.z)*(1.-smoothstep(.6,1.,hi));
  vec3 c=min(TX(color,s).rgb,vec3(24.)); c/=1.+max(c.r,max(c.g,c.b))*.12; o=vec4(c*fade,fade); }`

// The rays are few and scattered, so each pixel also asks the ones round it on the same surface.
export const SSR_BLUR = `${CAM} out vec4 o; uniform sampler2D map, depth, g;
void main(){ vec4 c=TX(map,uv0), G=TX(g,uv0); float z=TX(depth,uv0).r; if(z>=1.||G.w<.5||G.z>.46){ o=vec4(0.); return; }
  float zz=-at(uv0,z).z, R=1.5+G.z*26., a0=ign(gl_FragCoord.xy)*6.2832, w=1.; vec3 n=octOut(G.xy*2.-1.); vec2 px=2./size;
  for(int i=0;i<14;i++){ float f=(float(i)+.5)/14., a=a0+float(i)*2.39996; vec2 s=uv0+vec2(cos(a),sin(a))*sqrt(f)*R*px; float sz=-at(s,TX(depth,s).r).z; vec4 H=TX(g,s); float k=max(0.,1.-abs(sz-zz)/(.06*zz+.02))*pow(max(dot(n,octOut(H.xy*2.-1.)),0.),16.)*step(.5,H.w)*exp(-f*1.5); c+=TX(map,s)*k; w+=k; } o=c/w; }`

export const COMBINE = `${CAM} out vec4 o; uniform sampler2D color, depth, g, ao, ssr; uniform vec2 half_; uniform vec3 eye, far; uniform mat4 world; uniform int nLights; uniform vec4 L[8]; uniform vec3 C[8]; uniform vec4 haze; uniform float rain, t, show;
void main(){ vec4 c=TX(color,uv0); float z=TX(depth,uv0).r; vec3 p=at(uv0,z); vec4 G=TX(g,uv0); vec3 v=normalize(p); bool sky=z>=1.;
  // Half-size pictures, read from whichever neighbours lie at the same depth.
  vec2 q=uv0*half_-.5, f=fract(q); vec2 b=(floor(q)+.5)/half_, e=1./half_; vec2 a=vec2(0.); vec4 r=vec4(0.); float w=1e-5; for(int y=0;y<2;y++) for(int x=0;x<2;x++){ vec2 s=b+vec2(x,y)*e; vec4 k=TX(ao,s); float bw=(x==0?1.-f.x:f.x)*(y==0?1.-f.y:f.y)*(.02+max(0.,1.-abs(k.z+p.z)/(.04*-p.z+.02))); a+=k.xy*bw;
    #if SSR
      r+=TX(ssr,s)*bw;
    #endif
    w+=bw; } a/=w; r/=w; if(sky) a=vec2(1.);
  float l=dot(c.rgb,vec3(.3,.6,.1)); vec3 alb=clamp(c.rgb/max(l,.02)*.5,0.,.9);
  // Light bounces in corners, so shade in a pale or warm corner stays pale or warm.
  vec3 A=max(vec3(a.x),((a.x*(2.0404*alb-.3324)-4.7951*alb+.6417)*a.x+2.7552*alb+.6903)*a.x); c.rgb*=mix(A*mix(1.,a.x,.45),vec3(1.),smoothstep(1.5,6.,l))*a.y;
  #if SSR
  if(G.w>.5){ vec3 n=octOut(G.xy*2.-1.); float nv=max(dot(n,-v),0.), F0=mix(.04,.7,G.w-1.); vec4 k=G.z*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04); float a4=min(k.x*k.x,exp2(-9.28*nv))*k.x+k.y; vec2 ab=vec2(-1.04,1.04)*a4+k.zw; float F=clamp(F0*ab.x+ab.y,0.,1.); vec3 tint=mix(vec3(1.),clamp(c.rgb/max(l,.01),.4,1.6),G.w-1.); c.rgb=c.rgb*(1.-F*r.a)+r.rgb*F*tint; }
  #endif
  // Air: distance fades into the colour of the sky, low down more than high up; lamps glow in it.
  float d=sky?60.:length(p); vec3 dir=normalize((world*vec4(v,0.)).xyz);
  if(haze.y>0.&&!sky){ float y=dir.y*haze.z, od=haze.y*exp(-eye.y*haze.z)*(abs(y)>1e-4?(1.-exp(-max(d-haze.w,0.)*y))/y:max(d-haze.w,0.)); c.rgb=mix(c.rgb,far,1.-exp(-od)); }
  if(haze.x>0.) for(int i=0;i<nLights;i++){ vec3 k=eye-L[i].xyz; float bb=dot(dir,k), cc=dot(k,k), s=inversesqrt(max(cc-bb*bb,.0025)); c.rgb+=C[i]*haze.x*s*(atan((min(d,40.)+bb)*s)-atan(bb*s))*.0796; }
  if(show>.5) c.rgb=show<1.5?vec3(a.x):show<2.5?vec3(a.y):show<3.5?r.rgb:show<4.5?octOut(G.xy*2.-1.)*.5+.5:vec3(G.z);
  o=vec4(min(max(c.rgb,0.),vec3(200.)),1.); if(any(isnan(o))) o=vec4(0.,0.,0.,1.); }`

// Many slightly shifted small pictures into one steady large one.
export const TAA = `${CAM} out vec4 o; uniform sampler2D color, depth, vel, hist; uniform vec2 out_; uniform float fresh;
vec3 Y(vec3 c){ c/=1.+max(c.r,max(c.g,c.b)); return vec3(dot(c,vec3(.25,.5,.25)),dot(c,vec3(.5,0.,-.5)),dot(c,vec3(-.25,.5,-.25))); }
vec3 iY(vec3 c){ float t=c.x-c.z; vec3 r=max(vec3(t+c.y,c.x+c.z,t-c.y),0.); return r/max(1.-max(r.r,max(r.g,r.b)),1e-3); }
vec3 cat(vec2 uv){ vec2 s=uv*out_, c=floor(s-.5)+.5, f=s-c, w0=f*(-.5+f*(1.-.5*f)), w1=1.+f*f*(-2.5+1.5*f), w2=f*(.5+f*(2.-1.5*f)), w3=f*f*(-.5+.5*f), w12=w1+w2, a=(c-1.)/out_, b=(c+w2/w12)/out_, d=(c+2.)/out_;
  vec3 r=TX(hist,b).rgb*w12.x*w12.y+TX(hist,vec2(b.x,a.y)).rgb*w12.x*w0.y+TX(hist,vec2(a.x,b.y)).rgb*w0.x*w12.y+TX(hist,vec2(d.x,b.y)).rgb*w3.x*w12.y+TX(hist,vec2(b.x,d.y)).rgb*w12.x*w3.y; float k=w12.x*w12.y+w12.x*w0.y+w0.x*w12.y+w3.x*w12.y+w12.x*w3.y; return max(r/k,0.); }
void main(){ vec2 px=1./size, s=uv0*size, c=floor(s)+.5; float z=2.; vec2 near=c; vec3 m=vec3(0.), m2=vec3(0.), sum=vec3(0.); float w=0., best=0.;
  // Where this frame's samples really lie: pushed by the shift the picture was drawn with.
  vec2 off=jit*.5*size;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 q=c+vec2(x,y), uv=q*px; float d=TX(depth,uv).r; if(d<z){ z=d; near=q; } vec3 k=Y(TX(color,uv).rgb); m+=k; m2+=k*k; vec2 e=q-off-s; float g=exp(-2.3*dot(e,e)); sum+=k*g; w+=g; best=max(best,g); }
  m/=9.; vec3 sd=sqrt(max(m2/9.-m*m,0.)); vec3 now=sum/max(w,1e-4); vec2 v=TX(vel,near*px).xy, h=uv0-v;
  if(fresh>.5||h.x<0.||h.y<0.||h.x>1.||h.y>1.){ o=vec4(iY(now),1.); return; }
  vec3 old=Y(cat(h)); float mv=length(v*out_); vec3 r=sd*mix(1.5,1.,min(mv*.1,1.))+.002, e=old-m, k=abs(e)/r; float u=max(k.x,max(k.y,k.z)); if(u>1.) old=m+e/u;
  float a=mix(.05,.13,min(mv*.06,1.))*clamp(best*1.3,.35,1.3); a=max(a,.03); o=vec4(iY(mix(old,now,a)),1.); if(any(isnan(o))) o=vec4(iY(now),1.); }`

// A lens that is sharp up to some distance and softer behind it. What is sharp never smears into what is not.
export const FAR = `${CAM} out vec4 o; uniform sampler2D color, depth, keep; uniform vec2 out_; uniform vec3 blur;
float soft(vec2 uv){ float z=TX(depth,uv).r; return z>=1.?blur.z:smoothstep(blur.x,blur.y,-at(uv,z).z)*blur.z; }
void main(){ vec2 e=.5/size; float R=(soft(uv0+e)+soft(uv0-e)+soft(uv0+vec2(e.x,-e.y))+soft(uv0+vec2(-e.x,e.y)))*.25; vec3 c=TX(color,uv0).rgb; vec2 d=vec2(2.*e.x,0.), u=vec2(0.,2.*e.y);
  R*=1.-max(TX(keep,uv0).r,max(max(TX(keep,uv0+d).r,TX(keep,uv0-d).r),max(TX(keep,uv0+u).r,TX(keep,uv0-u).r))); if(R<.4){ o=vec4(c,1.); return; }
  float w=1.; for(int i=0;i<TAPS;i++){ float r=sqrt((float(i)+.5)/float(TAPS))*R, a=float(i)*2.39996; vec2 q=uv0+vec2(cos(a),sin(a))*r/out_; float k=clamp(soft(q)-r+1.,0.,1.)*(1.-TX(keep,q).r); c+=TX(color,q).rgb*k; w+=k; } o=vec4(c/w,1.); }`

// What stays sharp in front of the soft distance: drops on a window, which leave no depth of their own.
export const KEEP_V = `uniform mat3 at; out vec2 v;
void main(){ v=(at*vec3(uv,1.)).xy; vec3 transformed=position;
  #include <project_vertex>
}`
export const KEEP_F = 'precision highp float; in vec2 v; out vec4 o; uniform sampler2D map; uniform float some; void main(){ o=vec4(smoothstep(.06,.3,texture(map,v).a*some)); }'

export const TILES = `${TX}precision highp float; in vec2 uv0; out vec4 o; uniform sampler2D vel; uniform vec2 size;
void main(){ vec2 b=vec2(0.); float m=0.; for(int y=0;y<4;y++) for(int x=0;x<4;x++){ vec2 v=TX(vel,uv0+(vec2(x,y)-1.5)*4./size).xy; float l=dot(v,v); if(l>m){ m=l; b=v; } } o=vec4(b,0.,1.); }`
export const MOTION = `${TX}precision highp float; in vec2 uv0; out vec4 o; uniform sampler2D color, vel, tiles; uniform float amount, frame; uniform vec2 out_;
void main(){ vec2 t=1./vec2(textureSize(tiles,0)), b=vec2(0.); float m=0.; for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 v=TX(tiles,uv0+vec2(x,y)*t).xy; float l=dot(v,v); if(l>m){ m=l; b=v; } }
  vec3 c=TX(color,uv0).rgb; b*=amount; float len=length(b*out_); if(len<1.){ o=vec4(c,1.); return; } b*=min(1.,out_.y*.035/len); vec2 own=TX(vel,uv0).xy*amount; float j=fract(52.9829189*fract(dot(gl_FragCoord.xy+5.588238*frame,vec2(.06711056,.00583715)))); vec3 s=c; float w=1.;
  for(int i=0;i<TAPS;i++){ float k=(float(i)+j)/float(TAPS)-.5; vec2 q=uv0+b*k; vec2 vq=TX(vel,q).xy*amount; float ww=clamp(max(length(vq),length(own))/max(length(b),1e-6),0.,1.); s+=TX(color,q).rgb*ww; w+=ww; } o=vec4(s/w,1.); }`

export const DOWN = `${TX}precision highp float; in vec2 uv0; out vec4 o; uniform sampler2D map; uniform vec2 px; uniform float first;
vec3 T(float x,float y){ return min(TX(map,uv0+vec2(x,y)*px).rgb,vec3(60.)); } vec3 K(vec3 c){ return first>.5?c/(1.+max(c.r,max(c.g,c.b))*.25):c; }
void main(){ vec3 a=T(-2.,2.),b=T(0.,2.),c=T(2.,2.),d=T(-2.,0.),e=T(0.,0.),f=T(2.,0.),g=T(-2.,-2.),h=T(0.,-2.),i=T(2.,-2.),j=T(-1.,1.),k=T(1.,1.),l=T(-1.,-1.),m=T(1.,-1.); o=vec4(K(j+k+l+m)*.125*1.+K(a+b+d+e)*.03125+K(b+c+e+f)*.03125+K(d+e+g+h)*.03125+K(e+f+h+i)*.03125,1.); }`
export const UP = `${TX}precision highp float; in vec2 uv0; out vec4 o; uniform sampler2D map; uniform vec2 px;
void main(){ vec3 s=TX(map,uv0).rgb*4.; for(int i=0;i<4;i++){ vec2 d=vec2(i<2?-1.:1.,(i&1)==0?-1.:1.)*px; s+=TX(map,uv0+d).rgb; s+=2.*TX(map,uv0+(i<2?vec2(d.x*(i==0?1.:-1.),0.):vec2(0.,d.y))).rgb; } o=vec4(s/16.*.85,1.); }`
export const EYE = `${TX}precision highp float; in vec2 uv0; out vec4 o; uniform sampler2D map, was; uniform float rate;
void main(){ float s=0., w=0.; for(int y=0;y<6;y++) for(int x=0;x<8;x++){ vec2 u=(vec2(x,y)+.5)/vec2(8.,6.); float k=exp(-dot(u-.5,u-.5)*3.); s+=log(max(dot(TX(map,u).rgb,vec3(.3,.6,.1)),1e-4))*k; w+=k; } o=vec4(mix(TX(was,vec2(.5)).r,exp(s/w),rate),0.,0.,1.); }`

// Film: glow, exposure, a soft shoulder and toe (AgX, after Troy Sobotka), a cool lift in the shadows,
// warmth in the lights, slightly dark corners and fine grain. Rain falls here, over the steady picture.
export const FILM = `${TX}precision highp float; in vec2 uv0; out vec4 o; uniform sampler2D color, bloom, eye, depth; uniform float exposure, t, sharp, rain, snow; uniform vec4 topAt; uniform sampler2D top; uniform vec3 inMin, inMax; uniform vec2 px; uniform vec3 tint, eyeAt; uniform mat4 world, inv;
float h1(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
// Is this point under open sky? Not inside the room you are in, and not under a roof where the place knows its roofs.
float open_(vec3 p){ if(all(greaterThan(p,inMin))&&all(lessThan(p,inMax))) return 0.; vec2 s=(p.xz-topAt.xy)*topAt.zw; if(topAt.z>0.&&s.x>0.&&s.y>0.&&s.x<1.&&s.y<1.) return step(TX(top,s).r-.1,p.y); return 1.; }
vec3 curve(vec3 x){ vec3 a=x*x, b=a*a; return 15.5*b*a-40.14*b*x+31.96*b-6.868*a*x+.4298*a+.1191*x-.00232; }
vec3 agx(vec3 c){ const mat3 I=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104), O=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);
  c=I*max(c,1e-10); c=clamp((log2(c)+12.47393)/16.5,0.,1.); c=curve(c); float l=dot(c,vec3(.2126,.7152,.0722)); c=pow(max(c,0.),vec3(1.34)); l=pow(l,1.34); c=l+(c-l)*.9; return pow(max(O*c,0.),vec3(2.2)); }
void main(){ vec3 c=TX(color,uv0).rgb; vec3 n=TX(color,uv0+vec2(px.x,0.)).rgb+TX(color,uv0-vec2(px.x,0.)).rgb+TX(color,uv0+vec2(0.,px.y)).rgb+TX(color,uv0-vec2(0.,px.y)).rgb; vec3 s=c+(c-n*.25)*sharp; c=clamp(s,c*.6,c*1.5);
  vec3 b=TX(bloom,uv0).rgb;
  // Rain: four rings of thin streaks around the eye, each hidden by what stands nearer. They are about a pixel wide at any size.
  if(rain>0.){ float z=TX(depth,uv0).r; vec4 q=inv*vec4(uv0*2.-1.,z*2.-1.,1.); vec3 v=q.xyz/q.w; float d=z>=1.?1e4:length(v); vec3 w=normalize((world*vec4(normalize(v),0.)).xyz); float az=atan(w.z,w.x), ty=w.y/max(length(w.xz),.15), one=min(fwidth(az),px.x*6.); for(int i=0;i<4;i++){ float n0=float(i), R=2.+n0*(2.+n0*.6); if(d<R) break; if(topAt.z>0.&&open_(eyeAt+vec3(w.x/max(length(w.xz),.15),ty,w.z/max(length(w.xz),.15))*R)<.5) continue; float k=70.+n0*55.; vec2 p=vec2((az-ty*.13)*k,eyeAt.y+ty*R+t*8.5+n0*3.); float id=floor(p.x), r=h1(vec2(id,n0)); p.y+=r*9.; float y=fract(p.y), row=floor(p.y)+n0*7., on=step(.55,h1(vec2(id,row))), at=.2+.6*h1(vec2(row,id+.5)), wide=max(one*k*(1.3-.15*n0),.012), len=.16+.2*h1(vec2(id+.7,row)); c+=(b*.32+vec3(.02,.02,.028))*rain*on*(.35+.65*h1(vec2(id+.3,row)))*smoothstep(wide,0.,abs(fract(p.x)-at))*smoothstep(0.,len*.6,y)*smoothstep(len,len*.7,y); } }
  // Snow: the same rings, with flakes that drift.
  if(snow>0.){ float z=TX(depth,uv0).r; vec4 q=inv*vec4(uv0*2.-1.,z*2.-1.,1.); vec3 v=q.xyz/q.w; float d=z>=1.?1e4:length(v); vec3 w=normalize((world*vec4(normalize(v),0.)).xyz); float az=atan(w.z,w.x), lw=max(length(w.xz),.15), ty=w.y/lw, one=min(fwidth(az),px.x*6.);
    for(int i=0;i<6;i++){ float n0=float(i), R=1.1*pow(1.62,n0); if(d<R*sqrt(1.+ty*ty)) break; if(open_(eyeAt+vec3(w.x/lw,ty,w.z/lw)*R)<.5) continue;
      float k=.30+.05*n0; vec2 p=vec2(az*R,eyeAt.y+ty*R+t*(.75+.12*n0))/k; p.x+=sin(p.y*.7+n0*2.+t*.3)*.5+t*.15; for(int j=0;j<2;j++){ vec2 g=p*(1.+.6*float(j))+float(j)*17.3+n0*7.1, id=floor(g), r=vec2(h1(id),h1(id+31.7)); vec2 f=fract(g)-.5-(r-.5)*.62-.1*vec2(sin(t*1.7+r.x*40.),cos(t*1.3+r.y*40.)); float rad=max((.006+.010*r.x*r.x)/k,one*R/k*.75), m=smoothstep(rad,rad*.25,length(f))*step(.42,h1(id+7.7)); vec3 lit=b*.55+c*.25+vec3(.055,.057,.066); c=mix(c,max(lit*1.5,c),m*snow*.9*min(1.,.016/(k*rad)+.25)); } } }
  c=mix(c,b,.055)+b*.03;
  float av=TX(eye,vec2(.5)).r; c*=exposure*clamp(pow(.12/max(av,.002),.42),.5,1.9);
  vec2 q=uv0-.5; c*=mix(1.,.62,smoothstep(.25,.95,length(q*vec2(1.05,1.15))));
  c=agx(c*tint); float l=dot(c,vec3(.2126,.7152,.0722)); c=mix(c,c*vec3(1.03,.998,.955),smoothstep(.12,.7,l)); c+=vec3(.0042,.0034,.0066)*(1.-smoothstep(0.,.22,l));
  c=mix(12.92*c,1.055*pow(max(c,0.),vec3(1./2.4))-.055,step(.0031308,c)); float g=h1(gl_FragCoord.xy+fract(t)*vec2(311.7,173.3)); c+=(g-.5)*(.012*(1.-l)+.004); o=vec4(c,1.); }`
