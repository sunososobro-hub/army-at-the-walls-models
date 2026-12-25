"""Dry grass clumps: every blade is real geometry. Y up, base at y=0, metres. Needs numpy.
  python3 tools/nature/grass.py [output folder]      default: styles/three-kingdoms/realistic/nature
attributes: POSITION, NORMAL, TEXCOORD_0 = (side 0/1, height along the blade 0..1), TEXCOORD_1 = (half width in metres, a random number per blade), COLOR_0 linear.
The game widens a blade along the line between two neighbouring vertices with u = 0 and u = 1 at the same height, so every pair must stay together, in that order.
A clump = a few crowns; blades leave a crown together, arch over and bleach towards the tip; old leaves lie flat under them; seed heads are stalks with real side branches."""
import json, os, struct, sys
import numpy as np
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/three-kingdoms/realistic/nature')
MAT = dict(name='DryGrass', doubleSided=True, pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0, roughnessFactor=.9))
STRAW = np.array([[.36, .285, .165], [.30, .235, .13], [.42, .355, .24], [.24, .165, .085], [.20, .20, .095]])
ROOT, BLEACH, SEED = np.array([.085, .060, .036]), np.array([.56, .475, .325]), np.array([.40, .295, .175])
UP = np.array([0, 1., 0])
# crowns, their spread, foot radius; long / short / flat blades; heights; half width mm; lean, curl; seed heads; colours; share of broken blades;
# mid = (blades, heads); far = (blades, heads); light = mean brightness of near, mid, far (the game's ground tint is set to it); box = the clump's own box, kept from the first version
KIND = {
 'dry_grass_tall': dict(crowns=4, R=.115, foot=.034, long=28, short=20, flat=6, h=(.46, .80), low=(.16, .36), w=(2.2, 3.9), lean=.16, curl=1.25, heads=6, pal=[0, 1, 2, 2, 3], kink=.10, mid=(14, 5), far=(4, 1), light=(0.216, 0.217, 0.151), bleach=1, box=((-.674, -.516), (.592, .852, .595))),
 'dry_grass_tuft': dict(crowns=7, R=.150, foot=.040, long=36, short=36, flat=8, h=(.26, .50), low=(.13, .29), w=(2.2, 3.8), lean=.24, curl=1.30, heads=0, pal=[0, 0, 1, 2, 3], kink=.10, mid=(24, 0), far=(6, 0), light=(0.204, 0.207, 0.155), bleach=1, box=((-.501, -.435), (.502, .391, .425))),
 'dry_grass_short': dict(crowns=13, R=.225, foot=.030, long=30, short=52, flat=6, h=(.14, .25), low=(.08, .18), w=(1.9, 3.3), lean=.34, curl=1.20, heads=0, pal=[0, 1, 3, 4, 4], kink=.04, mid=(24, 0), far=(6, 0), light=(0.155, 0.16, 0.126), bleach=0.45, box=((-.416, -.381), (.310, .223, .322))),
 'dry_grass_bent': dict(crowns=4, R=.120, foot=.036, long=36, short=18, flat=22, h=(.30, .60), low=(.10, .26), w=(2.0, 3.6), lean=.70, curl=1.05, heads=0, pal=[0, 1, 2, 3, 3], kink=.42, mid=(24, 0), far=(6, 0), light=(0.18, 0.18, 0.147), bleach=1, box=((-.561, -.726), (.555, .428, .585))),
 'dry_grass_stalks': dict(fallen=True, crowns=3, R=.080, foot=.034, long=9, short=9, flat=3, h=(.30, .58), low=(.12, .30), w=(1.6, 2.6), lean=.14, curl=.85, heads=7, pal=[1, 3, 3, 2], kink=.18, mid=(13, 6), far=(2, 2), light=(0.203, 0.183, 0.156), bleach=1, box=((-.517, -.207), (.332, .985, .376))),
}
unit = lambda v: v / np.linalg.norm(v)

def curve(b, ts):
    """centre line of a blade at heights ts: leans, then arches over; a broken one folds sharply once"""
    f = np.linspace(0, 1, 25); a = b['lean'] + b['curl'] * f ** 1.5
    if b['kink']: a = a + np.where(f > b['kink'][0], b['kink'][1], 0)
    a = np.minimum(a, 2.5); s = b['h'] / 24
    r = np.r_[0, np.cumsum(np.sin((a[1:] + a[:-1]) / 2) * s)]; y = np.r_[0, np.cumsum(np.cos((a[1:] + a[:-1]) / 2) * s)]
    y = np.where(f > 0, np.maximum(y, .004 + .012 * b['rnd'] * np.minimum(1, f * 6)), 0)
    r, y = np.interp(ts, f, r), np.interp(ts, f, y)
    sw = b['sway'] * np.asarray(ts) ** 2 * b['h']; d = b['d']; q = np.array([-d[2], 0, d[0]])
    return np.array([b['x'] + d[0] * r + q[0] * sw, y, b['z'] + d[2] * r + q[2] * sw]).T

