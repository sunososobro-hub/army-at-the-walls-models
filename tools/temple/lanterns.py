"""Round, shop and old street lanterns, second round (#298), low-poly: near, _mid, _far (level q = 0, 1, 2; lantern_round_far is still the one from lighting_more.py). python3 tools/temple/lanterns.py [name ...]
Same nodes, materials and outer box as the files on the shelf; colours that were not there are body_2 / c_<hex>. Kit, save and the folded paper come from tools/siege."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../siege'))
from festival import Kit, V, cos, mix, pi, sin, unit
from lighting import polar
from lighting_more import bellows, egg, fit, save

# ---------------------------------------------------------------- brush characters: a stroke is (x0, y0, w0, x1, y1, w1, ...) in a box from -1 to 1
def box(x0, y0, x1, y1, w):
    """the frame of 口, 日, 田: a left stroke, a top stroke that turns down on the right, a closing stroke; the corners meet"""
    return [(x0, y1 + w * .3, w, x0 + .03, y0 - w * .3, w * .85), (x0, y1, w * .75, x1, y1, w * .9), (x1, y1 + w * .45, w * 1.15, x1 - .03, y0 - w * .3, w * .95), (x0, y0, w * .75, x1, y0, w * .8)]
CHAR = {
    '大': [(-.95, .28, .2, 0, .36, .16, .95, .46, .27), (.02, 1.0, .27, .0, .35, .25, -.3, -.4, .2, -.95, -.95, .05), (.0, .3, .12, .3, -.32, .22, .62, -.72, .34, 1.0, -.92, .08)],
    '吉': [(-.95, .6, .2, 0, .64, .15, .95, .7, .25), (.0, 1.02, .28, .0, .2, .22), (-.66, .14, .2, 0, .17, .15, .68, .2, .22), *box(-.56, -.84, .56, -.24, .22)],
    '平': [(-.76, .82, .19, 0, .85, .15, .78, .9, .23), (-.6, .6, .12, -.44, .42, .24, -.32, .24, .1), (.62, .64, .24, .46, .42, .16, .28, .22, .05), (-1.0, -.02, .2, 0, .03, .16, 1.0, .08, .25), (0, .86, .22, 0, -.1, .22, 0, -1.02, .1)],
    '安': [(-.08, 1.02, .12, .0, .9, .27, .06, .74, .12), (-.86, .68, .16, .9, .72, .2), (-.86, .74, .22, -.94, .34, .1), (.9, .76, .24, .8, .52, .14, .66, .36, .04), (-.06, .5, .24, -.26, .02, .18, -.5, -.34, .16, .1, -.62, .18, .74, -.98, .26), (.44, .14, .22, .24, -.32, .18, -.2, -.7, .13, -.86, -.98, .04), (-1.0, .02, .18, 0, .06, .15, 1.0, .1, .24)],
    '福': [(-.66, 1.0, .12, -.56, .88, .24, -.46, .76, .1), (-.98, .5, .16, -.3, .56, .2), (-.32, .58, .2, -.55, .1, .14, -1.0, -.3, .04), (-.6, .2, .19, -.6, -1.0, .15), (-.5, .06, .1, -.36, -.1, .2, -.26, -.2, .07), (-.12, .86, .15, .96, .92, .19), *box(.02, .3, .82, .64, .15), *box(-.06, -.88, .92, .02, .17), (.43, .02, .14, .43, -.88, .14), (-.02, -.43, .12, .88, -.42, .13)],
    '春': [(-.62, .74, .15, .64, .8, .19), (-.52, .48, .14, .54, .52, .17), (-.94, .2, .17, .94, .26, .22), (.02, 1.02, .23, -.1, .4, .19, -.42, -.12, .14, -.98, -.46, .04), (.18, .24, .1, .5, -.1, .2, 1.0, -.4, .09), *box(-.42, -.94, .42, -.08, .18), (-.38, -.5, .13, .38, -.49, .14)]}

def write(K, key, ch, x, y, h, R, lift, a0=0, seg=.02, tips=True):
    """character ch, 2h tall, centred at arc length x and height y of the round body R(y); a stroke is a smooth curve through its points, cut every seg metres to follow the body, with pointed ends"""
    on = lambda p: polar(R(y + p[1] * h) + lift, a0 + (x + p[0] * h * .92) / R(y), y + p[1] * h)
    for s in CHAR[ch]:
        A = np.array(s, float).reshape(-1, 3); A[:, 2] /= 2; E = np.vstack([2 * A[0] - A[1], A, 2 * A[-1] - A[-2]]); Q = [A[0]]
        for a, b, c, d in zip(E, E[1:], E[2:], E[3:]):
            m = max(1, round(np.linalg.norm(c[:2] - b[:2]) * h / seg))
            for i in range(1, m + 1): t = i / m; q = .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3); q[2] = mix(b[2], c[2], t); Q.append(q)
        P = [q[:2] for q in Q]; W = [q[2] for q in Q]; D = [unit(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]) for i in range(len(P))]; S = [V(-d[1], d[0]) * w for d, w in zip(D, W)]
        def put(f): f = [on(p) for p in f]; m = sum(f); K.face(key, f, (m[0], 0, m[2]), 75)
        for i in range(len(P) - 1): put([P[i] - S[i], P[i + 1] - S[i + 1], P[i + 1] + S[i + 1], P[i] + S[i]])
        if tips:
            if W[0] > .05: put([P[0] - S[0], P[0] + S[0], P[0] - D[0] * W[0] * .7 + S[0] * .45])                                                  # the brush lands
            if W[-1] > .05: put([P[-1] - S[-1], P[-1] + S[-1], P[-1] + D[-1] * W[-1] * .7 - S[-1] * .35])                                          # and is pressed before it lifts

def on_body(R, a0, y0, lift): return lambda x, y: polar(R(y0 + y) + lift, a0 + x / R(y0), y0 + y)                                             # x, y in metres on the paper
def poly(K, key, on, F):
    f = [on(*p) for p in F]; m = sum(f); K.face(key, f, (m[0], 0, m[2]), 170)
def blossom(K, key, R, a, y, r, lift, n=5, heart=True):
    """plum blossom: five round petals around an open heart"""
    on = on_body(R, a, y, lift)
    for k in range(n):
        t = pi / 2 + 2 * pi * k / n; u, v = V(cos(t), sin(t)), V(-sin(t), cos(t)); g = lambda s, w: tuple((u * s + v * w) * r)
        poly(K, key, on, [g(.3, 0), g(.55, -.36), g(.86, -.34), g(1, 0), g(.86, .34), g(.55, .36)] if heart else [g(.1, 0), g(.72, -.42), g(1, 0), g(.72, .42)])
    if heart: poly(K, key, on, [(.17 * r * cos(t), .17 * r * sin(t)) for t in [2 * pi * i / 5 - pi / 2 for i in range(5)]])
def ring(K, key, R, a, y, r, w, n, lift):
    on = on_body(R, a, y, lift); p = lambda s, k: (s * cos(2 * pi * k / n), s * sin(2 * pi * k / n))
    for k in range(n): poly(K, key, on, [p(r, k), p(r, k + 1), p(r - w, k + 1), p(r - w, k)])
def disc(K, key, R, a, y, r, n, lift, m):
    """m rings, so that it bends with the body"""
    on = on_body(R, a, y, lift); p = lambda s, k: on(s * cos(2 * pi * k / n), s * sin(2 * pi * k / n))
    for i in range(m):
        for k in range(n): f = [p(r * (i + 1) / m, k), p(r * (i + 1) / m, k + 1), *([p(r * i / m, k + 1), p(r * i / m, k)] if i else [p(0, 0)])]; c = sum(f); K.face(key, f, (c[0], 0, c[2]), 170)
def edge(K, key, R, y, up, h, n, lift):
    """row of n small rounded petals that starts at height y"""
    for k in range(n):
        a = 2 * pi * k / n; w = pi / n; f = [polar(R(y + up * h * t) + lift, a + w * x, y + up * h * t) for x, t in ((-1, 0), (-.72, .6), (0, 1), (.72, .6), (1, 0))]; m = sum(f); K.face(key, f, (m[0], 0, m[2]), 170)

# ---------------------------------------------------------------- round lantern: ten full lobes, gold cords, lotus collars, 福 on the front and the back
def lantern_round(q):
    K = Kit(); B, C, G = ('body', 0), ('caps', 0), ('body_2', 'd9a441'); N = 10; M = (4, 2, 1)[q]; H = (12, 8, 4)[q]; Y0, Y1 = .052, .528
    R = egg(.206, Y0, Y1, 2.3, .5); dent = (.15, .12, 0)[q]; off = pi / N; puff = lambda a: 1 - dent * abs(sin(a * N / 2)) ** 2.4
    ys = [mix(Y0, Y1, .5 - .5 * cos(pi * mix(.1, .9, i / H))) for i in range(H + 1)]
    K.sheet(B, [[polar(R(y) * puff(a), a, y) for a in [2 * pi * k / (N * M) + off for k in range(N * M + 1)]] for y in ys], (0, .29, 0), 75)
    n = (20, 12, 6)[q]
    if q < 2:
        for k in range(N): a = 2 * pi * k / N + off; K.tube(G, [polar(R(y) * (1 - dent) + .001, a, y) for y in ys], (.0062, .0075)[q], 3, 130, False)
    else:
        for k in range(N): a = 2 * pi * k / N + off; K.sheet(G, [[polar(R(y) + .005, a + w, y) for w in (-.035, .035)] for y in ys], (0, .29, 0), 170)
    # one petal on every lobe, following its bulge
    if q < 2:
        out = [(-1, 0), (-1, .4), (-.72, .74), (0, 1), (.72, .74), (1, .4), (1, 0)] if q == 0 else [(-1, 0), (-.9, .55), (0, 1), (.9, .55), (1, 0)]
        for y, s in ((.487, -1), (.093, 1)):
            for k in range(N):
                a = 2 * pi * k / N; w = pi / N * .74; on = lambda x, t: (lambda yy: polar(R(yy) * puff(a + w * x) + (.0075, .008)[q], a + w * x, yy))(y + s * .066 * t); f = [on(*p) for p in out]; c = on(0, .4)
                for i in range(len(f) - 1): K.face(G, [f[i], f[i + 1], c], (c[0], 0, c[2]), 170)
    for a in (0, pi) if q < 2 else ():                                                                                          # a red disc over the seams, gold rim, 福 inside
        l = (.004, .005)[q]; m = (20, 10)[q]; disc(K, B, R, a, .29, .078, m, l, (3, 2)[q]); ring(K, G, R, a, .29, .082, (.007, .009)[q], m, l + .0015); write(K, G, '福', 0, .29, .052, R, l + .002, a, (.024, .07)[q], False)
    if q == 0:
        for s, y in ((1, .5), (-1, .08)):                                                                                       # turned wooden caps with a gold line
            f = lambda P: K(*C).lathe(P if s > 0 else [(r, 2 * y - h) for r, h in P][::-1], n, crease=35, caps=False)
            f([(.07, y - .006), (.104, y - .004), (.108, y + .006), (.108, y + .016), (.1, y + .024), (.074, y + .03), (.074, y + .038), (.066, y + .046)] + ([(.036, y + .05), (.036, y + .06), (.052, y + .064), (.052, y + .074), (.034, y + .08), (0, y + .08)] if s > 0 else [(.05, y + .058), (.026, y + .066), (.018, y + .08), (0, y + .08)]))
            K(*G).lathe([(.1085, y + s * .011 - .004), (.1115, y + s * .011), (.1085, y + s * .011 + .004)], n, crease=70, caps=False)
    else:
        K(*C).lathe([(.108, .494), (.108, .516), (.07, .534), (.036, .55), (.052, .566), (.04, .58), (0, .58)] if q == 1 else [(.112, .49), (.108, .516), (.045, .54), (.045, .58), (0, .58)], n, crease=35, caps=False)
        K(*C).lathe([(0, 0), (.026, .012), (.07, .04), (.108, .062), (.108, .086)] if q == 1 else [(0, 0), (.108, .06), (.112, .09)], n, crease=35, caps=False)
        for y in (.505, .074): K(*G).lathe([(.1115, y - .006), (.1115, y + .006)], n, crease=70, caps=False)
    return fit(K, (1.03, 1.03, 1)[q], (.985, .985, 1)[q])

# ---------------------------------------------------------------- shop lantern: folded paper, white caps, big white characters, plum blossoms on the sides
def lantern_shop(q):
    K = Kit(); B, C = ('body', 0), ('caps', 0); n = (22, 14, 8)[q]; Y0, Y1 = .042, .447; m = (.02, .02, .002)[q]; R = egg(.165, Y0 - m, Y1 + m, 3, .45)
    skin = bellows(K, B, R, Y0, Y1, (11, 6, 4)[q], n, (.0042, .005, 0)[q], (24, 30, 60)[q])
    for c, y in (('大', .322), ('吉', .17)):
        for a in (0, pi): write(K, C, c, 0, y, .071, R, (.0025, .004, .012)[q], a, (.03, .06, .2)[q], q == 0)
    for a in (pi / 2, -pi / 2):
        if q == 0: blossom(K, C, R, a, .27, .052, .0025); blossom(K, C, R, a + .3, .175, .03, .0025, heart=False)
        elif q == 1: blossom(K, C, R, a, .25, .055, .004, heart=False)
    if q < 2:
        for y in (.4205, .0705) if q == 0 else (): K(*C).lathe([(skin(y - .004) - .001, y - .004), (skin(y) + .003, y), (skin(y + .004) - .001, y + .004)], n, crease=70, caps=False)
        K(*C).lathe([(.082, .438), (.09, .442), (.09, .456), (.082, .462), (.05, .463), (.046, .474), (.055, .478), (.055, .488), (.05, .492), (0, .492)] if q == 0 else [(.09, .44), (.09, .458), (.046, .464), (.055, .48), (.05, .492), (0, .492)], (18, 12)[q], crease=35, caps=False)
        K(*C).lathe([(0, 0), (.04, 0), (.05, .018), (.082, .024), (.09, .03), (.09, .044), (.082, .05)] if q == 0 else [(0, 0), (.046, 0), (.05, .018), (.09, .026), (.09, .048)], (18, 12)[q], crease=35, caps=False)
    else: K(*C).lathe([(.09, .438), (.09, .458), (.05, .466), (.05, .492), (0, .492)], 6, crease=60, caps=False); K(*C).lathe([(0, 0), (.05, .004), (.09, .026), (.09, .048)], 6, crease=60, caps=False)
    if q == 0: edge(K, C, R, .4165, -1, .018, 16, .0022); edge(K, C, R, .0745, 1, .018, 16, .0022)
    return fit(K, (.99, .96, 1)[q], (.97, .97, .91)[q])

# ---------------------------------------------------------------- old street lantern: strong bamboo hoops, dark wood, gold characters, gold lotus edge, 春 in a ring on the sides
def lantern_street(q):
    K = Kit(); B, C, G = ('body', 0), ('caps', 0), ('body_2', 'e0b04a'); n = (22, 14, 8)[q]; Y0, Y1 = .042, .447; m = (.012, .012, .002)[q]; R = egg(.166, Y0 - m, Y1 + m, 2.5, .5); H = (8, 5, 4)[q]
    skin = bellows(K, B, R, Y0, Y1, H, n, (.0065, .008, 0)[q], (24, 30, 60)[q])
    for c, y in (('平', .314), ('安', .176)):
        for a in (0, pi): write(K, G, c, 0, y, .0625, R, (.003, .005, .012)[q], a, (.035, .07, .2)[q], q == 0)
    for a in (pi / 2, -pi / 2):
        if q == 0: ring(K, G, R, a, .245, .062, .007, 16, .003); write(K, G, '春', 0, .245, .04, R, .003, a, .04, False)
        elif q == 1: ring(K, G, R, a, .245, .062, .012, 8, .005)
    if q < 2:
        for y in (.41, .079): K(*C).lathe([(skin(y - .007) - .001, y - .007), (skin(y) + .004, y), (skin(y + .007) - .001, y + .007)], n, crease=70, caps=False)
        K(*C).lathe([(.08, .438), (.09, .443), (.09, .457), (.076, .464), (.042, .466), (.038, .474), (.054, .479), (.054, .488), (.046, .492), (0, .492)] if q == 0 else [(.09, .44), (.09, .458), (.038, .468), (.054, .482), (.046, .492), (0, .492)], (18, 12)[q], crease=35, caps=False)
        K(*C).lathe([(0, 0), (.03, 0), (.05, .018), (.08, .024), (.09, .031), (.09, .045), (.08, .05)] if q == 0 else [(0, 0), (.046, .004), (.05, .018), (.09, .028), (.09, .048)], (18, 12)[q], crease=35, caps=False)
        for y in (.45, .038) if q == 0 else (): K(*G).lathe([(.0905, y - .0032), (.093, y), (.0905, y + .0032)], 18, crease=70, caps=False)
    else: K(*C).lathe([(.092, .436), (.09, .458), (.05, .466), (.05, .492), (0, .492)], 6, crease=60, caps=False); K(*C).lathe([(0, 0), (.05, .004), (.09, .026), (.092, .05)], 6, crease=60, caps=False)
    if q == 0: edge(K, G, R, .403, -1, .018, 18, .003); edge(K, G, R, .086, 1, .018, 18, .003)
    return fit(K, (.99, .96, 1)[q], (.96, .96, .885)[q])

if __name__ == '__main__':
    for n in sys.argv[1:] or ['lantern_round', 'lantern_shop', 'lantern_street']:
        for q, s in enumerate(('', '_mid') if n == 'lantern_round' else ('', '_mid', '_far')): save(globals()[n](q), n + s)
