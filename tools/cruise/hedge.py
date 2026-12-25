"""The liner's clipped hedge in a teak box (people hide behind it) and the light copy of the big potted palm that stands everywhere.
python3 tools/cruise/hedge.py [hedge_box] [potted_palm_mid]   (needs numpy and bpy, see kit.py). Same leaves and same joinery as planters.py.
potted_palm_mid is built here, not cut down by lod.mjs: thinning the full palm tore the brass bowl and ate the leaflets."""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; import planters
from planters import ROOT, JOINT, sn, cs, pi, lin, unit, key, ivory
ZC = .12                                                         # the box stands 12 cm in front of the origin
SLAB = V(.745, .575, .264); MID = V(0, 1.19, ZC); RND = .12         # half sizes, middle and rounding of the clipped foliage

def out_of_slab(P):
    """direction away from a rounded slab, for lighting the leaves as one clipped mass"""
    q = np.asarray(P, float) - MID; c = np.clip(q, -(SLAB - RND), SLAB - RND); d = q - c; far = np.linalg.norm(d, axis=-1, keepdims=True)
    inside = np.zeros_like(q); k = np.argmin(SLAB - np.abs(q), axis=-1); np.put_along_axis(inside, k[..., None], np.sign(np.take_along_axis(q, k[..., None], -1)), -1)
    return np.where(far > 1e-6, d / (far + 1e-9), inside)

class Green(planters.Planter):
    """tints per leaf; `mass` gives the soft normal of a point, or None to keep the real ones"""
    mass = None; ao = (.55, .45)
    def bake(s, **kw):
        out = Model.bake(s, **kw)
        for n in out.values():
            if 'Leaf' not in n: continue
            U, idx, ao = n['Leaf']; P = U[:, :3]
            if s.mass: d = s.mass(P); q = U[:, 3:6] * (1 - s.soft) + d * s.soft; U[:, 3:6] = q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-9)
            n['Leaf'] = (U, idx, np.clip((s.ao[0] + s.ao[1] * ao) * np.array([s.tint.get(key(p), 1.) for p in P]), .03, 1))
        return out

def case(m, r, X, Z, H, zc, boards, post=.07, rim=.03, lip=.05):
    """framed teak box: corner posts, rails, upright boards set back, mitred rim; every timber is cut from a single plank of the picture"""
    def side(k): a = k * pi / 2; w, e = ((X, Z), (Z, X))[k % 2]; return w, lambda u, y, o: V(cs(a) * u + sn(a) * (e + o), y, zc - sn(a) * u + cs(a) * (e + o))
    def timber(at, u0, u1, y0, y1, o0, o1, up, k, mitre=0, across=(0, 1)):
        L = (y1 - y0) if up else (u1 - u0); f = min(1, .95 / (max(L, .01) / 1.2)) / 1.2; v0 = 1 - JOINT[k] / 512 + .015; A = lambda t: k / 8 + .014 + .097 * (across[0] + (across[1] - across[0]) * t)
        g = [(A(0), v0), (A(1), v0), (A(1), v0 + L * f), (A(0), v0 + L * f)] if up else [(A(0), v0), (A(0), v0 + L * f), (A(1), v0 + (L - mitre) * f), (A(1), v0 + mitre * f)]
        m.quads('Teak', [[at(u0, y0, o0), at(u1, y0, o0), at(u1 - mitre, y1, o1), at(u0 + mitre, y1, o1)]], [g], 30)
    for c in range(4):
        w, at = side(c); n = boards[c % 2]; i = w - post; ks = [int(q) for q in r.permutation(8)]
        for j in range(n): u0, u1 = -i + 2 * i * j / n, -i + 2 * i * (j + 1) / n; o = -.024 - .005 * r.random(); timber(at, u0 + .0035, u1 - .0035, .09, H - .045, o, o, True, ks[j % 8])
        m.quads('Dark', [[at(-w, .05, -.036), at(w, .05, -.036), at(w, H, -.036), at(-w, H, -.036)]], [[(0, 0), (1, 0), (1, .5), (0, .5)]], 20)
        timber(at, -i, i, .03, .09, -.005, -.005, False, ks[5]); timber(at, -i, i, .09, .091, -.005, -.03, False, ks[5]); timber(at, -i, i, H - .05, H, -.005, -.005, False, ks[6])
        for s in (-1, 1): a, b = sorted((s * w, s * i)); timber(at, a, b, 0, H, 0, 0, True, (c + (s > 0)) % 4); q = [at(s * i, y, o) for y, o in ((0, 0), (H, 0), (H, -.036), (0, -.036))]; m.quads('Teak', [q if s > 0 else q[::-1]], [[(.02, .2), (.02, .6), (.05, .6), (.05, .2)][::1 if s > 0 else -1]], 20)
        t = H + lip; R = [(H, 0), (H, rim), (t - .01, rim), (t, rim - .01), (t, -.055), (H + .01, -.055)]
        for (y0, o0), (y1, o1), ac in zip(R, R[1:], [(0, .2), (.2, .4), (.4, .5), (.5, 1), (0, .3)]): timber(at, -w - o0, w + o0, y0, y1, o0, o1, False, ks[7], o0 - o1, ac)