class Clump:
    def __init__(self, fit): self.P, self.N, self.U, self.V, self.C, self.I, self.fit = [], [], [], [], [], [], fit
    def vert(self, p, n, u, t, w, r, c): self.P.append(p); self.N.append(n); self.U.append((u, t)); self.V.append((w, r)); self.C.append(np.clip(c, 0, 1)); return len(self.P) - 1
    def tri(self, a, b, c):
        P = self.P; f = np.cross(P[b] - P[a], P[c] - P[a]); self.I.append((a, b, c) if f @ self.N[a] >= 0 else (a, c, b))
    def ribbon(self, b, ts, wide, point=True):
        C = self.fit(curve(b, ts)); T = np.gradient(C, axis=0); s = np.array([-b['d'][2], 0, b['d'][0]]); prev = None
        for i, t in enumerate(ts):
            tan = unit(T[i]); side = unit(s * np.cos(b['face']) + np.cross(s, tan) * np.sin(b['face'])); n = unit(np.cross(tan, side)); n = n if n[1] >= 0 else -n
            c = b['col'] * (.86 + .14 * min(1, t / .5)); k = np.clip(t / .30, 0, 1); c = ROOT * (1 - k) + c * k; e = np.clip((t - .55) / .45, 0, 1) * b['bleach']; c = c * (1 - e) + BLEACH * e
            if point and i == len(ts) - 1: v = [self.vert(C[i], n, .5, t, b['w'], b['rnd'], c)]
            else: v = [self.vert(C[i] + side * wide(t) * b['w'] * q, n, u, t, b['w'], b['rnd'], c) for q, u in ((-1, 0), (1, 1))]
            if prev: self.tri(prev[0], prev[1], v[0]); len(v) > 1 and self.tri(prev[1], v[1], v[0])
            prev = v
    def sliver(self, root, tip, w, t, rnd, c, sd):
        d = unit(tip - root); s = unit(np.cross(d, sd)); n = unit(np.cross(d, s)); n = n if n[1] >= 0 else -n
        v = [self.vert(root - s * w, n, 0, t, w, rnd, c * .85), self.vert(root + s * w, n, 1, t, w, rnd, c * .85), self.vert(tip, n, .5, t, w, rnd, c * 1.2)]; self.tri(*v)
    def kite(self, a, m, b, s, w, t, rnd, c):
        n = unit(np.cross(b - a, s)); n = n if n[1] >= 0 else -n
        v = [self.vert(a, n, .5, t[0], w, rnd, c * .85), self.vert(m - s * w, n, 0, t[1], w, rnd, c), self.vert(m + s * w, n, 1, t[1], w, rnd, c), self.vert(b, n, .5, t[2], w, rnd, c * 1.15)]; self.tri(v[0], v[2], v[1]); self.tri(v[1], v[2], v[3])

BLADE = lambda t: .62 + 1.6 * t * (1 - t) - .55 * t ** 3     # narrow foot, widest near the middle, slim before the point
STALK = lambda t: .30

