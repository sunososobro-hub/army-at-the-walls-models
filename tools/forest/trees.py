"""Trees and undergrowth of a subtropical hill wood, made to be drawn by the thousand.
  python3 tools/forest/atlas.py && python3 tools/forest/trees.py && THREE_DIR=<three package> node tools/forest/bake.mjs && python3 tools/forest/trees.py far
Every plant is one mesh with one material (`Forest`, one shared picture), so a kind costs one draw call however many there are.
  near  the trunk, its limbs, and a folded card per branch end        mid  the same limbs and a part of the same cards, larger
  far   three upright pictures of the near one and one from above, 48 triangles (undergrowth: 6), material `ForestFar`
NORMAL    points away from the middle of the crown (and of its clump), so a tree is lit as one round thing and not leaf by leaf
COLOR_0   how much light gets in there: dark inside the crown and under it
TEXCOORD_1  x = how much it flutters in the wind (0 = wood, more than .05 = leaf), y = a number per branch, to tell them apart"""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atlas import BARK, CELL, OUT, S, uv
UP = np.array([0, 1., 0]); nz = lambda v: v / max(np.linalg.norm(v), 1e-9)
V = lambda *a: np.array(a, float)
FAR = 256; FAR_S = 2048                               # one far picture, all of them together

class Mesh:
    def __init__(s): s.P, s.N, s.U, s.W, s.C, s.I = [], [], [], [], [], []; s.n = 0
    def add(s, P, N, U, W, C, I): P = np.asarray(P, float); s.P.append(P); s.N.append(np.asarray(N, float)); s.U.append(np.asarray(U, float)); s.W.append(np.asarray(W, float)); s.C.append(np.broadcast_to(np.asarray(C, float).reshape(-1, 1) if np.ndim(C) == 1 else np.asarray(C, float), (len(P), 3))); s.I.append(np.asarray(I) + s.n); s.n += len(P)
    def tris(s): return sum(len(i) for i in s.I)
def save(m, name, path, far=False):
    b = b''; vw, ac = [], []
    def put(a, ct, ty, tg, mm=False, norm=False):
        nonlocal b; d = a.tobytes(); vw.append(dict(buffer=0, byteOffset=len(b), byteLength=len(d), target=tg)); b += d + b'\0' * (-len(d) % 4); x = dict(bufferView=len(vw) - 1, componentType=ct, count=len(a), type=ty)
        if mm: x['min'] = a.min(0).tolist(); x['max'] = a.max(0).tolist()
        if norm: x['normalized'] = True
        ac.append(x); return len(ac) - 1
    P, N, I = np.concatenate(m.P), np.concatenate(m.N), np.concatenate(m.I).ravel(); N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6); C = np.c_[np.concatenate(m.C).clip(0, 1), np.ones(len(P))]
    T = I.reshape(-1, 3); G = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); turn = (G * N[T].sum(1)).sum(1) < 0; T[turn] = T[turn][:, ::-1]; I = T.ravel()   # the front of every leaf is its lit side: engines turn the normal round on the back
    at = dict(POSITION=put(P.astype('<f4'), 5126, 'VEC3', 34962, True), NORMAL=put(N.astype('<f4'), 5126, 'VEC3', 34962), TEXCOORD_0=put(np.concatenate(m.U).astype('<f4'), 5126, 'VEC2', 34962), TEXCOORD_1=put(np.concatenate(m.W).astype('<f4'), 5126, 'VEC2', 34962), COLOR_0=put(np.round(C * 255).astype('u1'), 5121, 'VEC4', 34962, norm=True))
    tex = ['forest_far_c.webp'] if far else ['forest_c.webp', 'forest_n.webp']; mat = dict(name='ForestFar' if far else 'Forest', doubleSided=True, alphaMode='MASK', alphaCutoff=.4, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.8, baseColorTexture=dict(index=0)))
    if not far: mat['normalTexture'] = dict(index=1, scale=.6)
    j = dict(asset=dict(version='2.0', generator='meshmoor forest'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)], meshes=[dict(name=name, primitives=[dict(attributes=at, indices=put(I.astype('<u2'), 5123, 'SCALAR', 34963), material=0)])], materials=[mat], accessors=ac, bufferViews=vw, buffers=[dict(byteLength=len(b))],
             images=[dict(uri='tex/' + t) for t in tex], textures=[dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=i))) for i in range(len(tex))], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], extensionsUsed=['EXT_texture_webp'], extensionsRequired=['EXT_texture_webp'])
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(b)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(b), 0x004E4942) + b); return P

