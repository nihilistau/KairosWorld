import * as THREE from 'three'
import { NOISE } from './materials.js'

// The moving parts a baked model can't carry: rain on glass and in the air, water, flames, steam.
// A material or object names its effect in `fx` (set in tools/world3d).

// glTF counts v from the top; the effects want it from the bottom, as it was modelled.
const common = 'varying vec2 vUv; varying vec3 vW; void main() { vUv = vec2( uv.x, 1.0 - uv.y ); vec4 w = modelMatrix * vec4( position, 1.0 ); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }'

function rainGlass(shared, src) {
  return new THREE.ShaderMaterial({
    uniforms: { ...shared, uAmount: { value: src?.userData.amount ?? 1 }, uStrings: { value: src?.userData.strings ?? 0 } }, vertexShader: common, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    fragmentShader: `
      varying vec2 vUv; varying vec3 vW; uniform float uTime, uGain, uAmount, uStrings; ${NOISE}
      // uStrings 0..1: beads strung down thin wandering trails instead of straight threads and an even scatter.
      float strung( vec2 p, float s, float k ) {
        float col = floor( p.x * s ), h = kwHash( vec2( col, 11.0 + k ) );
        float path = 0.5 + 0.70 * ( kwNoise( vec2( col * 3.1 + k, p.y * 3.4 ) ) - 0.5 ) + 0.20 * ( kwNoise( vec2( col * 9.7, p.y * 17.0 ) ) - 0.5 );
        float x = ( fract( p.x * s ) - path ) / s, n = 48.0 + 34.0 * h, q = p.y * n, cell = floor( q );
        vec2 b = kwHash2( vec2( col + 5.0 * k, cell ) );
        float here = smoothstep( 0.30, 0.55, kwNoise( vec2( col * 7.7 + k, p.y * 1.9 + h * 9.0 ) ) );
        float r = mix( 0.0013, 0.0038, b.x * b.x ), y = ( fract( q ) - 0.5 ) / n;
        return here * ( step( 0.34, b.y ) * smoothstep( r, r * 0.3, length( vec2( x, y * 0.6 ) ) ) * ( 0.35 + 0.65 * b.x ) + 0.10 * smoothstep( 0.0016, 0.0, abs( x ) ) );
      }
      // vUv is in metres. Beads that sit still, threads where drops have run, a few still running.
      float beads( vec2 p, float s, float keep ) {
        vec2 g = p * s, i = floor( g ), h = kwHash2( i );
        vec2 c = 0.25 + 0.5 * h; float r = 0.10 + 0.22 * fract( h.x * 7.3 );
        vec2 d = ( fract( g ) - c ) * vec2( 1.0, 0.8 );
        return step( keep, fract( h.y * 13.7 ) ) * smoothstep( r, r * 0.35, length( d ) ) * ( 0.35 + 0.65 * fract( h.y * 5.1 ) );
      }
      void main() {
        vec2 p = vUv; float a = 0.0;
        a += ( beads( p, 74.0, 0.86 ) * 0.62 + beads( p + 3.7, 118.0, 0.74 ) * 0.52 + beads( p + 9.1, 175.0, 0.7 ) * 0.36 ) * ( 1.0 - 0.55 * uStrings );
        if ( uStrings > 0.0 ) a += ( strung( p, 8.0, 0.0 ) + 0.85 * strung( p + 1.3, 13.0, 1.0 ) + 0.6 * strung( p + 4.9, 19.0, 2.0 ) ) * uStrings;
        for ( int k = 0; k < 2; k ++ ) {
          float s = k == 0 ? 26.0 : 47.0, col = floor( p.x * s ), h = kwHash( vec2( col, 3.0 + float( k ) ) );
          float wob = ( kwNoise( vec2( col * 3.1, p.y * 2.2 ) ) - 0.5 ) * 0.55;
          float x = abs( fract( p.x * s ) - 0.5 - wob * 0.6 );
          float seg = smoothstep( 0.48, 0.72, kwNoise( vec2( col * 7.7, p.y * 4.2 + h * 9.0 ) ) );
          a += ( 1.0 - uStrings ) * step( 0.35, h ) * seg * smoothstep( 0.10, 0.0, x ) * ( k == 0 ? 0.46 : 0.32 ) * ( 0.06 + 1.0 * smoothstep( 0.45, 0.75, kwNoise( vec2( col * 5.3, p.y * 90.0 ) ) ) );
          float run = fract( - uTime * ( 0.05 + 0.10 * h ) + h * 5.0 ), y = fract( p.y * 0.42 + h * 3.0 ) - run;
          a += step( 0.72, h ) * smoothstep( 0.11, 0.0, x ) * smoothstep( 0.05, 0.0, abs( y ) ) * 0.55 * ( 1.0 - 0.85 * uStrings );
        }
        vec3 c = mix( vec3( 0.50, 0.50, 0.60 ), vec3( 0.86, 0.86, 0.95 ), clamp( a, 0.0, 1.0 ) );
        float haze = 0.012 + 0.02 * smoothstep( 0.9, 0.0, vUv.y );
        gl_FragColor = vec4( c * uGain, clamp( a * 0.62 + haze, 0.0, 0.8 ) * uAmount );
      }`,
  })
}

