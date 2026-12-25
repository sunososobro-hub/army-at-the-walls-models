"""The valley's three big background pieces, second version (#103): slate cliff, stony bank, wooded hillside.
Cliff and bank: a fine height field made with numpy (shape, colour, roughness), cut down to three sizes, each baked on one seamless chart. Hillside: single crowns on a slope.
  python3 tools/offroad/valley_field.py <out folder> [slate_cliff|slate_bank|forest_slope]      needs bpy, opencv-python-headless, scipy
Space: glTF (x right, y up, front +z). The outer boxes are those of the first version, the games place them by hand."""
import bpy, cv2, json, math, os, struct, sys
import numpy as np
from scipy.ndimage import gaussian_filter as blur, map_coordinates

# ---------- numpy helpers ----------
def noise(P, seed=0):
    """gradient noise, about -1..1; P (..., 3)"""
    P = np.asarray(P, np.float32) + seed * 17.31; I = np.floor(P).astype(np.int64); F = (P - I).astype(np.float32); U = F * F * F * (F * (F * 6 - 15) + 10); out = 0
    for c in range(8):
        d = np.array([c & 1, c >> 1 & 1, c >> 2]); J = I + d; h = J[..., 0] * 374761393 + J[..., 1] * 668265263 + J[..., 2] * 2147483647 + seed * 1274126177; h = (h ^ h >> 13) * 1274126177 & 0xffffffff; h ^= h >> 16
        a = (h & 1023) * (2 * np.pi / 1024); z = ((h >> 10 & 1023) / 511.5 - 1); q = np.sqrt(np.maximum(0, 1 - z * z)); G = np.stack([q * np.cos(a), q * np.sin(a), z], -1).astype(np.float32); out = out + (G * (F - d)).sum(-1) * np.where(d, U, 1 - U).prod(-1)
    return out.astype(np.float32) * 1.5
def fbm(P, oct=4, gain=.5, seed=0): return sum(noise(np.asarray(P) * 2 ** o, seed + o) * gain ** o for o in range(oct))
def rnd(*k):
    """a fixed random number 0..1 for whole-number keys"""
    h = np.int64(1469598103)
    for v in k: h = (h ^ np.asarray(v, np.int64)) * 1099511627 & 0x7fffffffffff; h = h ^ h >> 21
    return (h & 0xffffff) / 0xffffff
step = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
def mix(a, b, f): return np.asarray(a) + (np.asarray(b) - np.asarray(a)) * np.asarray(f)[..., None]
def relax(D, k):
    """no step in the field steeper than k per cell: sharp jumps become slanted broken faces"""
    D = D.copy()
    for A in (D, D.T):
        for i in range(1, len(A)): np.minimum(A[i], A[i - 1] + k, out=A[i])
        for i in range(len(A) - 2, -1, -1): np.minimum(A[i], A[i + 1] + k, out=A[i])
    return D
def normals(P):
    n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)

# ---------- cliff and bank: high points, low points, colour, roughness (rows go up or, for the bank, away to the front) ----------
def beds(b, a, T, L, seed, wob):
    """slate broken into layers of thickness T across b and blocks of length L along a -> block value, layer value, place in layer, distances to the two kinds of gap"""
    e = np.cumsum(np.random.default_rng(seed).uniform(.45, 1.6, 900) * T); e -= e[450]; i = np.clip(np.searchsorted(e, b) - 1, 0, 898); f = (b - e[i]) / (e[i + 1] - e[i]); l = L * (.6 + .9 * rnd(i, seed, 1)); q = a / l + rnd(i, seed, 2) * 50 + wob; k = np.floor(q); g = q - k
    return rnd(i, k, seed), rnd(i, seed, 3), f, np.minimum(f, 1 - f) * (e[i + 1] - e[i]), np.minimum(g, 1 - g) * l
