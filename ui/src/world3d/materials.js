import * as THREE from 'three'

// Turns the materials in a baked GLB into what the app draws. The light is already in the model
// (tools/world3d bakes it): a lightmap that travels in the occlusion slot, or vertex colours.
// Both hold light, square-root encoded; the material's own colour is multiplied in here.

const DECODE = 'float lm3( float x ) { return x * x; } vec3 lmDecode( vec3 c ) { return c * c * uLmScale * 3.14159265; }'

const HEAD = `
uniform float uLmScale;
uniform float uGain;
uniform vec3 uRim;
${DECODE}
`

// Shared by every baked material of a place, so the whole place can be dimmed or lit at once.
export function makeUniforms(lmScale = 4) {
  return {
    uLmScale: { value: lmScale },
    uGain: { value: 1 },
    uRim: { value: new THREE.Color(0, 0, 0) },
    uTime: { value: 0 },
    uReflect: { value: null },
    uReflectMatrix: { value: new THREE.Matrix4() },
    uRain: { value: 0 },
  }
}

const maps = THREE.ShaderChunk.lights_fragment_maps

export function bakedMaterial(src, shared, extras = {}) {
  const m = src.clone()
  const lm = src.aoMap
  m.aoMap = null
  m.userData.baked = true      // carries its own light: other renderers must add none
  if (lm) {
    lm.colorSpace = THREE.NoColorSpace
    lm.anisotropy = 4
    m.lightMap = lm
    m.lightMapIntensity = 1
  }
  if (m.map) m.map.anisotropy = 8
  const vertexLight = m.vertexColors && !lm
  const wet = extras.fx === 'wet' || m.userData.fx === 'wet'
  m.vertexColors = vertexLight
  const wetness = m.userData.wet ?? extras.wet ?? 0.6
  const blur = m.userData.wetblur ?? extras.wetblur ?? 2.5
  const ripple = m.userData.ripple ?? extras.ripple ?? 0.4
  const soft = m.userData.soft ?? 0      // 0..1, out of focus: travels in the picture's alpha to post.js
  // How the water lies: in clean-edged patches (patch 0..1), not in gaps and grout darker than `keep`,
  // and, on decking, board by board (boards 1: they run toward the back wall, 2: across; `board` wide).
  const lie = new THREE.Vector4(m.userData.patch ?? 0, m.userData.keep ?? 0, m.userData.boards ?? 0, m.userData.board ?? 0.14)
  // `slant`: how differently each board tilts its reflection. `cover` 0..1: how much of the ground the patches take;
  // `edge`: how soft their rims are. `crest`: bright slivers of sky on ruffled water. `damp`: what the ground between the patches still reflects.
  const lie2 = new THREE.Vector4(m.userData.slant ?? 0.10, 0.96 - (m.userData.cover ?? 0.48), m.userData.edge ?? 0.08, m.userData.crest ?? 0)
  // `glints` 0..1.5: reflections drawn down the ground and broken into level slivers, as on a wet drive seen from low.
  const glints = m.userData.glints ?? 0
  // `rag` 1..4: how torn the patches' edges are. `spit` 0..1: white ticks where the rain strikes. `lieX`, `lieZ` slide the patches about.
  const rag = new THREE.Vector4(m.userData.rag ?? 1, m.userData.spit ?? 0, m.userData.lieX ?? 0, m.userData.lieZ ?? 0)
  if (m.alphaTest) m.alphaToCoverage = !soft      // leaves and grass cut from a picture: smooth edges
  m.customProgramCacheKey = () => `kw-baked-${vertexLight ? 'v' : lm ? 'm' : 'n'}-${wet ? 'w' : ''}-${soft}`
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, shared)
    sh.uniforms.uWet = { value: wetness }
    sh.uniforms.uWetBlur = { value: blur }
    sh.uniforms.uRipple = { value: ripple }
    sh.uniforms.uLie = { value: lie }
    sh.uniforms.uLie2 = { value: lie2 }
    sh.uniforms.uDamp = { value: m.userData.damp ?? 0.36 }
    sh.uniforms.uGlints = { value: glints }
    sh.uniforms.uRag = { value: rag }
    // Looked up inside the triangle, never beside it: at a turned-away edge the light and pictures would otherwise be
    // read far outside their range and leave bright dots along every outline.
    const centred = (s) => ['color_pars', 'uv_pars'].reduce((t, c) => ['vertex', 'fragment'].reduce((q, k) => q.replace(`#include <${c}_${k}>`, THREE.ShaderChunk[`${c}_${k}`].replace(/varying/g, 'centroid varying')), t), s)
    sh.vertexShader = centred(sh.vertexShader)
    let f = centred(sh.fragmentShader)
    f = f.replace('#include <common>', `#include <common>\n${HEAD}`)
    if (vertexLight) f = f.replace('#include <color_fragment>', '')
    let chunk = maps
      .replace('lightMapTexel.rgb * lightMapIntensity', 'lmDecode( lightMapTexel.rgb ) * uGain')
      .replace('irradiance += getIBLIrradiance( geometryNormal );', lm || vertexLight ? '' : 'irradiance += getIBLIrradiance( geometryNormal ) * uGain;')
    if (vertexLight) chunk = chunk.replace('#ifdef USE_LIGHTMAP', 'irradiance += lmDecode( vColor.rgb ) * uGain;\n#ifdef USE_LIGHTMAP')
    f = f.replace('#include <lights_fragment_maps>', `
      reflectedLight.directDiffuse = vec3( 0.0 );
      reflectedLight.directSpecular = vec3( 0.0 );
      ${chunk}
    `)
    if (wet) {
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vWorldP;')
        .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvWorldP = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;')
      f = f.replace('#include <common>', `#include <common>
        varying vec3 vWorldP;
        uniform sampler2D uReflect; uniform mat4 uReflectMatrix; uniform float uTime, uWet, uWetBlur, uRipple, uRain, uGlints, uDamp; uniform vec4 uLie, uLie2, uRag;
        ${NOISE}`)
      f = f.replace('#include <opaque_fragment>', `
        {
          vec2 wp = vWorldP.xz;
          float puddle = smoothstep( 0.30, 0.72, kwFbm( wp * 0.75 ) );
          vec2 lean = vec2( 0.0 ); float dry = 1.0;
          if ( uLie.x > 0.0 ) {
            vec2 pp = ( wp + uRag.zw ) * 0.8;
            if ( uLie.z > 0.5 ) {
              vec2 q = uLie.z < 1.5 ? wp : wp.yx; float b = floor( q.x / uLie.w ), h = kwHash( vec2( b, 7.0 ) );
              pp = vec2( b * 5.17 + q.x * 2.0, q.y * 0.55 + h * 17.0 );
              lean = ( vec2( h, kwHash( vec2( b, 19.0 ) ) ) - 0.5 ) * uLie2.x;
            }
            float f = kwFbm( pp ) + ( ( kwNoise( wp * 11.0 ) - 0.5 ) * 0.10 + ( kwNoise( wp * 31.0 ) - 0.5 ) * 0.06 ) * uRag.x;
            puddle = mix( puddle, smoothstep( uLie2.y - uLie2.z, uLie2.y + uLie2.z, f ), uLie.x );
          }
          if ( uLie.y > 0.0 ) dry = smoothstep( uLie.y * 0.45, uLie.y, sqrt( dot( diffuseColor.rgb, vec3( 0.3333 ) ) ) );
          vec2 rip = lean + vec2( kwNoise( wp * 9.0 + uTime * 0.35 ) - 0.5, kwNoise( wp * 9.0 + 31.7 - uTime * 0.3 ) - 0.5 ) * 0.05 * uRipple;
          rip += kwDrops( wp * 5.0, uTime ) * 0.06 * uRipple * uRain;
          vec4 q = uReflectMatrix * vec4( vWorldP + vec3( rip.x, 0.0, rip.y ), 1.0 );
          vec2 uvR = q.xy / q.w;
          vec3 V = normalize( cameraPosition - vWorldP );
          float fr = 0.06 + 0.94 * pow( 1.0 - clamp( V.y, 0.0, 1.0 ), 3.0 );
          float lod = uWetBlur * ( 1.0 - 0.45 * puddle );
          vec3 r = textureLod( uReflect, uvR, lod ).rgb * 0.6 + textureLod( uReflect, uvR + vec2( 0.0, 0.012 * uWetBlur ), lod + 1.0 ).rgb * 0.4;
          if ( uLie.x > 0.0 ) {   // drawn out toward the eye, the way lamps streak on wet boards
            vec3 s = vec3( 0.0 ); float w = 0.012 * uWetBlur * mix( 1.7, 0.7, puddle ), l = lod * mix( 1.0, 0.5, puddle );
            for ( int i = 0; i < 5; i ++ ) s += textureLod( uReflect, uvR + vec2( 0.0, ( float( i ) - 1.0 ) * w ), l ).rgb * ( i == 1 ? 0.32 : 0.17 );
            r = mix( r, s, uLie.x );
          }
          float sliver = 0.0;
          if ( uGlints > 0.0 ) {   // g counts roughly in pixels of the painting: across the view, and down from the horizon
            vec2 d = wp - cameraPosition.xz; float far = length( d );
            vec2 g = 1240.0 * vec2( atan( d.x, - d.y ), ( cameraPosition.y - vWorldP.y ) / far );
            float n1 = kwNoise( vec2( g.x * 0.020, g.y * 0.26 + uTime * 0.5 ) ), n2 = kwNoise( vec2( g.x * 0.045 + 9.0, g.y * 0.50 - uTime * 0.6 ) ), n3 = kwNoise( vec2( g.x * 0.075 + 31.0, g.y * 0.62 + uTime * 0.4 ) );
            vec3 s = vec3( 0.0 );
            for ( int i = 0; i < 9; i ++ ) { float o = ( float( i ) - 4.0 ) * 0.014; s += textureLod( uReflect, uvR + vec2( ( n2 - 0.5 ) * 0.008, o + ( n1 - 0.5 ) * 0.03 ), lod ).rgb / 9.0; }
            float str = min( uGlints, 1.0 );
            r = mix( r, s, 0.75 * str ) * ( 1.0 + uGlints * ( mix( - 0.34, 0.14, smoothstep( 0.25, 0.65, n1 ) ) + 0.95 * smoothstep( 0.62, 0.86, n2 ) ) );
            r *= mix( 1.0, mix( 0.70, 1.15, smoothstep( 0.01, 0.16, dot( r, vec2( 0.3, 0.4 ).xyx ) ) ), str );      // dim things sink into the wet, lamps stand out
            sliver = uGlints * smoothstep( 0.80, 0.94, n3 ) * smoothstep( 0.40, 0.70, kwNoise( wp * 1.7 + 5.0 ) );
          }
          float k = clamp( fr * uWet * mix( 0.55 + 0.75 * puddle, uDamp + ( 1.16 - uDamp ) * puddle, uLie.x ), 0.0, 1.0 ) * dry;
          outgoingLight = outgoingLight * ( 1.0 - 0.35 * k ) + r * k;
          outgoingLight += ( r * 0.9 + vec3( 0.030, 0.032, 0.040 ) ) * sliver * uGain;
          if ( uRag.y > 0.0 ) {   // short level ticks, each there for a moment
            vec2 d = wp - cameraPosition.xz, g = 1240.0 * vec2( atan( d.x, - d.y ), ( cameraPosition.y - vWorldP.y ) / max( length( d ), 0.05 ) ) / vec2( 9.0, 6.0 ), c = floor( g ), h = kwHash2( c + floor( uTime * 1.5 + kwHash( c ) * 5.0 ) * 3.7 );
            vec2 e = ( fract( g ) - 0.25 - 0.5 * h ) * vec2( 9.0, 6.0 );
            float tick = step( 0.90, kwHash( c + 3.3 ) ) * smoothstep( 1.0, 0.3, length( e / vec2( 1.0 + 2.6 * h.y * h.y, 0.9 ) ) );
            outgoingLight += ( r * 1.2 + vec3( 0.05, 0.05, 0.06 ) * uGain ) * tick * uRag.y;
          }
          if ( uLie2.w > 0.0 ) {
            vec2 cp = wp * vec2( 6.0, 17.0 ) + ( kwNoise( wp * 7.0 + uTime * 0.2 ) - 0.5 ) * 3.0;
            float swell = kwNoise( cp + uTime * vec2( 0.25, - 0.3 ) ), ridge = 1.0 - abs( 2.0 * kwNoise( cp * 1.3 + 9.0 - uTime * vec2( 0.2, 0.25 ) ) - 1.0 );
            float lies = mix( 1.0, puddle, step( 0.01, uLie.x ) ) * dry * uLie2.w;
            outgoingLight *= 1.0 + lies * mix( - 0.45, 0.25, smoothstep( 0.25, 0.75, swell ) );
            outgoingLight += vec3( 0.26, 0.29, 0.36 ) * smoothstep( 0.86, 0.98, ridge ) * smoothstep( 0.35, 0.65, kwNoise( wp * 5.3 + 7.0 ) ) * lies * uGain;
          }
        }
        #include <opaque_fragment>`)
    }
    if (soft) f = f.replace(/(#include <opaque_fragment>)(?![\s\S]*#include <opaque_fragment>)/, `$1\ngl_FragColor.a = ${(1 - soft).toFixed(3)};`)
    sh.fragmentShader = f
  }
  return m
}