function water(shared, src) {
  const u = src.userData
  if (u.calm) return calmWater(shared, u)
  const deep = new THREE.Color(u.deep || '#0d3f52'), pale = new THREE.Color(u.pale || '#4fb0b8')
  return new THREE.ShaderMaterial({
    // caustic: the bright net of light on a lit pool's floor; streak: lamps drawn out into broken columns.
    // lamp: "x,z,radius,power" (three.js axes, `;` between them), a glow under the water.
    // mirror: how much of the surroundings shows in it. fine: how small the ripples are; net: strength of the caustic net; dash: a painter's level strokes of light and dark.
    uniforms: { ...shared, uDeep: { value: deep }, uPale: { value: pale }, uGlow: { value: u.glow ?? 1 }, uChop: { value: u.ripple ?? 1 },
      uCaustic: { value: u.caustic ?? 0 }, uStreak: { value: u.streak ?? 0 }, uLamp: { value: poolLamps(u.lamp) },
      uFine: { value: u.fine ?? 1 }, uNet: { value: u.net ?? 1 }, uDash: { value: u.dash ?? 0 }, uMirror: { value: u.mirror ?? 1 } },
    vertexShader: common,
    fragmentShader: `
      varying vec2 vUv; varying vec3 vW; uniform float uTime, uGain, uGlow, uRain, uChop, uCaustic, uStreak, uFine, uNet, uDash, uMirror; uniform vec3 uDeep, uPale; uniform vec4 uLamp[ 4 ];
      uniform sampler2D uReflect; uniform mat4 uReflectMatrix; ${NOISE}
      vec2 cells( vec2 p ) { vec2 i = floor( p ), f = fract( p ); float d = 9.0, e = 9.0;   // nearest and next nearest
        for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) { vec2 g = vec2( x, y ), h = kwHash2( i + g );
          vec2 r = g + 0.5 + 0.42 * sin( uTime * 0.7 + 6.28 * h ) - f; float q = dot( r, r ); if ( q < d ) { e = d; d = q; } else e = min( e, q ); } return sqrt( vec2( d, e ) ); }
      void main() {
        vec2 p = vW.xz, pf = p * uFine; float t = uTime;
        vec2 n = vec2( kwNoise( pf * 3.0 + t * 0.35 ) - kwNoise( pf * 3.0 + 17.0 - t * 0.3 ), kwNoise( pf * 3.1 + 5.0 + t * 0.3 ) - kwNoise( pf * 2.9 + 41.0 - t * 0.33 ) );
        n += 0.5 * vec2( kwNoise( pf * 9.0 - t * 0.6 ) - 0.5, kwNoise( pf * 9.0 + 9.0 + t * 0.6 ) - 0.5 );
        n = n * uChop + kwDrops( p * 3.2, t ) * uRain * 0.8;
        vec2 ce = cells( pf * 2.1 + n * 0.35 );
        float c = pow( min( ce.x, 1.0 ), 2.2 );
        vec3 body = mix( uDeep, uPale, clamp( 0.30 + c * 0.75 + n.x * 0.2, 0.0, 1.0 ) ) * uGlow;
        if ( uCaustic > 0.0 ) {
          float big = kwFbm( p * 0.45 + 3.0 ), near = 0.0;
          for ( int i = 0; i < 4; i ++ ) near += uLamp[ i ].w * exp( - dot( p - uLamp[ i ].xy, p - uLamp[ i ].xy ) / ( uLamp[ i ].z * uLamp[ i ].z + 1e-4 ) );
          float net = smoothstep( 0.16, 0.0, ce.y - ce.x ) * ( 0.35 + 0.65 * kwNoise( p * 1.7 + 9.0 ) );
          vec3 lit = mix( uDeep, uPale, clamp( 0.12 + 0.62 * big + near * 0.75 + n.x * 0.18 + ( c - 0.3 ) * 0.22, 0.0, 1.25 ) ) * uGlow * ( 1.0 + near * 0.45 );
          body = mix( body, lit + ( uPale * 0.9 + 0.12 ) * net * uNet * ( 0.16 + near * 0.35 ) * uGlow, uCaustic );
        }
        if ( uDash > 0.0 ) {
          vec2 e = p - cameraPosition.xz; float far = length( e );
          vec2 q = vec2( atan( e.x, - e.y ) * 26.0, far * 6.5 ) + n * 0.7;
          float a = kwNoise( q + t * vec2( 0.10, 0.35 ) ), b = kwNoise( q * vec2( 1.7, 2.6 ) + 13.0 - t * vec2( 0.15, 0.4 ) );
          body *= 1.0 + uDash * ( ( a - 0.5 ) * 0.40 + ( b - 0.5 ) * 0.75 );
          body += uPale * smoothstep( 0.74, 0.92, b ) * uDash * 0.55 * uGlow;
        }
        vec3 V = normalize( cameraPosition - vW );
        float fr = 0.03 + 0.97 * pow( 1.0 - clamp( V.y, 0.0, 1.0 ), 4.0 );
        vec4 q = uReflectMatrix * vec4( vW + vec3( n.x, 0.0, n.y ) * 0.16, 1.0 );
        vec2 uvR = q.xy / q.w;
        vec3 r = textureLod( uReflect, uvR, 1.0 ).rgb;
        if ( uStreak > 0.0 ) {
          vec3 s = vec3( 0.0 );
          for ( int i = 0; i < 6; i ++ ) { float k = float( i );
            float o = ( k - 1.5 ) * 0.020 + ( kwNoise( p * vec2( 7.0, 7.0 ) + k * 5.3 + t * 0.5 ) - 0.5 ) * 0.030;
            s += textureLod( uReflect, uvR + vec2( ( kwNoise( p * 6.0 + k * 9.1 - t * 0.4 ) - 0.5 ) * 0.006, o ), 0.6 ).rgb * smoothstep( 0.30, 0.62, kwNoise( p * vec2( 9.0 ) + k * 3.1 - t * 0.6 ) ); }
          r = mix( r, s * 0.42, uStreak );
        }
        r *= uMirror;
        vec3 col = mix( body, r, clamp( fr * mix( 1.0, uMirror, 0.6 ), 0.0, 0.92 ) ) + r * r * ( 0.5 + uStreak * 1.1 );
        gl_FragColor = vec4( col * uGain, 1.0 );
      }`,
  })
}

