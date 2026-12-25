"""The three hanging lanterns on a rod: festival, riverside and temple, second round (#302), low-poly: near, _mid, _far (level q = 0, 1, 2). python3 tools/temple/lanterns_hung.py [name ...]
Same nodes, materials and outer box as the files on the shelf; the bright gold is body_2 / c_<hex>. The brush and the small patterns come from lanterns.py (#298)."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanterns import CHAR, Kit, V, bellows, blossom, box, cos, disc, edge, egg, fit, mix, on_body, pi, polar, poly, ring, save, sin, write
from lighting import DIR, hook, tassel

CHAR.update({
    '國': [(-.86, .95, .18, -.85, 0, .15, -.86, -1.0, .15), (-.86, .86, .13, .86, .9, .15), (.87, .97, .2, .86, 0, .16, .87, -1.0, .17), (-.86, -.86, .13, .86, -.86, .14), (-.6, .5, .11, .64, .57, .14), *box(-.48, -.1, -.1, .22, .11), (-.62, -.6, .15, .02, -.42, .05),
          (.12, .78, .16, .24, .1, .14, .42, -.34, .13, .68, -.62, .11), (.67, -.64, .13, .71, -.34, .03), (.54, .22, .14, .32, -.2, .1, .02, -.62, .03), (.38, .82, .07, .56, .68, .14)],
    '泰': [(-.6, .74, .15, .62, .82, .18), (-.5, .46, .14, .52, .52, .17), (-.96, .16, .16, 0, .2, .12, .96, .27, .2), (.02, 1.04, .21, -.1, .5, .17, -.4, -.02, .13, -1.0, -.5, .04), (.16, .2, .08, .5, -.14, .18, 1.0, -.46, .07),
          (.0, .02, .17, .0, -.92, .15), (.02, -.94, .14, -.2, -.8, .03), (-.42, -.16, .08, -.2, -.34, .16), (-.56, -.86, .14, -.14, -.54, .04), (.46, -.14, .15, .18, -.4, .04), (.14, -.5, .06, .6, -.86, .18)],
    '民': [(-.64, .84, .14, .6, .89, .17), (.6, .96, .2, .55, .34, .15), (-.6, .39, .13, .58, .41, .13), (-.64, .92, .2, -.64, -.84, .17), (-.72, -.88, .2, -.3, -.7, .12, .02, -.48, .04), (-.6, -.06, .13, .88, .03, .19), (.06, .4, .16, .18, -.1, .15, .44, -.6, .15, .84, -.92, .14), (.84, -.95, .15, .91, -.54, .03)],
    '如': [(-.58, .98, .2, -.7, .3, .17, -.86, -.2, .15, -.52, -.52, .15, -.16, -.86, .21), (-.24, .46, .18, -.4, -.2, .15, -.96, -.94, .04), (-1.02, .32, .15, -.5, .38, .12, -.06, .46, .18), *box(.2, -.62, .88, .34, .2)],
    '意': [(-.06, 1.06, .1, .08, .9, .2), (-.6, .76, .13, .62, .82, .17), (-.34, .68, .16, -.22, .53, .08), (.36, .72, .15, .2, .53, .06), (-.98, .42, .14, 0, .45, .11, .98, .5, .19), *box(-.46, -.27, .46, .2, .14), (-.44, -.03, .1, .44, -.02, .1),
          (-.72, -.46, .06, -.88, -.84, .17), (-.44, -.48, .14, -.32, -.9, .15, .32, -.94, .15, .48, -.62, .04), (-.06, -.48, .08, .1, -.68, .17), (.62, -.44, .08, .88, -.74, .19)],
    'water': [(-1.0, .3, .03, -.55, .06, .13, 0, -.04, .17, .55, .06, .13, 1.0, .3, .03), (-.6, -.2, .03, -.3, -.31, .11, 0, -.35, .14, .3, -.31, .11, .6, -.2, .03)]})
def plain(s):
    """a stroke for far away: two points, or three when it bends"""
    P = [s[i:i + 3] for i in range(0, len(s), 3)]; a, b = V(*P[0][:2]), V(*P[-1][:2]); d = b - a; L = np.linalg.norm(d); m = max(P, key=lambda p: abs(d[0] * (p[1] - a[1]) - d[1] * (p[0] - a[0]))); w = lambda p: (p[0], p[1], max(p[2], .12))
    return w(P[0]) + (w(m) if L and abs(d[0] * (m[1] - a[1]) - d[1] * (m[0] - a[0])) / L > .13 else ()) + w(P[-1])
for c in '如意': CHAR[c] = [tuple(v * (1.35 if i % 3 == 2 else 1) for i, v in enumerate(s)) for s in CHAR[c]]                                     # small on the lantern, so a fuller brush
for c in '國泰民安福如意': CHAR['far ' + c] = [plain(s) for s in CHAR[c] if len(s) > 6 or np.hypot(s[3] - s[0], s[4] - s[1]) > .4]

def lotus(K, key, R, a, y, r, lift, full=True):
    """papercut lotus: a fan of seven pointed petals, each split along its middle, over a seed pod; y is the foot of the flower"""
    on = on_body(R, a, y, lift); T = [(0, 1.0, .155), (34, .97, .15), (66, .93, .14), (95, .86, .11)] if full else [(0, 1.0, .2), (44, .96, .2), (88, .88, .16)]
    for deg, L, w in T:
        for s in (-1, 1) if deg else (1,):
            t = s * deg * pi / 180; u, v = V(sin(t), cos(t)), V(cos(t), -sin(t)); g = lambda q, z: tuple((u * q * L + v * z) * r)
            if full:
                for m in (-1, 1): poly(K, key, on, [g(.27, .012 * m), g(.45, w * .72 * m), g(.63, w * m), g(.82, w * .62 * m), g(1, 0), g(.72, .012 * m)])
            else: poly(K, key, on, [g(.2, 0), g(.6, -w), g(1, 0), g(.6, w)])
    if full: poly(K, key, on, [(.2 * r * cos(t), .2 * r * sin(t)) for t in [pi * i / 5 for i in range(6)]])

def collar(K, key, R, puff, y, s, h, n, lift, q):
    """ring of n petals from height y towards the middle (s = +-1): near ones are a frame with a small leaf inside and the cloth showing between"""
    w = pi / n * .95; O = [(-1, 0), (-1, .36), (-.66, .7), (0, 1), (.66, .7), (1, .36), (1, 0)]
    for k in range(n):
        a = 2 * pi * k / n; on = lambda x, t: (lambda yy: polar(R(yy) * puff(a + w * x) + lift, a + w * x, yy))(y + s * h * t)
        def put(F): f = [on(*p) for p in F]; m = sum(f); K.face(key, f, (m[0], 0, m[2]), 170)
        if q == 0:
            I = [(x * .7, t * .8) for x, t in O]
            for i in range(6): put([O[i], O[i + 1], I[i + 1], I[i]])
            put([(-.4, 0), (0, 0), (0, .62), (-.4, .3)]); put([(0, 0), (.4, 0), (.4, .3), (0, .62)])
        else: put([O[0], O[1], (0, .4), (0, 0)]); put([O[1], O[3], (0, .4)]); put([O[3], O[5], (0, .4)]); put([O[5], O[6], (0, 0), (0, .4)])

def lid(K, key, prof, n, dip):
    """round lid beaten into n petals: the profile dips between them; dip per row"""
    K.sheet(key, [[polar(r - (d if k % 2 else 0), pi * k / n, y - (d * .35 if k % 2 else 0)) for k in range(2 * n + 1)] for (r, y), d in zip(prof, dip)], (0, prof[0][1] - .2, 0), 35)

# ---------------------------------------------------------------- red silk festival lantern: twelve panels with gold cords, 福 in a gold ring, blossoms on the sides
def lantern_festival(q):
    K = Kit(); B, G, W, Y = ('body', 0), ('brass', 0), ('wire', 0), ('body_2', 'e9b44c'); N = 12 if q < 2 else 10; M = (3, 2, 1)[q]; Y0, Y1 = .255, .68; ym = (Y0 + Y1) / 2; off = pi / N
    R = lambda y: .206 * max(0, 1 - abs((y - ym) / (.5 * (Y1 - Y0) * 1.085)) ** 2.35) ** .5
    dent = (.075, .06, 0)[q]; puff = lambda a: 1 - dent * abs(sin((a - off) * N / 2 + pi / 2)) ** 2.4                                      # silk bulges between the cords
    H = (11, 7, 5)[q]; ys = [mix(Y0, Y1, .5 - .5 * cos(pi * mix(.05, .95, i / H))) for i in range(H + 1)]
    K.sheet(B, [[polar(R(y) * puff(a), a, y) for a in [2 * pi * k / (N * M) + off for k in range(N * M + 1)]] for y in ys], (0, ym, 0), 75)
    cord = lambda a, w, l: K.sheet(Y, [[polar(R(y) * (1 - dent) + l, a + x, y) for x in (-w, w)] for y in ys], (0, ym, 0), 170)
    if q < 2:
        for k in range(N): a = 2 * pi * k / N + off; K.tube(Y, [polar(R(y) * (1 - dent) + .0005, a, y) for y in ys], .0042, 3, 130, False) if q == 0 else cord(a, .022, .003)
        for s, y in ((-1, Y1 - .018), (1, Y0 + .018)): collar(K, G, R, puff, y, s, .072, N, (.004, .006)[q], q)
        for a in (0, pi):
            l = (.004, .006)[q]; m = (20, 10)[q]; disc(K, B, R, a, ym, .083, m, l, (3, 2)[q]); ring(K, Y, R, a, ym, .087, (.0065, .009)[q], m, l + .0015); write(K, Y, '福', 0, ym, .058, R, l + .002, a, (.024, .07)[q], False)
        for a in (pi / 2, -pi / 2):
            if q == 0: blossom(K, Y, R, a, ym + .012, .047, .0035); blossom(K, Y, R, a + 2 * off, ym - .046, .03, .003, heart=False); blossom(K, Y, R, a - 2 * off, ym + .06, .024, .003, heart=False)
            else: blossom(K, Y, R, a, ym, .05, .005, heart=False)
    else:
        for k in range(N):
            if k not in (0, 4, 5, 9): cord(2 * pi * k / N + off, .03, .005)                                                        # none behind the character
        for a in (0, pi): write(K, Y, 'far 福', 0, ym, .075, R, .009, a, .2, False)
    n = (18, 12, 7)[q]; L = lambda P, k=G, c=40, n=n: K(*k).lathe(P, n, crease=c, caps=False)
    if q == 0:                                                                                                                 # lid like an open flower, under it a gold bead line
        L([(.088, .664), (.102, .668), (.102, .676), (.092, .681)]); lid(K, G, [(.09, .674), (.105, .680), (.082, .689), (.056, .697), (.044, .705)], 12, [0, .007, .006, .003, 0]); L([(.044, .700), (.05, .706), (.046, .713), (.03, .716), (.034, .722), (.02, .73), (0, .732)], n=10)
        L([(.05, .215), (.08, .222), (.1, .24), (.1, .254), (.09, .266)]); L([(.1005, .2435), (.1035, .247), (.1005, .2505)], Y, 70)
    elif q == 1: L([(.09, .664), (.102, .67), (.102, .681), (.05, .7), (.05, .71), (0, .732)]); L([(.05, .215), (.1, .238), (.1, .262)])
    else: L([(.1, .66), (.1, .683), (0, .73)]); L([(.06, .215), (.1, .265)])
    m = (22, 12, 0)[q]                                                                                                         # fringe under the cap
    if m: a = [pi * k / m for k in range(2 * m + 1)]; K.sheet(G, [[polar(.086, t, .23) for t in a], [polar(.101 if k % 2 else .087, t, .128 if k % 2 else .122) for k, t in enumerate(a)]], (0, .18, 0), 20)
    if q < 2: K.tube(G, [(0, .216, 0), (0, .12, 0)], .008, 4, 80, False)
    tassel(K, G, (0, 0, 0), (.135, .135, .22)[q], 0, (.052, .052, .062)[q], (9, 6, 4)[q])
    hook(K, W, .715, .892, .009, .042, q); return fit(K, (.985, .985, 1)[q], (.93, .925, .92)[q])

# ---------------------------------------------------------------- ribbed paper lantern of the riverside street: 如意 in gold, a lotus on the water on the sides
def lantern_riverside(q):
    K = Kit(); B, C, G = ('body', 0), ('caps', 0), ('body_2', 'd8a545'); n = (20, 12, 9)[q]; Y0, Y1 = .228, .612; ym = (Y0 + Y1) / 2; H = (13, 7, 5)[q]
    R = lambda y: .062 + .099 * max(0, 1 - abs((y - ym) / (.5 * (Y1 - Y0))) ** 2.1) ** .62
    ys = [mix(Y0, Y1, i / H) for i in range(H + 1)]; prof = []
    for i, y in enumerate(ys):                                                                                                 # bamboo hoops, the paper sinks in between them
        prof.append((R(y), y))
        if i < H and q < 2: m = (y + ys[i + 1]) / 2; prof.append((R(m) - (.005, .0085)[q], m))
    K(*B).lathe(prof, n, crease=(28, 34, 60)[q], caps=False)
    for i in ((2, 11), (1, 6), (1, 4))[q]:                                                                                       # two dark hoops
        r, y = R(ys[i]), ys[i]; k = (R(y + .004) - R(y - .004)) / .008; h = (.0065, .0065, .009)[q]; K(*C).lathe([(r + k * -h + .002, y - h), (r + .0045, y), (r + k * h + .002, y + h)] if q < 2 else [(r - k * h + .003, y - h), (r + k * h + .003, y + h)], n, crease=70, caps=False)
    for a in (0, pi):
        for c, y in (('如', .058), ('意', -.055)):
            write(K, G, 'far ' * (q == 2) + c, 0, ym + y, .05, R, (.003, .006, .009)[q], a, (.03, .08, .3)[q], False)
    for a in (pi / 2, -pi / 2):
        if q < 2: lotus(K, G, R, a, ym - .022, (.078, .08)[q], (.003, .007)[q], q == 0); write(K, G, 'water', 0, ym - .055, .08, R, (.003, .006)[q], a, (.012, .03)[q], False)
    if q == 0:
        for y, s in ((ys[11] - .009, -1), (ys[2] + .009, 1)): edge(K, G, R, y, s, .015, 18, .0028)
    n = (16, 10, 6)[q]
    if q < 2:
        K(*C).lathe([(.066, .604), (.083, .609), (.083, .621), (.06, .63), (.04, .634), (.034, .641), (.05, .648), (.044, .657), (.02, .664)] if q == 0 else [(.083, .607), (.083, .621), (.04, .636), (.05, .648), (.015, .664)], n, crease=40)
        K(*C).lathe([(.03, .19), (.066, .197), (.083, .209), (.083, .222), (.066, .234)] if q == 0 else [(.04, .19), (.083, .209), (.083, .228)], n, crease=40)
        for y in (.615, .2155): K(*G).lathe([(.0835, y - .0035), (.0855, y), (.0835, y + .0035)], n, crease=70, caps=False)
    else:
        K(*C).lathe([(.085, .602), (.08, .625), (.015, .664)], n, crease=40); K(*C).lathe([(.04, .19), (.085, .23)], n, crease=40); K(*G).lathe([(.0875, .604), (.085, .618)], n, crease=70, caps=False)
    K.tube(B, [(0, .195, 0), (0, .14, 0)], (.006, .007, .009)[q], (5, 4, 3)[q], 80, False)
    if q < 2: K.blob(G, (0, .163, 0), (.0165, .013, .0165), (8, 6)[q], (4, 3)[q], (0, 1, 0))
    tassel(K, B, (0, 0, 0), .15, 0, .047, (9, 5, 3)[q]); hook(K, C, .66, .902, .0072, .031, q); return fit(K, (.96, .955, .98)[q], (.96, .93, .92)[q])

# ---------------------------------------------------------------- temple lantern: 國泰民安 on two sides, a lotus on the water on the other two, petalled brass lid
def lantern_temple(q):
    K = Kit(); B, G, F, T, W = ('body', 0), ('brass', 0), ('finial', 0), ('post', 0), ('body_2', 'f2c14e'); n = (22, 14, 9)[q]; Y0, Y1 = .33, .96; R = egg(.288, Y0 - .045, Y1 + .045, 2.5, .47)
    bellows(K, B, R, Y0, Y1, (9, 5, 4)[q], n, (.0045, .006, 0)[q], (26, 30, 60)[q])
    l = (.004, .008, .013)[q]
    for c, x, y in (('國', 1, 1), ('泰', 1, -1), ('民', -1, 1), ('安', -1, -1)):
        for a in (0, pi): write(K, W, 'far ' * (q == 2) + c, x * .1, .645 + y * .1, .088, R, l, a, (.06, .16, .4)[q], False)
    for a in (pi / 2, -pi / 2):
        if q < 2: lotus(K, W, R, a, .625, (.15, .155)[q], (.0035, .008)[q], q == 0); write(K, W, 'water', 0, .57, .15, R, l, a, (.02, .06)[q], False)
        else: lotus(K, W, R, a, .6, .14, .012, False)
    if q < 2:
        for s, y in ((-1, Y1 - .012), (1, Y0 + .012)): collar(K, G, R, lambda a: 1, y, s, .078, (14, 9)[q], l, q)
    m = (18, 12, 6)[q]; L = lambda k, P, c=45, m=m: K(*k).lathe(P, m, crease=c, caps=False)
    if q == 0:
        L(G, [(.15, .945), (.19, .948), (.194, .956), (.186, .964)]); lid(K, G, [(.17, .956), (.2, .966), (.165, .981), (.115, .997), (.072, 1.008)], 14, [0, .013, .011, .007, 0]); L(G, [(.074, 1.002), (.08, 1.01), (.066, 1.018), (.02, 1.02)], m=10)
    else: L(G, [(.16, .945), (.2, .952), (.2, .968), (.11, .994), (.02, 1.02)] if q == 1 else [(.2, .948), (.2, .97), (0, 1.02)])
    L(G, [(.06, .268), (.11, .272), (.15, .284), (.186, .302), (.2, .314), (.2, .328), (.188, .336), (.15, .338)] if q == 0 else [(.06, .268), (.13, .276), (.2, .312), (.2, .33), (.15, .338)] if q == 1 else [(.06, .268), (.2, .31), (.2, .335)])
    if q == 0: L(F, [(.032, 1.015), (.036, 1.03), (.02, 1.045), (.03, 1.065), (.03, 1.078), (.014, 1.095), (.02, 1.108), (.008, 1.12)], 50, 10)      # hanger: gourd, rod, ring
    elif q == 1: L(F, [(.036, 1.015), (.02, 1.045), (.03, 1.07), (.008, 1.115)], 50, 6)
    hook(K, F, 1.02 if q == 2 else 1.1, 1.344, (.009, .01, .012)[q], .036, q)
    if q == 2: K.tube(T, [(0, .3, 0), (0, .15, 0)], .05, 4, 80, False)                                                           # knot and tassel
    if q < 2: K.blob(T, (0, .245, 0), (.042, .03, .042), (9, 6)[q], (5, 4)[q], (0, 1, 0)); L(G, [(.05, .208), (.056, .215), (.05, .222)] if q == 0 else [(.05, .205), (.05, .225)], 60, (12, 7)[q])
    tassel(K, T, (0, 0, 0), (.225, .225, .3)[q], 0, .13, (12, 7, 4)[q], q < 2)
    return fit(K, (.995, .99, 1.01)[q], (.955, .96, .97)[q])

def store(K, name):
    """save() writes c_ colours anew; one that was already on the shelf keeps its exact material"""
    path = f'{DIR}/{name}.glb'; load = lambda b: json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); old = {m['name']: m for m in load(open(path, 'rb').read())['materials']}; save(K, name)
    b = open(path, 'rb').read(); j = load(b); j['materials'] = [old.get(m['name'], m) for m in j['materials']]; j['asset']['generator'] = 'meshmoor tools/temple/lanterns_hung.py'
    rest = b[20 + struct.unpack('<I', b[12:16])[0]:]; js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 20 + len(js) + len(rest)) + struct.pack('<I4s', len(js), b'JSON') + js + rest)

if __name__ == '__main__':
    for n in sys.argv[1:] or ['lantern_festival', 'lantern_riverside', 'lantern_temple']:
        for q, s in enumerate(('', '_mid', '_far')): store(globals()[n](q), n + s)