# ---------- wood ----------
def limb(m, P, R, sides, bark, dark=1., v0=0.):
    """a tube with bark; the strip goes round there and back, so there is no seam"""
    x0, x1 = (q / S for q in BARK[bark]); P = np.asarray(P, float); n = len(P); R = np.broadcast_to(R, n); f = None; L = v0; X, N, U, W, C, I = [], [], [], [], [], []
    for i in range(n):
        d = nz(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]); f = nz(np.cross(d, V(.3, .1, 1))) if f is None else nz(f - d * (f @ d)); s = np.cross(d, f); L += np.linalg.norm(P[i] - P[i - 1]) if i else 0
        for k in range(sides + 1): a = 2 * math.pi * k / sides; q = f * math.cos(a) + s * math.sin(a); X.append(P[i] + q * R[i]); N.append(q); U.append((x0 + (x1 - x0) * (1 - abs(1 - 2 * k / sides)), L / 6.4)); W.append((0, 0)); C.append(dark)
    q = sides + 1
    for i in range(n - 1):
        for k in range(sides): a = i * q + k; I += [(a, a + 1, a + q), (a + 1, a + q + 1, a + q)]
    m.add(X, N, U, W, np.array(C), I)
def path(p, d, L, n, r, wander=.1, pull=0.):
    P = [np.array(p, float)]; d = nz(d)
    for _ in range(n): d = nz(d + r.normal(0, wander, 3) + UP * pull / n); P.append(P[-1] + d * L / n)
    return np.array(P)

# ---------- leaves ----------
def card(m, p, d, side, w, h, cell, ball, light, phase, fold=.18, bend=.12, flat=False, flip=False, span=(0, 1), stiff=.35):
    """a branch end growing from p along d. ball(point) -> normal, light(point) -> 0..1. Folded along its middle and bent, unless flat"""
    side = nz(side - d * (side @ d)); up = np.cross(side, d); X, N, U, W, C = [], [], [], [], []; us = (0, 1) if flat else (0, .5, 1)
    for v in (0, 1):
        for u in us:
            o = p + d * h * v + side * w * (u - .5) - up * (h * bend * v + w * fold * abs(u - .5) * 2) * (not flat); X.append(o); N.append(ball(o)); U.append(uv(cell, span[0] + (span[1] - span[0]) * (1 - u if flip else u), v)); W.append((stiff if v == 0 else 1., phase)); C.append(light(o))
    m.add(X, N, U, W, np.array(C), [(0, 1, 3), (0, 3, 2)] if flat else [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)])