def slate_cliff():
    nx, ny = 1000, 640; X, V = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, ny)); o = np.zeros_like(X); R = lambda s, *q: np.stack([*q], -1) * s
    top = lambda x: 7.6 + 1.0 * noise(R(.42, x, o, o + 3), 5) + .85 * (rnd(np.floor(x / 1.7 + 9), 77) - .5) * 1.2; y0 = V * 8.6; x0 = X * 7
    half = 6.35 + .75 * noise(R(.5, y0, o, o + X * .01), 21 + 1) * 1.3 + .9 * (rnd(np.floor((y0 + np.sign(X) * 40) / 1.15), 31) - .5); half = blur(np.where(X < 0, half, np.roll(half, 90, 0)), (5, 0)); x = X * half; y = V * blur(top(x), (0, 6)) - .6 * (1 - V)
    w = R(.33, x, y, o); wob = .42 * noise(w, 2) + .10 * noise(R(1.3, x, y, o), 3); b = (y - x * .92) * .735 + wob; a = (y + x) * .707 + .25 * noise(R(.6, x, y, o), 4); jig = .22 * noise(R(1.9, x, y, o), 6)
    v1, l1, f1, d1, j1 = beds(b, a, 1.25, 3.6, 11, jig); v2, l2, f2, d2, j2 = beds(b, a, .40, 1.5, 12, jig); v3, l3, f3, d3, j3 = beds(b + .02 * noise(R(5, x, y, o), 7), a, .115, .75, 13, jig * 2)
    F = 1.25 * v1 + .50 * v2 * (.4 + v1) + .13 * v3 + .38 * (f1 - .5) + .12 * (f2 - .5) + .03 * (f3 - .5); F -= .30 * step(d1, .07, 0) * step(noise(R(.8, x, y, o), 8), -.5, .2) + .16 * step(j1, .05, 0) + .07 * step(d2, .03, 0)
    F = relax(F, 2.4 * 14 / nx); big = 1.15 * noise(R(.24, x, y, o + 2), 9) + .5 * noise(R(.6, x, y, o + 5), 10); fine = .045 * fbm(R(2.6, x, y, o), 5, .55, 40)
    u = np.abs(X); back = 9.0 * np.maximum(0, u - .80) ** 1.6 / .0761 * .42 + 3.6 * np.maximum(0, V - .88) ** 1.4 / .0514 + .9 * V + .5 * np.maximum(0, .1 - V)
    z = F + big - back; P = np.stack([x, y, z + fine], -1); lo = np.stack([x, y, blur(z, 1.1)], -1); n = normals(np.stack([x, y, blur(z + fine, 1.5)], -1)); up = n[..., 1]
    s = np.stack([x, y, z], -1); g = .30 * l1 + .22 * v1 + .26 * v2 + .22 * l3 + .16 * fbm(s * 2.2, 5, .6, 50) + .10 * fbm(np.stack([b * 26, a * 1.6, o], -1), 3, .6, 60); C = mix((.070, .078, .086), (.330, .338, .332), step(g, .08, .92))
    C = mix(C, (.44, .44, .42), .55 * step(v3 + .5 * noise(s * 1.4, 61), .93, 1.2)); C = mix(C, (.150, .112, .072), .60 * step(fbm(s * .75, 4, .6, 62) + .25 * (l2 - .5), .30, .62)); wet = step(fbm(np.stack([x * 1.5, y * .16, o], -1), 4, .6, 63), .10, .50); C = C * (1 - .34 * wet[..., None])
    cave = np.clip((blur(z, 14) - z) * 2.0, 0, 1); C = C * (1 - .42 * cave[..., None]) * (1 - .55 * np.maximum(step(d1, .05, 0), .6 * step(d2, .022, 0))[..., None]); vein = step(np.abs(noise(s * .9, 64)), .012, .003) * step(noise(s * 1.1, 65), .15, .4); C = mix(C, (.50, .50, .48), .6 * vein)
    m = step(up + .55 * fbm(s * 1.7, 5, .65, 66) + .35 * (V - .5), .52, .86); C = mix(C, mix((.030, .042, .014), (.105, .112, .040), step(fbm(s * 7, 4, .7, 67), -.4, .5)), .88 * m); mud = step(.75 + .45 * fbm(s * 1.1, 4, .6, 68) - y - .6, 0, .5); C = mix(C, mix((.13, .118, .098), (.22, .205, .175), step(fbm(s * 9, 3, .7, 69), -.4, .4)), .75 * mud)
    r = .62 - .28 * wet + .18 * step(g, .3, .9) + .25 * m + .1 * mud; spots = []; G = np.random.default_rng(4); ups = blur(up, 3)
    for _ in range(9000):
        i, j = G.integers(70, ny - 25), G.integers(60, nx - 60); p = P[i, j]
        if ups[i, j] > .50 and all(np.linalg.norm(p - q) > .75 for q, _ in spots) and (i < ny * .8 or G.random() < .25): spots.append((p, ups[i, j]))
        if len(spots) == 26: break
    return P, lo, C, np.clip(r, .1, 1), dict(size=2048, ao=1.1, tris=(23000, 7350, 2190), tufts=spots, box=((-7, -.6, -6.6207), (7, 8.325, 2.8201)))

