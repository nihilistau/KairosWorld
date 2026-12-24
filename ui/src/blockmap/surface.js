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
          vec3 book = mix(vec3(.12, .034, .02), vec3(.03, .036, .05), h2(floor(vec2(p.x * 7., f / .52)))) * (.5 + .8 * h2(floor(vec2(p.x * 7., f / .52)) + 9.));
          float in_ = step(.07, bay) * step(bay, .93) * step(.12, shelf) * step(f, 2.6) * step(.32, h2(vec2(floor(p.x / 2.6), floor(y / 3.9))));
          vec3 o = mix(warm * lit, book * (.5 + lit), in_);
          o = mix(o, vec3(.022, .012, .008), step(f, .72) * step(.18, fract(p.x / 3.4)));     // long dark tables
          vec2 l = vec2((fract(p.x / 1.7) - .5) * 1.7, f - .98);
          float on = step(.4, h2(vec2(floor(p.x / 1.7), floor(y / 3.9) + 3.)));
          o = mix(o, vec3(.02, .34, .12), on * step(abs(l.x), .2 - max(l.y, 0.) * .7) * step(abs(l.y), .09));
          o += vec3(.9, .8, .4) * on * smoothstep(.3, .0, length((l + vec2(0., .16)) * vec2(.7, 1.6))) * .5;
          return o + vec3(1., .72, .4) * smoothstep(.12, .0, abs(f - 2.85)) * step(.3, fract(p.x / 2.2)) * .7;
        }
        if (k < 15.5) {                                      // cafe: a dark counter, bottles, a chalkboard, hanging lamps
          vec3 o = warm * (.42 + .4 * smoothstep(.6, 3., y));
          vec2 b = vec2(fract(p.x / 6.5) * 6.5 - 3.6, y - 2.35);
          o = mix(o, vec3(.012, .013, .014) + .1 * step(.62, n2(p * vec2(9., 14.))) * step(.45, fract(y * 5.)), step(abs(b.x), 1.25) * step(abs(b.y), .42));
          float bottles = step(1.35, y) * step(y, 1.4 + .35 * h2(vec2(floor(p.x * 5.), 4.)));
          o = mix(o, vec3(.05, .024, .012) * (.6 + h2(vec2(floor(p.x * 5.), 9.))), bottles);
          o = mix(o, vec3(.034, .019, .012) * (.8 + .4 * step(.08, fract(p.x * 1.4))), step(y, 1.28));
          return o + vec3(1., .62, .28) * 1.3 * smoothstep(.3, .05, length(vec2((fract(p.x / 2.1) - .5) * 2.1, y - 2.8)));
        }
        if (k < 16.5) {                                      // food court: lit counters under bright signs, dark tables and chairs in front
          float at = fract(p.x / 5.2) * 5.2 - 2.6, n = floor(p.x / 5.2), in_ = step(abs(at), 2.25);
          vec3 o = warm * (.16 + .16 * smoothstep(1., 5., y));
          vec3 sign = h2(vec2(n, 8.)) < .5 ? vec3(1., .24, .32) : vec3(1., .6, .25);
          o = mix(o, warm * 1.5 * (.75 + .25 * smoothstep(1.4, 3.2, y)), in_ * step(1.35, y) * step(y, 3.2));
          vec2 menu = vec2(fract((at + 2.25) / .9), (y - 2.62) / .42);
          o = mix(o, vec3(1.1, .85, .6) * (.55 + .45 * step(.5, fract(menu.x * 3.))), in_ * step(.12, menu.x) * step(menu.x, .88) * step(0., menu.y) * step(menu.y, 1.));
          float pan = h2(vec2(floor(p.x * 3.), n));
          o = mix(o, vec3(.035, .018, .012) * (1. + pan), in_ * step(1.35, y) * step(y, 1.45 + .42 * pan));
          o = mix(o, vec3(.012, .010, .012), step(3.25, y) * step(y, 4.05) * in_);
          o += sign * 1.1 * in_ * step(abs(at), 1.2) * step(abs(y - 3.65), .17) * step(.3, h2(vec2(floor(p.x * 11.), n + 2.)));
          float table = step(abs(y - 1.08), .05) * step(.14, fract(p.x / 1.6)) + step(y, 1.08) * step(abs(fract(p.x / 1.6) - .57), .04);
          float chair = step(y, 1.32) * step(abs(fract(p.x / .8 + .2) - .5), .16) * step(.55, y + .3 * h2(vec2(floor(p.x / .8 + .2), 2.)));
          o = mix(o, vec3(.016, .010, .009), clamp(table + chair, 0., 1.));
          return o + vec3(1., .7, .4) * smoothstep(.22, .04, length(vec2((fract(p.x / 2.6) - .5) * 2.6, y - 4.55)));
        }
        // a shop: a bright back wall under ceiling spots, and in front of it a rail of clothes or shelves of goods
        float top = k > 18.5 ? 4.0 : 2.4;                    // the mall's windows are taller
        p.x *= 2.4 / top * 1.15; y *= 2.4 / top;
        float cell = floor(p.x / 2.05), pick = h2(vec2(cell, 5.));
        float x = fract(p.x / 2.05) * 2.05 - 1.02, spot = (fract(p.x / 1.02) - .5) * 1.02;
        vec3 o = warm * (.60 + .32 * smoothstep(.4, 2.2, y) + .22 * smoothstep(.6, 0., abs(spot)) * smoothstep(1.0, 2.2, y));
        o = mix(o, warm * .42, step(y, .42));
        o = mix(o, warm * .30, step(2.28, y));
        if (pick < .62) {
          float g = floor(p.x / .17), len = .65 + .5 * h2(vec2(g, 1.)), wide = .33 + .12 * h2(vec2(g, 7.));
          float hang = step(abs(x), .86) * step(y, 1.78) * step(1.78 - len, y) * step(abs(fract(p.x / .17) - .5), wide);
          float dye = h2(vec2(g, 3.));
          vec3 cloth = (dye < .3 ? vec3(.30, .24, .19) : dye < .55 ? vec3(.10, .035, .035) : dye < .75 ? vec3(.045, .05, .08) : vec3(.022)) * (.7 + .6 * h2(vec2(g, 2.)));
          o = mix(o, cloth, hang);
          o = mix(o, vec3(.02), step(abs(x), .94) * step(abs(y - 1.81), .025));
          o = mix(o, vec3(.02), step(abs(abs(x) - .93), .02) * step(y, 1.81));
        } else {
          float row = floor((y - .42) / .46), shelf = fract((y - .42) / .46), g = floor(p.x / .19);
          float goods = step(abs(x), .9) * step(.42, y) * step(y, 1.8) * step(shelf, .35 + .4 * h2(vec2(g, row))) * step(.12, fract(p.x / .19));
          vec3 thing = mix(vec3(.30, .16, .09), vec3(.10, .11, .15), h2(vec2(g, row + 4.)));
          o = mix(o, thing, goods);
          o = mix(o, vec3(.05, .035, .03), step(abs(x), .95) * step(.42, y) * step(y, 1.82) * step(.92, shelf));
        }
        return o + vec3(1., .82, .6) * smoothstep(.09, .03, length(vec2(spot, (y - 2.24) * 1.6)));
      }
      void main() {
        float y = uFlip > 0. ? -vP.y : vP.y;
        if (uFlip > 0. && y < .12) discard;
        vec2 edge = abs(vP.xz) - uEdge.xy + uEdge.z;       // the roads end where the rounded base does
        if (length(max(edge, 0.)) > uEdge.z) discard;
        // buildings between you and what you are looking at thin out, so you never look into a wall
        float away = distance(cameraPosition, vec3(vP.x, vP.y, vP.z));
        if (uFlip < .5 && y > 1.2 && away < uNear &&
            fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))) > smoothstep(uNear * .86, uNear, away)) discard;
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
        else if (vK < 5.5) {                                  // lawn: worn and lush patches, tufts, and close by the blades
          vec2 w = fwidth(vP.xz); float px = max(w.x, w.y);
          c *= .70 + .34 * n2(vP.xz * 2.6) + .3 * n2(vP.xz * .22);
          float fine = clamp(1.3 - px * 11., 0., 1.);
          c *= 1. + fine * (.9 * n2(vP.xz * vec2(16., 9.)) * n2(vP.xz * 23. + 7.) - .22) + clamp(1.3 - px * 4., 0., 1.) * .4 * (n2(vP.xz * 6.) - .5);
        }
        else if (vK < 6.5) { vec3 q = floor(vP * 4.6 + n2(vP.xz * 5.) * .8); c *= (.5 + .8 * h2(q.xz + q.y * 7.1)) * (.75 + .5 * n2(vP.xz * 2.2 + y)); }
        else if (vK < 7.5) { c *= .84 + .3 * n2(vP.xz * 1.1); shine = .75; }
        else if (vK < 8.5) { shine = 1.; }
        else if (vK < 9.5) { float f = fract((abs(N.y) > .5 ? vP.x : wall.x) * 3.2); c *= .8 + .3 * h2(vec2(floor((abs(N.y) > .5 ? vP.x : wall.x) * 3.2), 1.)) - .25 * smoothstep(.9, 1., f); }
        else if (vK < 10.5) { vec2 t = course(wall, vec2(1.1, .5), .025); c *= (.8 + .4 * t.x) * (1. - .3 * t.y); }
        else if (vK > 17.5 && vK < 18.5) { c *= .84 + .3 * n2(vP.xz * 1.1); shine = .38; }
        vec3 o = c * lamp;
        if ((vK > 13.5 && vK < 17.5) || vK > 18.5) o = room(vK, wall, y);
        else if (vK > 12.5 && vK < 13.5) o = vC * (uFlip > .5 && vC.r > vC.b * 2. ? 5. : 1.7);     // a lamp leaves a long bright streak on wet ground
        else if (vK > 11.5 && vK < 12.5) {
          // lit windows are not one flat colour: a ceiling light, curtains at the sides, dark shapes low down
          vec2 g = wall * vec2(.31, .34);
          o = vC * (.62 + .42 * n2(g * 2.1 + 3.) - .16 * smoothstep(.45, .8, n2(g * vec2(9., 4.) + 11.)));
        }
        vec3 V = normalize(cameraPosition - vec3(vP.x, uFlip > 0. ? y : vP.y, vP.z));
        float fr = pow(1. - clamp(abs(dot(N, V)), 0., 1.), 4.);
        if (vK > 10.5 && vK < 11.5) o = o * .6 + vec3(.16, .18, .25) * (.12 + .7 * fr) + vec3(.05, .055, .07) * n2(wall * .8);
        if (shine > 0. && uFlip < .5) {
          if (N.y > .9 && y < .3) {   // wet ground: what stands on it, upside down and broken by puddles
            float pud = smoothstep(.35, .75, n2(vP.xz * .16) * .65 + n2(vP.xz * .7) * .35);
            vec2 wob = (vec2(n2(vP.xz * 2.2 + uTime * .3), n2(vP.xz * 2.2 + 40. - uTime * .3)) - .5) * .0045 * (1.2 - pud);
            vec2 s = gl_FragCoord.xy / uSize + wob;
            // drawn out up and down, more where the ground is only damp; every pixel starts elsewhere so it shows no steps
            float start = fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))), far = mix(.075, .018, pud), sum = 0.;
            vec3 m = vec3(0.);
            for (int i = 0; i < 14; i++) {
              float t = (float(i) + start) / 7. - 1., k = exp(-t * t * 2.5);
              m += min(texture2D(uMirror, s + vec2(0., t * far)).rgb, 4.) * k; sum += k;
            }
            m /= sum;
            // rings where drops fall into the puddles, close by
            vec2 q = vP.xz * 1.7, id = floor(q); float age = fract(uTime * .9 + h2(id)), near = clamp(1.4 - max(fwidth(q.x), fwidth(q.y)) * 22., 0., 1.);
            float ring = abs(length(fract(q) - .3 - .4 * vec2(h2(id + 3.), h2(id + 8.))) - age * .3);
            m += (m * .8 + vec3(.03, .034, .05)) * smoothstep(.03, .0, ring) * (1. - age) * near * pud;
            m /= max(1., max(m.r, max(m.g, m.b)));
            o = mix(o, o * .7 + m * 1.15, shine * (.22 + .4 * pud + .5 * fr) * mix(1., .5, smoothstep(.45, .85, V.y)));
          } else o += vec3(.3, .33, .46) * fr * shine * .5;
        }
        vec2 out_ = abs(vP.xz - uFocus.xy) - uFocus.zw;
        float beyond = smoothstep(1., 11., length(max(out_, 0.)));
        o = mix(o, vec3(dot(o, vec3(.3, .5, .2))) * vec3(.2, .2, .26), uDim * beyond * .72);
        gl_FragColor = vec4(o, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        if (uFlip < .5) gl_FragColor.rgb = mix(vec3(dot(gl_FragColor.rgb, vec3(.3, .59, .11))), gl_FragColor.rgb, 1.18);
      }`,
  })
}