def broadleaf(kind, seed, H, bare, spread, puffs, rad, trunk, cells, n, size, lean=.04, rise=.7, bark='broad', squash=.64, top=.9):
    """trunk, limbs, and at the end of every limb a clump of leaves; the sky shows between the clumps. puffs = limbs, rad = size of a clump"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); a0 = r.uniform(0, 6.28); T = path((0, -.35, 0), V(math.cos(a0) * lean, 1, math.sin(a0) * lean), H * top + .35, 10, r, .055, .25); at = lambda t: T[min(9, int(t * 10))] + (T[min(9, int(t * 10)) + 1] - T[min(9, int(t * 10))]) * (t * 10 - min(9, int(t * 10)))
    R = trunk * (1 - .80 * np.linspace(0, 1, 11) ** .9); R[0] *= 1.45; pick = range(11) if near else (0, 2, 5, 8, 10); limb(m, T[list(pick)], R[list(pick)], 8 if near else 4, bark, .85)
    B = [(T[-1] + UP * rad * .15, rad * .92)]          # (middle, radius) of every clump; the first sits on the top
    for i in range(puffs):
        t = bare + (.97 - bare) * ((i + r.uniform(.1, .9)) / puffs) ** .85; a = a0 + i * 2.39996 + r.uniform(-.35, .35); low = 1 - (t - bare) / (1 - bare); L = spread * (.42 + .66 * low ** .7) * r.uniform(.78, 1.12); d = nz(V(math.cos(a), rise * r.uniform(.5, 1.2) + .35 * (1 - low), math.sin(a))); q = path(at(t), d, L, 4, r, .13, .35); w = trunk * (.40 - .16 * t)
        if near or i % 4: limb(m, q if near else q[[0, 2, 4]], np.linspace(w, .022, 5 if near else 3), 4 if near else 3, bark, .75)
        c = q[-1] + nz(q[-1] - q[-2]) * rad * .3; k = rad * r.uniform(.72, 1.15) * (.80 + .30 * low); B.append((c, k))
        for j in (2, 3):                              # forks off the limb, some with a small clump of their own
            e = path(q[j], nz(q[j + 1 if j < 4 else 4] - q[j]) + r.normal(0, .75, 3) + UP * .25, L * r.uniform(.25, .42), 2, r, .15); own = r.random() < .72
            if near: limb(m, e, np.array([w * .45, w * .3, .012]), 3, bark, .7)
            if own: B.append((e[-1], rad * r.uniform(.45, .68)))
    M = np.array([c for c, _ in B]); K = np.array([k for _, k in B]); lo, hi = (M - K[:, None]).min(0), (M + K[:, None]).max(0); cen = (lo + hi) / 2; ext = (hi - lo) / 2; share = K ** 2 / (K ** 2).sum(); z = 0
    for (c, k), s in zip(B, share):
        for _ in range(max(3, round(n * s))):
            z += 1; g = np.random.default_rng((seed, z)); o = nz(g.normal(0, 1, 3) + UP * .22); p = c + o * k * V(1, squash, 1) * (g.uniform(.25, .80) if g.random() < .8 else g.uniform(.8, 1.12)); d = nz(o * .75 + nz(g.normal(0, 1, 3)) * .62 + UP * .16); h = size * g.uniform(.74, 1.18); cell = cells[g.integers(len(cells))]; keep = g.random(); flip = g.random() < .5; ph = g.random(); tint = g.uniform(.86, 1.10); side = g.normal(0, 1, 3)
            if not near and keep > .205: continue
            ball = lambda x: nz(nz((x - cen) / ext) * .62 + nz((x - c) / k) * .42 + UP * .22)
            def light(x): e, f = min(1.15, np.linalg.norm((x - cen) / ext)), min(1.1, np.linalg.norm((x - c) / k)); return np.clip((.34 + .60 * e ** 1.6) * (.62 + .40 * f ** 1.5) * (.80 + .20 * np.clip((x[1] - c[1]) / k + .5, 0, 1)) * (.84 + .16 * np.clip((x[1] - lo[1]) / (hi[1] - lo[1]) * 1.6, 0, 1)) * 1.16 * tint, .12, 1)
            g2 = 1. if near else 1.75; card(m, p - d * h * g2 * .35, d, side, h * g2 * .95, h * g2, cell, ball, light, ph, flat=True, flip=flip)
    return m
def conifer(kind, seed, H, bare, wide, boughs, trunk, size, ragged=.2):
    """a straight trunk, boughs all round it, shorter towards the top, their ends turned up"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); T = path((0, -.35, 0), UP, H + .1, 8, r, .012, .1); R = trunk * np.linspace(1, .05, 9) ** .85; R[0] *= 1.35; pick = list(range(9) if near else (0, 3, 6, 8)); limb(m, T[pick], R[pick], 8 if near else 4, 'cedar', .85); cen = V(T[5][0], H * (bare + 1) / 2, T[5][2]); ext = V(wide, H * (1 - bare) / 2 + .3, wide)
    prof = lambda t: (1 - t) ** .72 * (.55 + .45 * min(1, t * 5 + .35)); z = 0
    for i in range(boughs):
        t = ((i + r.uniform(.1, .9)) / boughs) ** .93; y = H * (bare + (1 - bare) * t); a = i * 2.39996 + r.uniform(-.4, .4); L = max(.45, wide * prof(t) * r.uniform(1 - ragged, 1 + ragged * .4)); p = V(np.interp(y, T[:, 1], T[:, 0]), y, np.interp(y, T[:, 1], T[:, 2])); o = V(math.cos(a), 0, math.sin(a)); rise = -.22 + .85 * t; q = np.array([p, p + (o + UP * rise) * L * .5, p + (o + UP * (rise + .22)) * L * .92]); w = .018 + trunk * .16 * (1 - t)
        if near: limb(m, q[:2], np.array([w, w * .5]), 3, 'cedar', .55)
        k = max(3, round(2.2 + 8.2 * L / wide))
        for j in range(k):
            z += 1; g = np.random.default_rng((seed, z)); u = (j + .55) / k; c = q[0] + (q[1] - q[0]) * u * 2 if u < .5 else q[1] + (q[2] - q[1]) * (u * 2 - 1); d = nz(o * (.95 if j == k - 1 else .55) + np.cross(o, UP) * (1 if j % 2 else -1) * (.12 if j == k - 1 else .85) + UP * (rise * .7 + .22 + g.uniform(-.55, .55))); h = size * g.uniform(.8, 1.15) * (.62 + .38 * (1 - t)); keep, flip, ph, tint = g.random(), g.random() < .5, g.random(), g.uniform(.86, 1.1); side = np.cross(d, UP) * (.35 if j % 3 else 1) + g.normal(0, .62, 3)
            if not near and keep > .29: continue
            def light(x): e = np.hypot(x[0] - p[0], x[2] - p[2]) / max(L, .5); return np.clip((.26 + .72 * min(1, e) ** 1.2) * (.80 + .22 * t) * 1.08 * tint, .12, 1)
            ball = lambda x: nz(nz((x - cen) / ext) * V(1, .5, 1) + o * .25 + UP * .38); g2 = 1. if near else 1.62; card(m, c - d * h * .22 * g2, d, side, h * g2 * .82, h * g2, ('cedar_a', 'cedar_b')[g.integers(2)], ball, light, ph, flat=True, flip=flip, span=(.12, .88))
    for j in range(3 if near else 1): a = j * 2.1; card(m, T[-1] - UP * size * .6, UP, V(math.cos(a), 0, math.sin(a)), size * .62, size, 'cedar_a', lambda x: nz(UP + (x - T[-1]) * V(1, 0, 1)), lambda x: 1., .5, flat=not near)
    return m