def slate_bank():
    nx, nz = 1140, 760; x, z = np.meshgrid(np.linspace(-3, 3, nx), np.linspace(-2, 2, nz)); G = np.random.default_rng(9); q = np.stack([x, z, x * 0], -1); dx = 6 / (nx - 1)
    rim = .13 * noise(q * .9, 1) + .07 * noise(q * 2.3, 2); e = np.clip(1 - np.maximum(np.abs(x) / 3, np.abs(z) / 2) ** 2.2 * 1.0 + rim * 1.2, 0, 1); dome = -.147 + .325 * step(e, 0, .72) * step(np.minimum((3 - np.abs(x)) / .5, (2 - np.abs(z)) / .5), 0, 1); dome = dome + .03 * noise(q * .8, 3) * step(e, 0, .3)
    sand = .0035 * fbm(q * 22, 3, .6, 5); H = dome + sand; Lo = dome.copy(); base = blur(fbm(q * 16, 4, .7, 6), 0); C = mix((.040, .043, .046), (.105, .107, .104), step(base, -.6, .7)); C = mix(C, (.115, .100, .078), .5 * step(fbm(q * 1.3, 3, .6, 7), .15, .6)); r = np.full(x.shape, .78, np.float32); sid = np.zeros(x.shape)
    def stone(cx, cz, R, thick, sink, low, shade, warm):
        nonlocal H, Lo
        i0, i1, j0, j1 = [int(np.clip(v, 0, m)) for v, m in (((cz - R * 1.7 + 2) / dx, nz), ((cz + R * 1.7 + 2) / dx, nz), ((cx - R * 1.7 + 3) / dx, nx), ((cx + R * 1.7 + 3) / dx, nx))]; sl = np.s_[i0:i1, j0:j1]
        if i1 - i0 < 3 or j1 - j0 < 3: return
        u, v = x[sl] - cx, z[sl] - cz; k = G.integers(5, 8); an = G.uniform(0, 6.28) + (np.arange(k) + G.uniform(-.28, .28, k)) * 6.283 / k; asp = G.uniform(.55, .85); t = G.uniform(0, 3.14); d = np.full(u.shape, 9., np.float32)
        for A in an: nx_, nz_ = np.cos(A), np.sin(A); sup = R * np.sqrt(np.cos(A - t) ** 2 + (asp * np.sin(A - t)) ** 2) * G.uniform(.85, 1.05); d = np.minimum(d, sup - u * nx_ - v * nz_)
        tx, tz = G.normal(0, .13, 2); g = base_at(cx, cz); topp = g + thick * (1 - sink) + u * tx + v * tz; half = topp - .30 * thick * (rnd(int(cx * 999), 5) > .45) * step(u * np.cos(t + 1) + v * np.sin(t + 1) + .02 * noise(np.stack([u * 8, v * 8, u * 0], -1), 8), -.01, .012)
        h = np.minimum(half + .006 * fbm(np.stack([u, v, u * 0 + cx], -1) * 14, 3, .6, 9) * min(1, R * 6), g - .02 + d * 1.9); w = (d > 0) & (h > H[sl]); H[sl] = np.where(w, h, H[sl])
        if low: hl = np.minimum(topp, g - .02 + d * 1.9); Lo[sl] = np.where((d > 0) & (hl > Lo[sl]), hl, Lo[sl])
        P = np.stack([x[sl], z[sl], x[sl] * 0], -1); a = u * np.cos(t) + v * np.sin(t); c_ = -u * np.sin(t) + v * np.cos(t); grain = fbm(np.stack([a * 5, c_ * 34, a * 0 + cx * 7], -1), 4, .6, 10); col = mix(np.array((.205, .213, .216)) * shade, np.array((.335, .337, .326)) * shade, step(grain + .3 * noise(P * 6, 11), -.7, .8)); col = mix(col, (.23, .18, .125), warm * step(noise(P * 4 + cx, 12), -.2, .6)); vn = step(np.abs(noise(np.stack([a * 3, c_ * 9, a * 0 + cz * 5], -1), 13)), .02, .006); col = mix(col, (.60, .60, .57), .45 * vn * (rnd(int(cz * 999), 6) > .8)); col = mix(col, col * .42, step(d, .022, .0) * .7); C[sl] = np.where(w[..., None], col, C[sl]); r[sl] = np.where(w, .56 + .12 * np.clip(grain, -1, 1), r[sl]); sid[sl] = np.where(w, 1, sid[sl])
    base_at = lambda cx, cz: float(dome[int(np.clip((cz + 2) / dx, 0, nz - 1)), int(np.clip((cx + 3) / dx, 0, nx - 1))])
    def many(n, a, b, p, th, low, ex=2.9, ez=1.9):
        for _ in range(n): R = a + (b - a) * G.random() ** p; stone(G.uniform(-ex, ex), G.uniform(-ez, ez), R, R * G.uniform(*th), G.uniform(.15, .45), low, G.uniform(.62, 1.12), G.random() ** 3 * .8)
    many(3600, .012, .032, 1.6, (.5, .9), 0, 3, 2); many(950, .035, .075, 1.4, (.35, .7), 0); many(150, .09, .19, 1.4, (.28, .5), 1, 2.65, 1.7); many(24, .20, .36, 1.2, (.26, .42), 1, 2.35, 1.4); H = relax(H, 2.6 * dx); H = blur(H, .6)
    gap = np.clip((blur(H, 7) - H) * 26, 0, 1); C = C * (1 - .5 * gap[..., None]); return np.stack([x, H, z], -1), np.stack([x, relax(blur(Lo, .8), 2.4 * dx), z], -1), C, r, dict(size=2048, ao=.16, tris=(28000, 9500, 2950), box=((-3, -.147, -2), (3, .268, 2)), floor=True)