// A lit pool on a still night (calm=1): a clear body of colour, fine level ripples drawn at the scale the painter has them, a thin net
// of light near the eye, and what stands behind it drawn down the water in long broken columns.
// lamp: up to six "x,z,radius,power" glows under the water (a power below 0 is deeper water). lens: up to three "x,z" lamps seen
// in the wall. shore: "x0,x1,z0,z1", the pool's edges, for the pale line of shallow light under them. mirror: how much is reflected;
// warm: how much brighter lamps stand out in it; reach: how far down the water a column runs (0..0.2 of the picture's height).
function calmWater(shared, u) {
  const list = (text, n, size, rest) => { const got = String(text || '').split(';').filter(Boolean).map((s) => s.split(',').map(Number)); return Array.from({ length: n }, (_, i) => new (size === 4 ? THREE.Vector4 : THREE.Vector2)(...(got[i] || rest))) }
  return new THREE.ShaderMaterial({
    uniforms: { ...shared, uDeep: { value: new THREE.Color(u.deep || '#0d3f52') }, uPale: { value: new THREE.Color(u.pale || '#4fb0b8') }, uCream: { value: new THREE.Color(u.cream || '#c8d2bc') },
      uLamp: { value: list(u.lamp, 6, 4, [0, 0, 1, 0]) }, uLens: { value: list(u.lens, 3, 2, [1e4, 1e4]) }, uShore: { value: list(u.shore, 1, 4, [-1e4, 1e4, -1e4, 1e4])[0] },
      uKnobs: { value: new THREE.Vector4(u.mirror ?? 0.5, u.warm ?? 1, u.reach ?? 0.06, u.net ?? 1) }, uFlat: { value: new THREE.Vector2(u.base ?? 0.4, u.ripple ?? 1) } },
    vertexShader: common,
    fragmentShader: `
      varying vec3 vW; uniform float uTime, uGain, uRain; uniform vec3 uDeep, uPale, uCream; uniform vec4 uLamp[ 6 ], uShore, uKnobs; uniform vec2 uLens[ 3 ], uFlat;
      uniform sampler2D uReflect; uniform mat4 uReflectMatrix; ${NOISE}
      vec2 paper( vec2 p ) { vec2 d = p - cameraPosition.xz; return 1240.0 * vec2( atan( d.x, - d.y ), ( cameraPosition.y - vW.y ) / max( length( d ), 0.05 ) ); }   // roughly pixels of the painting
      float thread( float n, float w ) { return smoothstep( w, 0.0, abs( n - 0.5 ) ); }                 // a fine line where a noise crosses its middle
      vec2 cells( vec2 p ) { vec2 i = floor( p ), f = fract( p ); float d = 9.0, e = 9.0;
        for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) { vec2 k = vec2( x, y ), h = kwHash2( i + k );
          vec2 r = k + 0.5 + 0.40 * sin( uTime * 0.5 + 6.28 * h ) - f; float q = dot( r, r ); if ( q < d ) { e = d; d = q; } else e = min( e, q ); } return sqrt( vec2( d, e ) ); }
      void main() {
        vec2 p = vW.xz, g = paper( p ); float t = uTime;
        float close = smoothstep( 150.0, 330.0, g.y );                       // 0 at the far side, 1 at the painter's feet
        vec2 fine = vec2( 0.046, 0.66 ), wide = vec2( 0.028, 0.38 );         // ripples: some 20 by 2 pixels far off, 40 by 4 close by
        float a = kwNoise( g * fine + vec2( t * 0.10, t * 0.30 ) ), b = kwNoise( g * wide + vec2( 7.0 - t * 0.06, 3.0 + t * 0.20 ) ), c = kwNoise( g * vec2( 0.085, 0.80 ) + vec2( 19.0, 5.0 - t * 0.25 ) );
        float swell = mix( a, b, 0.25 + 0.45 * close ) - 0.5;
        vec2 ring = kwDrops( p * 2.6, t ) * uRain;

        // the water itself: depth, lamps under it, the pale line along its edges
        float depth = uFlat.x + 0.10 * ( kwNoise( p * 0.7 + 3.0 ) - 0.5 ), near = 0.0;
        for ( int i = 0; i < 6; i ++ ) { vec2 d = p - uLamp[ i ].xy; float k = uLamp[ i ].w * exp( - dot( d, d ) / ( uLamp[ i ].z * uLamp[ i ].z + 1e-4 ) ); depth += k; near += max( k, 0.0 ); }
        float rim = min( min( p.x - uShore.x, uShore.y - p.x ), min( p.y - uShore.z, uShore.w - p.y ) );
        depth += 0.22 * smoothstep( 0.42, 0.0, rim ) * ( 1.0 - close );
        depth += uFlat.y * ( swell * 0.30 + ( c - 0.5 ) * 0.12 );
        vec3 body = mix( uDeep, uPale, clamp( depth, 0.0, 1.3 ) );
        body = mix( body, uCream, clamp( ( near - 0.35 ) * 0.75, 0.0, 0.8 ) * ( 0.8 + 0.5 * swell ) );
        body *= 1.0 - uFlat.y * 0.42 * thread( a, 0.07 ) * smoothstep( 0.42, 0.62, c ) * ( 1.0 - 0.5 * close );      // the dark side of a ripple
        body += uPale * uFlat.y * 0.42 * thread( kwNoise( g * mix( fine, wide, 0.6 ) + vec2( 31.0, 11.0 + t * 0.22 ) ), 0.045 ) * smoothstep( 0.45, 0.7, b );   // and its lit crest
        vec2 q = p * 6.0 + vec2( kwNoise( p * 3.1 + t * 0.12 ), kwNoise( p * 3.3 + 9.0 - t * 0.1 ) ) * 1.1;
        vec2 ce = cells( q );
        float net = smoothstep( 0.085, 0.0, ce.y - ce.x ) * smoothstep( 0.36, 0.66, kwNoise( p * 3.1 + 4.0 ) + 0.10 * near );
        body += ( uPale * 0.42 + uCream * 0.20 ) * net * uKnobs.w * close * ( 0.55 + 0.6 * near );

        // what it reflects, each level ripple showing a different height of it
        vec4 m = uReflectMatrix * vec4( vW + vec3( ring.x, 0.0, ring.y ) * 0.05, 1.0 );
        vec2 uv = m.xy / m.w;
        float sway = ( kwNoise( vec2( g.x * 0.012, g.y * mix( 0.24, 0.12, close ) + t * 0.35 ) ) - 0.5 ) * 0.010 + ( kwNoise( vec2( g.x * 0.02 + 5.0, g.y * 0.33 - t * 0.4 ) ) - 0.5 ) * 0.006;
        vec3 r = vec3( 0.0 ), peak = vec3( 0.0 );
        for ( int i = 0; i < 9; i ++ ) {
          float o = ( float( i ) - 4.0 ) / 4.0 * uKnobs.z + ( a - 0.5 ) * 0.022;
          vec3 s = textureLod( uReflect, uv + vec2( sway, o ), 0.3 ).rgb;
          r += s / 9.0; peak = max( peak, s * ( 1.0 - 0.55 * abs( float( i ) - 4.0 ) / 4.0 ) );
        }
        float bars = smoothstep( 0.36, 0.60, kwNoise( vec2( g.x * 0.034, g.y * 0.30 + t * 0.35 ) ) );
        float fr = uKnobs.x * mix( 1.0, 0.45, smoothstep( 190.0, 340.0, g.y ) );
        vec3 col = mix( body, r, clamp( fr * ( 0.75 + 0.45 * bars ), 0.0, 0.9 ) );
        float shine = max( peak.r, max( peak.g, peak.b ) );
        float dots = smoothstep( 0.56, 0.72, kwNoise( vec2( g.x * 0.11, g.y * mix( 0.30, 0.17, close ) + t * 0.5 ) ) );
        col += min( peak, 1.0 ) * smoothstep( 0.45, 1.5, shine ) * uKnobs.y * mix( 0.05, 1.0, dots ) * mix( 0.25, 1.0, bars );

        // lamps in the wall, and drops that catch the light
        for ( int i = 0; i < 3; i ++ ) { vec2 d = ( g - paper( uLens[ i ] ) ) / vec2( 9.0, 2.2 ); float k = dot( d, d ); col += vec3( 1.0, 0.96, 0.84 ) * ( exp( - k ) * 0.8 + exp( - k * 0.06 ) * 0.10 ); }
        vec2 cell = floor( g / 7.0 ), h = kwHash2( cell + floor( t * 0.9 + kwHash( cell ) ) * 3.0 );
        float speck = step( 0.93, kwHash( cell + 40.0 ) ) * smoothstep( 1.25, 0.2, length( ( fract( g / 7.0 ) - 0.2 - 0.6 * h ) * 7.0 ) );
        col += mix( uPale, vec3( 0.9, 0.86, 0.76 ), 0.6 ) * speck * ( 0.10 + 0.75 * h.x * h.x ) * uRain;
        gl_FragColor = vec4( col * uGain, 1.0 );
      }`,
  })
}