def bamboo(kind, seed=71, H=11.5, culms=15):
    """a clump of culms that lean apart and hang over at the tip"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); cen, ext = V(0, H * .66, 0), V(3.6, H * .42, 3.6); z = 0
    for i in range(culms):
        a = i * 2.39996 + r.uniform(-.3, .3); o = V(math.cos(a), 0, math.sin(a)); h = H * r.uniform(.72, 1.05); foot = o * .16 * math.sqrt(i + .3) * 1.4; lean, hang = r.uniform(.03, .12) * h, r.uniform(.08, .18) * h; at = lambda t: foot + UP * (h * (t - .10 * max(0, (t - .6) / .4) ** 2) - .25 * (t == 0)) + o * (lean * t + hang * max(0, (t - .45) / .55) ** 2); w = r.uniform(.040, .058); ts = np.array([0, .3, .55, .75, .9, 1]) if near else np.array([0, .5, 1.])
        limb(m, [at(t) for t in ts], w * (1 - .85 * ts ** 1.6), 4 if near else 3, 'bamboo', .85, r.uniform(0, 5))
        for j in range(22):
            z += 1; g = np.random.default_rng((seed, z)); t = .30 + .68 * (j + g.random()) / 22; p = at(t); b = g.uniform(0, 6.28); d = nz(V(math.cos(b), g.uniform(-.25, .45), math.sin(b)) + o * .35); s = 1.35 * g.uniform(.75, 1.15) * (1.1 - .35 * t); keep, ph, tint = g.random(), g.random(), g.uniform(.88, 1.1)
            if not near and keep > .30: continue
            light = lambda x: np.clip((.42 + .58 * min(1, np.linalg.norm((x - cen) / ext)) ** 1.3) * 1.1 * tint, .15, 1); g2 = 1. if near else 1.6; card(m, p - d * s * .08, d, g.normal(0, 1, 3) + np.cross(d, UP), s * g2, s * g2, 'bamboo', lambda x: nz(nz((x - cen) / ext) + UP * .35), light, ph, .15, .22, True, g.random() < .5)
    return m
def bush(kind, seed, R, H, n, cells, size, low=.1):
    """a low clump of sprays on hidden stems"""
    m, near = Mesh(), kind == ''; ext = V(R, H, R); cen = V(0, H * .15, 0)
    for z in range(n):
        g = np.random.default_rng((seed, z)); a = z * 2.39996 + g.uniform(-.4, .4); q = math.sqrt((z + .5) / n); o = V(math.cos(a), 0, math.sin(a)); p = o * R * .62 * q; p = p + UP * (H * low * g.random() - .04); d = nz(o * (.15 + .75 * q) + UP * g.uniform(.65, 1.1) + g.normal(0, .14, 3)); h = size * g.uniform(.75, 1.15) * (1.12 - .35 * q); keep, ph, tint = g.random(), g.random(), g.uniform(.86, 1.12)
        if not near and keep > .42: continue
        light = lambda x: np.clip((.30 + .75 * np.clip(x[1] / H, 0, 1) ** .8 + .12 * q) * tint, .15, 1); g2 = 1. if near else 1.35; card(m, p, d, g.normal(0, 1, 3) * V(1, .2, 1), h * g2, h * g2, cells[g.integers(len(cells))], lambda x: nz((x - cen) / ext * V(.8, 1, .8) + UP * .45), light, ph, .2, .16, not near, g.random() < .5, stiff=.12)
    return m
def fronds(kind, seed, n, L, wide):
    """a rosette of arching fronds"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed); seg = 5 if near else 2
    for i in range(n):
        a = i * 2.39996 + r.uniform(-.25, .25); o = V(math.cos(a), 0, math.sin(a)); e = r.uniform(.45, 1.15); l = L * r.uniform(.72, 1.1); ph, tint, sp = r.random(), r.uniform(.84, 1.12), (0, .5) if r.random() < .5 else (.5, 1)
        if not near and i % 3 == 2: continue
        d = nz(o * .75 + UP * e); p = o * .05 - UP * .03; X, N, U, W, C, I = [], [], [], [], [], []; s = np.cross(d, UP); s = nz(s); w = l * wide * (1 if near else 1.15)
        for k in range(seg + 1):
            t = k / seg; up = np.cross(s, d); up = up if up[1] > 0 else -up
            for x in ((-1, 0, 1) if near else (-1, 1)): X.append(p + s * x * w / 2 + up * abs(x) * w * .10); N.append(nz(up + o * .2 + UP * .5)); U.append(uv('fern', sp[0] + .015 + (sp[1] - sp[0] - .03) * (x + 1) / 2, t)); W.append((.1 + .9 * t, ph)); C.append(np.clip((.32 + .75 * t ** .7) * tint, 0, 1))
            d = nz(d - UP * (1.35 / seg) * (.45 + t)); p = p + d * l / seg
        c = 3 if near else 2
        for k in range(seg):
            for x in range(c - 1): q = k * c + x; I += [(q, q + 1, q + c), (q + 1, q + c + 1, q + c)]
        m.add(X, N, U, W, np.array(C), I)
    return m