# ---------- the wooded hillside: 24 crowns share one picture, about 460 of them stand on a dark slope ----------
AX, UP, WIDE = np.array((0, .5, .866)), np.array((0, .866, -.5)), math.radians(112)
def crown(kind, seed):
    """one crown of radius 1 around (0,0,0): direction (n, 3) -> distance; only the side towards the front and the sky is ever asked for"""
    G = np.random.default_rng(seed); B = [(np.zeros(3), .62)]
    if kind == 'cedar': B = [(np.array((G.normal(0, .05), t * 1.25 - .45, G.normal(0, .05))), .62 - .44 * t) for t in np.linspace(0, 1, 7)]; B[2] = (np.zeros(3), .5)
    else:
        tall = {'round': .95, 'tall': 1.25, 'flat': .78}[kind]
        while len(B) < 46:
            d = G.normal(size=3); d /= np.linalg.norm(d)
            if d @ AX > -.5: B.append((d * G.uniform(.55, .80) * (1.05, tall, 1.05), G.uniform(.16, .33)))
    def far(d):
        t = np.full(d.shape[:-1], .3, np.float32)
        for c, r in B: q = d @ c; k = r * r - c @ c + q * q; t = np.maximum(t, np.where(k > 0, q + np.sqrt(np.maximum(k, 0)), 0))
        return t
    return far
