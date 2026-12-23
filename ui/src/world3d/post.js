import * as THREE from 'three'
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js'

// The finish that makes the render sit with the paintings: ink lines where forms meet, glow round
// the lamps, a little brushwork, vignette and grain. Colours stay plain sRGB, as in the bake.

const VS = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }'
const mat = (fragmentShader, uniforms) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader, uniforms, depthTest: false, depthWrite: false })

export class Post {
  constructor(renderer) {
    this.renderer = renderer
    const half = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }
    this.scene = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 })
    this.scene.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType)
    this.a = new THREE.WebGLRenderTarget(4, 4, half); this.b = new THREE.WebGLRenderTarget(4, 4, half)
    this.c = new THREE.WebGLRenderTarget(4, 4, half); this.d = new THREE.WebGLRenderTarget(4, 4, half)
    this.settings = { ink: 0.5, pen: 0, bloom: 0.55, brush: 1, vignette: 0.32, grain: 0.022, neutral: 1, lift: [0.004, 0.004, 0.006], saturation: 1, contrast: 1, focus: [1e3, 1e4, 0], tilt: [1, 2, 0] }
    this.bright = mat(`varying vec2 vUv; uniform sampler2D t; uniform vec2 px; void main() { vec3 c = vec3( 0.0 );
      for ( int y = 0; y < 2; y ++ ) for ( int x = 0; x < 2; x ++ ) { vec3 s = min( texture2D( t, vUv + ( vec2( x, y ) - 0.5 ) * 2.0 * px ).rgb, 6.0 );
        float l = max( s.r, max( s.g, s.b ) ); c += s * smoothstep( 0.42, 1.1, l ); } gl_FragColor = vec4( c * 0.25, 1.0 ); }`,
    { t: { value: null }, px: { value: new THREE.Vector2() } })
    this.blur = mat(`varying vec2 vUv; uniform sampler2D t; uniform vec2 dir; void main() { vec3 c = texture2D( t, vUv ).rgb * 0.1964826;
      c += ( texture2D( t, vUv + dir * 1.411765 ).rgb + texture2D( t, vUv - dir * 1.411765 ).rgb ) * 0.2969069;
      c += ( texture2D( t, vUv + dir * 3.294118 ).rgb + texture2D( t, vUv - dir * 3.294118 ).rgb ) * 0.0944704;
      c += ( texture2D( t, vUv + dir * 5.176471 ).rgb + texture2D( t, vUv - dir * 5.176471 ).rgb ) * 0.0103814; gl_FragColor = vec4( c, 1.0 ); }`,
    { t: { value: null }, dir: { value: new THREE.Vector2() } })
    this.final = mat(`varying vec2 vUv; uniform sampler2D t, depth, g1, g2; uniform vec2 px; uniform float near, far, time, ink, pen, bloom, brush, vignette, grain, saturation, contrast, neutral, aspect;
      uniform vec3 lift, focus, tilt;
      float z( vec2 u ) { float d = texture2D( depth, u ).x; return ( near * far ) / ( far - ( far - near ) * d ); }
      float band( vec2 u ) { return smoothstep( tilt.x, tilt.y, abs( u.y - 0.5 ) * 2.0 ); }   // a tilted lens: sharp across the middle, soft above and below
      vec3 smear( vec2 u ) {   // a small Kuwahara: flattens noise into brush-like patches, keeps edges
        vec3 best = texture2D( t, u ).rgb; float bv = 1e9;
        for ( int q = 0; q < 4; q ++ ) { vec2 s = vec2( q == 0 || q == 2 ? -1.0 : 1.0, q < 2 ? -1.0 : 1.0 ); vec3 m = vec3( 0.0 ); float m2 = 0.0;
          for ( int y = 0; y < 3; y ++ ) for ( int x = 0; x < 3; x ++ ) { vec3 c = min( texture2D( t, u + s * vec2( x, y ) * px ).rgb, 4.0 ); m += c; m2 += dot( c, c ); }
          m /= 9.0; float v = m2 / 9.0 - dot( m, m ); if ( v < bv ) { bv = v; best = m; } }
        return best; }
      float h( vec2 p ) { return fract( sin( dot( p, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ); }
      float line( vec2 u ) {
        float q = 1.0 / z( u );
        vec4 s = 1.0 / vec4( z( u - vec2( px.x, 0.0 ) ), z( u + vec2( px.x, 0.0 ) ), z( u - vec2( 0.0, px.y ) ), z( u + vec2( 0.0, px.y ) ) ) - q;
        float lap = abs( s.x + s.y ) + abs( s.z + s.w );      // zero on any flat face
        vec2 thin = min( abs( s.xz ), abs( s.yw ) );           // a step on both sides: a leaf or a wire, which needs no outline
        return smoothstep( 0.010, 0.055, lap / q ) * ( 1.0 - 0.85 * smoothstep( 0.008, 0.03, max( thin.x, thin.y ) / q ) );
      }
      void main() {
        vec3 c = brush > 0.0 ? mix( texture2D( t, vUv ).rgb, smear( vUv ), brush * 0.65 ) : texture2D( t, vUv ).rgb;
        float blurred = 0.0;
        if ( focus.z > 0.0 ) {   // out of focus: past focus.x..y metres, or where the material says so (soft=)
          blurred = max( 1.0 - texture2D( t, vUv ).a, smoothstep( focus.x, focus.y, z( vUv ) ) );
          if ( blurred > 0.02 ) {
            vec3 sum = c * 0.5; float n = 0.5;
            for ( int i = 1; i < 28; i ++ ) {
              float a = float( i ) * 2.39996, q = sqrt( float( i ) / 28.0 );
              vec2 u = vUv + vec2( cos( a ), sin( a ) ) * q * focus.z * blurred * px;
              vec4 k = texture2D( t, u ); float w = max( 1.0 - k.a, smoothstep( focus.x, focus.y, z( u ) ) ) + 0.02;
              sum += min( k.rgb, 4.0 ) * w; n += w;
            }
            c = sum / n;
          }
        }
        if ( tilt.z > 0.0 ) {
          float k = band( vUv ); blurred = max( blurred, k );
          if ( k > 0.02 ) {
            vec3 sum = c; float n = 1.0;
            for ( int i = 1; i < 28; i ++ ) { float a = float( i ) * 2.39996; sum += min( texture2D( t, vUv + vec2( cos( a ), sin( a ) ) * sqrt( float( i ) / 28.0 ) * tilt.z * k * px ).rgb, 4.0 ); n += 1.0; }
            c = sum / n;
          }
        }
        if ( ink > 0.0 ) {
          float d0 = z( vUv ), e = 0.0;
          if ( pen > 0.0 ) {      // a softer, slightly wider line that does not show the pixels' steps
            for ( int y = -1; y < 2; y ++ ) for ( int x = -1; x < 2; x ++ ) e += line( vUv + vec2( x, y ) * pen * px ) * ( x == 0 ? 0.5 : 0.25 ) * ( y == 0 ? 0.5 : 0.25 );
          } else for ( int i = 0; i < 4; i ++ ) {      // four quarter-pixel looks, so the line has soft edges
            vec2 u = vUv + vec2( i == 0 || i == 3 ? -0.5 : 0.5, i < 2 ? -0.5 : 0.5 ) * px;
            e += line( u ) * 0.25;
          }
          e *= ( 1.0 - smoothstep( 14.0, 34.0, d0 ) ) * ( 1.0 - 0.8 * blurred );
          c *= 1.0 - e * ink;
        }
        c += ( texture2D( g1, vUv ).rgb * 0.55 + texture2D( g2, vUv ).rgb * 0.9 ) * bloom;
        {   // the baked greys lean pink; the paintings' do not. Only near-greys move, so skin and lamps stay warm.
          float hi = max( c.r, max( c.g, c.b ) ), w = neutral * ( 1.0 - smoothstep( 0.25, 0.6, ( hi - min( c.r, min( c.g, c.b ) ) ) / max( hi, 1e-4 ) ) );
          c *= vec3( 1.0 - 0.02 * w, 1.0 + 0.048 * w, 1.0 - 0.02 * w );
        }
        float l = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) );
        c = mix( vec3( l ), c, saturation );
        c = c + lift * ( 1.0 - c );
        vec2 v = ( vUv - 0.5 ) * vec2( min( aspect, 1.78 ) / 1.78, 1.0 );
        c *= 1.0 - vignette * smoothstep( 0.18, 0.62, dot( v, v ) * 1.9 );
        c = mix( c, 1.0 - 0.28 * exp( - ( c - 0.72 ) / 0.28 ), step( 0.72, c ) );   // soft shoulder
        c = mix( c * 12.92, 1.055 * pow( max( c, 0.0 ), vec3( 1.0 / 2.4 ) ) - 0.055, step( 0.0031308, c ) );
        c = ( c - 0.5 ) * contrast + 0.5;
        c += ( h( vUv * 917.0 + fract( time ) ) - 0.5 ) * grain;
        gl_FragColor = vec4( c, 1.0 );
      }`, {
      t: { value: null }, depth: { value: null }, g1: { value: null }, g2: { value: null }, px: { value: new THREE.Vector2() }, near: { value: 0.1 }, far: { value: 100 },
      time: { value: 0 }, ink: { value: 0 }, pen: { value: 0 }, bloom: { value: 0 }, brush: { value: 0 }, vignette: { value: 0 }, grain: { value: 0 }, aspect: { value: 1.78 },
      saturation: { value: 1 }, contrast: { value: 1 }, neutral: { value: 0 }, lift: { value: new THREE.Vector3() }, focus: { value: new THREE.Vector3( 1e3, 1e4, 0 ) },
      tilt: { value: new THREE.Vector3( 1, 2, 0 ) },
    })
    this.quad = new FullScreenQuad()
  }

  setSize(w, h) {
    this.w = w; this.h = h
    this.scene.setSize(w, h)
    const q = (t, k) => t.setSize(Math.max(2, Math.round(w / k)), Math.max(2, Math.round(h / k)))
    q(this.a, 4); q(this.b, 4); q(this.c, 16); q(this.d, 16)
  }

  pass(m, target) {
    this.quad.material = m
    this.renderer.setRenderTarget(target)
    this.quad.render(this.renderer)
  }

  blurTo(from, to, tmp, k) {
    const u = this.blur.uniforms
    u.t.value = from.texture; u.dir.value.set(k / to.width, 0); this.pass(this.blur, tmp)
    u.t.value = tmp.texture; u.dir.value.set(0, k / to.height); this.pass(this.blur, to)
  }

  render(scene, camera, time) {
    const r = this.renderer, s = this.settings
    r.setRenderTarget(this.scene); r.clear(); r.render(scene, camera)
    this.bright.uniforms.t.value = this.scene.texture
    this.bright.uniforms.px.value.set(1 / this.w, 1 / this.h)
    this.pass(this.bright, this.a)
    for (let i = 0; i < 2; i++) this.blurTo(this.a, this.a, this.b, 1.0)     // short steps: wider ones leave a grid round small lamps
    this.blurTo(this.a, this.c, this.d, 1.0)
    for (let i = 0; i < 3; i++) this.blurTo(this.c, this.c, this.d, 1.0)
    const u = this.final.uniforms
    u.t.value = this.scene.texture; u.depth.value = this.scene.depthTexture; u.g1.value = this.a.texture; u.g2.value = this.c.texture
    const k = Math.max(1, this.h / 900)
    u.px.value.set(k / this.w, k / this.h)
    u.near.value = camera.near; u.far.value = camera.far; u.time.value = time; u.aspect.value = this.w / this.h
    for (const n of ['ink', 'pen', 'bloom', 'brush', 'vignette', 'grain', 'saturation', 'contrast', 'neutral']) u[n].value = s[n]
    u.lift.value.set(...s.lift); u.focus.value.set(...(s.focus || [1e3, 1e4, 0])); u.tilt.value.set(...(s.tilt || [1, 2, 0]))
    this.pass(this.final, null)
  }

  dispose() { [this.scene, this.a, this.b, this.c, this.d].forEach((t) => t.dispose()); this.quad.dispose() }
}