def taros(kind, seed, n, H, size):
    """giant taro: a few thick stalks, each with one great leaf hanging from its end"""
    m, near = Mesh(), kind == ''; r = np.random.default_rng(seed)
    for i in range(n):
        a = i * 2.39996 + r.uniform(-.3, .3); o = V(math.cos(a), 0, math.sin(a)); h = H * r.uniform(.55, 1.05); q = h * r.uniform(.35, .75); s = size * r.uniform(.7, 1.12) * (.75 + .25 * h / H); ph, tint = r.random(), r.uniform(.84, 1.1); P = np.array([o * .04 - UP * .05, o * q * .35 + UP * h * .62, o * q + UP * h])
        if near or i % 2: limb(m, P if near else P[[0, 2]], np.linspace(.024, .010, 3 if near else 2), 3, 'bamboo', .8)
        d = nz(o * .80 - UP * r.uniform(.45, .95)); sd = nz(np.cross(d, UP) + r.normal(0, .12, 3)); up = np.cross(sd, d); up = up if up[1] > 0 else -up; X, N, U, W, C = [], [], [], [], []; vs = (0, .3, .65, 1) if near else (0, 1); us = (0, .5, 1) if near else (0, 1); hub = P[-1]
        for v in vs:
            for u in us: X.append(hub + d * s * (v - .30) + sd * s * .95 * (u - .5) + up * s * (.16 * abs(u - .5) * 2 - .42 * max(0, v - .3) ** 2 - .25 * max(0, .3 - v))); N.append(nz(up + UP * .5 + sd * (u - .5) * .5)); U.append(uv('taro', u, v)); W.append((.25 + .35 * v, ph)); C.append(np.clip((.62 + .38 * h / H) * tint * (.82 + .18 * v), 0, 1))
        c = len(us); m.add(X, N, U, W, np.array(C), [t for k in range(len(vs) - 1) for x in range(c - 1) for q in [k * c + x] for t in ((q, q + 1, q + c), (q + 1, q + c + 1, q + c))])
    return m