def aim(u, v): r = np.hypot(u, v); a = np.minimum(r, 1.12) * WIDE; k = np.sin(a) / np.maximum(r, 1e-6); return np.cos(a)[..., None] * AX + (u * k)[..., None] * np.array((1, 0, 0)) + (v * k)[..., None] * UP
SHAPES = [('round', 1), ('round', 2), ('flat', 3), ('round', 4), ('tall', 5), ('flat', 6), ('tall', 7), ('cedar', 8)]
TINTS = [[(.060, .098, .030), (.040, .072, .024), (.090, .122, .040)]] * 4 + [[(.050, .088, .032), (.034, .062, .024), (.125, .132, .048)]] * 3 + [[(.028, .054, .027), (.036, .062, .030), (.075, .092, .036)]]
def forest_slope(out):
    name = 'forest_slope'; n = 190; g = np.linspace(-1.06, 1.06, n); u, v = np.meshgrid(g, g); PP, CC, protos = [], [], []
    for i in range(24):
        kind, sd = SHAPES[i % 8]; far = crown(kind, sd * 10 + i // 8); d = aim(u, v); t = blur(far(d), .8); p = d * t[..., None]; leaf = fbm(p * 4.2 + i, 3, .7, 20); fine = fbm(p * 13 + i, 2, .7, 24); q = p + d * (.095 * leaf + .045 * fine)[..., None]; nn = normals(np.stack([*np.moveaxis(d * blur(t, 2)[..., None], -1, 0)], -1))
        cave = np.clip((blur(t, 11) - t) * 4.5, 0, 1); lit = .50 + .42 * np.clip(nn[..., 1], -.6, 1) + .20 * np.clip(p[..., 1], -1, 1); tint = np.array(TINTS[i % 8][i // 8]) * (1.38, 1.14, 1.05); C = tint * (lit * (1 + .46 * np.clip(leaf, -1, 1) + .40 * np.clip(fine, -1, 1)) * (1 - .42 * cave))[..., None]; C = mix(C, C * (1.25, 1.08, .75), step(noise(p * 1.7 + i, 30), .1, .6) * .5); C = np.maximum(C, (.010, .018, .008)); C = mix(C, np.array((.012, .021, .009)), step(np.hypot(u, v), .72, 1.0) * step(p[..., 1], .25, -.45) * .8)
        c0 = np.array((i * 4., 0, 0)); PP.append(q + c0); CC.append(C); protos.append(far)
    w = np.stack([u * 1.0 + 24 * 4., v * 0, -v], -1); PP.append(w); CC.append(np.array((.009, .016, .007)) * (1 + .6 * np.clip(fbm(np.stack([u * 9, v * 9, u * 0], -1), 4, .7, 40), -1, 1))[..., None])
    tile = lambda i, a, b: np.stack([(i % 5 + .5 + a * .47) / 5, (i // 5 + .5 + b * .47) / 5], -1)     # up = up, as in Blender
    def disc(rings, i):
        """crown i as a centre and a few rings of points -> points, chart, triangles"""
        A = [(0., 0.)]; F = []; pre = [0]
        for k, m in enumerate(rings):
            r = ((k + 1) / len(rings)) ** (.85 if len(rings) > 1 else 1); cur = [len(A) + j for j in range(m)]; A += [(r * math.cos(6.2832 * (j + .5 * (k % 2)) / m + .3), r * math.sin(6.2832 * (j + .5 * (k % 2)) / m + .3)) for j in range(m)]
            if k == 0: F += [(0, cur[j], cur[(j + 1) % m]) for j in range(m)]
            else:      # stitch two rings
                an = lambda q: math.atan2(A[q][1], A[q][0]) % 6.28318; P0, P1 = sorted(pre, key=an), sorted(cur, key=an); a = b = 0
                while a < len(P0) or b < len(P1):
                    na, nb = an(P0[a % len(P0)]) + 6.28318 * (a // len(P0)), an(P1[b % len(P1)]) + 6.28318 * (b // len(P1)); ea = an(P0[(a + 1) % len(P0)]) + 6.28318 * ((a + 1) // len(P0)); eb = an(P1[(b + 1) % len(P1)]) + 6.28318 * ((b + 1) // len(P1))
                    if b < len(P1) and (a >= len(P0) or eb <= ea): F.append((P0[a % len(P0)], P1[b % len(P1)], P1[(b + 1) % len(P1)])); b += 1
                    else: F.append((P0[a % len(P0)], P1[b % len(P1)], P0[(a + 1) % len(P0)])); a += 1
            pre = cur
        A = np.array(A); d = aim(A[:, 0], A[:, 1]); s = np.array([(aim(A[:, 0] + e, A[:, 1] + h)) for e, h in ((0, 0), (.1, 0), (-.1, 0), (0, .1), (0, -.1))]); t = protos[i](s).mean(0) * 1.03; return d * t[:, None], tile(i, A[:, 0], A[:, 1]), np.array(F)
    # where the trees stand
    G = np.random.default_rng(12); cot = 1 / math.tan(math.radians(50))
    def rel(a, b): q = np.stack([a, b, a * 0], -1); return step(b, 0, 40) * (5 * np.exp(-((a + 13) / 9) ** 2) + 5 * np.exp(-((a - 24) / 7) ** 2)) + 7.5 * noise(q * .040, 1) + 3.0 * noise(q * .095, 2) - 6.5 * np.exp(-((a - 10 + .22 * b) / 6) ** 2) * step(b, 4, 26) - 5 * np.exp(-((a + 25 - .20 * b) / 5) ** 2) * step(b, 4, 22)
    crest = lambda a: 36 + 21 * np.exp(-((a + 14) / 12.5) ** 2) + 15 * np.exp(-((a - 23) / 10) ** 2) + 5 * np.exp(-((a + 36) / 6) ** 2) + 5 * noise(np.stack([a * .11, a * 0, a * 0 + 7], -1), 3) - 12 * step(np.abs(a), 32, 47); ground = lambda a, b: -b * cot * 1.24 + rel(a, b) - 20 * step(np.abs(a), 33, 46) ** 1.5; T = []
    for _ in range(60000):
        if len(T) == 650: break
        a, b = G.uniform(-44, 44), G.uniform(-1.5, 60); R = (1.75 + 1.75 * G.random() ** 1.7) * (1 - .34 * b / 60)
        if b > crest(np.array(a)): continue
        z = float(ground(np.array(a), np.array(b)))
        if all((q[0] - a) ** 2 + (q[1] - b) ** 2 + (q[2] - z) ** 2 * .8 > (.535 * (q[3] + R)) ** 2 for q in T): T.append((a, b, z, R, int(rnd(len(T), 5) * 8) + 8 * int(G.choice(3, p=[.45, .38, .17])), G.uniform(-.65, .65)))
    print(len(T), 'trees'); info = {}
    for lod, (tag, rings, gx, gy) in enumerate((('', (7, 11, 13), 44, 30), ('_mid', (5, 7), 24, 15), ('_far', (4, 5), 12, 8))):
        bpy.ops.wm.read_factory_settings(use_empty=True); k = np.arange(n * n).reshape(n, n); q4 = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4); hi = solid('hi', np.concatenate([p.reshape(-1, 3) for p in PP]), np.concatenate([q4 + i * n * n for i in range(25)])); paint(hi, np.concatenate([c.reshape(-1, 3) for c in CC]), np.full((25 * n * n, 3), .86))
        D = [disc(rings, i) for i in range(24)]; V = [d[0] + (i * 4., 0, 0) for i, d in enumerate(D)] + [np.array([(95, 0, 1), (97, 0, 1), (97, 0, -1), (95, 0, -1)], float)]; U = [d[1] for d in D] + [tile(24, np.array([-1, 1, 1, -1]), np.array([-1, -1, 1, 1]))]; F = []; o = 0
        for i in range(25): F.append((D[i][2] if i < 24 else np.array([(0, 1, 2), (0, 2, 3)])) + o); o += len(V[i])
        lo = solid('lo', np.concatenate(V), np.concatenate(F)); me = lo.data; me.uv_layers.new(name='UVMap'); vi = np.concatenate(F).ravel(); me.uv_layers[0].data.foreach_set('uv', np.concatenate(U)[vi].astype(np.float32).ravel()); coat(lo); size = 2048 >> lod; z = bake(hi, lo, size, .5, .35)
        fn = np.zeros((o, 3)); VV = np.concatenate(V); FF = np.concatenate(F); w = np.cross(VV[FF[:, 1]] - VV[FF[:, 0]], VV[FF[:, 2]] - VV[FF[:, 0]]); [np.add.at(fn, FF[:, j], w) for j in range(3)]; fn /= np.linalg.norm(fn, axis=1)[:, None]; at = np.cumsum([0] + [len(x) for x in V])
        TT = T
        if lod == 2: keep = np.random.default_rng(1).permutation(len(T))[:int(len(T) * .42)]; TT = [(a, b, c, R * 1.42, i, y) for a, b, c, R, i, y in (T[j] for j in sorted(keep))]
        OV, ON, OU, OF = [], [], [], []; m = 0; a, b = np.meshgrid(np.linspace(-45, 45, gx + 1), np.linspace(0, 1, gy + 1)); b = b * (crest(a) + 1.5) - 2.5 * (1 - b); P = np.stack([a, b, ground(a, b) - .4], -1); N = normals(P); k = np.arange(a.size).reshape(a.shape); f = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[:-1, :-1], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 3); OV.append(P.reshape(-1, 3)); ON.append(N.reshape(-1, 3)); OU.append(tile(24, a.ravel() / 45, np.linspace(-1, 1, gy + 1).repeat(gx + 1))); OF.append(f); m = a.size
        for a, b, c, R, i, y in TT: ro = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]]); OV.append(D[i][0] @ ro.T * R + (a, b + .62 * R, c + .25 * R)); ON.append(fn[at[i]:at[i + 1]] @ ro.T); OU.append(D[i][1]); OF.append(D[i][2] + m); m += len(D[i][0])
        V, N, U, F = map(np.concatenate, (OV, ON, OU, OF)); U = U * (1, -1) + (0, 1); B = np.array(((-45, -2.5633, -61.826), (45, 60.1127, 3.9438))); a, b = V.min(0), V.max(0); k = (B[1] - B[0]) / (b - a); print('box fitted by', k.round(3)); V = (V - a) * k + B[0]; info['tris' + tag] = len(F)
        ao = z['ao'].mean(2); finish(f'{out}/nature/{name}{tag}.glb', name, V, N, U, F, z, np.clip(z['c'], 0, 1) * (.6 + .4 * ao[..., None]) * 1.5, ao, lod)
    return info

# ---------- Blender: cut down, one chart, bake ----------
yup, zup = (lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)), (lambda a: np.stack([a[..., 0], -a[..., 2], a[..., 1]], -1))
def grid(name, P, flip=False):
    n, m = P.shape[:2]; i = np.arange(n * m).reshape(n, m); a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); F = np.stack([a, d, c, b] if flip else [a, b, c, d], 1); me = bpy.data.meshes.new(name); me.vertices.add(n * m); me.vertices.foreach_set('co', zup(P).astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def solid(name, P, F): me = bpy.data.meshes.new(name); me.from_pydata(zup(P).tolist(), [], F.tolist()); me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def paint(hi, C, R):
    for n, A in (('c', C), ('r', R)): q = hi.data.attributes.new(n, 'FLOAT_COLOR', 'POINT'); q.data.foreach_set('color', np.concatenate([np.clip(A, 0, 1), np.ones((len(A), 1))], -1).astype(np.float32).ravel())
    m = bpy.data.materials.new('hi'); m.use_nodes = True; T = m.node_tree; T.nodes.clear()
    for n, t in (('em', 'ShaderNodeEmission'), ('out', 'ShaderNodeOutputMaterial'), ('bs', 'ShaderNodeBsdfDiffuse'), ('c', 'ShaderNodeAttribute'), ('r', 'ShaderNodeAttribute')): q = T.nodes.new(t); q.name = n
    T.nodes['c'].attribute_name = 'c'; T.nodes['r'].attribute_name = 'r'; hi.data.materials.append(m)
def coat(lo): m = bpy.data.materials.new('lo'); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.name = 'ti'; m.node_tree.nodes.active = t; lo.data.materials.append(m)
def finish(path, name, V, N, U, F, z, c, ao, lod, orm=None):
    """pictures to sRGB, normals and roughness at half size on the big one, then the file"""
    orm = np.dstack([ao, np.clip(z['r'][..., 1], .04, 1), ao * 0]) if orm is None else orm; c = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055); pic = lambda a, q: cv2.imencode('.jpg', np.clip(a[..., ::-1] * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes(); half = lambda a: cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    save(path, name, V, N, U, F, [pic(c, 82), pic(z['n'] if lod else half(z['n']), 84), pic(half(orm), 78)])
def only(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def cut(o, tris, flat):
    only(o); d = o.modifiers.new('t', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier='t'); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = tris / len(o.data.polygons); bpy.ops.object.modifier_apply(modifier='d'); me = o.data
    me.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    if not flat: bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', iterations=40, margin=0)
    bpy.ops.object.mode_set(mode='OBJECT'); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    if flat: vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); uv = co.reshape(-1, 3)[vi][:, :2].copy()
    else:   # turn the chart upright and fill the picture
        c = uv - uv.mean(0); best = min(np.linspace(0, math.pi / 2, 91), key=lambda t: np.prod(np.ptp(c @ np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]), 0))); uv = c @ np.array([[math.cos(best), -math.sin(best)], [math.sin(best), math.cos(best)]])
    uv = (uv - uv.min(0)) / np.ptp(uv, 0); uv = uv * (.992, .952) + (.004, .044); me.uv_layers[0].data.foreach_set('uv', uv.astype(np.float32).ravel()); me.shade_smooth()
