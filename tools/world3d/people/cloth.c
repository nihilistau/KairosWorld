// Cloth on a moving body: position-based, small steps. Compiled on first use by tailor.py.
#include <math.h>
#include <stdlib.h>
#include <string.h>

typedef float f;
typedef struct { int i, j; f L, pull, push; } Link;

static inline f len(const f *a) { return sqrtf(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]); }

// n cloth points x; links between them; body points B (and normals N) for every frame, `near` K of them per
// cloth point; H the cloth as the skeleton alone would carry it, pulled toward by `hold`.
// moves frames of motion, then `rest` frames standing still. seat: y, z0, z1 of a flat seat (y < -5: none).
void settle(int n, f *x, int m, const Link *l, int moves, int rest, int nb, const f *B, const f *N, int K, const int *near,
            const f *thick, const f *hold, const f *H, const f *flat, int sub, int iters, f gravity, f cling, f damp, f grip, f self, const f *seat) {
  f *v = calloc(3 * n, sizeof(f)), *old = malloc(3 * n * sizeof(f));
  f *plane = calloc(4 * n, sizeof(f)), *drag = calloc(3 * n, sizeof(f));
  int cells = 1 << 17, *headc = malloc(cells * sizeof(int)), *next = malloc(n * sizeof(int));
  f dt = 1.f / 60 / sub, vmax = 1.5f;
  for (int fr = 0; fr < moves + rest; fr++) {
    int a = fr < moves ? fr : moves - 1, b = fr + 1 < moves ? fr + 1 : moves - 1;
    const f *Ba = B + 3L * nb * a, *Bb = B + 3L * nb * b, *Na = N + 3L * nb * a, *Nb = N + 3L * nb * b, *Ha = H + 3L * n * a, *Hb = H + 3L * n * b;
    for (int s = 0; s < sub; s++) {
      f t = (s + 1.f) / sub;
      memcpy(old, x, 3 * n * sizeof(f));
      for (int i = 0; i < n; i++) {
        f *w = v + 3 * i, sp;
        w[1] -= gravity * dt;
        if (plane[4 * i + 3] > -1e8f) for (int k = 0; k < 3; k++) w[k] -= cling * dt * plane[4 * i + k];      // the air outside presses it in
        for (int k = 0; k < 3; k++) w[k] *= damp;
        sp = len(w); if (sp > vmax) for (int k = 0; k < 3; k++) w[k] *= vmax / sp;
        for (int k = 0; k < 3; k++) {
          drag[3 * i + k] = (Hb[3 * i + k] - Ha[3 * i + k]) / sub * 0.92f;      // carried along while the body moves
          old[3 * i + k] = x[3 * i + k] += drag[3 * i + k]; x[3 * i + k] += w[k] * dt;
        }
      }
      // the skin under each point, as a plane blended from the body points near it
      for (int i = 0; i < n; i++) {
        f p[3] = {0, 0, 0}, q[3] = {0, 0, 0}, W = 0, best = 1e9;
        for (int k = 0; k < K; k++) {
          int j = near[i * K + k]; f c[3], d2 = 0;
          for (int e = 0; e < 3; e++) { c[e] = Ba[3 * j + e] * (1 - t) + Bb[3 * j + e] * t; d2 += (x[3 * i + e] - c[e]) * (x[3 * i + e] - c[e]); }
          f g = 1 / (d2 + 2e-5f); g *= g; W += g; if (d2 < best) best = d2;
          for (int e = 0; e < 3; e++) { p[e] += g * c[e]; q[e] += g * (Na[3 * j + e] * (1 - t) + Nb[3 * j + e] * t); }
        }
        f nl = len(q) + 1e-9f, off = 0;
        for (int e = 0; e < 3; e++) { q[e] /= nl; off += q[e] * p[e] / W; plane[4 * i + e] = q[e]; }
        plane[4 * i + 3] = best < 0.09f * 0.09f ? off : -1e9f;
      }
      if (self > 0 && s % 2 == 0) {      // cloth against cloth
        memset(headc, -1, cells * sizeof(int)); f c = 1 / self;
#define CELL(a, b, d) ((unsigned)((a) * 73856093 ^ (b) * 19349663 ^ (d) * 83492791) & (cells - 1))
        for (int i = 0; i < n; i++) {
          int h = CELL((int)floorf(x[3 * i] * c), (int)floorf(x[3 * i + 1] * c), (int)floorf(x[3 * i + 2] * c));
          next[i] = headc[h]; headc[h] = i;
        }
        for (int i = 0; i < n; i++) {
          int u = floorf(x[3 * i] * c), w = floorf(x[3 * i + 1] * c), z = floorf(x[3 * i + 2] * c);
          for (int o = 0; o < 27; o++)
            for (int j = headc[CELL(u + o % 3 - 1, w + o / 3 % 3 - 1, z + o / 9 - 1)]; j >= 0; j = next[j]) {
              if (j <= i) continue;
              f d[3], g[3]; for (int e = 0; e < 3; e++) { d[e] = x[3 * j + e] - x[3 * i + e]; g[e] = flat[3 * j + e] - flat[3 * i + e]; }
              f r = len(d); if (r >= self || r < 1e-6f || len(g) < self * 2.4f) continue;
              f k = (self - r) / r * 0.25f;
              for (int e = 0; e < 3; e++) { x[3 * j + e] += d[e] * k; x[3 * i + e] -= d[e] * k; }
            }
        }
      }
      for (int it = 0; it < iters; it++) {
        for (int e = 0; e < m; e++) {
          const Link *q = l + ((s + it) % 2 ? m - 1 - e : e);
          f *p0 = x + 3 * q->i, *p1 = x + 3 * q->j, d[3] = {p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]};
          f r = len(d) + 1e-9f, dl = r - q->L, k = (dl > 0 ? q->pull : q->push);
          if (k == 0) continue;
          k *= dl / r * 0.5f;
          for (int c = 0; c < 3; c++) { p0[c] += d[c] * k; p1[c] -= d[c] * k; }
        }
        for (int i = 0; i < n; i++) {
          f *p = x + 3 * i, *q = plane + 4 * i, h = p[0] * q[0] + p[1] * q[1] + p[2] * q[2] - q[3], need = thick[i] - h;
          if (q[3] > -1e8f && need > 0) {
            if (need > 0.03f) need = 0.03f;
            for (int c = 0; c < 3; c++) p[c] += q[c] * need;
f g[3], along = 0, r;                      // friction: sliding is held back as hard as it is pressed
            for (int c = 0; c < 3; c++) { g[c] = old[3 * i + c] - p[c]; along += g[c] * q[c]; }
            for (int c = 0; c < 3; c++) g[c] -= along * q[c];
            r = len(g) + 1e-9f; r = grip * need / r; if (r > 1) r = 1;
            for (int c = 0; c < 3; c++) p[c] += g[c] * r;
          }
          if (seat[0] > -5 && p[1] < seat[0] && p[2] > seat[1] && p[2] < seat[2]) p[1] = seat[0];
          if (hold[i] > 0) for (int c = 0; c < 3; c++) p[c] += (Ha[3 * i + c] * (1 - t) + Hb[3 * i + c] * t - p[c]) * hold[i];
        }
      }
      for (int i = 0; i < 3 * n; i++) v[i] = (x[i] - old[i]) / dt;
    }
  }
  free(v); free(old); free(plane); free(drag); free(headc); free(next);
}

// How open each point is to the light: rays against the points around it would be slow, so cloth uses the
// height field of its own neighbours: for each point, the mean rise of nearby cloth above its tangent plane.
void hollow(int n, const f *x, const f *nn, int K, const int *near, f *out) {
  for (int i = 0; i < n; i++) {
    f s = 0;
    for (int k = 0; k < K; k++) {
      const f *a = x + 3 * i, *b = x + 3 * near[i * K + k], *q = nn + 3 * i; f d[3] = {b[0] - a[0], b[1] - a[1], b[2] - a[2]}, r = len(d) + 1e-9f;
      f u = (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) / r; s += u > 0 ? u : 0.35f * u;
    }
    out[i] = s / K;
  }
}
