"""Maitreya as the laughing monk Budai: bare belly, open robe, one knee up, prayer beads over the knee, the other hand on the cloth bag.
python3 tools/temple/maitreya.py      Five plain materials and no vertex colours (the game expects them), so every detail is a shape."""
from carve import *
STONE, GLD, FLESH, BLK, RED = [np.full(3, i / 10) for i in range(5)]      # stand-ins: the number of the material
DX = -.105                                                               # the old outline is not centred: the bag sticks out on one side
Hc = A(0, 1.75, .05)

# ---------------- skin ----------------
def trunk(p):
    m = mirror(p); d = join(.09, ell(p, (0, .92, .13), (.355, .315, .335)), ell(p, (0, 1.20, .02), (.30, .24, .22)), cap(m, (.06, 1.36, -.01), (.27, 1.32, -.01), .11, .105))
    d = join(.05, d, ell(m, (.125, 1.215, .165), (.135, .10, .085))); d = carve(d, ell(p, (0, .90, .475), (.026, .03, .04)), .03); return join(.05, d, cap(p, (0, 1.36, 0), (0, 1.60, .05), .155, .155))
def skull(p):
    q = p - Hc; m = mirror(q); d = join(.07, ell(q, (0, .075, -.02), (.225, .225, .235)), ell(q, (0, -.075, .02), (.245, .165, .205)), ell(q, (0, -.17, .03), (.19, .085, .165)))
    d = join(.045, d, ell(m, (.125, -.055, .135), (.092, .078, .085)), ell(q, (0, -.165, .165), (.062, .045, .05))); d = join(.03, d, cap(m, (.03, .085, .195), (.12, .085, .155), .028, .022))
    d = carve(d, ell(m, (.088, .035, .235), (.055, .026, .04)), .03); d = join(.03, d, ell(m, (.088, .03, .165), (.045, .03, .04)))
    d = join(.022, d, cap(q, (0, .055, .2), (0, -.01, .25), .018, .034), ell(m, (.034, -.022, .225), (.024, .02, .028)))
    d = carve(d, cap(m, (0, -.115, .235), (.095, -.075, .20), .020, .010), .018); d = join(.03, d, ell(q, (0, -.255, .06), (.165, .05, .13)))
    return d
def ears(p):
    m = mirror(p - Hc); d = join(.03, ell(m, (.245, .02, -.02), (.028, .10, .062)), cap(m, (.245, -.06, -.005), (.262, -.215, .015), .024, .032)); return carve(d, ell(m, (.275, .025, -.005), (.022, .062, .034)), .015)

# ---------------- cloth ----------------
def folds(p, k=1):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; a = np.arctan2(x, z); back = np.clip(-z / .12, 0, 1)
    front = .009 * k * np.sin(a * 11 + y * 5) * np.clip((1.38 - y) / .25, 0, 1)
    b = np.arctan2(x, -z); drop = .026 * (1 - 2 * np.abs(np.cos(b * 4.4 + .25 * np.sin(y * 9))) ** .8) * np.clip((1.10 - y) / .3, 0, 1)      # long folds that open towards the hem
    swag = .017 * np.sin((y - 1.3 * x * x) * 40) * np.clip((y - 1.0) / .1, 0, 1) * np.clip((1.44 - y) / .08, 0, 1)                      # hanging curves between the shoulders
    return front * (1 - back) + (drop + swag) * back
def sleeve(p, S_, E, W):
    u = unit(W - E); pl = .007 * np.sin(p[..., 1] * 55 + p[..., 0] * 30) + .008 * np.sin(((p - E) @ u) * 60 + p[..., 1] * 14); c = join(.06, cap(p, S_, E, .118, .105), cap(p, E, E + u * .125, .098, .112), cap(p, E + A(0, -.05, .02), E + u * .12 + A(0, -.11, 0), .07, .075)); return smax(c, (p - E) @ u - .135, .008) + pl
ELB, WR = A(-.50, 1.10, .02), A(-.47, 1.115, .235)
ELB2, WR2 = A(.50, 1.13, -.03), A(.50, 1.06, .17)
OY, OW = [.6, .75, .95, 1.1, 1.2, 1.38, 1.47], [.27, .315, .325, .28, .232, .148, .115]
def opening(p):
    """> 0 where the robe hangs open over the belly"""
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; w = np.interp(y, OY, OW); return np.minimum(w - x, (z + .03) * 1.0)
def shell(p):
    d = join(.07, trunk(p), ell(p, (0, .72, -.10), (.36, .30, .25)), ell(p, (0, .54, -.10), (.41, .30, .285))) - .034; d = d + folds(p); d = smax(d, p[..., 1] - 1.475 + .10 * np.clip(p[..., 2], -.2, .2), .02)
    for S_, E, W, dr in ((A(-.29, 1.335, -.01), ELB, WR, .05), (A(.29, 1.335, -.01), ELB2, WR2, .05)):
        d = join(.05, d, sleeve(p, S_, E, W))
    return d