def bake(hi, lo, size, ao, reach):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = ao; res = {}; T = hi.data.materials[0].node_tree; em = T.nodes['em']; out = T.nodes['out'].inputs[0]; bs = T.nodes['bs']; ti = lo.data.materials[0].node_tree.nodes['ti']; bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
    for k, kind, sp in (('c', 'EMIT', 4), ('r', 'EMIT', 1), ('n', 'NORMAL', 4), ('ao', 'AO', 24)):
        I = bpy.data.images.new(k, size, size, float_buffer=True); I.colorspace_settings.name = 'Non-Color'; s.cycles.samples = sp; ti.image = I
        if kind == 'EMIT': T.links.new(T.nodes[k].outputs[0], em.inputs[0]); T.links.new(em.outputs[0], out)
        else: T.links.new(bs.outputs[0], out)
        bpy.ops.object.bake(type=kind, margin=12, use_clear=True, use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 2.5); A = np.empty(size * size * 4, np.float32); I.pixels.foreach_get(A); res[k] = A.reshape(size, size, 4)[::-1, :, :3].copy(); bpy.data.images.remove(I)
    return res
def blades(spots, full):
    """grass tufts on the ledges, facing the front; colours come from the strip at the bottom of the picture"""
    G = np.random.default_rng(3); V, N, U, F = [], [], [], []
    for s, (p, up) in enumerate(spots[:26 if full > 1 else 14]):
        n = (0, 9, 20, 34)[full]; k = .30 + .32 * G.random()
        for _ in range(n):
            a = G.uniform(-1.25, 1.25); out = np.array([math.sin(a), 0, .35 + .65 * math.cos(a)]); L = k * G.uniform(.6, 1.2); b = p + np.array([G.normal(0, .10), -.05, G.normal(0, .06) + .02]) * (1, 1, 1); q = np.array([1, 0, 0]) * (.016 if full > 1 else .035) * G.uniform(.8, 1.3); c = b + np.array([0, L * .72, 0]) + out * L * .28; t = b + np.array([0, L * G.uniform(.55, .95), 0]) + out * L * .85; h = (int(G.integers(16)) + .5) / 16; i = len(V); nr = np.array([0, .75, .66])
            V += [b - q, b + q, c + q * .7, c - q * .7, t]; N += [nr] * 5; U += [(h, .985 + .0)] * 2 + [(h, .975)] * 2 + [(h, .966)]; F += [(i, i + 1, i + 2), (i, i + 2, i + 3), (i + 3, i + 2, i + 4)]
    return np.array(V), np.array(N), np.array(U), np.array(F)