function poolLamps(text) {
  const got = String(text || '').split(';').filter(Boolean).map((s) => s.split(',').map(Number))
  return [0, 1, 2, 3].map((i) => new THREE.Vector4(...(got[i] || [0, 0, 1, 0])))
}

function flame(shared) {
  return new THREE.ShaderMaterial({
    uniforms: { ...shared }, transparent: true, depthWrite: false,
    vertexShader: `uniform float uTime; varying float vY; varying vec3 vN, vV; void main() { vec3 p = position; vY = clamp( p.y / 0.037, 0.0, 1.0 );
      vec4 o = modelMatrix * vec4( 0.0, 0.0, 0.0, 1.0 ); float s = o.x * 13.0 + o.z * 7.0;
      p.x += sin( uTime * 5.0 + s ) * 0.0022 * vY * vY; p.z += cos( uTime * 4.1 + s ) * 0.0018 * vY * vY; p.y *= 1.0 + 0.10 * sin( uTime * 7.3 + s ) + 0.06 * sin( uTime * 12.7 + s );
      vec4 mv = modelViewMatrix * vec4( p, 1.0 ); vN = normalMatrix * normal; vV = - mv.xyz; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying float vY; varying vec3 vN, vV; uniform float uGain; void main() { float e = clamp( dot( normalize( vN ), normalize( vV ) ), 0.0, 1.0 );
      vec3 c = mix( vec3( 1.0, 0.45, 0.14 ), vec3( 1.0, 0.90, 0.66 ), smoothstep( 0.1, 0.8, e ) ) * 2.4;
      gl_FragColor = vec4( c, smoothstep( 0.0, 0.45, e ) * mix( 1.0, 0.55, vY ) ); }`,
  })
}

