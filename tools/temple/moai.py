"""Moai, near / mid / far: heavy brow, long nose, pouting lips, long ears, arms along the sides with long fingers meeting under the belly, belt at the back, hewn surface, on a darker platform of fitted stones.
python3 tools/temple/moai.py      Two plain materials and no vertex colours, as before; the darker one is used for the deep places and the platform."""
from carve import *

JOINTS = [k * 45 + d for k, d in enumerate((22, 18, 25, 22, 26, 20, 24, 21))]
def slab(p, cuts=True):
    """platform of fitted stones: the old low block, cut by joints, on a wider foot"""
    a = np.degrees(np.arctan2(p[..., 0], p[..., 2])) % 360; x, y, z = p[..., 0], p[..., 1], p[..., 2]; wob = .014 * np.sin(np.radians(a) * 3 + 1) + .010 * np.sin(np.radians(a) * 7 + y * 9)
    d = rbox(p, (0, .02, 0), (.65, .15, .65), .035) + np.abs(wob) + .16 * np.maximum(np.abs(x) + np.abs(z) - .98, 0) * 4; r = np.hypot(x, z)
    if not cuts: return d
    joint = np.min([r * np.abs(np.sin(np.radians(a - k))) + np.where(np.cos(np.radians(a - k)) > 0, 0, 9) for k in JOINTS], 0); return smax(d, .021 - joint - np.clip(.52 - r, 0, 1), .02)
def statue(p, fine=2):
    m = mirror(p); x, y, z = m[..., 0], p[..., 1], p[..., 2]
    # trunk: narrow at the foot, broad square shoulders, round belly
    hw = np.interp(y, [.1, .5, .9, 1.2, 1.32, 1.42], [.44, .43, .44, .455, .42, .29]); hd = np.interp(y, [.1, .5, .9, 1.2, 1.42], [.29, .30, .27, .25, .19]); e = 3.2
    d = ((x / hw) ** e + (np.abs(z + .02) / hd) ** e) ** (1 / e) - 1; d = smax(d * .24, y - 1.44, .10); d = join(.10, d, ell(p, (0, .72, .13), (.29, .30, .20)), ell(m, (.17, 1.17, .14), (.17, .11, .10)))
    if fine:                                                             # collar bones, breast line, nipples
        d = join(.03, d, cap(m, (.035, 1.27, .25), (.30, 1.355, .155), .034, .026)); d = carve(d, cap(m, (.02, 1.215, .30), (.24, 1.29, .25), .022, .018), .03); d = carve(d, cap(m, (.03, 1.035, .315), (.27, 1.055, .245), .024, .018), .035); d = join(.012, d, ell(m, (.185, 1.125, .243), (.024, .024, .02)))
    # head: tall block, flat face, back sloping in
    hw = np.interp(y, [1.36, 1.55, 1.8, 2.2, 2.45, 2.65], [.23, .315, .305, .305, .285, .245]); f = np.interp(y, [1.36, 1.5, 1.8, 2.25, 2.645], [.20, .31, .26, .285, .18]); b = np.interp(y, [1.36, 1.6, 2.2, 2.645], [-.2, -.25, -.28, -.18]); c, hd = (f + b) / 2, (f - b) / 2; e = 3.6
    h = (((x / hw) ** e + (np.abs(z - c) / hd) ** e) ** (1 / e) - 1) * .24; h = smax(h, y - 2.645, .07); h = smax(h, 1.38 - y + .25 * (z - .1), .06)
    h = join(.05, h, cap(m, (0, 1.50, .305), (.15, 1.515, .265), .07, .055), cap(m, (.15, 1.515, .265), (.28, 1.76, .06), .05, .04))                              # chin and jaw
    h = carve(h, ell(m, (.165, 2.105, .335), (.135, .105, .15)), .04); h = carve(h, ell(m, (.215, 1.86, .345), (.10, .19, .085)), .06)                                        # sockets, hollow cheeks
    h = join(.03, h, cap(m, (0, 2.25, .315), (.265, 2.225, .21), .066, .058))                                                                                    # brow
    h = join(.03, h, cap(p, (0, 2.24, .30), (0, 1.89, .385), .046, .072), cap(p, (0, 2.2, .25), (0, 1.89, .30), .045, .06), ell(m, (.076, 1.855, .335), (.052, .046, .065))); h = carve(h, ell(m, (.046, 1.808, .38), (.027, .02, .035)), .012)   # nose, nostrils
    h = join(.02, h, cap(m, (0, 1.705, .335), (.15, 1.68, .28), .034, .018), cap(m, (0, 1.635, .335), (.14, 1.65, .285), .034, .018)); h = carve(h, cap(m, (0, 1.669, .378), (.18, 1.664, .30), .009, .006), .012)
    ear = join(.03, rbox(m, (.325, 1.99, -.02), (.04, .28, .08), .03), ell(m, (.328, 1.71, -.005), (.038, .09, .06))); ear = carve(ear, ell(m, (.378, 2.03, -.012), (.036, .19, .042)), .015); h = np.minimum(h, ear)
    d = join(.05, d, h)
    # arms, and the long fingers on the belly
    arm = join(.04, cap(m, (.43, 1.22, -.01), (.46, .72, 0), .115, .10), cap(m, (.46, .72, 0), (.33, .475, .225), .095, .06)); d = join(.012, carve(d, cap(m, (.375, 1.16, .20), (.385, .74, .235), .030, .034), .03), arm)
    if fine == 0: d = join(.03, d, cap(m, (.31, .46, .23), (.08, .42, .325), .06, .045)); return d
    for i in range(4): a, b, c = (.33, .50 - .035 * i, .235 - .006 * i), (.19, .475 - .052 * i, .335 - .012 * i), (.035 + .018 * abs(i - 1), .475 - .054 * i, .352 - .014 * i); d = np.minimum(d, np.minimum(cap(m, a, b, .034, .029), cap(m, b, c, .029, .021)))
    d = np.minimum(d, cap(m, (.32, .53, .235), (.21, .61, .31), .034, .022))
    if fine == 1: return d
    d = carve(d, ell(p, (0, .70, .345), (.024, .024, .03)), .012)
    # back: spine and the belt with its ring
    d = join(.05, d, ell(m, (.20, 1.12, -.235), (.13, .17, .05))); d = carve(d, cap(p, (0, .60, -.33), (0, 1.3, -.29), .040, .030), .05)
    d = join(.012, d, cap(m, (0, .47, -.315), (.22, .48, -.295), .05, .05), cap(m, (.22, .48, -.295), (.42, .53, -.16), .05, .045))
    return d