def hedge_box(m):
    r = np.random.default_rng(3); m.soft = .55; m.mass = out_of_slab; m.ao = (.72, .4)
    case(m, r, .75, .25, .485, ZC, (6, 2)); a, b = .70, .20
    m.grid('Dark', [[(x, .505 + (.03 * r.random() if abs(x) < a - .01 and abs(z) < b - .01 else 0), ZC + z) for x in lin(-a, a, 7)] for z in lin(b, -b, 4)], ang=80)
    for s, name in ((-1, 'leaf_L'), (1, 'leaf_R')):
        with m.part(name, (s * .4, .5, ZC)):
            for x in (.2, .54): j = r.uniform(-.03, .03, 2); m.tube('Wood', [(s * x, .5, ZC), (s * x + j[0], .62, ZC + .02), (s * x + j[1], .8, ZC)], [.019, .015, .012], 4)
            half(m, r, s)

def half(m, r, s):
    """one half of the clipped hedge: a dark lumpy inside, then leaves spread evenly over the faces, also where the halves meet: the game pulls them apart right in front of the player"""
    x0, x1 = (-.02, SLAB[0] - .04); y0, y1 = MID[1] - SLAB[1] + .03, MID[1] + SLAB[1] - .05; h = SLAB[2] - .035
    ring = [(x0, h - .07), (x0 + .07, h), (x1 - .07, h), (x1, h - .07), (x1, -h + .07), (x1 - .07, -h), (x0 + .07, -h), (x0, -h + .07)]; ring = ring if s < 0 else ring[::-1]
    cx = (x0 + x1) / 2; rows = []
    for y, k in ((y0, 0), (y0, .8), (y0 + .1, 1), ((y0 + y1) / 2, 1), (y1 - .07, 1), (y1, .8), (y1, 0)):
        rows.append([V(s * (cx + (x - cx) * k), y, ZC + z * k) + (r.uniform(-.016, .016, 3) * (0 if k == 0 else 1)) for x, z in ring])
    for row in rows:
        for p in row: m.tint[key(p)] = .22
    m.grid('Leaf', [q[::-1] for q in rows], True, ang=80)
    W, Hh, D = SLAB; faces = [((0, 0, 1), W * 2 * Hh, .95), ((0, 0, -1), W * 2 * Hh, .8), ((s, 0, 0), 2 * D * 2 * Hh, .85), ((0, 1, 0), W * 2 * D, 1.25), ((-s, 0, 0), 2 * D * 2 * Hh, 1.05)]; N = 384; tot = sum(q * k for _, q, k in faces)
    for nrm, area, k in faces:
        n = int(round(N * area * k / tot)); nrm = V(*nrm); inner = nrm[0] == -s; g = (.7548777, .5698403); o = r.random(2)
        for i in range(n):
            u, v = (o[0] + i * g[0]) % 1, (o[1] + i * g[1]) % 1           # evenly spread, never in rows
            if nrm[2]: p = V(s * W * u, MID[1] + Hh * (2 * v - 1), ZC + nrm[2] * D)
            elif nrm[1]: p = V(s * W * u, MID[1] + Hh, ZC + D * (2 * v - 1))
            else: p = V(s * (-.03 if inner else W), MID[1] + Hh * (2 * v - 1), ZC + D * (2 * u - 1) * (.76 if inner else 1))
            d0 = nrm if inner else out_of_slab(p + nrm * .02); q = p - MID; c = np.clip(q, -(SLAB - RND), SLAB - RND)
            if not inner: p = MID + c + d0 * RND if np.linalg.norm(q - c) > 1e-6 else p     # follow the rounded edge
            p = p - d0 * r.uniform(.0, .055); t = unit(np.cross(d0, r.normal(size=3)) + V(0, .45, 0)); d = unit(t + d0 * (r.uniform(.05, .3) if inner else r.uniform(.2, .7))); L = .152 * r.uniform(.8, 1.25)
            low = np.clip((p[1] - .62) / .5, 0, 1); ivory(m, r, p - d * L * .35, d, d0, L, .084 * r.uniform(.85, 1.2), r.random(2), r.uniform(.6, 1.) * (.78 + .22 * low) * (.8 if inner else 1))