function steam(shared, src) {
  return new THREE.ShaderMaterial({
    uniforms: { ...shared, uAmount: { value: src.userData.amount ?? 0.35 }, uSeed: { value: src.userData.seed ?? 0 }, uSoft: { value: src.userData.soft ?? 0 }, uTint: { value: new THREE.Color(src.userData.tint || '#8f8890') } },
    vertexShader: common, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    fragmentShader: `varying vec2 vUv; uniform float uTime, uAmount, uGain, uSeed, uSoft; uniform vec3 uTint; ${NOISE}
      void main() { vec2 p = vUv * vec2( 2.2, 1.6 ) + uSeed * 3.17; float t = uTime * 0.10;
        vec2 w = vec2( kwFbm( p * 1.3 + vec2( 0.0, - t ) ), kwFbm( p * 1.3 + vec2( 4.0, - t * 1.3 ) ) );
        float n = kwFbm( p * 1.6 + w * mix( 1.8, 0.8, uSoft ) - vec2( 0.0, t * 1.6 ) );
        float edge = smoothstep( 0.0, 0.28, vUv.x ) * smoothstep( 1.0, 0.72, vUv.x ) * smoothstep( 0.0, 0.10, vUv.y ) * smoothstep( 1.0, 0.45, vUv.y );
        gl_FragColor = vec4( uTint * uGain, smoothstep( mix( 0.34, 0.24, uSoft ), mix( 0.78, 0.86, uSoft ), n ) * edge * uAmount ); }`,
  })
}