def rough(p):
    """weather: soft dents, not mirrored"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; face = np.exp(-(((mirror(p) - A(.08, 1.93, .33)) / A(.2, .34, .15)) ** 2).sum(-1)); return (.006 * np.sin(x * 9 + y * 5 + 1) * np.sin(z * 8 - y * 7) + .004 * np.sin(x * 19 - z * 17 + y * 13)) + (1 - face) * chips(p)
def chips(p):
    """hewn stone: flat strokes with ridges between them, a few broken places"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; a = np.arctan2(x, z); t = lambda v: np.abs(v % 1 - .5) * 2
    d = .020 * (t(y * 2.6 + a * .5) - .5) + .016 * (t(a * 1.5 - y * 1.1 + .3) - .5)
    for c, r, k in (((.30, 2.60, .05), .16, .035), ((-.44, 1.36, .12), .15, .045), ((.50, .80, -.1), .13, .035), ((-.28, 2.5, -.2), .17, .035), ((.2, .3, -.3), .15, .03)): d = d - k * np.clip(1 - np.linalg.norm(p - A(*c), axis=-1) / r, 0, 1) ** .6
    return d * np.where(z < 0, 1 - np.exp(-((y - .48) / .1) ** 2), 1)                    # the belt stays whole
def weight(V):
    m = mirror(V); f = np.exp(-(((m - A(.08, 1.93, .33)) / A(.2, .36, .17)) ** 2).sum(1)); h = np.exp(-(((m - A(.15, .45, .33)) / A(.2, .13, .12)) ** 2).sum(1)); b = np.exp(-((V[:, 1] - .48) / .08) ** 2) * (V[:, 2] < -.1); return np.where(V[:, 1] < 0, .02, .34 + .9 * b + 2.4 * f + 1.8 * h)
def dark(p):
    """> 0 in the eye sockets and in the ear hollow"""
    m = mirror(p); e = -ell(m, (.165, 2.12, .25), (.125, .07, .16)); ear = -ell(m, (.36, 2.03, -.012), (.04, .165, .036)); return np.maximum(e, ear)

def build(target, stones, step, fine):
    """statue and platform apart, so the colour changes exactly where the stones begin"""
    T = low(lambda p: smax(statue(p, fine) - rough(p) * (.62 if fine else .45), .10 - p[..., 1], .01), (-.75, 0, -.75), (.75, 2.75, .75), step, target, weight); D, L = cut(T, dark); f = Fig(); f.tris(L, np.zeros(3), 38); f.tris(D, np.ones(3), 60)
    f.tris(low(slab if fine else lambda p: slab(p, False), (-.8, -.2, -.8), (.8, .3, .8), step, stones, lambda V: np.where(V[:, 1] < 0, .02, 1)), np.ones(3), 38); P, N, C_ = f.merged(); return P, N, C_[:, 0, 0] > .5
MATS = [{'name': f'Material_{i}', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': c, 'roughnessFactor': .85, 'metallicFactor': 0}} for i, c in enumerate(([0.25397158846300344, 0.23108151264566007, 0.18817410320995331, 1], [0.14435914227287386, 0.1273304073599658, 0.10227711063000239, 1]))]
BOX = [[-.664, 0, -.664], [.664, 2.645, .664]]
def main():
    for suf, t, sl, st, fine in (('', 1490, 326, .013, 2), ('_mid', 640, 150, .016, 1), ('_far', 335, 50, .02, 0)):
        P, N, k = build(t, sl, st, fine); P[..., 1] = np.maximum(P[..., 1], 0); P, s = fit(P, BOX); v = seen(P); print('hidden', (~v).sum(), 'stretch', s.round(3)); P, N, k = P[v], N[v], k[v]
        print(k.sum()); print('moai' + suf, *save(os.path.join(os.environ.get('OUT', OUT), f'moai{suf}.glb'), 'moai', [('Mesh_0', 0, P[~k], N[~k], None), ('Mesh_1', 1, P[k], N[k], None)][:2 if k.any() else 1], MATS))
if __name__ == '__main__': main()
