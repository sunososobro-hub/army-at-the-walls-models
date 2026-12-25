#!/usr/bin/env python3
"""Lotus throne of taiwan/realistic (near and mid), made from scratch: eight-sided foot with mouldings, a ring of turned-down petals, three rows of rising petals, seed-pod top.
python3 tools/temple/throne.py [output folder].  The top (y 1.40, radius .93) carries the statue and stays where it was. write() is also used by ridge.py."""
import io, json, math, os, struct, sys
import numpy as np
from PIL import Image

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/taiwan/realistic/temple')
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

class Mesh:
    """position, normal, uv, colour; every grid is smooth inside itself"""
    def __init__(self): self.V, self.I, self.n = [], [], 0
    def add(self, P, N, UV, C, F):
        P, N, UV = (np.asarray(a, float).reshape(-1, k) for a, k in ((P, 3), (N, 3), (UV, 2))); C = np.broadcast_to(np.asarray(C, float).reshape(-1, 3), P.shape); N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        self.V.append(np.c_[P, N, UV, C]); self.I.append(np.asarray(F, int).reshape(-1, 3) + self.n); self.n += len(P)
    def grid(self, P, UV, C, flip=False, loop=False, N=None):
        """rows x columns; column direction x row direction faces out. loop: last column repeats the first"""
        P = np.asarray(P, float); R, K = P.shape[:2]; F = []
        for i in range(R - 1):
            for k in range(K - 1): a, b, c, d = i * K + k, i * K + k + 1, (i + 1) * K + k + 1, (i + 1) * K + k; F += [(a, b, c), (a, c, d)] if (i + k) % 2 else [(a, b, d), (b, c, d)]
        F = np.array(F); F = F[:, ::-1] if flip else F; Q = P.reshape(-1, 3); fn = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); ok = np.linalg.norm(fn, axis=1) > 1e-10; F, fn = F[ok], fn[ok]
        if N is None:                                          # corners at the same place share a normal
            key = {}; ix = np.array([key.setdefault(tuple(np.round(q * 2e4).astype(int)), len(key)) for q in Q]); A = np.zeros((len(key), 3))
            for k in range(3): np.add.at(A, ix[F[:, k]], fn)
            N = A[ix]
        C = np.asarray(C, float); C = np.broadcast_to(C, (R, K, 3)) if C.ndim != 2 else np.repeat(C[:, None], K, 1); self.add(P, N, UV, C, F)
    def done(self):
        V, I = np.vstack(self.V), np.vstack(self.I); u, inv = np.unique(np.round(V, 5), axis=0, return_inverse=True); I = inv.reshape(-1)[I]; I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
        order = np.unique(I); re = np.full(len(u), -1); re[order] = np.arange(len(order)); return u[order], re[I]

def write(src, dst, meshes, pics):
    """same nodes, materials, samplers and vertex attributes as src; meshes {node: Mesh}; pics {image number: jpeg}. A material whose colour picture is new loses its old repeat"""
    d = open(src, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); B = d[28 + n:]; out, views, acc, tris, lo, hi = b'', [], [], 0, [], []
    def put(b, tgt=None):
        nonlocal out; views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(b), **({'target': tgt} if tgt else {})}); out += b + b'\0' * (-len(b) % 4); return len(views) - 1
    def arr(A, ct, ty, tgt=34962, **k): acc.append({'type': ty, 'componentType': ct, 'count': len(A), 'bufferView': put(A.tobytes(), tgt), **k}); return len(acc) - 1
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        p = j['meshes'][nd['mesh']]['primitives'][0]; V, I = meshes[nd['name']].done(); X = V[:, :3].astype(np.float32); f = lambda A: A.astype(np.float32); assert len(V) < 65536
        c = np.round(np.clip(np.c_[V[:, 8:11], np.ones(len(V))], 0, 1) * 65535).astype(np.uint16)
        p['attributes'] = {'POSITION': arr(X, 5126, 'VEC3', min=X.min(0).tolist(), max=X.max(0).tolist()), 'NORMAL': arr(f(V[:, 3:6]), 5126, 'VEC3'), 'TEXCOORD_0': arr(f(V[:, 6:8]), 5126, 'VEC2'), 'COLOR_0': arr(c, 5123, 'VEC4', normalized=True)}
        p['indices'] = arr(I.reshape(-1).astype(np.uint16), 5123, 'SCALAR', 34963); tris += len(I); lo.append(X.min(0)); hi.append(X.max(0))
    for m in j['materials']:
        for t in (m['pbrMetallicRoughness']['baseColorTexture'], m['normalTexture']):
            if j['textures'][t['index']]['source'] in pics: t.pop('extensions', None)
    if 'KHR_texture_transform' not in json.dumps(j['materials']): [j.pop(k, None) for k in ('extensionsUsed', 'extensionsRequired')]
    for i, im in enumerate(j['images']): v = j['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0); im['bufferView'] = put(pics.get(i) or B[o:o + v['byteLength']])
    j['accessors'], j['bufferViews'], j['buffers'] = acc, views, [{'byteLength': len(out)}]; s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(dst, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + out)
    print(os.path.basename(dst), tris, 'triangles', os.path.getsize(dst), 'bytes, box', np.min(lo, 0).round(3), np.max(hi, 0).round(3))

# ---- pictures ----
def blur(A, r):
    for ax in (0, 1):
        for _ in range(2): C = np.cumsum(np.pad(A, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], 'edge'), ax); n = A.shape[ax]; A = (np.take(C, np.arange(n) + 2 * r + 1, ax) - np.take(C, np.arange(n), ax)) / (2 * r + 1)
    return A