function clearGlass(shared, src) {
  const m = new THREE.MeshPhysicalMaterial({ color: src.color.clone().multiplyScalar(0.12), roughness: 0.05, metalness: 0, transparent: true, opacity: src.opacity ?? 0.16,
    side: THREE.DoubleSide, depthWrite: false, envMapIntensity: 2.2, specularIntensity: 1 })
  const rim = src.userData.rim      // 0..1: how strongly the turned-away edges of a glass catch the light
  if (rim) {
    const tint = new THREE.Color(src.userData.rimtint || '#cfc6c0')
    m.customProgramCacheKey = () => 'kw-glass-rim'
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uRimK = { value: rim }; sh.uniforms.uRimC = { value: tint }; sh.uniforms.uGain = shared.uGain
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uRimK, uGain; uniform vec3 uRimC;')
        .replace('#include <opaque_fragment>', `float kwE = pow( 1.0 - abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) ), 3.0 ) * uRimK;
          outgoingLight = mix( outgoingLight, uRimC * uGain, kwE ); diffuseColor.a = clamp( diffuseColor.a + kwE, 0.0, 1.0 );
          #include <opaque_fragment>`)
    }
  }
  return m
}

const MAKERS = { rainglass: rainGlass, water, flame, steam, glass: clearGlass }