# name: Chinese name, how to make it, is it a tree
KINDS = {
    'tree_slim_a': ('高瘦闊葉樹（細葉）', lambda k: broadleaf(k, 5, 15.5, .40, 3.1, 9, 1.08, .17, ('narrow_a', 'narrow_b'), 600, 1.05, .07, .80, top=.92), True),
    'tree_slim_b': ('高瘦闊葉樹（斜）', lambda k: broadleaf(k, 23, 13.5, .42, 2.9, 8, 1.02, .15, ('broad_a', 'small'), 580, 1.0, .12, .95), True),
    'tree_round_a': ('圓冠闊葉樹', lambda k: broadleaf(k, 8, 11.5, .30, 3.6, 12, 1.55, .24, ('broad_a', 'broad_b'), 640, 1.30, .05, .55), True),
    'tree_round_b': ('圓冠闊葉樹（矮寬）', lambda k: broadleaf(k, 31, 9.0, .26, 3.7, 11, 1.50, .21, ('small', 'broad_b'), 620, 1.25, .12, .45), True),
    'cryptomeria_a': ('柳杉', lambda k: conifer(k, 3, 20., .24, 2.6, 74, .27, 1.55), True),
    'cryptomeria_b': ('柳杉（瘦、下枝少）', lambda k: conifer(k, 9, 17., .40, 2.1, 60, .21, 1.45, .42), True),
    'sapling_a': ('小樹', lambda k: broadleaf(k, 12, 5.2, .32, 1.25, 6, .56, .050, ('broad_b', 'small'), 260, .60, .1, .8), True),
    'sapling_b': ('小樹（細葉、歪）', lambda k: broadleaf(k, 44, 4.2, .28, 1.15, 5, .54, .042, ('narrow_a', 'shrub'), 230, .60, .24, .8), True),
    'bamboo_clump': ('竹叢', bamboo, True),
    'shrub_wild': ('野生灌木', lambda k: bush(k, 5, 1.0, 1.35, 46, ('shrub', 'shrub', 'broad_a'), .95, .35), False),
    'weed_flower': ('野花雜草', lambda k: bush(k, 7, .75, .75, 26, ('weed',), .72, .02), False),
    'fern_clump': ('蕨叢', lambda k: fronds(k, 3, 13, 1.0, .42), False),
    'giant_taro': ('姑婆芋', lambda k: taros(k, 4, 9, 1.15, .72), False),
}
def far_cell(i, j): return (i * 4 + j) % (FAR_S // FAR), (i * 4 + j) // (FAR_S // FAR)
def box(m):
    """(half width, height, middle x, middle z): the pictures turn about the middle of the crown, not about the foot of a leaning trunk"""
    P = np.concatenate(m.P); a, b = P.min(0), P.max(0); c = (a + b) / 2; r = np.hypot(P[:, 0] - c[0], P[:, 2] - c[2]).max() * 1.01; return float(r), float(b[1] * 1.005), float(c[0]), float(c[2])
def far(i, name, tree):
    """upright pictures through the middle, and one from above spread over the crown like a cap"""
    near = KINDS[name][1](''); R, H, mx, mz = box(near); mid = V(mx, 0, mz); m = Mesh(); P = np.concatenate(near.P); leaf = np.concatenate(near.W)[:, 0] > .05; Q = P[leaf]; lo = float(np.percentile(Q[:, 1], 4)); cy = (lo + H) / 2; ry = (H - lo) / 2; e = 1.5 / FAR; ball = lambda x: nz(V((x[0] - mx) / R, max(0, (x[1] - cy) / ry), (x[2] - mz) / R) + UP * .45); nu, nv = (2, 3) if tree else (1, 1)
    def grid(cell, f, nu, nv, sway):
        X, N, U, W, I = [], [], [], [], []; cx, cyy = far_cell(i, cell); sc = FAR / FAR_S
        for b in range(nv + 1):
            for a in range(nu + 1): u, v = a / nu, b / nv; x = f(u, v); X.append(x); N.append(ball(x)); U.append(((cx + e + (1 - 2 * e) * u) * sc, (cyy + 1 - e - (1 - 2 * e) * v) * sc)); W.append((max(.06, sway(x)), .5))
        for b in range(nv):
            for a in range(nu): q = b * (nu + 1) + a; I += [(q, q + 1, q + nu + 1), (q + 1, q + nu + 2, q + nu + 1)]
        m.add(X, N, U, W, np.ones(len(X)), I)
    for k in range(3 if tree else 2):
        a = math.pi * k / (3 if tree else 2); o = V(math.cos(a), 0, -math.sin(a)); grid(k, lambda u, v: mid + o * R * (2 * u - 1) + UP * H * v, nu, nv, lambda x: .5 * x[1] / H)
    def cap(u, v): x, z = 2 * u - 1, 2 * v - 1; return V(mx + x * R, cy + ry * (.32 - .16 * min(1, x * x + z * z)) if tree else H * .55, mz - z * R)   # nearly flat: seen from the side it is a line, not an umbrella
    grid(3, cap, *((3, 2) if tree else (1, 1)), lambda x: .5); return m

def index():
    f = os.path.join(OUT, '../../index.json'); J = json.load(open(f, encoding='utf8')); it = J['categories']['nature']['items']
    for name, (zh, make, tree) in KINDS.items():
        a, b, c = make(''), make('_mid'), far(list(KINDS).index(name), name, tree); P = np.concatenate(a.P); it[name] = dict(zh=zh, file=f'nature/forest/{name}.glb', mid=f'nature/forest/{name}_mid.glb', far=f'nature/forest/{name}_far.glb', tris=a.tris(), tris_mid=b.tris(), tris_far=c.tris(), size=[round(float(v), 2) for v in np.ptp(np.maximum(P, [-99, 0, -99]), 0)], parts=[])
    s = json.dumps(J, ensure_ascii=False, indent=1) + '\n'; open(f, 'w', encoding='utf8').write(s)
if __name__ == '__main__':
    only = [a for a in sys.argv[1:] if a in KINDS]; J = {}
    for i, (name, (zh, make, tree)) in enumerate(KINDS.items()):
        if 'far' in sys.argv: f = far(i, name, tree); save(f, name + '_far', f'{OUT}/{name}_far.glb', True); print(name + '_far', f.tris()); continue
        if only and name not in only: continue
        a = make(''); save(a, name, f'{OUT}/{name}.glb'); b = make('_mid'); save(b, name + '_mid', f'{OUT}/{name}_mid.glb'); print(f'{name:15} near {a.tris():5} mid {b.tris():4} ', [round(float(v), 1) for v in np.ptp(np.concatenate(a.P), 0)])
    if 'far' in sys.argv: index()
    else:
        for i, (name, (zh, make, tree)) in enumerate(KINDS.items()): R, H, x, z = box(make('')); J[name] = dict(R=R, H=H, x=x, z=z, tree=tree, cells=[far_cell(i, j) for j in range(4)])
        json.dump(J, open('/tmp/forest_far.json', 'w'))