def robe(p): return smax(shell(p), opening(p), .012)
def cuff_in(p):
    return np.minimum(*[smax(cap(p, E + unit(W - E) * .07, E + unit(W - E) * .3, .082, .086), 0 * p[..., 0] - 1, .01) for E, W in ((ELB, WR), (ELB2, WR2))])
def robe2(p): return smax(robe(p), -cuff_in(p), .008)
def border():
    """middle line of the coloured edge: up the left side of the opening, round the neck, down the other side"""
    y = np.array([.66, .74, .82, .90, .98, 1.06, 1.14, 1.22, 1.30, 1.38, 1.44]); x = np.interp(y, OY, OW) + .012; O = np.stack([x, y, 0 * y], -1); one = O + A(0, 0, 1) * (reach(shell, O, A(0, 0, 1)[None], .7) + .004)[:, None]
    t = np.array([48, 85, 130, 180]); two = np.stack([.178 * S(t), [1.474, 1.482, 1.486, 1.488], .19 * C(t) - .005], -1); k = np.concatenate([one, two]); return np.concatenate([k, (k * A(-1, 1, 1))[:-1][::-1]])
def pants(p):
    f = .009 * np.sin(p[..., 0] * 26 + p[..., 2] * 24 + p[..., 1] * 18)
    seat = join(.1, ell(p, (0, .64, -.06), (.40, .17, .30)), ell(p, (0, .60, .12), (.36, .12, .26)))
    fold = join(.06, cap(p, (.17, .66, .02), (.50, .635, .20), .145, .115), cap(p, (.50, .625, .20), (.06, .60, .385), .108, .078))                         # his left leg lies folded
    up = join(.05, cap(p, (-.15, .68, .0), (-.50, .965, .185), .15, .115), cap(p, (-.50, .965, .185), (-.455, .64, .285), .110, .118))                       # his right knee is up
    d = join(.05, seat, fold, up) + f; return np.maximum(d, .526 - p[..., 1])
def bag(p):
    q = p - A(.60, .525, .12); d = join(.07, ell(q, (.03, .135, 0), (.26, .20, .235)), ell(q, (-.03, .30, .01), (.16, .14, .15)), ell(q, (.12, .08, .08), (.16, .11, .15))); a = np.arctan2(q[..., 0], q[..., 2]); k = np.clip((q[..., 1] - .05) / .25, 0, 1); d = d + .021 * k * np.sin(a * 8 + 2 * q[..., 1])
    neck = cap(q, (-.045, .38, .01), (-.06, .45, .01), .062, .045); top = cap(q, (-.06, .47, .01), (-.055, .525, .01), .05, .085) + .012 * np.sin(a * 6); return np.maximum(join(.05, d, neck, top), np.interp(p[..., 0], [.47, .56], [.526, .45]) - p[..., 1])

def piece(f, sdf, lo, hi, step, target, col, weight=None, half=False, crease=50, split=None, other=None):
    T = low(sdf, lo, hi, step, target, weight, half); C_ = np.repeat(col[None], len(T), 0)
    if split is not None: a, b = cut(T, split); T = np.concatenate([a, b]); C_ = np.r_[np.repeat(other[None], len(a), 0), np.repeat(col[None], len(b), 0)]
    f.tris(T, C_, crease); return T