def plants(g, rng):
    """the blades and stalks of one clump, as numbers"""
    B, th0 = [], rng.random() * 6.283; K = [(g['R'] * np.sqrt((i + .35) / g['crowns']), th0 + i * 2.4) for i in range(g['crowns'])]
    for kind, n in (('long', g['long']), ('short', g['short']), ('flat', g['flat']), ('head', g['heads'])):
        for i in range(n):
            R, th = K[i % len(K)]; cx, cz = R * np.cos(th), R * np.sin(th); a = i / max(1, n) * 6.283 * 5.618 + rng.normal(0, .5); f = g['foot'] * np.sqrt(rng.random()) * (.5 if kind == 'head' else 1)
            out = np.array([np.cos(a), 0, np.sin(a)]) + np.array([cx, 0, cz]) / g['R'] * .55; out = unit(out)
            h = rng.uniform(*g['h']) if kind == 'long' else rng.uniform(*g['low']) if kind == 'short' else rng.uniform(*g['low']) * 1.35 if kind == 'flat' else g['box'][1][1] * (1.02 - .34 * i / max(1, n - 1))
            lean = abs(rng.normal(g['lean'], g['lean'] * .45)); curl = g['curl'] * rng.uniform(.45, 1.05)
            if kind == 'flat': lean, curl = rng.uniform(1.15, 1.4), rng.uniform(.1, .35)
            if kind == 'head': lean, curl = rng.uniform(.03, .20), rng.uniform(.10, .38)
            col = STRAW[g['pal'][rng.integers(len(g['pal']))]] * rng.uniform(.80, 1.18)
            if kind == 'flat': col = col * .6 + np.array([.20, .165, .12]) * .4
            B.append(dict(kind=kind, x=cx + np.cos(a) * f, z=cz + np.sin(a) * f, d=out, h=h, w=rng.uniform(*g['w']) / 1000 * (.85 if kind == 'short' else 1), lean=lean, curl=curl, col=col, rnd=rng.random(), face=rng.normal(0, .5), sway=rng.normal(0, .10),
                bleach=g['bleach'] * rng.uniform(.15, .75) * (.3 if kind == 'flat' else 1), kink=(rng.uniform(.35, .68), rng.uniform(.8, 1.6)) if kind == 'long' and rng.random() < g['kink'] else None))
    if g.get('fallen'): next(b for b in B if b['kind'] == 'long').update(d=unit(np.array([-1, 0, -.12])), h=.66, lean=.25, curl=.3, sway=0, kink=(.3, 1.0))   # one stalk has fallen over
    return B

def fitter(B, box, most=1.7):
    """stretch the centre lines, side by side from the middle, so that the clump fills its box"""
    (x0, z0), (x1, y1, z1) = box; pts = lambda L: np.concatenate([curve(b, np.linspace(0, 1, 7)) for b in L]); P = pts([b for b in B if b['kind'] != 'head']); m, M = P.min(0), P.max(0); top = pts(B)[:, 1].max(); k = lambda a, b: np.clip(a / b, .5, most)
    kx, kz, ky = (k(x0, m[0]), k(x1, M[0])), (k(z0, m[2]), k(z1, M[2])), y1 / top
    return lambda C: np.stack([C[:, 0] * np.where(C[:, 0] < 0, *kx), C[:, 1] * ky, C[:, 2] * np.where(C[:, 2] < 0, *kz)], 1)

def head(M, b, lod, wk=1.):
    """a stalk with its seed head: near = branches on both sides, nodding; mid = a kite and side slivers; far = a kite"""
    rng = np.random.default_rng(int(b['rnd'] * 1e6)); s0 = np.array([-b['d'][2], 0, b['d'][0]]); c = SEED * (.85 + .35 * b['rnd'])
    if lod == 0:
        M.ribbon(b, [0, .4, .75, 1], STALK); n = 11
        for i in range(n):
            t = .68 + .31 * i / (n - 1); p, q = M.fit(curve(b, [t, min(1, t + .02)])); up = unit(q - p) if t < .98 else UP; a = i * 2.4 + b['rnd'] * 6; o = unit(s0 * np.cos(a) + np.cross(up, s0) * np.sin(a)); L = (.085 - .040 * (i / (n - 1))) * rng.uniform(.85, 1.15) * (.8 if i == 0 else 1)
            tip = p + unit(up * 1.0 + o * .26 + b['d'] * .16) * L; M.sliver(p, tip, L * .046, t, b['rnd'], c * rng.uniform(.8, 1.2), o if abs(o @ up) < .9 else s0)
        return
    M.ribbon(b, [0, .8 if lod == 1 else .9], lambda t: .30 if t == 0 else 0, True) if lod == 1 else None
    a, m, e = M.fit(curve(b, [.68 if lod == 1 else 0, .84 if lod == 1 else .8, 1])); s = unit(s0 * np.cos(b['face']) + b['d'] * np.sin(b['face']))
    M.kite(a, m, e + UP * .02, s, .0085 * wk if lod == 1 else .0042 * wk, (.68 if lod == 1 else 0, .84, 1), b['rnd'], c if lod == 1 else c * .6 + b['col'] * .4)
    if lod == 1:
        for sg in (-1, 1): p = M.fit(curve(b, [.76 if sg < 0 else .83]))[0]; M.sliver(p, p + UP * .05 + s * sg * .022 + b['d'] * .012, .0045 * wk, .8, b['rnd'], c, np.cross(s, UP))

def area(M): P = np.array(M.P); I = np.array(M.I); return np.linalg.norm(np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]), axis=1).sum() / 2