def noise(h, w, cell, rng): return np.asarray(Image.fromarray(rng.random((max(2, h // cell), max(2, w // cell))).astype(np.float32)).resize((w, h), Image.BICUBIC)) - .5
def jpg(A, n, q): b = io.BytesIO(); Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)).resize((n, n), Image.LANCZOS).save(b, 'JPEG', quality=q, subsampling=0, optimize=True); return b.getvalue()
def normal(H, k):
    """H in pixels, k: how strong"""
    gy, gx = np.gradient(H * k); N = np.dstack([-gx, gy, np.ones_like(H)]); return N / np.linalg.norm(N, axis=2, keepdims=True)

M = 1024                                                       # the sheet: petal top left, seed pod top right, plain metal below it, carved panel along the bottom
PET, POD, PLAIN, BAND = (0, 0, .5, .75), (.5, 0, 1, .5), (.5, .5, 1, .75), (0, .75, 1, 1)
def cell(r): x0, y0, x1, y1 = [round(v * M) for v in r]; h, w = y1 - y0, x1 - x0; y, x = np.mgrid[0:h, 0:w]; return (slice(y0, y1), slice(x0, x1)), (x + .5) / w, (y + .5) / h
def uv(r, u, v, pad=.012): x0, y0, x1, y1 = r; return x0 + pad + (x1 - x0 - 2 * pad) * np.asarray(u), y0 + pad + (y1 - y0 - 2 * pad) * np.asarray(v)

def scroll(H, cx, cy, r, turn, s, w):
    """a tendril curling in on itself"""
    Y, X = np.mgrid[0:H.shape[0], 0:H.shape[1]]
    for t in np.linspace(0, 1, 90):
        a = turn + s * t * 8.2; rr = r * (1 - t) ** .8 + 2; x, y = cx + rr * math.cos(a), cy + rr * math.sin(a); b = w * (1.15 - .5 * t); H[:] = np.maximum(H, b * np.sqrt(np.clip(1 - ((X - x) ** 2 + (Y - y) ** 2) / b ** 2, 0, 1)))
def sheets():
    rng = np.random.default_rng(8); H = np.zeros((M, M)); K = np.ones((M, M))
    s, u, v = cell(PET); x = u * 2 - 1                          # u across the petal, v 0 at the tip
    vein = sum(np.exp(-((np.abs(x) - c * np.clip(v * 1.6 + .08, 0, 1)) / .022) ** 2) for c in (.24, .48, .72)); h = 5 * vein * sm(.0, .16, v) * sm(1, .7, v)
    h += 9 * np.exp(-(x / .05) ** 2) * sm(.02, .2, v)
    h += 13 * sm(.80, .93, np.abs(x))                          # rolled rim
    arch = .60 * np.sqrt(np.clip((v - .20) / .42, 1e-4, 1)) * (1 - .15 * sm(.6, 1, v)); e = (np.abs(x) - arch) * np.where(v < .62, .8, 1); inner = sm(.03, -.03, e)       # a second, smaller petal lies on the first
    h = h * (1 - inner * .35) + 9 * inner + 9 * np.exp(-(e / .035) ** 2) * sm(.17, .24, v); H[s] = h
    s, u, v = cell(POD); x, y = u * 2 - 1, v * 2 - 1; r = np.hypot(x, y); h = 8 * (sm(.80, .84, r) - sm(.92, .96, r)) + 5 * np.exp(-((r - .72) / .02) ** 2)
    for rr, n in ((0, 1), (.2, 6), (.40, 12), (.59, 18)):
        for k in range(n): a = 2 * math.pi * (k + rr) / n; q = np.hypot(x - rr * math.cos(a), y - rr * math.sin(a)); h = h - 7 * np.exp(-((q - .062) / .014) ** 2) + 5 * np.sqrt(np.clip(1 - (q / .05) ** 2, 0, 1))
    H[s] = h; s, u, v = cell(PLAIN); H[s] = blur(rng.random(u.shape) - .5, 5) * 14
    s, u, v = cell(BAND); h = np.zeros(u.shape); hh, ww = h.shape; e = np.minimum(np.minimum(u, 1 - u) * ww, np.minimum(v, 1 - v) * hh); c = hh / 2
    for i in (-1, 1):
        for cx, cy, r, t, d in ((.335, .47, 62, 2.9, 1), (.20, .56, 54, .3, -1), (.095, .47, 40, 2.7, 1)): X = cx if i < 0 else 1 - cx; scroll(h, X * ww, cy * hh, r, t if i < 0 else math.pi - t, d * (1 if i < 0 else -1), 13)
    q = np.hypot((u - .5) * ww, (v - .5) * hh); a = np.arctan2((v - .5) * hh, (u - .5) * ww); pr = 78 * (.80 + .20 * np.abs(np.cos(4 * a))); h = np.where(q < pr, 17 * np.sqrt(np.clip(1 - (q / pr) ** 2, 0, 1)) + 5 * np.abs(np.cos(4 * a)), h); h = np.maximum(h, 17 * np.sqrt(np.clip(1 - (q / 26) ** 2, 0, 1)) + 7 * (q < 26))
    h = np.where(e < 26, 12 * sm(26, 18, e) * sm(0, 6, e), h); H[s] = h
    N = normal(blur(H, 1), .62); cav = np.clip((H - blur(H, 9)) / 6, -1, 1); n = noise(M, M, 150, rng) * .5 + noise(M, M, 40, rng) * .35 + noise(M, M, 9, rng) * .2
    k = np.clip(.90 + .26 * cav + .16 * n, .15, 1); worn = np.clip(-cav * 1.2 + n * .5, 0, 1)[..., None]
    tone = lambda *c: np.array(c, float); C = k[..., None] * ((1 - worn * .6) * tone(255, 200, 126) + worn * .6 * tone(150, 82, 40)); return C, N * 127.5 + 127.5

# ---- shape ----
GOLD, BRONZE = np.array([.967, 1, .472]), np.array([.44, .43, .41])
def bez(p, t): a, b, c, d = map(np.array, p); t = np.asarray(t, float)[:, None]; return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * d
def petal(m, ang, spine, w, cup, col, nt, nu, back=0, full=.52, dark=.5):
    """spine: four (radius, height) from foot to tip; w half width; cup: how far the edges fall back; back: rows of the inside that show"""
    t = 1 - np.linspace(1, 0, nt + 1) ** 1.25; S = bez(spine, t); D = np.gradient(S, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; O = np.c_[D[:, 1], -D[:, 0]]    # outward
    O *= 1 if O[len(O) // 2, 0] > 0 or O[len(O) // 2, 1] > 0 else -1
    W = w * np.where(t < full, .62 + .38 * np.sin(np.clip(t / full, 0, 1) * math.pi / 2), np.sqrt(np.clip(1 - np.clip((t - full) / (1 - full), 0, 1) ** 1.6, 0, 1))); W[-1] = 0; x = np.linspace(-1, 1, nu + 1); x = np.sign(x) * np.abs(x) ** .85
    ro = np.array([math.sin(ang), 0, math.cos(ang)]); ri = np.array([math.cos(ang), 0, -math.sin(ang)])
    def sheet(rows, off, x=x):
        P = np.zeros((len(rows), len(x), 3))
        for a, i in enumerate(rows):
            for k in range(len(x)): fall = cup * (x[k] ** 2) * W[i] / w - .22 * cup * max(0, abs(x[k]) - .75) / .25 * W[i] / w; q = S[i] + O[i] * (off - fall); P[a, k] = ro * q[0] + ri * x[k] * W[i] + np.array([0, q[1], 0])
        return P
    s = dark + (1 - dark) * sm(0, .75, t); u, v = np.meshgrid(x * .5 + .5, 1 - t); U = np.dstack(uv(PET, u, v)); m.grid(sheet(range(nt + 1), 0), U, s[:, None] * col, flip=S[-1, 1] < S[0, 1])
    if back: r = list(range(nt - back, nt + 1)); m.grid(sheet(r, -.008, [-1, 0, 1]), np.dstack(uv(PLAIN, u, v))[r][:, [0, nu // 2, nu]], (s[r] * .62)[:, None] * col, flip=True)

def turned(m, prof, n, region, sides=0, col=None):
    """bands round the axis; prof (radius, height, shade, picture part or None); sides: eight flat faces instead of a round"""
    for (r0, y0, s0), (r1, y1, s1), reg in zip(prof[:-1], prof[1:], region):
        c = BRONZE if col is None else col; h = math.hypot(r1 - r0, y1 - y0)
        for i in range(sides or 1):
            a = [2 * math.pi * (i + k) / sides for k in (0, 1)] if sides else np.linspace(0, 2 * math.pi, n + 1); P = [[(r * math.sin(b), y, r * math.cos(b)) for b in a] for r, y in ((r0, y0), (r1, y1))]; K = len(a)
            if reg == 'band': U = np.dstack(uv(BAND, *np.meshgrid([0, 1], [1, 0]), pad=.004))
            else: g = np.linspace(0, 1, K); U = np.dstack(uv(PLAIN, *np.meshgrid(g * (1 if sides else 1), [(y0 * 2.3) % .6, (y0 * 2.3) % .6 + min(.4, h * 1.2)])))
            N = None
            if not sides: d = np.array([y1 - y0, r0 - r1]) / h; N = [[(d[0] * math.sin(b), d[1], d[0] * math.cos(b)) for b in a]] * 2
            m.grid(P, U, [np.array(c) * s0, np.array(c) * s1], N=N)

def throne(mid):
    m = Mesh(); R = 1.728; T = 2 * math.pi
    foot = [(R, 0, .55), (R, .075, 1), (1.700, .10, 1.15), (1.645, .115, .9), (1.625, .15, .6), (1.600, .165, .55), (1.600, .335, .75), (1.625, .35, .6), (1.665, .375, .9), (1.690, .395, 1.1), (1.690, .435, 1.15), (1.665, .455, 1.1), (1.38, .470, .5)]
    if mid: foot = [foot[i] for i in (0, 1, 3, 5, 6, 8, 10, 11, 12)]
    turned(m, foot, 0, ['band' if abs(a[0] - 1.6) < .001 and a[0] == b[0] else 'plain' for a, b in zip(foot[:-1], foot[1:])], 8)
    n = 16 if mid else 40                                      # gold string of beads lying on the foot, then the round neck
    rg, rr, c = 1.50, .034, .478; ks = 3 if mid else 6; P = [[((rg + rr * math.cos(b)) * math.sin(a), c + rr * 1.1 * math.sin(b), (rg + rr * math.cos(b)) * math.cos(a)) for a in np.linspace(0, T, n + 1)] for b in np.linspace(-1.2, math.pi + .6, ks)]
    m.grid(P, np.dstack(uv(PLAIN, *np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, .2, ks)))), GOLD)
    neck = [(1.42, .465, .35), (1.18, .56, .5), (1.10, .665, .6), (1.13, .70, 1), (1.12, .74, 1.0), (1.00, .77, .4), (.96, .95, .35)]; turned(m, [neck[i] for i in (0, 2, 4, 6)] if mid else neck, 18 if mid else 32, ['plain'] * 9)
    turned(m, [(.96, .95, .35), (.95, 1.33, .6), (.94, 1.385, 1), (.915, 1.40, 1.05)][::3 if mid else 1], 18 if mid else 36, ['plain'] * 9, col=GOLD)
    k = 18 if mid else 36; a = np.linspace(0, T, k + 1)[:-1]; P = np.c_[np.sin(a), a * 0, np.cos(a)] * .915 + (0, 1.40, 0); q = uv(POD, .5 + .49 * np.sin(a), .5 + .49 * np.cos(a)); cc = uv(POD, .5, .5); m.add(np.vstack([[0, 1.40, 0], P]), [(0, 1, 0)] * (k + 1), np.vstack([cc, np.c_[q]]), GOLD * .92, [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)])
    N = 16; g = lambda f, i: T * (i + f) / N; nt, nu = (4, 4) if mid else (6, 6)
    for i in range(N):
        petal(m, g(.5, i), [(1.08, .655), (1.22, .665), (1.36, .61), (1.475, .505)], .235, .055, BRONZE * 1.25, 2 if mid else 4, 2 if mid else 4, dark=.45)
        petal(m, g(0, i), [(1.03, .70), (1.23, .71), (1.33, .86), (1.40, 1.035)], .222, .075, GOLD, nt, nu, 3 if mid else 5)
        petal(m, g(.5, i), [(.98, .80), (1.15, .86), (1.20, 1.06), (1.245, 1.265)], .205, .065, BRONZE * 1.55, nt, nu, 3 if mid else 5)
        petal(m, g(0, i), [(.93, .98), (1.05, 1.08), (1.06, 1.33), (1.085, 1.552)], .185, .055, GOLD, nt, nu, 3 if mid else 5)
    return m

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else DIR; C, N = sheets()
    for n, mid, px, q in (('lotus_throne', 0, 512, (62, 74)), ('lotus_throne_mid', 1, 256, (62, 72))): s = f'{DIR}/{n}.glb'; write(s, f'{out}/{n}.glb', {'body_1': throne(mid)}, {1: jpg(C, px, q[0]), 2: jpg(N, px, q[1])})
if __name__ == '__main__': main()