// Small noise kit shared by the effects.
export const NOISE = `
float kwHash( vec2 p ) { p = fract( p * vec2( 123.34, 456.21 ) ); p += dot( p, p + 45.32 ); return fract( p.x * p.y ); }
vec2 kwHash2( vec2 p ) { float n = kwHash( p ); return vec2( n, kwHash( p + n + 7.1 ) ); }
float kwNoise( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( kwHash( i ), kwHash( i + vec2( 1, 0 ) ), f.x ), mix( kwHash( i + vec2( 0, 1 ) ), kwHash( i + vec2( 1, 1 ) ), f.x ), f.y ); }
float kwFbm( vec2 p ) { float a = 0.5, s = 0.0; for ( int i = 0; i < 4; i ++ ) { s += a * kwNoise( p ); p = p * 2.03 + 11.7; a *= 0.5; } return s; }
// Rings from raindrops landing on water: returns a small push of the surface.
vec2 kwDrops( vec2 p, float t ) {
  vec2 push = vec2( 0.0 );
  for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) {
    vec2 c = floor( p ) + vec2( x, y ), h = kwHash2( c );
    float life = fract( t * ( 0.55 + h.x * 0.5 ) + h.y );
    vec2 d = p - ( c + 0.2 + 0.6 * kwHash2( c + floor( t * ( 0.55 + h.x * 0.5 ) + h.y ) ) );
    float r = length( d ), w = ( r - life * 0.7 ) * 26.0;
    push += normalize( d + 1e-4 ) * sin( w ) * exp( - w * w * 0.12 ) * ( 1.0 - life );
  }
  return push;
}`