def clump(g, B, lod, widen=1.):
    fit = fitter(B, g['box']); M = Clump(fit); H = [b for b in B if b['kind'] == 'head']; L = [b for b in B if b['kind'] != 'head']
    upright = fitter(B, g['box'], 1.)                       # stalks are not pulled sideways
    if lod == 0:
        for b in L:
            ts = {'long': [0, .22, .5, .78, 1], 'short': [0, .45, 1], 'flat': [0, .5, 1]}[b['kind']]
            if b['kink']: k = b['kink'][0]; ts = [0, k * .55, k, k + .05, 1]
            M.ribbon(b, ts, BLADE)
        M.fit = upright
        for b in H: head(M, b, 0)
        return M
    nb, nh = g['mid'] if lod == 1 else g['far']; mean = np.mean([b['col'] for b in L], 0); long = [b for b in L if b['kind'] == 'long']; short = [b for b in L if b['kind'] == 'short']; flat = [b for b in L if b['kind'] == 'flat']
    if lod == 1: a = min(len(long), round(nb * .62)); f = max(1, round(nb * .12)); pick = long[:a] + flat[:f] + short[:nb - a - f]
    else: # spread round the compass, so that the clump is not lopsided from afar
        o = sorted(long, key=lambda b: np.arctan2(b['d'][2], b['d'][0])); pick = [o[int((i + .5) * len(o) / nb)] for i in range(nb)]
    for b in pick:
        c = dict(b, w=b['w'] * widen, col=b['col'] * .75 + mean * .25)
        if lod == 2: c.update(lean=min(.8, b['lean'] + b['curl'] * .28), curl=0, kink=None, sway=0, face=0, h=b['h'] * 1.04)
        if lod == 1 and b['kink']: c['ts'] = [0, b['kink'][0], 1]
        M.ribbon(c, c.get('ts', [0, .58, 1]) if lod == 1 else [0, 1], BLADE if lod == 1 else lambda t: 1.)
    M.fit = upright
    for b in H[::max(1, len(H) // nh)][:nh] if nh else []: head(M, b, lod, 1 if lod == 1 else max(1, widen * .5))
    return M

def glb(path, name, M):
    b, views, acc = b'', [], []
    def add(a, ct, ty, tgt, mm=False):
        nonlocal b
        d = a.tobytes(); views.append(dict(buffer=0, byteOffset=len(b), byteLength=len(d), target=tgt)); b += d + b'\0' * (-len(d) % 4)
        x = dict(bufferView=len(views) - 1, componentType=ct, count=a.size if ty == 'SCALAR' else len(a), type=ty)
        if mm: x['min'] = a.min(0).tolist(); x['max'] = a.max(0).tolist()
        acc.append(x); return len(acc) - 1
    f = lambda x: np.asarray(x, '<f4')
    at = dict(POSITION=add(f(M.P), 5126, 'VEC3', 34962, True), NORMAL=add(f(M.N), 5126, 'VEC3', 34962), TEXCOORD_0=add(f(M.U), 5126, 'VEC2', 34962), TEXCOORD_1=add(f(M.V), 5126, 'VEC2', 34962), COLOR_0=add(f(M.C), 5126, 'VEC3', 34962))
    i = add(np.asarray(M.I, '<u2').ravel(), 5123, 'SCALAR', 34963)
    j = dict(asset=dict(version='2.0', generator='meshmoor grass'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)], meshes=[dict(name=name, primitives=[dict(attributes=at, indices=i, material=0)])], materials=[MAT], accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(b))])
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(b)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(b), 0x004E4942) + b)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for si, (k, g) in enumerate(KIND.items()):
        B = plants(g, np.random.default_rng(700 + si)); near = clump(g, B, 0); A = area(near)
        for lod, suf, share in ((0, '', 1), (1, '_mid', .8), (2, '_far', .75)):
            if lod == 0: M = near
            else: # fewer blades, wider, so that a clump covers as much of the picture as before
                w = 1.
                for _ in range(6): M = clump(g, B, lod, w); w = min(w * A * share / area(M), 8)
            C, I = np.array(M.C), np.array(M.I); X = np.array(M.P)[I]; a = np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1); M.C = np.clip(C * g['light'][lod] / ((C[I].mean((1, 2)) * a).sum() / a.sum()), 0, 1)
            P = np.array(M.P); P[:, 1] = np.maximum(P[:, 1], 0); M.P = list(P); glb(f'{OUT}/{k}{suf}.glb', k + suf, M)
            print(k + suf, len(M.I), 'tris, area', round(area(M), 4), 'box', P.min(0).round(3), P.max(0).round(3), 'colour', np.mean(M.C, 0).round(3))