def strip(size):
    """16 greens and straws, root (bottom) to tip"""
    h = int(size * .036); t = np.linspace(1, 0, h)[:, None, None]; G = np.random.default_rng(5); w = G.random((1, 16, 1)) ** 1.5; A = np.array((.050, .080, .022)) * (1 - w) + np.array((.200, .180, .085)) * w; A = A * (.40 + .85 * t); return cv2.resize(A.astype(np.float32), (size, h), interpolation=cv2.INTER_NEAREST)
def save(path, name, V, N, U, F, pics):
    row = np.concatenate([V, N, U], 1).astype(np.float32); u, inv = np.unique(np.round(row, 5), axis=0, return_inverse=True); F = inv.ravel()[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; big = len(u) > 65534; blob, views = b'', []
    def put(d, **k): nonlocal blob; views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(d), **k)); blob += d + b'\0' * (-len(d) % 4)
    for a in (u[:, :3], u[:, 3:6], u[:, 6:]): put(a.astype('<f4').tobytes(), target=34962)
    put(F.astype('<u4' if big else '<u2').tobytes(), target=34963); [put(p) for p in pics]; A = lambda v, t, c=5126, n=len(u), **k: dict(bufferView=v, componentType=c, count=n, type=t, **k)
    j = dict(asset=dict(version='2.0', generator='meshmoor offroad'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)], meshes=[dict(name=name, primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3, material=0)])], materials=[dict(name='Trim', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1), occlusionTexture=dict(index=2))],
             accessors=[A(0, 'VEC3', min=u[:, :3].min(0).tolist(), max=u[:, :3].max(0).tolist()), A(1, 'VEC3'), A(2, 'VEC2'), A(3, 'SCALAR', 5125 if big else 5123, F.size)], textures=[dict(source=i, sampler=0) for i in range(3)], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], images=[dict(bufferView=4 + i, mimeType='image/jpeg') for i in range(3)], bufferViews=views, buffers=[dict(byteLength=len(blob))])
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(blob)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(blob), 0x004E4942) + blob); print(os.path.basename(path), len(F), 'triangles', len(u), 'points', f'{os.path.getsize(path) / 1e6:.2f} MB', u[:, :3].min(0).round(2), u[:, :3].max(0).round(2), flush=True)
def make(name, out):
    if name == 'forest_slope': return forest_slope(out)
    bpy.ops.wm.read_factory_settings(use_empty=True); P, L, C, R, o = globals()[name](); B = np.array(o['box']); a, b = L.reshape(-1, 3).min(0), L.reshape(-1, 3).max(0); k = (B[1] - B[0]) / (b - a); print(name, 'box fitted by', k.round(3)); fit = lambda Q: (Q - a) * k + B[0]; P, L = fit(P), fit(L); up = o.get('floor', False); hi = grid('hi', P, up); paint(hi, C.reshape(-1, 3), np.repeat(R.reshape(-1, 1), 3, 1)); info = {}; half = lambda n: np.r_[0:n - 1:2, n - 1]; L = L[half(L.shape[0])][:, half(L.shape[1])]
    for lod, (tag, tris) in enumerate(zip(('', '_mid', '_far'), o['tris'])):
        lo = grid('lo' + tag, L, up); cut(lo, tris, up); coat(lo); size = o['size'] >> lod; z = bake(hi, lo, size, o['ao'], (B[1] - B[0]).min() * (.10 if up else .16)); lo.hide_render = True
        me = lo.data; g = lambda c, at, w, ty=np.float32: (lambda q: (c.foreach_get(at, q), q.reshape(-1, w))[1])(np.empty(len(c) * w, ty)); vi = g(me.loops, 'vertex_index', 1, np.int32).ravel(); U = g(me.uv_layers[0].data, 'uv', 2); U[:, 1] = 1 - U[:, 1]; V = yup(g(me.vertices, 'co', 3))[vi]; N = yup(g(me.corner_normals, 'vector', 3)); F = np.arange(len(vi)).reshape(-1, 3)
        ao = z['ao'].mean(2); c = np.clip(z['c'], 0, 1) * (.62 + .38 * ao[..., None]); orm = np.dstack([ao, np.clip(z['r'][..., 1], .04, 1), ao * 0])
        if o.get('tufts'): w = blades([(fit(p), q) for p, q in o['tufts']], 3 - lod); F = np.concatenate([F, w[3] + len(V)]); V, N, U = [np.concatenate(q) for q in ((V, w[0]), (N, w[1]), (U, w[2]))]; s = strip(size); h = len(s); c[-h:] = s; orm[-h:] = (1, .85, 0); z['n'][-h:] = (.5, .5, 1)
        finish(f'{out}/nature/{name}{tag}.glb', name, V, N, U, F, z, c, ao, lod, orm); info['tris' + tag] = len(F)
    return info
if __name__ == '__main__':
    np.seterr(over='ignore')
    for n in sys.argv[2:] or ('slate_cliff', 'slate_bank', 'forest_slope'): print(n, json.dumps(make(n, sys.argv[1])))