def potted_palm_mid(m):
    m.ao = (.4, .6); m.soft = .45; m.mass = lambda P: (lambda d: d / np.linalg.norm(d, axis=1, keepdims=True))(P - V(0, .45, 0))
    m.box('Mahogany', 0, .04, 0, .42, .08, .42, .015)
    seg = 20; a = np.arange(seg) / seg * 2 * pi; prof = [(.15, .08, 0), (.155, .1, 0), (.08, .13, 0), (.062, .17, 0), (.085, .195, 0), (.15, .222, .5), (.24, .31, 1), (.262, .41, .35), (.252, .5, 0), (.225, .55, 0), (.285, .59, 0), (.285, .605, 0), (.232, .6, 0), (.222, .56, 0)]
    m.grid('Brass', [[(q * (1 + .06 * f * (.6 if k % 2 else -.6)) * sn(t), y, q * (1 + .06 * f * (.6 if k % 2 else -.6)) * cs(t)) for k, t in enumerate(a)] for q, y, f in prof], True, ang=46)   # the ribs of the bowl are the ring itself, in and out
    for s in (-1, 1): m.torus('Brass', s * .283, .435, 0, .042, .0085, 9, 4, 'x'); m.ball('Brass', s * .262, .485, 0, .026, 6)
    m.lathe('Dark', [(.226, .563), (.12, .578), (0, .588)], 10)
    r = np.random.default_rng(8); q8 = np.random.default_rng(9)     # r places the fronds exactly as in the full palm, q8 does the rest
    def frond(az, el, L, y0, droop):
        d = V(sn(az), 0, cs(az)); sd = V(cs(az), 0, -sn(az)); t = lin(0, 1, 7); e = el - droop * t ** 1.4; st = L / 6; q = np.cumsum(np.r_[[[0, 0, 0]], [st * (d * cs(k) + V(0, sn(k), 0)) for k in (e[:-1] + e[1:]) / 2]], 0) + V(0, y0, 0) + d * .03; tint = q8.uniform(.78, 1.)
        up = [np.cross(d * cs(k) + V(0, sn(k), 0), sd) for k in e]; w = .011 * (1 - .8 * t) + .0015     # stem: a folded strip, two sides
        for i in range(6):
            A, B = q[i], q[i + 1]; a0, a1, c0, c1 = A - sd * w[i], B - sd * w[i + 1], A + sd * w[i], B + sd * w[i + 1]; A, B = A - up[i] * w[i] * np.sign(up[i][1] or 1), B - up[i + 1] * w[i + 1] * np.sign(up[i + 1][1] or 1); m.leaf([[a0, A, B], [a0, B, a1], [A, c0, c1], [A, c1, B]], [[(.1, .1), (.12, .1), (.12, .3)], [(.1, .1), (.12, .3), (.1, .3)], [(.12, .1), (.14, .1), (.14, .3)], [(.12, .1), (.14, .3), (.12, .3)]], tint * 1.05)
        n = N_LEAFLETS; r.random(38)
        for i in range(n):
            u = .2 + .8 * i / (n - 1); c = np.array([np.interp(u, t, q[:, k]) for k in range(3)]); k = np.interp(u, t, e); fw = d * cs(k) + V(0, sn(k), 0); hi = np.cross(fw, sd); hi = hi if hi[1] > 0 else -hi; ln = L * .36 * sn(pi * min(u * .85 + .14, 1)) + .05
            for s in (-1, 1):
                di = unit(fw * (.55 + .5 * u) + sd * s * (1.05 - .6 * u - .3 * u ** 6) + hi * .28); b = c + di * ln * .45; e2 = c + di * ln - V(0, .3 * ln, 0); wv = unit(np.cross(di, hi)) * .024 * (1 + q8.random() * .35); o = q8.random() * .5
                m.leaf([[c, b - wv, b + wv], [b - wv, e2, b + wv]], [[(o + .05, 0), (o, .2), (o + .1, .2)], [(o, .2), (o + .05, .45), (o + .1, .2)]], tint * q8.uniform(.85, 1.))
    for i in range(15): frond(i * 2.4 + r.random() * .4, 1.5 - .055 * i + .08 * r.random(), .935 * (1.0 + .3 * r.random()), .57, .6 + .05 * i)
    for i in range(14):                                            # short young leaves that hide the foot of the stems
        az = i * 2.4; o = V(sn(az), 0, cs(az)); ivory(m, r, o * .05 + V(0, .57, 0), unit(o + V(0, r.uniform(.7, 1.6), 0)), V(0, 1, 0) - o * .3, r.uniform(.22, .32), .085, r.random(2), r.uniform(.6, .85), .22)
N_LEAFLETS = 14

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8')); it = I['categories']['nature']['items']
    for n in sys.argv[1:] or ['hedge_box', 'potted_palm_mid']:
        f = os.path.join(ROOT, 'nature', n + '.glb'); m = Green(n); globals()[n](m); tri, size = m.save(f); print(n, tri, size, os.path.getsize(f))
        if n in it: it[n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
