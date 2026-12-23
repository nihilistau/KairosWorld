// Small shader pieces that more than one file here needs.

export const NOISE = `
float h1(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec2 h2(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
float vn(vec2 p, vec2 per){ vec2 i=floor(p), f=p-i; f=f*f*f*(f*(f*6.-15.)+10.); vec2 a=mod(i,per), b=mod(i+1.,per);
  return mix(mix(h1(a),h1(vec2(b.x,a.y)),f.x),mix(h1(vec2(a.x,b.y)),h1(b),f.x),f.y); }
float fbm(vec2 p, vec2 per){ float s=0., a=.5; for(int i=0;i<5;i++){ s+=a*vn(p,per); p=p*2.; per*=2.; a*=.5; } return s/.96875; }
vec3 worley(vec2 p, vec2 per){ vec2 i=floor(p), f=p-i; float a=9., b=9.; float id=0.; for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 g=vec2(x,y), c=mod(i+g,per), o=g+h2(c)-f; float d=dot(o,o); if(d<a){ b=a; a=d; id=h1(c+7.7); } else if(d<b) b=d; } return vec3(sqrt(a),sqrt(b),id); }
`

// Directions on one square, for keeping a normal in two numbers.
export const OCT = `
vec2 octIn(vec3 n){ n/=abs(n.x)+abs(n.y)+abs(n.z); vec2 s=vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.); return n.z>=0.?n.xy:(1.-abs(n.yx))*s; }
vec3 octOut(vec2 e){ vec3 n=vec3(e,1.-abs(e.x)-abs(e.y)); float t=max(-n.z,0.); n.x+=n.x>=0.?-t:t; n.y+=n.y>=0.?-t:t; return normalize(n); }
`
export const FULL_V = 'out vec2 uv0; void main(){ uv0=uv; gl_Position=vec4(position.xy,0.,1.); }'