export function fxMaterial(name, shared, src) {
  const make = MAKERS[name]
  return make ? make(shared, src) : null
}

// Rain in the air: thin streaks falling through a box, drawn as one instanced quad. `slant`: how far the wind leans
// it (sideways per metre of fall), `thick` their width, `clear` metres before the eye that stay free of it.
export function rainVolume(shared, { size = [14, 6, 14], at = [0, 0, 0], count = 900, length = 0.38, opacity = 0.20, slant = 0.05, thick = 1, clear = 0.4 } = {}) {
  const g = new THREE.InstancedBufferGeometry()
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3))
  g.setIndex([0, 1, 2, 0, 2, 3])
  const seed = new Float32Array(count * 4)
  let s = 7
  const r = () => { s = (s * 16807) % 2147483647; return s / 2147483647 }
  for (let i = 0; i < count * 4; i++) seed[i] = r()
  g.setAttribute('seed', new THREE.InstancedBufferAttribute(seed, 4))
  g.instanceCount = count
  const m = new THREE.ShaderMaterial({
    uniforms: { ...shared, uSize: { value: new THREE.Vector3(...size) }, uLen: { value: length }, uOp: { value: opacity }, uLean: { value: new THREE.Vector3(slant, thick, clear) } },
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec4 seed; uniform vec3 uSize, uLean; uniform float uTime, uLen; varying float vA; varying float vY;
      void main() { float v = 5.5 + seed.w * 2.5; vec3 p = vec3( ( seed.x - 0.5 ) * uSize.x, uSize.y * fract( seed.y - uTime * v / uSize.y ), ( seed.z - 0.5 ) * uSize.z );
        vec4 a = modelViewMatrix * vec4( p, 1.0 ), b = modelViewMatrix * vec4( p + vec3( uLean.x, 1.0, 0.0 ) * uLen * ( 0.5 + seed.w ), 1.0 );
        vec4 mv = mix( a, b, position.y ); vec2 d = normalize( b.xy - a.xy + 1e-5 ); float w = max( 0.0016, - mv.z * 0.00055 ) * uLean.y;
        mv.xy += vec2( - d.y, d.x ) * position.x * w; vY = position.y; vA = smoothstep( uLean.z, uLean.z * 4.0, - mv.z ) * ( 0.4 + 0.6 * seed.w );
        gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying float vA, vY; uniform float uOp, uGain; void main() { gl_FragColor = vec4( vec3( 0.62, 0.62, 0.75 ) * uGain, vA * uOp * sin( clamp( vY, 0.0, 1.0 ) * 3.14159 ) ); }`,
  })
  const o = new THREE.Mesh(g, m)
  o.position.set(at[0], at[1], at[2])
  o.frustumCulled = false
  o.name = 'rain'
  return o
}

// A soft halo round a small light.
let haloTex
export function halo(color, size, opacity = 0.5) {
  if (!haloTex) {
    const n = 128, d = new Uint8Array(n * n * 4)
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const r = Math.hypot(x - 63.5, y - 63.5) / 64, a = Math.max(0, 1 - r)
      d.set([255, 255, 255, Math.round(255 * a * a * a)], (y * n + x) * 4)
    }
    haloTex = new THREE.DataTexture(d, n, n); haloTex.needsUpdate = true
    haloTex.magFilter = haloTex.minFilter = THREE.LinearFilter
  }
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: haloTex, color, opacity, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }))
  s.scale.setScalar(size)
  return s
}
