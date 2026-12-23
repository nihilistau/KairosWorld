import * as THREE from 'three'

// The one material of the miniature blocks. Light is baked into a picture; what a surface is made of comes in the alpha
// of its colour (the order of KINDS in tools/world3d/blocks/bake.py), and the pattern is drawn here from where it is.
export function surface(light, shared) {
  light.colorSpace = THREE.NoColorSpace
  light.flipY = false
  light.generateMipmaps = true
  light.minFilter = THREE.LinearMipmapLinearFilter
  light.anisotropy = 4
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { ...shared, uLight: { value: light } },
    vertexShader: `
      attribute vec4 color;
      varying vec2 vL; varying vec3 vC; varying vec3 vP; varying vec3 vN; varying float vK;
      void main() {
        vL = uv; vC = pow(color.rgb, vec3(2.2)); vK = floor(color.a * 255. + .5); vN = normal;
        vec4 w = modelMatrix * vec4(position, 1.);
        vP = w.xyz;
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: `
      uniform sampler2D uLight, uMirror; uniform vec2 uSize; uniform float uFlip, uTime, uDim, uNear; uniform vec4 uFocus; uniform vec3 uEdge;
      varying vec2 vL; varying vec3 vC; varying vec3 vP; varying vec3 vN; varying float vK;
      float h2(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
      float n2(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
        return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
      // courses of bricks, tiles or stones: x = shade of this one, y = how much of a joint
      vec2 course(vec2 p, vec2 size, float joint) {
        vec2 q = p / size; float row = floor(q.y); q.x += mod(row, 2.) * .5;
        vec2 f = fract(q), w = fwidth(p / size) + .0001;
        vec2 e = min(f, 1. - f) * size;
        float line = 1. - smoothstep(0., joint + max(w.x * size.x, w.y * size.y), min(e.x, e.y));
        float far = clamp(max(w.x, w.y) * 1.6 - .25, 0., 1.);
        return mix(vec2(h2(floor(q)), line), vec2(.5, .12), far);
      }
      // rooms behind big glass, drawn from where on the wall this is
      vec3 room(float k, vec2 p, float y) {
        vec3 warm = vC * (.75 + .25 * n2(p * .4));
        if (k < 14.5) {                                      // library: shelves of books, a green lamp here and there
          float f = y < 4.3 ? y - .2 : mod(y - 4.8, 3.1);
          float lit = smoothstep(2.4, 3.1, f) * .9 + .32;
          float bay = fract(p.x / 2.6), shelf = fract(f / .52);
          vec3 book = mix(vec3(.19, .07, .04), vec3(.07, .08, .10), h2(floor(vec2(p.x * 7., f / .52)))) * (.5 + .8 * h2(floor(vec2(p.x * 7., f / .52)) + 9.));
          float in_ = step(.07, bay) * step(bay, .93) * step(.12, shelf) * step(f, 2.6) * step(.32, h2(vec2(floor(p.x / 2.6), floor(y / 3.9))));
          vec3 o = mix(warm * lit, book * (.5 + lit), in_);
          vec2 l = vec2((fract(p.x / 1.7) - .5) * 1.7, f - 1.05);
          o += vec3(.10, .75, .28) * smoothstep(.26, .1, length(l * vec2(.8, 1.5))) * step(.4, h2(vec2(floor(p.x / 1.7), floor(y / 3.9) + 3.)));
          return o + vec3(1., .72, .4) * smoothstep(.12, .0, abs(f - 2.85)) * step(.3, fract(p.x / 2.2)) * .7;
        }
        if (k < 15.5) {                                      // cafe: a dark counter, bottles, a chalkboard, hanging lamps
          vec3 o = warm * (.42 + .4 * smoothstep(.6, 3., y));
          o = mix(o, vec3(.05, .055, .06), step(1.9, y) * step(y, 2.8) * step(.35, fract(p.x / 6.5)) * step(fract(p.x / 6.5), .75));
          float bottles = step(1.35, y) * step(y, 1.4 + .35 * h2(vec2(floor(p.x * 5.), 4.)));
          o = mix(o, vec3(.12, .07, .04), bottles);
          o = mix(o, vec3(.10, .06, .04), step(y, 1.3));
          return o + vec3(1., .62, .28) * 1.6 * smoothstep(.34, .05, length(vec2((fract(p.x / 2.1) - .5) * 2.1, y - 2.75)));
        }
        vec3 o = warm * (.4 + .25 * smoothstep(1., 5., y));  // food court: two bright counters behind dark tables
        float stall = step(2.2, y) * step(y, 3.5) * step(.12, fract(p.x / 6.)) ;
        o = mix(o, vec3(1., .74, .46) * (.7 + .5 * h2(floor(vec2(p.x * 2.2, y * 3.)))), stall);
        o = mix(o, vec3(.07, .055, .055), step(y, 1.75) * step(.22, fract(p.x / 1.5)));
        return o + vec3(1., .7, .4) * smoothstep(.3, .05, length(vec2((fract(p.x / 2.6) - .5) * 2.6, y - 4.6)));
      }
      void main() {
        float y = uFlip > 0. ? -vP.y : vP.y;
        if (uFlip > 0. && y < .12) discard;
        vec2 edge = abs(vP.xz) - uEdge.xy + uEdge.z;       // the roads end where the rounded base does
        if (length(max(edge, 0.)) > uEdge.z) discard;
        // buildings between you and what you are looking at thin out, so you never look into a wall
        float away = distance(cameraPosition, vec3(vP.x, vP.y, vP.z));
        if (uFlip < .5 && y > 1.2 && away < uNear * smoothstep(uNear * .2, uNear, away) + uNear * .25 &&
            fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))) > smoothstep(uNear * .55, uNear, away)) discard;
        vec3 lamp = texture2D(uLight, vL).rgb; lamp = lamp * lamp * 4.;
        vec3 N = normalize(vN);
        vec3 c = vC;
        // a flat way of laying a pattern on any wall or roof
        vec2 wall = vec2(abs(N.x) > abs(N.z) ? vP.z : vP.x, y);
        float slope = max(.25, sqrt(1. - N.y * N.y));
        vec2 roof = vec2(abs(N.x) > abs(N.z) ? vP.z : vP.x, y / slope);
        float shine = 0.;
        if (vK < .5) { c *= .94 + .12 * n2(vP.xz * 1.7 + y); }
        else if (vK < 2.5) {
          vec2 t = course(roof, vK < 1.5 ? vec2(.34, .42) : vec2(.5, .34), .03);
          c *= (.74 + .5 * t.x) * (1. - .55 * t.y) * (.85 + .3 * n2(vP.xz * .5)); shine = .22;
        }
        else if (vK < 3.5) { vec2 t = course(wall, vec2(.46, .16), .018); c *= (.8 + .4 * t.x) * (1. - .3 * t.y); }
        else if (vK < 4.5) { vec2 t = course(vP.xz, vec2(1.2, .8), .03); c *= (.86 + .28 * t.x) * (1. - .35 * t.y); shine = .4; }
        else if (vK < 5.5) { c *= .72 + .36 * n2(vP.xz * 2.6) + .22 * n2(vP.xz * .22); }
        else if (vK < 6.5) { vec3 q = floor(vP * 4.6 + n2(vP.xz * 5.) * .8); c *= .62 + .72 * h2(q.xz + q.y * 7.1) ; }
        else if (vK < 7.5) { c *= .84 + .3 * n2(vP.xz * 1.1); shine = .75; }
        else if (vK < 8.5) { shine = 1.; }
        else if (vK < 9.5) { float f = fract((abs(N.y) > .5 ? vP.x : wall.x) * 3.2); c *= .8 + .3 * h2(vec2(floor((abs(N.y) > .5 ? vP.x : wall.x) * 3.2), 1.)) - .25 * smoothstep(.9, 1., f); }
        else if (vK < 10.5) { vec2 t = course(wall, vec2(1.1, .5), .025); c *= (.8 + .4 * t.x) * (1. - .3 * t.y); }
        vec3 o = c * lamp;
        if (vK > 13.5) o = room(vK, wall, y);
        else if (vK > 12.5) o = vC * 1.7;
        else if (vK > 11.5) {
          // lit windows are not one flat colour: a ceiling light, curtains at the sides, dark shapes low down
          vec2 g = wall * vec2(.31, .34);
          o = vC * (.62 + .42 * n2(g * 2.1 + 3.) - .34 * smoothstep(.5, .75, n2(g * vec2(9., 4.) + 11.)));
        }
        vec3 V = normalize(cameraPosition - vec3(vP.x, uFlip > 0. ? y : vP.y, vP.z));
        float fr = pow(1. - clamp(abs(dot(N, V)), 0., 1.), 4.);
        if (vK > 10.5 && vK < 11.5) o = o * .6 + vec3(.16, .18, .25) * (.12 + .7 * fr) + vec3(.05, .055, .07) * n2(wall * .8);
        if (shine > 0. && uFlip < .5) {
          if (N.y > .9 && y < .3) {   // wet ground: what stands on it, upside down and broken by puddles
            float pud = smoothstep(.35, .75, n2(vP.xz * .16) * .65 + n2(vP.xz * .7) * .35);
            vec2 wob = (vec2(n2(vP.xz * 2.2 + uTime * .3), n2(vP.xz * 2.2 + 40. - uTime * .3)) - .5) * .0045 * (1.2 - pud);
            vec2 s = gl_FragCoord.xy / uSize + wob;
            vec3 m = vec3(0.);
            for (int i = 0; i < 9; i++) m += texture2D(uMirror, s + vec2(0., (float(i) - 4.) * .004 * (1.25 - pud))).rgb;
            o = mix(o, o * .7 + m / 9. * 1.15, shine * (.22 + .4 * pud + .5 * fr) * mix(1., .45, smoothstep(.45, .85, V.y)));
          } else o += vec3(.3, .33, .46) * fr * shine * .5;
        }
        vec2 out_ = abs(vP.xz - uFocus.xy) - uFocus.zw;
        float beyond = smoothstep(1., 11., length(max(out_, 0.)));
        o = mix(o, vec3(dot(o, vec3(.3, .5, .2))) * vec3(.2, .2, .26), uDim * beyond * .72);
        gl_FragColor = vec4(o, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  })
}