def budai():
    f = Fig()
    piece(f, trunk, (-.5, .5, -.4), (.5, 1.6, .55), .016, 210, FLESH, lambda V: np.where((V[:, 2] > .02) & (V[:, 1] > .65), 1 + (V[:, 1] > 1.38), .02), True, 80)
    g = lambda V: .15 + 2 * np.exp(-(((mirror(V) - Hc - A(.05, -.02, .2)) / A(.12, .14, .1)) ** 2).sum(1))
    T = piece(f, skull, Hc - .36, Hc + .36, .011, 520, FLESH, g, True, 80); piece(f, ears, Hc - A(.36, .3, .2), Hc + A(.36, .2, .2), .008, 170, FLESH, None, True, 60)
    face = lambda x, y, up=.003: np.array([x, Hc[1] + y, 1 - cast(A(x, Hc[1] + y, 1)[None], A(0, 0, -1)[None], T)[0] + up])
    for k in (-1, 1):                                                    # laughing eyes, thin brows
        x = np.array([.040, .060, .088, .116, .134]); y = np.array([.020, .037, .044, .036, .016]); w = np.array([.003, .0075, .009, .0075, .003]); f.strip([face(k * a, b - c, .003) for a, b, c in zip(x, y, w)][::k], [face(k * a, b + c, .003) for a, b, c in zip(x, y, w)][::k], BLK)
        x = np.array([.036, .062, .096, .138]); y = np.array([.098, .118, .121, .094]); w = np.array([.007, .009, .008, .002]); f.strip([face(k * a, b - c, .003) for a, b, c in zip(x, y, w)][::k], [face(k * a, b + c, .003) for a, b, c in zip(x, y, w)][::k], BLK)
    x = np.linspace(-1, 1, 9); up = [face(a * .10, -.112 + .036 * a * a, .004) for a in x]; dn = [face(a * .10, -.112 + .036 * a * a - .034 * (1 - a * a) ** .7 - .001, .004) for a in x]; f.strip(dn, up, BLK); f.strip([face(a * .052, -.112 + .036 * a * a * .27 - .036, .007) for a in x[::2]], [face(a * .06, -.112 + .036 * a * a * .36 - .022 - .004 * (1 - a * a), .007) for a in x[::2]], RED)   # open mouth and tongue
    piece(f, robe2, (-.78, .45, -.5), (.78, 1.6, .55), .012, 568, GLD, lambda V: np.where(np.abs(opening(V)) < .05, 1.2, .6), False, 48)
    band(f, border()); hems(f)
    piece(f, pants, (-.75, .48, -.5), (.75, 1.2, .6), .016, 270, GLD, lambda V: np.where(V[:, 1] < .535, .02, 1), False, 60)
    piece(f, bag, (.25, .48, -.3), (1., 1.2, .5), .014, 260, RED, lambda V: np.where(V[:, 1] < .535, .02, 1), False, 45)
    b = A(.60, .525, .12); f.tube([b + A(-.057 + .068 * math.sin(a), .455 + .006 * math.sin(3 * a), .01 + .066 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 10)], [.016] * 10, 4, GLD, 60, (False, False), up=(0, 1, 0))
    beads(f)
    # hands and feet
    for E, W in ((ELB, WR), (ELB2, WR2)): f.tube([E + (W - E) * .3, W], [.05, .042], 7, FLESH, 80, (False, False))
    hand(f, WR, (-.05, -.35, .9), (0, -1, -.4), -1, (.25, .35, .45, .5), (.5, .2), FLESH, 1.35, .05); hand(f, WR2, (.35, -.35, .7), (.1, -1, -.2), 1, (.6, .65, .7, .75), (.6, .5), FLESH, 1.35, .05)
    foot(f, (-.455, .57, .30), (-.47, .55, .50), (0, -1, 0), FLESH, 1.15); foot(f, (.10, .60, .40), (-.14, .585, .43), (0, .2, -1), FLESH, 1.1)
    return f
def band(f, K):
    """flat strip that lies on the robe"""
    e = 1e-3; n = np.stack([shell(K + d) - shell(K - d) for d in np.eye(3) * e], -1); n /= np.linalg.norm(n, axis=1)[:, None]; t = np.gradient(K, axis=0); s = np.cross(n, t); s /= np.linalg.norm(s, axis=1)[:, None]
    f.grid([K - s * .026 - n * .03, K - s * .022 + n * .012, K + s * .022 + n * .012, K + s * .026 - n * .03], RED, 50)
def ring(f, sdf, C, D, up, w, lift=.007, col=RED, loop=True):
    """coloured edge: rays D from C out to the cloth, a strip of width w along `up` lying just on it"""
    G = [(C + up * h) + D * (reach(sdf, C + up * h, D, .6) + l)[:, None] for h, l in ((-w / 2, -.012), (-w / 2, lift), (w / 2, lift), (w / 2, -.012))]; f.grid(G, col, 50, loop)
def hems(f):
    """red edge along the back of the robe"""
    a = np.radians(np.linspace(98, 262, 27)); ring(f, shell, A(0, .553, -.06), np.stack([np.sin(a), 0 * a, np.cos(a)], 1), A(0, 1, 0), .036, .006, RED, False)

# ---------------- throne ----------------
def outline(inset, y, hx, hz, cut=.045):
    x, z = hx - inset, hz - inset; c = cut; return [A(a, y, b) for a, b in ((-x + c, z), (x - c, z), (x, z - c), (x, -z + c), (x - c, -z), (-x + c, -z), (-x, -z + c), (-x, z - c))]
