"""Hexagonal palace lantern, harbour lamp post, Christmas lamp post, second round (#300), low-poly, each in three sizes: near, _mid, _far (level q = 0, 1, 2). python3 tools/siege/posts.py [name ...]
These replace the three functions of the same names in lighting.py (#160): run this file, not that one, for these parts. The lamp posts carry vertex colours, so the glass glows from its middle at no extra cost."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import lighting
from festival import Kit, V, cos, mix, pi, sin, unit
from lighting import flutes, hook, leaf, polar, tassel

def rib(K, key, P, up, side, w, h, fine=True):
    """raised line along points P: a little gable (fine) or a flat strip"""
    s = unit(side) * w / 2
    for a, b in zip(P, P[1:]):
        if fine:
            for e in (s, -s): K.face(key, [a + e, b + e, b + up * h, a + up * h], up * .5 + unit(e), 20)
        else: K.face(key, [a - s + up * h, a + s + up * h, b + s + up * h, b - s + up * h], up, 20)

# ---------------------------------------------------------------- red silk festival lantern
def hex_lantern_post(q):
    K = Kit(); A, G, D, T, B = ('amber', 0), ('brass', 0), ('brown', 0), ('post', 0), ('brown_2', '7d4527'); Y = ('brass_2', 'dca544'); c6 = [pi / 3 * k for k in range(7)]; L = lambda key, p, cr=25, caps=True: K(*key).lathe(p, 6, crease=cr, caps=caps)
    L(A, [(.386, .5), (.386, 1.34)], 25, False)
    # base: stepped tray with a waist and gold lines
    L(D, [(.2, .352), (.4, .372), (.43, .4), (.52, .418), (.52, .452), (.49, .462), (.49, .5), (.38, .502)] if q == 0 else [(.3, .352), (.52, .418), (.52, .452), (.49, .5), (.38, .502)] if q == 1 else [(.3, .352), (.52, .43), (.39, .502)])
    if q < 2: L(Y, [(.4925, .47), (.4925, .492)], 25, False); L(Y, [(.5225, .424), (.5225, .446)], 25, False)
    for k in range(6):
        a, b = polar(1, c6[k], 0), polar(1, c6[k + 1], 0); m = (a + b) / 2; o = unit(m); s = unit(b - a)                                # one side: s to the right, o outwards
        P = lambda x, y, z=0, o=o, s=s: o * (.386 * cos(pi / 6) + z) + s * x + V(0, y, 0)
        def bar(x0, y0, x1, y1, t, z, sides=False, key=B):
            d = unit(V(x1 - x0, y1 - y0)); e = V(-d[1], d[0]) * t / 2; p = [(x0 - e[0], y0 - e[1]), (x1 - e[0], y1 - e[1]), (x1 + e[0], y1 + e[1]), (x0 + e[0], y0 + e[1])]
            K.face(key, [P(*u, z) for u in p], o, 20)
            if sides:
                for i, dn in ((0, -e), (2, e)): K.face(key, [P(*p[i], z), P(*p[i + 1], z), P(*p[i + 1], 0), P(*p[i], 0)], s * dn[0] + V(0, dn[1], 0), 20)
        # corner post, square to the corner
        r = .418; t = .026; u = V(cos(c6[k]), 0, -sin(c6[k])); f = [a * r - u * t, a * r + u * t, a * (r - .045) + u * t * 1.3, a * (r - .045) - u * t * 1.3]; U = V(0, .5, 0); O = V(0, 1.345, 0)
        for i, out in ((0, a), (1, u), (3, -u)) if q < 2 else ((1, a + u), (3, a - u)): K.face(G, [(a * r if q == 2 and i == 1 else f[i]) + U, (a * r if q == 2 and i == 3 else f[(i + 1) % 4]) + U, (a * r if q == 2 and i == 3 else f[(i + 1) % 4]) + O, (a * r if q == 2 and i == 1 else f[i]) + O], out, 20)
        for y in ((.522, 1.318) if q < 2 else (1.318,)): bar(-.19, y, .19, y, .044, .024, q == 0, G)
        # window: dark wooden lattice, so that it reads against the light, round a red plum blossom with a gold heart
        x, y0, y1 = .115, .655, 1.185
        if q < 2:
            for g in ((-x, y0, x, y0), (-x, y1, x, y1), (-x, y0, -x, y1), (x, y0, x, y1)): bar(*g, (.018, .021)[q], .014)
            for g in ((0, .54, 0, y0), (0, y1, 0, 1.3), (-.185, .92, -x, .92), (x, .92, .185, .92)) if q else ((0, .54, 0, y0), (0, y1, 0, 1.3), (-.185, .8, -x, .8), (x, .8, .185, .8), (-.185, 1.04, -x, 1.04), (x, 1.04, .185, 1.04), (-.05, y0, -.05, y0 + .1), (.05, y1, .05, y1 - .1), (-x, .755, -.05, .755), (x, 1.085, .05, 1.085), (.05, y0, .05, y0 + .1), (-.05, y1, -.05, y1 - .1), (x, .755, .05, .755), (-x, 1.085, -.05, 1.085)): bar(*g, (.014, .019)[q], .013)
        else: bar(-.185, .7, .185, .7, .028, .012); bar(-.185, 1.14, .185, 1.14, .028, .012); bar(0, .54, 0, 1.3, .022, .01)
        c = lambda h, r, z: P(r * sin(h), .92 + r * cos(h), z)
        if q == 0:
            for i in range(5): h = 2 * pi * i / 5; K.face(T, [P(0, .92, .02), c(h - .55, .052, .015), c(h - .3, .078, .011), c(h + .3, .078, .011), c(h + .55, .052, .015)], o, 20)
            K.face(Y, [c(2 * pi * i / 5 + pi / 5, .025, .022) for i in range(5)], o)
        else: K.face(T, [c(2 * pi * i / (5, 4)[q - 1], .07, .015) for i in range((5, 4)[q - 1])], o)
        if q == 1: K.face(Y, [c(2 * pi * i / 3, .03, .018) for i in range(3)], o)
        if q == 0:                                                                                                              # carved brackets under the eave
            for e in (1, -1): K.face(G, [P(e * .19, 1.296, .02), P(e * .19, 1.2, .02), P(e * .168, 1.215, .02), P(e * .15, 1.262, .02), P(e * .105, 1.274, .02), P(e * .09, 1.296, .02)], o, 20)
        # apron under the tray: a cloud-shaped board, and a tassel on each corner
        W = lambda x, y, o=o, s=s: o * (.43 * cos(pi / 6)) + s * x + V(0, y, 0)
        if q < 2:
            E = [(-.215, .285), (-.19, .288), (-.165, .33), (-.1, .342), (-.06, .37), (0, .318), (.06, .37), (.1, .342), (.165, .33), (.19, .288), (.215, .285)] if q == 0 else [(-.215, .285), (-.1, .36), (0, .318), (.1, .36), (.215, .285)]
            K.sheet(Y, [[W(x, .4) for x, _ in E], [W(*e) for e in E]], (0, .35, 0), 20)
        else: K.sheet(Y, [[W(x, .4) for x in (-.215, 0, .215)], [W(-.215, .29), W(0, .36), W(.215, .29)]], (0, .35, 0), 20)
        h = a * .432
        if q == 0: K.tube(T, [h + V(0, .4, 0), h + V(0, .26, 0)], .0045, 3, 130, False); tassel(K, T, h, .29, .13, .026, 4, False)
        elif q == 1: K.tube(T, [h + V(0, .4, 0), h + V(0, .13, 0)], [.005, .026], 3, 130, False)
        # roof: hollow slope, corners swept up, tiled
        nu, nv = ((4, 3), (2, 2), (2, 1))[q]; lift = lambda x, v: .075 * abs(x) ** 2.4 * (1 - v) ** 2
        def roof(x, v):
            r = mix(.52, .05, v); p = (a + b) / 2 * r + (b - a) / 2 * r * x; dip = 1 - .035 * (1 - x * x) * (1 - v); return p * V(dip, 0, dip) + V(0, 1.378 + .2 * v ** 1.45 + lift(x, v), 0)
        S = [[roof(-1 + 2 * i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]; K.sheet(D, S, (0, .6, 0), 35)
        e = [p - V(0, .034, 0) for p in S[0]]
        for i in range(nu if q < 2 else 0):
            K.face(Y, [S[0][i], S[0][i + 1], e[i + 1], e[i]], o, 35); K.face(D, [e[i], e[i + 1], V(0, 1.345, 0) + polar(.36, (c6[k] + c6[k + 1]) / 2, 0)], (0, -1, 0), 35)
        if q == 2: K.face(D, [*S[0], V(0, 1.36, 0)], (0, -1, 0), 35)
        for i, j in ((0, 0), (nu, 1)) if q < 2 else (): K.face(D, [e[i], (a, b)[j] * .36 + V(0, 1.345, 0), V(0, 1.345, 0) + polar(.36, (c6[k] + c6[k + 1]) / 2, 0)], (0, -1, 0), 35)
        up = unit(V(0, 1, 0) + o * .45)
        def tiled(c, v):                                                                                                        # point on the flat faces of S, so that a row never sinks into the roof
            j = min(int(v * nv + 1e-6), nv - 1); w = v * nv - j; h = [mix(.52, .05, u / nv) / 2 for u in (j, j + 1)]; x = c / mix(*h, w); i = min(max(int((x + 1) / 2 * nu), 0), nu - 1); u = (x + 1) / 2 * nu - i
            return mix(mix(S[j][i], S[j][i + 1], u), mix(S[j + 1][i], S[j + 1][i + 1], u), w)
        for c in ((-.176, -.088, 0, .088, .176), (-.13, 0, .13), (-.1, .1))[q]:                                                  # tile rows run straight down the slope and stop at the ridge
            top = min(.93, (.26 - abs(c)) / .235 - .03); R = [tiled(c, v) for v in [j / nv for j in range(nv) if j / nv < top - .08] + [top]]
            rib(K, B, R, up, s, (.034, .046, .05)[q], (.018, .024, .014)[q], q < 2)
            if q == 0: K.face(Y, [R[0] + o * .004 + d for d in (s * .021 + V(0, .002, 0), V(0, .024, 0), -s * .021 + V(0, .002, 0), V(0, -.02, 0))], o, 20)
        if q < 2:                                                                                                               # gold ridge with a curled end, and a small tassel
            R = [a * mix(.52, .05, v) + V(0, 1.384 + .2 * v ** 1.45 + lift(1, v), 0) for v in ((0, .15, .35, .65, 1) if q == 0 else (0, .35, 1))]
            K.tube(Y, [a * .528 + V(0, 1.482, 0), *R] if q == 0 else R, [.006, .015, .014, .013, .012, .011] if q == 0 else [.013, .013, .012], (4, 3)[q], 130, q == 0)
            h = a * .492
            if q == 0: K.tube(T, [h + V(0, 1.42, 0), h + V(0, 1.28, 0)], .0045, 3, 130, False); tassel(K, T, h, 1.29, 1.08, .026, 4)
            else: K.tube(T, [h + V(0, y, 0) for y in (1.42, 1.25, 1.08)], [.005, .012, .026], 3, 130, False)
        else: h = a * .492; K.tube(T, [h + V(0, 1.4, 0), h + V(0, 1.1, 0)], [0, .024], 3, 80, False)
    n = (7, 6, 4)[q]                                                                                                            # gourd on the roof
    K(*Y).lathe([(.07, 1.565), (.076, 1.58), (.04, 1.598), (.062, 1.63), (.058, 1.655), (.026, 1.68), (.036, 1.705), (.012, 1.735)] if q == 0 else [(.07, 1.565), (.076, 1.585), (.04, 1.6), (.062, 1.64), (.012, 1.735)] if q == 1 else [(.075, 1.565), (0, 1.735)], n, crease=50, caps=False)
    hook(K, D, 1.72, 2.232, .0145, .064, q)
    if q < 2: K.blob(Y, (0, .315, 0), (.055, .042, .055), (10, 6)[q], (5, 3)[q], (0, 1, 0))
    tassel(K, T, (0, 0, 0), (.285, .285, .355)[q], 0, (.1, .108, .12)[q], (10, 6, 3)[q], q < 2)
    if q == 0: K(*Y).lathe([(.062, .196), (.068, .206), (.062, .216)], 10, crease=60, caps=False)
    return K

# ---------------------------------------------------------------- lamp posts: one mesh, one colour per corner
N = 'Mesh_0'
def glow(mid, half, core, rim, square=False):
    """colour of lit glass: brightest half-way up (and in the middle of each pane of a square lamp), warmer towards the edges"""
    a, b = (np.array(lighting.lin(h)) for h in (core, rim))
    def f(p):
        y = (p[:, 1] - mid) / half; x = np.minimum(abs(p[:, 0]), abs(p[:, 2])) / .17 if square else 0; return b + (a - b) * (1 - np.clip(np.hypot(x, y), 0, 1) ** 1.8)[:, None]
    return f

GLASS = 'ffd98f'
def save(K, name, light):
    """lighting.save, then the corners in the glass colour are repainted by `light`"""
    lighting.save(K, name); path = f'{lighting.DIR}/{name}.glb'; b = bytearray(open(path, 'rb').read()); j = lighting.read(path); at = j['meshes'][0]['primitives'][0]['attributes']; start = 28 + int.from_bytes(b[12:16], 'little')
    def view(k, t, w): a = j['accessors'][at[k]]; return np.frombuffer(b, t, a['count'] * w, start + j['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1, w)
    P, C = view('POSITION', np.float32, 3), view('COLOR_0', np.uint16, 4); lit = (C[:, :3] == [round(x * 65535) for x in lighting.lin(GLASS)]).all(1)
    C[lit, :3] = np.round(np.clip(light(P[lit].astype(float)), 0, 1) * 65535); open(path, 'wb').write(b)

def petals(K, key, tip, y, r, h, out, n, w, a0=0):
    """collar of rounded leaves standing against the post; the top of each leans out a little"""
    for i in range(n):
        a = 2 * pi * (i + a0) / n; o = polar(1, a, 0); s = V(cos(a), 0, -sin(a)); p = lambda x, u, z: o * (r + z) + s * x * w + V(0, y + h * u, 0)
        K.face(key, [p(-.85, 0, 0), p(.85, 0, 0), p(1, .6, out * .4), p(-1, .6, out * .4)], o, 20)
        K.face(tip, [p(-1, .6, out * .4), p(1, .6, out * .4), p(.6, .88, out * .8), p(0, 1, out), p(-.6, .88, out * .8)], o, 20)

def scroll(K, key, d, pts, r, n=4):
    """flat iron scroll in the plane of d and up"""
    K.tube(key, [d * x + V(0, y, 0) for x, y in pts], r, n, 100, True)

def lamp_post_harbor(q):
    K = Kit(); D, E, W, C = (N, '272b2f'), (N, '3b434b'), (N, GLASS), (N, 'a9803f'); n = (8, 8, 6)[q]; L = lambda key, p, m=n, cr=25, caps=True: K(*key).lathe(p, m, crease=cr, caps=caps)
    # foot
    L(D, [(.19, 0), (.19, .055), (.17, .07), (.15, .085), (.142, .27), (.155, .285), (.155, .305), (.1, .345), (.082, .4)] if q == 0 else [(.19, 0), (.19, .06), (.15, .085), (.145, .29), (.082, .4)] if q == 1 else [(.19, 0), (.15, .085), (.145, .29), (.075, .4)], caps=False)
    if q == 0:                                                                                                                 # raised panel with an old-brass lozenge on each face
        for k in range(8):
            a = 2 * pi * (k + .5) / 8; o = polar(1, a, 0); s = V(cos(a), 0, -sin(a)); f = lambda x, y, z: o * (mix(.15, .142, (y - .085) / .185) * cos(pi / 8) + z) + s * x + V(0, y, 0)
            K.face(E, [f(*u, .005) for u in ((-.036, .11), (.036, .11), (.036, .248), (-.036, .248))], o, 20); K.face(C, [f(*u, .009) for u in ((0, .13), (.02, .179), (0, .228), (-.02, .179))], o, 20)
    if q < 2: petals(K, E, C, .335, .096, .1, -.014, (8, 6)[q], (.034, .044)[q], .5)
    if q == 0: flutes(K, D, .4, 1.4, .074, .064, 8); flutes(K, D, 1.4, 1.72, .06, .056, 8)
    else: L(D, [(.074, .4), (.054, 1.79)], (8, 5)[q - 1], 60, False)
    for y, r in ((1.42, .084), (1.74, .076)) if q < 2 else ((1.42, .08),): L(C, [(r - .02, y - .026), (r, y - .011), (r, y + .011), (r - .02, y + .026)] if q == 0 else [(r - .02, y - .028), (r, y), (r - .02, y + .028)], (10, 7, 5)[q], 42, False)
    # ladder rest with balls and scrolls
    K.tube(D, [(-.17, 1.42, 0), (.17, 1.42, 0)], .0125, (5, 4, 3)[q], 80, False)
    for s in (1, -1):
        if q < 2: K.blob(C, (s * .172, 1.42, 0), .0215, (6, 5)[q], (4, 3)[q], (0, 1, 0))
        else: K(*C).box((s * .172, 1.42, 0), (.034, .034, .034))
        if q == 0: scroll(K, D, V(s, 0, 0), ((.055, 1.29), (.075, 1.345), (.12, 1.362), (.137, 1.395), (.118, 1.408)), [.009, .009, .009, .008, .005], 3)
    # lantern: a stem with a leaf capital, four scroll arms, tray, tapered glass, corner bars, tented roof with a chimney
    sq = lambda r, y: [V(x * r, y, z * r) for x, z in ((-1, 1), (1, 1), (1, -1), (-1, -1), (-1, 1))]
    def shell(key, prof, cr=25): K.sheet(key, [sq(r, y) for r, y in prof], (0, (prof[0][1] + prof[-1][1]) / 2, 0), cr)
    corners = ((1, 1), (1, -1), (-1, 1), (-1, -1))
    if q == 0:
        L(D, [(.05, 1.76), (.04, 1.8), (.052, 1.87), (.09, 1.908)], 8, 50, False)
        for x, z in corners: scroll(K, D, V(x, 0, z), ((.036, 1.772), (.083, 1.775), (.112, 1.81), (.112, 1.86), (.086, 1.885), (.066, 1.862), (.078, 1.843)), [.012, .012, .012, .012, .011, .009, .006], 4)
        for x, z in corners: K.tube(D, [V(x, 0, z) * .112 + V(0, 1.85, 0), V(x, 0, z) * .122 + V(0, 1.912, 0)], .01, 4, 60, False)
    else: L(D, [(.05, 1.78), (.15, 1.915)], (8, 5)[q - 1], 50, False)
    shell(D, [(.1, 1.905), (.15, 1.908), (.15, 1.932), (.135, 1.94)] if q == 0 else [(.06, 1.908), (.15, 1.908), (.15, 1.94)]); K.face(D, sq(.1, 1.905)[:4], (0, -1, 0)) if q == 0 else None
    if q == 0: shell(C, [(.1515, 1.915), (.1515, 1.925)])
    g = lambda y: mix(.128, .162, (y - 1.935) / .33); m = (4, 2, 0)[q]
    for a in [0, pi / 2, pi, 3 * pi / 2]:
        o, s = polar(1, a, 0), V(cos(a), 0, -sin(a)); f = lambda x, y, z=0: o * (g(y) + z) + s * x + V(0, y, 0); ys = [mix(1.935, 2.265, i / m) for i in range(m + 1)] if m else [1.935, 2.265]
        if m: K.sheet(W, [[f(g(y) * (-1 + 2 * i / m), y) for i in range(m + 1)] for y in ys], (0, 2.1, 0), 30)
        else:
            z = f(0, 2.09); c = [f(x * g(y), y) for x, y in ((-1, 1.935), (1, 1.935), (1, 2.265), (-1, 2.265))]
            for i in range(4): K.face(W, [c[i], c[(i + 1) % 4], z], o, 30)
        def bar(x0, y0, x1, y1, w, z=.007):
            d = unit(V(x1 - x0, y1 - y0)); e = V(-d[1], d[0]) * w / 2; p = [(x0 - e[0], y0 - e[1]), (x1 - e[0], y1 - e[1]), (x1 + e[0], y1 + e[1]), (x0 + e[0], y0 + e[1])]; K.face(D, [f(*u, z) for u in p], o, 20)
        if q == 0:                                                                                                             # border panes round one large light, so the flame shows
            bar(-g(1.985), 1.985, g(1.985), 1.985, .01); bar(-g(2.205), 2.205, g(2.205), 2.205, .01)
            for e in (1, -1): bar(e * .088, 1.935, e * .112, 2.265, .01)
        else:
            for y in (2.0, 2.2): bar(-g(y), y, g(y), y, (.012, .014)[q - 1])
            if q == 1:
                for e in (1, -1): bar(e * .085, 1.935, e * .108, 2.265, .012)
    for x, z in corners:
        d = V(x, 0, z)
        if q < 2: K.tube(D, [d * (g(y) - .002) + V(0, y, 0) for y in (1.93, 2.27)], .0165, 4, 30, False)
        else: K.tube(D, [d * (g(y) + .001) + V(0, y, 0) for y in (1.93, 2.27)], .017, 3, 30, False)
    R = [(.16, 2.248), (.195, 2.25), (.2, 2.262), (.193, 2.272), (.12, 2.292), (.075, 2.32), (.056, 2.345)] if q == 0 else [(.16, 2.25), (.2, 2.258), (.12, 2.292), (.056, 2.345)] if q == 1 else [(.16, 2.255), (.2, 2.268), (.05, 2.35)]
    shell(D, R)
    if q == 0:
        for x, z in corners: d = V(x, 0, z); K.tube(E, [d * r + V(0, y + .002, 0) for r, y in ((.199, 2.272), (.12, 2.294), (.075, 2.322), (.056, 2.346))], [.009, .008, .007, .007], 3, 130, False); K.blob(C, d * .194 + V(0, 2.283, 0), (.012, .016, .012), 4, 3, (0, 1, 0))
        shell(E, [(.046, 2.34), (.046, 2.362), (.066, 2.364), (.008, 2.38)]); K.blob(C, (0, 2.386, 0), (.016, .014, .016), 6, 4, (0, 1, 0))
    else: K(*C).lathe([(.05, 2.335), (.045, 2.36), (.0, 2.4)], 4, crease=30, caps=False)
    return K, glow(2.09, .2, 'ffeeb0', 'f3a640', True)

def star(K, key, c, R, r, z, n=5):
    c = V(*c); P = [c + V((R, r)[i % 2] * sin(pi * i / n), (R, r)[i % 2] * cos(pi * i / n), 0) for i in range(2 * n)]
    for e in (1, -1):
        for i in range(2 * n): K.face(key, [P[i], P[(i + 1) % (2 * n)], c + V(0, 0, e * z)], (0, 0, e), 10)

def lamp_post_xmas(q):
    K = Kit(); D, E, W, R, R2, G, G2, G3, Y = (N, '2a2725'), (N, '3f3930'), (N, GLASS), (N, 'a51616'), (N, 'c92a22'), (N, '0e4a16'), (N, '1f6b28'), (N, '34853a'), (N, 'e0a83a'); BLUE, WARM = (N, '3f7fd0'), (N, 'ffd873'); L = lambda key, p, m, cr=30, caps=False: K(*key).lathe(p, m, crease=cr, caps=caps)
    n = (10, 8, 6)[q]
    L(D, [(.25, 0), (.25, .06), (.225, .08), (.21, .1), (.195, .27), (.21, .285), (.21, .305), (.15, .34), (.12, .39), (.1, .46)] if q == 0 else [(.25, 0), (.25, .07), (.21, .1), (.2, .29), (.12, .37), (.09, .46)] if q == 1 else [(.25, 0), (.21, .1), (.2, .29), (.085, .46)], n)
    if q == 0:
        for k in range(10):
            a = 2 * pi * (k + .5) / 10; o = polar(1, a, 0); s = V(cos(a), 0, -sin(a)); f = lambda x, y, z=.007: o * (mix(.21, .195, (y - .1) / .17) * cos(pi / 10) + z) + s * x + V(0, y, 0); K.face(E, [f(*u) for u in ((-.045, .12), (.045, .12), (.04, .25), (-.04, .25))], o, 20)
            K.face(Y, [f(*u, .011) for u in ((0, .14), (.022, .185), (0, .23), (-.022, .185))], o, 20)
    if q < 2: petals(K, E, Y, .345, .132, .115, -.012, (10, 6)[q], (.038, .06)[q], .5)
    r = lambda y: mix(.078, .056, (y - .46) / 2.64)
    if q == 0: flutes(K, D, .46, 3.1, r(.46), r(3.1), 8)
    else: L(D, [(r(.46), .46), (r(3.12), 3.12)], (8, 5)[q - 1], 60)
    for y, w in ((.56, .094), (1.1, .09), (2.86, .08)) if q == 0 else ((1.1, .09), (2.86, .08)): L(Y, [(w - .02, y - .03), (w, y - .014), (w, y + .014), (w - .02, y + .03)] if q == 0 else [(w - .02, y - .03), (w, y), (w - .02, y + .03)], (10, 6, 5)[q], 42)
    # ladder rest; a red and a gold bauble hang from it
    K.tube(D, [(-.175, 2.99, 0), (.175, 2.99, 0)], .0115, (4, 3, 3)[q], 80, False)
    for s in (1, -1):
        if q < 2: K.blob(E, (s * .18, 2.99, 0), .021, (6, 4)[q], (4, 2)[q], (0, 1, 0))
        if q == 0: K.tube(Y, [(s * .15, 2.98, 0), (s * .15, 2.9, 0)], .004, 3, 80, False); K.blob(Y, (s * .15, 2.902, 0), (.014, .012, .014), 4, 2, (0, 1, 0))
        if q < 2: K.blob((R2, Y)[s < 0], (s * .15, (2.852, 2.88)[q], 0), .046, (8, 5)[q], (5, 4)[q], (0, 1, 0))
        else: K.blob((R2, Y)[s < 0], (s * .15, 2.915, 0), .052, 4, 2, (0, 1, 0), crease=170)
    # globe in a cage
    L(D, [(.055, 3.09), (.075, 3.12), (.12, 3.14), (.2, 3.2), (.195, 3.222), (.16, 3.225)] if q == 0 else [(.055, 3.09), (.12, 3.14), (.2, 3.2), (.16, 3.225)] if q == 1 else [(.055, 3.09), (.2, 3.205), (.16, 3.225)], (12, 9, 7)[q], 40)
    yc = 3.4; g = lambda t: (.262 * sin(t) ** .8, yc - .205 * cos(t)); m = (6, 4, 4)[q]; k = (16, 10, 8)[q]; L(W, [g(mix(.55, pi - .55, i / m)) for i in range(m + 1)], k, 80)
    ribs = (8, 5, 4)[q]
    for i in range(ribs):
        a = 2 * pi * i / ribs; P = [g(mix(.55, pi - .55, j / m)) for j in range(m + 1)]; s = V(cos(a), 0, -sin(a)) * (.0085, .01, .013)[q]
        c = [polar(u + (.012, .012, .014)[q], a, y) for u, y in P]; b = [polar(u - .004, a, y) for u, y in P]
        for e in (1, -1): K.sheet(D, [[c[j], b[j] + s * e] for j in range(m + 1)], [polar(.1, a, P[j][1]) - s * e * 2 for j in range(m + 1)], 60)
    # bell-shaped hood with a scalloped rim, gold bead and a star
    if q == 0:
        P = [[polar(rr * (1 + sc * (abs(cos(8 * a)) - 1)), a, y) for a in [2 * pi * i / 32 for i in range(33)]] for rr, y, sc in ((.277, 3.552, .06), (.268, 3.582, .06))]; K.sheet(D, P, (0, 3.56, 0), 50); L(D, [(.262, 3.578), (.2, 3.6), (.12, 3.622), (.07, 3.645), (.035, 3.665)], 16, 50); L(Y, [(.205, 3.6), (.2, 3.607), (.19, 3.605)], 16, 60)
        K.face(D, [polar(.262, 2 * pi * i / 16, 3.578) for i in range(16)], (0, -1, 0))
    else: L(D, [(.16, 3.57), (.286, 3.565), (.262, 3.59), (.12, 3.622), (.035, 3.665)] if q == 1 else [(.16, 3.57), (.275, 3.57), (.05, 3.66)], (10, 7)[q - 1], 40)
    if q < 2: K.blob(Y, (0, 3.668, 0), (.034, .02, .034), (7, 4)[q], (3, 2)[q], (0, 1, 0))
    star(K, Y, (0, 3.75, 0), .075, .033, .024) if q < 2 else star(K, Y, (0, 3.74, 0), .08, .035, .02, 4)
    # Christmas dress: garland from the ladder rest nearly to the foot, lights, wreath, bow
    y0, y1, turns = 2.8, .72, 4.25; m = (40, 22, 15)[q]; path = lambda t: polar(r(mix(y0, y1, t)) + .02, 2 * pi * turns * t + .6, mix(y0, y1, t)); hs = [i / m for i in range(m + 1)]
    K.tube(G, [path(t) for t in hs], (.021, .026, .032)[q], 3, 130, False)
    c = (56, 14, 0)[q]
    for i in range(c):
        t = (i + .5) / c; p = path(t); o = unit(V(p[0], 0, p[2])); d = unit(path(t + .005) - p); u = np.cross(o, d); b = 2.4 * i; e = unit(o * (.6 + .4 * abs(cos(b))) + u * sin(b) * 1.1 - d * .5); leaf(K, (G2, G, G3)[i % 3], p + e * .008, (.019, .026)[q], p + e * (.058, .06)[q])
    c = (17, 9, 5)[q]
    for i in range(c):                                                                                                          # coloured bulbs
        t = (i + .6) / c; p = path(t); o = unit(V(p[0], 0, p[2]))
        if q < 2: K.blob((R2, WARM, BLUE, WARM)[i % 4], p + o * .034, (.019, .025, .019) if q == 0 else .022, 4, 2, (0, 1, 0), crease=170)
        else: K.tooth((R2, WARM)[i % 2], p + o * .01, .03, p + o * .05)
    wy, wr = 2.12, .15; K.ring(G, (0, wy, 0), (0, 1, 0), wr, (.042, .05, .056)[q], (12, 9, 8)[q], (3, 3, 4)[q])
    c = (78, 22, 8)[q]
    for i in range(c):
        a = 2 * pi * i / c * (3 if q == 0 else 1) + (i // (c // 3) * .09 if q == 0 else 0); b = (.15, 1.2, -.85)[i // (c // 3)] if q == 0 else (.7, -.5)[i % 2]; o = polar(1, a, 0); s = V(cos(a), 0, -sin(a)); e = unit(o * cos(b) + V(0, sin(b), 0) + s * .35 * (-1) ** i); p = o * wr + V(0, wy, 0) + e * .024; leaf(K, (G2, G3, G)[(i + i // 26) % 3], p, (.026, .036, .05)[q], p + e * (.075, .068, .07)[q])
    for i in range((9, 5, 0)[q]): a = 2 * pi * (i + .5) / (9, 5, 1)[q]; K.blob((Y, R2, WARM)[i % 3], polar(wr + .048, a, wy + .03 * (-1) ** i), (.026, .026)[q], (5, 4)[q], (3, 2)[q], (0, 1, 0), crease=170)
    z = wr + .072; k = 1.3
    for s in (1, -1):                                                                                                          # bow: two loops with a gold edge below, two tails
        X = lambda x, y, d: V(s * x * k, wy + y * k, z + d)
        if q < 2:
            f = [X(.01, .012, .01), X(.062, .05, .012), X(.118, .058, -.008), X(.13, .012, -.012), X(.112, -.034, -.008), X(.058, -.026, .012), X(.01, -.012, .01)]; m = X(.078, .012, .036)
            for i in range(7): K.face((R2 if i in (0, 1, 2) else R), [f[i], f[(i + 1) % 7], m], (0, 0, 1), 60)
        else: K.face(R2, [X(.004, 0, 0), X(.12, .065, 0), X(.12, -.03, 0)], (0, 0, 1))
        T = [X(.008, -.01, .006), X(.045, -.1, .02), X(.06, -.21, -.03)]; w = [.014, .028, .035]
        if q < 2:
            K.sheet(R, [[p - V(x, 0, 0), p + V(x, 0, 0)] for p, x in zip(T, w)], (0, wy - .1, -1), 50); e = T[2]; h = V(.035, 0, 0); K.face(R, [e - h, e, e - h - V(0, .04, 0)], (0, 0, 1)); K.face(R, [e, e + h, e + h - V(0, .04, 0)], (0, 0, 1))
            if q == 0:
                for u in (1, -1): F = V(0, 0, .002); K.sheet(Y, [[p + V(u * x, 0, 0) + F, p + V(u * x * .74, 0, 0) + F] for p, x in zip(T, w)], (0, wy - .1, -1), 50)
        else: K.face(R, [T[0], T[2] - V(.035, 0, 0), T[2] + V(.035, 0, 0)], (0, 0, 1))
    if q < 2: K.blob(R2, (0, wy, z + .01), (.03, .032, .024), (6, 4)[q], (3, 2)[q], (0, 1, 0))
    return K, glow(3.37, .2, 'ffeba6', 'f0a23c')

if __name__ == '__main__':
    for n in sys.argv[1:] or ['hex_lantern_post', 'lamp_post_harbor', 'lamp_post_xmas']:
        for q, s in enumerate(('', '_mid', '_far')):
            K = globals()[n](q); lighting.save(K, n + s) if n.startswith('hex') else save(K[0], n + s, K[1])