def petals(f, hx, hz, y0, i0, y1, i1, nx, nz):
    """a row of lotus petals from the waist (height y0, inset i0) out to the slab (y1, i1)"""
    for ax, n, L, d in ((0, nx, hx, hz), (2, nz, hz, hx)):
        for sd in (1, -1):
            for k in range(n):
                w = 2 * (L - .035) / n; c = -L + .035 + w * (k + .5); h = y1 - y0
                def at(u, t, out):
                    a = c + u * w * .5; o = d - (i0 + (i1 - i0) * t) + out; q = A(a, y0 + h * t, o) if ax == 0 else A(o, y0 + h * t, -a); return q * (A(sd, 1, sd))
                rim = [at(-.6, 0, -.004), at(.6, 0, -.004), at(.93, .45, .002), at(.62, .8, .010), at(0, 1.0, .026), at(-.62, .8, .010), at(-.93, .45, .002)]; m = at(0, .5, .040); T = [[m, rim[i], rim[(i + 1) % 7]] for i in range(7)]
                f.tris([t if h > 0 else t[::-1] for t in T], STONE, 28)
def pedestal():
    """stone seat with a drawn-in waist between two rows of petals; same outer box as the old block"""
    f = Fig(); hx, hz = .55, .5
    P = [(0, 0), (0, .046), (.016, .056), (.040, .056), (.105, .158), (.105, .166), (.125, .172), (.125, .232), (.105, .238), (.105, .246), (.040, .348), (.012, .348), (0, .358), (0, .392), (.008, .4)]
    G = [outline(i, y, hx, hz) for i, y in P]; f.grid(G, STONE, 35, True); f.tris([[G[-1][0], G[-1][k], G[-1][k + 1]] for k in range(1, 7)], STONE, 10)
    petals(f, hx, hz, .158, .105, .062, .040, 6, 5); petals(f, hx, hz, .246, .105, .342, .040, 6, 5)
    for x in (-.41, -.14, .14, .41):
        for z in (1, -1): f.box((x, .202, z * (hz - .122)), (.034, .064, .03), STONE)
    for z in (-.36, 0, .36):
        for x in (1, -1): f.box((x * (hx - .122), .202, z), (.03, .064, .034), STONE)
    for t in f.P: t += A(DX, 0, -.017)
    return f
def cushion(f):
    G = [[q + A(DX, 0, -.017) for q in outline(i, y, .49, .44, .06)] for i, y in ((.03, .4), (.004, .418), (0, .440), (0, .490), (.008, .512), (.034, .525))]; f.grid(G, GLD, 60, True); f.tris([[G[-1][0], G[-1][k], G[-1][k + 1]] for k in range(1, 7)], GLD, 10)
    f.grid([[q + A(DX, 0, -.017) for q in outline(i, y, .49, .44, .06)] for i, y in ((.004, .446), (-.007, .450), (-.007, .478), (.004, .482))], RED, 30, True)
def beads(f, n=23):
    """prayer beads round the neck, on the chest"""
    top = lambda p: np.minimum(shell(p), trunk(p) - .03)
    for i in range(n):
        a = (i / (n - 1) * 2 - 1); x = .205 * math.sin(a * 2.15); y = 1.115 + .355 * abs(a) ** 1.9; o = A(x, y, 0)[None]; z = reach(top, o, A(0, 0, 1)[None], .7)[0]; r = .032 if i != n // 2 else .044; c = A(x, y, max(z, .02) - .004); f.lathe(c, [(0, -r), (r * .87, -r * .5), (r * .87, r * .5), (0, r)], 6, BLK if i != n // 2 else RED, 80)
def main():
    f = budai()
    for t in f.P: t += A(DX, 0, 0)
    cushion(f)
    path = os.path.join(os.environ.get('OUT', OUT), 'maitreya.glb'); raw = open(os.path.join(OUT, 'maitreya.glb'), 'rb').read(); mats = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]])['materials']
    P, N, C_ = f.merged(); kind = np.rint(C_[:, 0, 0] * 10).astype(int); S0 = pedestal().merged()
    print('box', P.reshape(-1, 3).min(0).round(3), P.reshape(-1, 3).max(0).round(3)); v = seen(np.concatenate([P, S0[0]])); S0 = [x[v[len(P):]] for x in S0]; v = v[:len(P)]; print('hidden', (~v).sum(), [int((kind[v] == i).sum()) for i in range(5)]); P, N, kind = P[v], N[v], kind[v]
    print(save(path, 'maitreya', [('clutter_1', 0, S0[0], S0[1], None)] + [(f'body_{i}', i, P[kind == i], N[kind == i], None) for i in (1, 2, 3, 4)], mats))
if __name__ == '__main__': main()
