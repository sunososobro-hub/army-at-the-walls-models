"""Hanging lanterns and lamp posts (#160), low-poly, each in three sizes: near, _mid, _far (level q = 0, 1, 2). python3 tools/siege/lighting.py [name ...]
Node and material names come from the glb already on the shelf. The lamp posts carry vertex colours in one mesh; lantern colours are material numbers of the old file."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from festival import Kit, V, cos, mix, pi, read, sin, unit
from handheld import lin
DIR = os.path.join(os.path.dirname(__file__), '../../styles/taiwan/lowpoly/lighting')

def save(K, name):
    """keys of K are (node, hex) for the lamp posts, (node, 0) for the lanterns, (node_2, hex) for a colour the old file did not have"""
    path = f'{DIR}/{name}.glb'; old = read(path); mats = old['materials']; blob, views, acc, meshes, nodes, tris, box = b'', [], [], [], [], 0, []
    def put(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    painted = mats[0]['name'] == 'vcolor'; known = {n['name']: old['meshes'][n['mesh']]['primitives'][0]['material'] for n in old['nodes'] if '_2' not in n['name']}
    for part in dict.fromkeys([*known, *(k[0] for k in K.m)]):
        n, vs, ix, cs = 0, [], [], []
        for (p, c), m in K.m.items():
            if p != part: continue
            v, i = m.build(); vs.append(v); ix.append(i.astype(np.uint16) + np.uint16(n)); n += len(v)
            if painted: cs.append(np.tile(np.array([*(round(x * 65535) for x in lin(c)), 65535], np.uint16), (len(v), 1)))
        v, i = np.concatenate(vs), np.concatenate(ix); p = v[:, :3]; box.extend([p.min(0), p.max(0)]); tris += len(i) // 3; mat = known.get(part)
        if mat is None:
            h = next(c for q, c in K.m if q == part); mat = next((x for x, m in enumerate(mats) if m['name'] == 'c_' + h), None)
            if mat is None: mats.append({'name': 'c_' + h, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [*lin(h), 1], 'roughnessFactor': .6, 'metallicFactor': .35}}); mat = len(mats) - 1
        at = {'POSITION': put(p, 'VEC3', 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962)}
        if painted: at['COLOR_0'] = put(np.concatenate(cs), 'VEC4', 34962, normalized=True)
        meshes.append({'name': part, 'primitives': [{'attributes': at, 'indices': put(i, 'SCALAR', 34963), 'material': mat}]}); nodes.append({'name': part, 'mesh': len(nodes)})
    j = {'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/lighting.py'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'materials': mats, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {tris} tris, {os.path.getsize(path) / 1024:.1f} KB, from {np.min(box, 0).round(3)} to {np.max(box, 0).round(3)}')

def leaf(K, key, c, w, tip):
    """4-triangle point without a base, smooth so that it needs few vertices"""
    c, tip = V(*c), V(*tip); d = unit(tip - c); s = unit(np.cross(d, (0, 0, 1)) if abs(d[2]) < .8 else (1, 0, 0)); t = np.cross(d, s); q = [c + w * v for v in (s, t, -s, -t)]
    for i in range(4): K.face(key, [q[i], q[(i + 1) % 4], tip], (q[i] + q[(i + 1) % 4]) / 2 - c, 170)

def squash(K, z, x=1):
    """the old lanterns were a little shallower than wide; keeps the outer box"""
    for m in K.m.values(): m.tris = [([(p[0] * x, p[1], p[2] * z) for p in t[0]], *t[1:]) for t in m.tris]
    return K

polar = lambda r, a, y: V(r * sin(a), y, r * cos(a))                                                                            # a = 0 is the front (+z)

def tassel(K, key, c, top, bot, r, n, head=True):
    """silk tassel: a bound head and a skirt pleated into threads, hollow underneath because people look up at it; n threads"""
    c = V(c[0], 0, c[2]); L = top - bot; hh = min(L * .3, r * 1.5); y1 = top - hh
    ring = lambda y, r0, r1: [c + polar(r1 if k % 2 else r0, pi * k / n, y) for k in range(2 * n + 1)]
    if head: K.blob(key, c + V(0, top - hh * .5, 0), (r * .62, hh * .55, r * .62), max(4, min(8, n)), 3 if n < 7 else 4, (0, 1, 0), crease=70)
    P = [ring(y1 + hh * .12, r * .5, r * .42), ring(y1 - hh * .3, r * .74, r * .56), ring(bot, r, r * .74)]
    if n < 5: P = P[::2]
    K.sheet(key, P, [c + V(0, (p[0][1] + q[0][1]) / 2, 0) for p, q in zip(P, P[1:])] + [c], 25 if n > 4 else 100)
    for k in range(2 * n): K.face(key, [P[-1][k], P[-1][k + 1], c + V(0, bot + L * .3, 0)], (0, -1, 0), 170)

def hook(K, key, y0, y1, r, ring, q):
    """thin rod with an eye on top"""
    n = (6, 4, 3)[q]; K.tube(key, [(0, y0, 0), (0, y1 - 2 * ring, 0)], r, n, 80, False); t = r * (1, 1.05, 1.25)[q]
    K.ring(key, (0, y1 - ring - t * .7, 0), (0, 0, 1), ring - t * .35, t, (12, 7, 5)[q], (4, 3, 3)[q])

def strokes(K, key, S, at, seg):
    """brush strokes (x0, y0, x1, y1, w0, w1) laid on a curved surface at(x, y)"""
    for x0, y0, x1, y1, w0, w1 in S:
        d = unit(V(x1 - x0, y1 - y0)); s = V(-d[1], d[0]); n = max(1, round(abs(x1 - x0) / seg)); P = [(V(mix(x0, x1, t), mix(y0, y1, t)), mix(w0, w1, t) / 2) for t in [i / n for i in range(n + 1)]]
        for (a, u), (b, w) in zip(P, P[1:]): q = [at(*(a - s * u)), at(*(b - s * w)), at(*(b + s * w)), at(*(a + s * u))]; K.face(key, q, V(sum(q)[0], 0, sum(q)[2]), 60)

FU = [(-.62, .98, -.44, .8, .2, .1), (-.92, .62, -.18, .62, .14, .14), (-.2, .62, -.86, -.08, .15, .06), (-.52, .24, -.52, -.98, .16, .12), (-.44, .12, -.16, -.14, .16, .08),      # the character for good luck: left side
      (-.02, .92, .96, .92, .14, .14), (.14, .6, .84, .6, .12, .12), (.14, .24, .84, .24, .12, .12), (.14, .66, .14, .2, .13, .13), (.84, .66, .84, .2, .13, .13),
      (.02, -.1, .96, -.1, .13, .13), (.02, -.92, .96, -.92, .13, .13), (.02, -.52, .96, -.52, .11, .11), (.05, -.04, .05, -.98, .14, .14), (.93, -.04, .93, -.98, .14, .14), (.49, -.1, .49, -.92, .12, .12)]

# ---------------------------------------------------------------- red silk festival lantern
def lantern_festival(q):
    K = Kit(); B, G, W = ('body', 0), ('brass', 0), ('wire', 0); N = (12, 10, 12)[q]; M = (4, 2, 1)[q]; Y0, Y1 = .255, .68; ym = (Y0 + Y1) / 2
    R = lambda y: .206 * max(0, 1 - abs((y - ym) / (.5 * (Y1 - Y0) * 1.085)) ** 2.35) ** .5
    puff = lambda a: 1 - (0, .06, .0)[1 if q < 2 else 2] * abs(cos(a * N / 2)) ** 2.2                                             # silk bulges between the ribs; ribs at a = pi/N + ...
    rows = [mix(Y0, Y1, .5 - .5 * cos(pi * mix(.04, .96, i / m))) for m in [(14, 8, 5)[q]] for i in range(m + 1)]
    K.sheet(B, [[polar(R(y) * puff(a), a, y) for a in [2 * pi * k / (N * M) + pi / N for k in range(N * M + 1)]] for y in rows], (0, ym, 0), (34, 40, 60)[q])
    lift = (.0035, .007, .009)[q]; on = lambda a, y: polar(R(y) * puff(a) + lift, a, y)
    if q < 2:                                                                                                                  # gold cloud collar, one leaf on each panel
        for k in range(N):
            for s, e in ((1, Y1 - .02), (-1, Y0 + .02)):
                a = 2 * pi * k / N; h = pi / N * .97; y = [e, e - s * .036, e - s * .062, e - s * .088]; f = [on(a - h, y[0]), on(a, y[0]), on(a + h, y[0]), on(a + h, y[1]), on(a + h * .52, y[2]), on(a, y[3]), on(a - h * .52, y[2]), on(a - h, y[1])]; m = on(a, y[1])
                for i in range(8): K.face(G, [f[i], f[(i + 1) % 8], m], (m[0], 0, m[2]), 60)
    for o in (0, pi):
        at = lambda x, y, o=o: (lambda yy: polar(R(yy) + lift + .001, x * .083 / R(yy) + o, yy))(ym + y * .082); strokes(K, G, FU, at, (.42, 2, 2)[q])
    n = (16, 10, 7)[q]; L = lambda p: K(*G).lathe(p, n, crease=40)
    L([(.09, .665), (.1, .67), (.1, .681), (.074, .69), (.05, .697), (.044, .71), (.03, .72)] if q == 0 else [(.1, .665), (.1, .681), (.05, .697), (.03, .72)] if q == 1 else [(.1, .665), (.1, .683), (.03, .72)])
    L([(.05, .215), (.08, .222), (.1, .24), (.1, .254), (.09, .266)] if q == 0 else [(.05, .215), (.1, .238), (.1, .262)] if q == 1 else [(.06, .215), (.1, .262)])
    m = (22, 12, 0)[q]                                                                                                         # fringe under the cap
    if m:
        a = [pi * k / m for k in range(2 * m + 1)]; P = [[polar(.086, t, .23) for t in a], [polar(.101 if k % 2 else .087, t, .128 if k % 2 else .122) for k, t in enumerate(a)]]; K.sheet(G, P, (0, .18, 0), 20)
    if q < 2: K.tube(G, [(0, .216, 0), (0, .12, 0)], .008, 4, 80, False)
    tassel(K, G, (0, 0, 0), (.135, .135, .22)[q], 0, (.052, .052, .062)[q], (9, 6, 4)[q])
    hook(K, W, .715, .892, .009, .042, q); return squash(K, (.92, .9, .88)[q], (1.01, 1, 1.03)[q])

# ---------------------------------------------------------------- ribbed paper lantern of the riverside street
def lantern_riverside(q):
    K = Kit(); B, C, G = ('body', 0), ('caps', 0), ('body_2', 'd8a545'); n = (18, 11, 9)[q]; Y0, Y1 = .228, .612; ym = (Y0 + Y1) / 2; H = (13, 7, 5)[q]
    R = lambda y: .062 + .099 * max(0, 1 - abs((y - ym) / (.5 * (Y1 - Y0))) ** 2.1) ** .62
    ys = [mix(Y0, Y1, i / H) for i in range(H + 1)]; prof = []
    for i, y in enumerate(ys):                                                                                                 # bamboo hoops, the paper sinks in between them
        prof.append((R(y), y))
        if i < H and q < 2: m = (y + ys[i + 1]) / 2; prof.append((R(m) - (.0065, .009)[q], m))
    K(*B).lathe(prof, n, crease=(28, 34, 60)[q], caps=False)
    if q < 2:
        for i in ((2, 11) if q == 0 else (1, 6)):                                                                                # two dark hoops
            r, y = R(ys[i]), ys[i]; k = (R(ys[i] + .004) - R(ys[i] - .004)) / .008; h = .0065; K(*C).lathe([(r + k * -h + .002, y - h), (r + .0045, y), (r + k * h + .002, y + h)], n, crease=70, caps=False)
    n = (16, 10, 6)[q]
    if q < 2:
        K(*C).lathe([(.066, .604), (.083, .609), (.083, .621), (.06, .63), (.04, .634), (.034, .641), (.05, .648), (.044, .657), (.02, .664)] if q == 0 else [(.083, .607), (.083, .621), (.04, .636), (.05, .648), (.015, .664)], n, crease=40)
        K(*C).lathe([(.03, .19), (.066, .197), (.083, .209), (.083, .222), (.066, .234)] if q == 0 else [(.04, .19), (.083, .209), (.083, .228)], n, crease=40)
        for y in (.615, .2155): K(*G).lathe([(.0835, y - .0035), (.0855, y), (.0835, y + .0035)], n, crease=70, caps=False)
    else:
        K(*C).lathe([(.085, .602), (.08, .625), (.015, .664)], n, crease=40); K(*C).lathe([(.04, .19), (.085, .23)], n, crease=40); K(*G).lathe([(.0875, .604), (.085, .618)], n, crease=70, caps=False)
    K.tube(B, [(0, .195, 0), (0, .14, 0)], (.006, .007, .009)[q], (5, 4, 3)[q], 80, False)
    if q < 2: K.blob(G, (0, .163, 0), (.0165, .013, .0165), (8, 6)[q], (4, 3)[q], (0, 1, 0))
    tassel(K, B, (0, 0, 0), .15, 0, .047, (9, 5, 3)[q]); hook(K, C, .66, .902, .0072, .031, q); return squash(K, .97)

# ---------------------------------------------------------------- six-sided palace lantern
def hex_lantern_post(q):
    K = Kit(); A, G, D, T = ('amber', 0), ('brass', 0), ('brown', 0), ('post', 0); c6 = [pi / 3 * k for k in range(7)]; L = lambda key, p, cr=25, caps=True: K(*key).lathe(p, 6, crease=cr, caps=caps)
    L(A, [(.386, .5), (.386, 1.34)], 25, False)
    # base: stepped tray with a waist, gold line and small cloud feet
    L(D, [(.2, .352), (.4, .372), (.43, .4), (.52, .418), (.52, .452), (.49, .462), (.49, .5), (.38, .502)] if q == 0 else [(.3, .352), (.52, .418), (.52, .452), (.49, .5), (.38, .502)] if q == 1 else [(.3, .352), (.52, .43), (.39, .502)])
    if q < 2: L(G, [(.4915, .474), (.4915, .49)], 25, False)
    for k in range(6):
        a, b = polar(1, c6[k], 0), polar(1, c6[k + 1], 0); m = (a + b) / 2; o = unit(m); s = unit(b - a); w = .4 / 2                    # one side: s to the right, o outwards
        P = lambda x, y, z=0, m=m, s=s, o=o: o * (.386 * cos(pi / 6) + z) + s * x + V(0, y, 0)
        def bar(x0, y0, x1, y1, t, z, sides=False):
            d = unit(V(x1 - x0, y1 - y0)); e = V(-d[1], d[0]) * t / 2; p = [(x0 - e[0], y0 - e[1]), (x1 - e[0], y1 - e[1]), (x1 + e[0], y1 + e[1]), (x0 + e[0], y0 + e[1])]
            K.face(G, [P(*u, z) for u in p], o, 20)
            if sides:
                for i, dn in ((0, -e), (2, e)): K.face(G, [P(*p[i], z), P(*p[i + 1], z), P(*p[i + 1], 0), P(*p[i], 0)], s * dn[0] + V(0, dn[1], 0), 20)
        # corner post, square to the corner
        r = .418; t = .026; u = V(cos(c6[k]), 0, -sin(c6[k])); f = [a * r - u * t, a * r + u * t, a * (r - .045) + u * t * 1.3, a * (r - .045) - u * t * 1.3]; U = V(0, .5, 0); O = V(0, 1.345, 0)
        for i, out in ((0, a), (1, u), (3, -u)) if q < 2 else ((1, a + u), (3, a - u)): K.face(G, [(a * r if q == 2 and i == 1 else f[i]) + U, (a * r if q == 2 and i == 3 else f[(i + 1) % 4]) + U, (a * r if q == 2 and i == 3 else f[(i + 1) % 4]) + O, (a * r if q == 2 and i == 1 else f[i]) + O], out, 20)
        for y in ((.522, 1.318) if q < 2 else (1.318,)): bar(-.19, y, .19, y, .044, .024, q == 0)
        if q == 0:                                                                                                              # stepped lattice around a light opening with a flower
            x, y0, y1 = .105, .655, 1.185
            for g in ((-x, y0, x, y0), (-x, y1, x, y1), (-x, y0, -x, y1), (x, y0, x, y1)): bar(*g, .017, .014)
            for g in ((0, .54, 0, y0), (0, y1, 0, 1.3), (-.185, .8, -x, .8), (x, .8, .185, .8), (-.185, 1.04, -x, 1.04), (x, 1.04, .185, 1.04), (-.06, y0, -.06, y0 + .11), (.06, y1, .06, y1 - .11), (-x, .765, -.06, .765), (x, 1.075, .06, 1.075)): bar(*g, .014, .013)
            for i in range(5):
                h = 2 * pi * i / 5; K.face(G, [P(0, .92, .012), P(.034 * sin(h - .6), .92 + .034 * cos(h - .6), .008), P(.056 * sin(h), .92 + .056 * cos(h), .006), P(.034 * sin(h + .6), .92 + .034 * cos(h + .6), .008)], o, 20)
        elif q == 1:
            x, y0, y1 = .105, .655, 1.185
            for g in ((-x, y0, x, y0), (-x, y1, x, y1), (-x, y0, -x, y1), (x, y0, x, y1), (0, .54, 0, y0), (0, y1, 0, 1.3), (-.185, .92, -x, .92), (x, .92, .185, .92)): bar(*g, .019, .013)
        else: bar(-.185, .92, .185, .92, .03, .012); bar(0, .54, 0, 1.3, .024, .01)
        if q == 0:                                                                                                              # carved brackets under the eave
            for e in (1, -1): K.face(G, [P(e * .19, 1.296, .02), P(e * .19, 1.2, .02), P(e * .168, 1.215, .02), P(e * .15, 1.262, .02), P(e * .105, 1.274, .02), P(e * .09, 1.296, .02)], o, 20)
        # roof: hollow slope, corners swept up
        nu, nv = ((4, 3), (2, 2), (2, 1))[q]; lift = lambda x, v: .075 * abs(x) ** 2.4 * (1 - v) ** 2
        def roof(x, v):
            r = mix(.52, .05, v); p = (a + b) / 2 * r + (b - a) / 2 * r * x; dip = 1 - .035 * (1 - x * x) * (1 - v); return p * V(dip, 0, dip) + V(0, 1.378 + .2 * v ** 1.45 + lift(x, v), 0)
        S = [[roof(-1 + 2 * i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]; K.sheet(D, S, (0, .6, 0), 35)
        e = [p - V(0, .03, 0) for p in S[0]]
        for i in range(nu if q < 2 else 0):
            K.face(D, [S[0][i], S[0][i + 1], e[i + 1], e[i]], o, 35); K.face(D, [e[i], e[i + 1], V(0, 1.345, 0) + polar(.36, (c6[k] + c6[k + 1]) / 2, 0)], (0, -1, 0), 35)
        if q == 2: K.face(D, [*S[0], V(0, 1.36, 0)], (0, -1, 0), 35)
        for i, j in ((0, 0), (nu, 1)) if q < 2 else (): K.face(D, [e[i], (a, b)[j] * .36 + V(0, 1.345, 0), V(0, 1.345, 0) + polar(.36, (c6[k] + c6[k + 1]) / 2, 0)], (0, -1, 0), 35)
        if q < 2:                                                                                                               # gold ridge with a curled end, and a small tassel
            R = [a * mix(.52, .05, v) + V(0, 1.384 + .2 * v ** 1.45 + lift(1, v), 0) for v in ((0, .15, .35, .65, 1) if q == 0 else (0, .35, 1))]
            K.tube(G, [a * .528 + V(0, 1.482, 0), *R] if q == 0 else R, [.006, .015, .014, .013, .012, .011] if q == 0 else [.013, .013, .012], (4, 3)[q], 130, q == 0)
            h = a * .492
            if q == 0: K.tube(T, [h + V(0, 1.42, 0), h + V(0, 1.28, 0)], .0045, 3, 130, False); tassel(K, T, h, 1.29, 1.08, .026, 4)
            else: K.tube(T, [h + V(0, y, 0) for y in (1.42, 1.25, 1.08)], [.005, .012, .026], 3, 130, False)
        else: h = a * .492; K.tube(T, [h + V(0, 1.4, 0), h + V(0, 1.1, 0)], [0, .024], 3, 80, False)
    n = (7, 6, 4)[q]                                                                                                            # gourd on the roof
    K(*G).lathe([(.07, 1.565), (.076, 1.58), (.04, 1.598), (.062, 1.63), (.058, 1.655), (.026, 1.68), (.036, 1.705), (.012, 1.735)] if q == 0 else [(.07, 1.565), (.076, 1.585), (.04, 1.6), (.062, 1.64), (.012, 1.735)] if q == 1 else [(.075, 1.565), (0, 1.735)], n, crease=50, caps=False)
    hook(K, D, 1.72, 2.232, .0145, .064, q)
    if q < 2: K.blob(G, (0, .315, 0), (.055, .042, .055), (10, 6)[q], (5, 3)[q], (0, 1, 0))
    tassel(K, T, (0, 0, 0), (.285, .285, .355)[q], 0, (.108, .108, .12)[q], (9, 6, 3)[q], q < 2); return K

# ---------------------------------------------------------------- lamp posts
def flutes(K, key, y0, y1, r0, r1, n):
    """column with n flat ribs and n grooves"""
    P = [[polar(r * (1 if k % 4 < 2 else .84), pi / 2 * ((k // 4) * 4 + (0, 1.7, 2.35, 3.35)[k % 4]) / n, y) for k in range(4 * n + 1)] for y, r in ((y0, r0), (y1, r1))]; K.sheet(key, P, (0, (y0 + y1) / 2, 0), 20)

def lamp_post_harbor(q):
    K = Kit(); N = 'Mesh_0'; D, E, W = (N, '272b2f'), (N, '363d44'), (N, 'ffd98f'); n = (8, 8, 6)[q]; L = lambda key, p, m=n, cr=25, caps=True: K(*key).lathe(p, m, crease=cr, caps=caps)
    # foot
    L(D, [(.19, 0), (.19, .055), (.17, .07), (.15, .085), (.142, .27), (.155, .285), (.155, .305), (.1, .345), (.082, .4)] if q == 0 else [(.19, 0), (.19, .06), (.15, .085), (.145, .29), (.082, .4)] if q == 1 else [(.19, 0), (.15, .085), (.145, .29), (.075, .4)], caps=False)
    if q == 0:                                                                                                                 # raised panel on each face
        for k in range(8):
            a = 2 * pi * (k + .5) / 8; o = polar(1, a, 0); s = V(cos(a), 0, -sin(a)); f = lambda x, y, z: o * (mix(.15, .142, (y - .085) / .185) * cos(pi / 8) + z) + s * x + V(0, y, 0)
            K.face(E, [f(*u, .005) for u in ((-.036, .11), (.036, .11), (.036, .248), (-.036, .248))], o, 20)
    if q == 0: flutes(K, D, .4, 1.4, .074, .064, 8); flutes(K, D, 1.4, 1.79, .06, .054, 8)
    else: L(D, [(.074, .4), (.054, 1.79)], (8, 5)[q - 1], 60, False)
    for y, r in ((.41, .088), (1.42, .084), (1.76, .078)) if q < 2 else ((1.42, .08),): L(E, [(r - .02, y - .028), (r, y - .012), (r, y + .012), (r - .02, y + .028)] if q == 0 else [(r - .02, y - .028), (r, y), (r - .02, y + .028)], (10, 7, 5)[q], 42, False)
    # ladder rest with balls and scrolls
    K.tube(D, [(-.17, 1.42, 0), (.17, 1.42, 0)], .0125, (5, 4, 3)[q], 80, False)
    for s in (1, -1):
        if q < 2: K.blob(E, (s * .172, 1.42, 0), .0215, (6, 5)[q], (4, 3)[q], (0, 1, 0))
        else: K(*E).box((s * .172, 1.42, 0), (.034, .034, .034))
        if q == 0: K.tube(D, [(s * .135, 1.414, 0), (s * .128, 1.37, 0), (s * .095, 1.33, 0), (s * .055, 1.3, 0)], [.006, .008, .009, .009], 4, 100, False)
    # lantern: four curved arms, tray, tapered glass, corner bars, roof with a vent
    sq = lambda r, y: [V(x * r, y, z * r) for x, z in ((-1, 1), (1, 1), (1, -1), (-1, -1), (-1, 1))]
    def shell(key, prof, cr=25): K.sheet(key, [sq(r, y) for r, y in prof], (0, (prof[0][1] + prof[-1][1]) / 2, 0), cr)
    if q == 0:
        for x, z in ((1, 1), (1, -1), (-1, 1), (-1, -1)): d = V(x, 0, z); K.tube(D, [d * r + V(0, y, 0) for r, y in ((.034, 1.775), (.075, 1.785), (.112, 1.83), (.118, 1.915))], [.012, .013, .012, .011], 4, 100, False)
        L(D, [(.05, 1.78), (.062, 1.81), (.03, 1.85), (.03, 1.915)], 8, 50, False)
    else: L(D, [(.05, 1.78), (.15, 1.915)], (8, 5)[q - 1], 50, False)
    shell(D, [(.1, 1.905), (.15, 1.908), (.15, 1.932), (.135, 1.94)] if q == 0 else [(.06, 1.908), (.15, 1.908), (.15, 1.94)]); K.face(D, sq(.1, 1.905)[:4], (0, -1, 0)) if q == 0 else None
    g = lambda y: mix(.128, .162, (y - 1.935) / .33); shell(W, [(g(1.935), 1.935), (g(2.265), 2.265)])
    for x, z in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        d = V(x, 0, z)
        if q < 2: K.tube(D, [d * (g(y) - .002) + V(0, y, 0) for y in (1.93, 2.27)], .0175, 4, 30, False)
        else: K.tube(D, [d * (g(y) + .001) + V(0, y, 0) for y in (1.93, 2.27)], .017, 3, 30, False)
    for a in [0, pi / 2, pi, 3 * pi / 2]:
        o, s = polar(1, a, 0), V(cos(a), 0, -sin(a))
        def bar(x0, y0, x1, y1, w, z=.007, sides=False):
            d = unit(V(x1 - x0, y1 - y0)); e = V(-d[1], d[0]) * w / 2; p = [(x0 - e[0], y0 - e[1]), (x1 - e[0], y1 - e[1]), (x1 + e[0], y1 + e[1]), (x0 + e[0], y0 + e[1])]; f = lambda u, z: o * (g(u[1]) + z) + s * u[0] + V(0, u[1], 0)
            K.face(D, [f(u, z) for u in p], o, 20)
            if sides:
                for i, n_ in ((0, -e), (2, e)): K.face(D, [f(p[i], z), f(p[i + 1], z), f(p[i + 1], 0), f(p[i], 0)], s * n_[0] + V(0, n_[1], 0), 20)
        for y in (2.045, 2.155): bar(-g(y), y, g(y), y, (.011, .012, .014)[q])
        if q < 2: bar(0, 1.935, 0, 2.265, (.011, .012)[q])
    shell(D, [(.16, 2.258), (.195, 2.262), (.2, 2.275), (.195, 2.288), (.115, 2.318), (.062, 2.345)] if q == 0 else [(.16, 2.26), (.2, 2.265), (.196, 2.288), (.062, 2.345)] if q == 1 else [(.16, 2.262), (.2, 2.28), (.05, 2.345)])
    if q == 0: shell(E, [(.062, 2.34), (.062, 2.355), (.075, 2.357), (.04, 2.372)]); K.blob(E, (0, 2.377, 0), (.02, .018, .02), 6, 4, (0, 1, 0))
    else: K(*E).lathe([(.05, 2.335), (.045, 2.36), (.0, 2.4)], 4, crease=30, caps=False)
    return K

def lamp_post_xmas(q):
    K = Kit(); N = 'Mesh_0'; D, E, W, R, G, G2, Y = (N, '29271f'), (N, '3a352c'), (N, 'ffd98a'), (N, '9b1414'), (N, '0e4a16'), (N, '1f6b28'), (N, 'e0a83a'); D = (N, '2a2725'); L = lambda key, p, m, cr=30, caps=False: K(*key).lathe(p, m, crease=cr, caps=caps)
    n = (10, 8, 6)[q]
    L(D, [(.25, 0), (.25, .06), (.225, .08), (.21, .1), (.195, .27), (.21, .285), (.21, .305), (.15, .34), (.12, .39), (.1, .46)] if q == 0 else [(.25, 0), (.25, .07), (.21, .1), (.2, .29), (.12, .37), (.09, .46)] if q == 1 else [(.25, 0), (.21, .1), (.2, .29), (.085, .46)], n)
    if q == 0:
        for k in range(10):
            a = 2 * pi * (k + .5) / 10; o = polar(1, a, 0); s = V(cos(a), 0, -sin(a)); f = lambda x, y: o * (mix(.21, .195, (y - .1) / .17) * cos(pi / 10) + .007) + s * x + V(0, y, 0); K.face(E, [f(*u) for u in ((-.045, .12), (.045, .12), (.04, .25), (-.04, .25))], o, 20)
    r = lambda y: mix(.078, .056, (y - .46) / 2.64)
    if q == 0: flutes(K, D, .46, 3.1, r(.46), r(3.1), 8)
    else: L(D, [(r(.46), .46), (r(3.12), 3.12)], (8, 5)[q - 1], 60)
    for y, w in ((.47, .098), (1.255, .09), (2.6, .084)) if q == 0 else ((1.255, .09), (2.6, .084)): L(E, [(w - .02, y - .035), (w, y - .017), (w, y + .017), (w - .02, y + .035)] if q == 0 else [(w - .02, y - .03), (w, y), (w - .02, y + .03)], (10, 6, 5)[q], 42)
    K.tube(D, [(-.155, 2.95, 0), (.155, 2.95, 0)], .0115, (4, 3, 3)[q], 80, False)
    if q < 2:
        for s in (1, -1): K.blob(E, (s * .16, 2.95, 0), .021, (6, 4)[q], (4, 2)[q], (0, 1, 0))
    # globe in a cage
    L(D, [(.055, 3.09), (.075, 3.12), (.12, 3.14), (.2, 3.2), (.195, 3.222), (.16, 3.225)] if q == 0 else [(.055, 3.09), (.12, 3.14), (.2, 3.2), (.16, 3.225)] if q == 1 else [(.055, 3.09), (.2, 3.205), (.16, 3.225)], (12, 9, 7)[q], 40)
    yc = 3.4; g = lambda t: (.262 * sin(t) ** .8, yc - .205 * cos(t)); m = (5, 4, 4)[q]; k = (16, 10, 8)[q]; L(W, [g(mix(.55, pi - .55, i / m)) for i in range(m + 1)], k, 80)
    ribs = (8, 5, 4)[q]
    for i in range(ribs):
        a = 2 * pi * i / ribs; t = m; P = [g(mix(.55, pi - .55, j / t)) for j in range(t + 1)]; s = V(cos(a), 0, -sin(a)) * (.0085, .01, .013)[q]
        c = [polar(u + (.012, .012, .014)[q], a, y) for u, y in P]; b = [polar(u - .004, a, y) for u, y in P]
        for e in (1, -1):
            K.sheet(D, [[c[j], b[j] + s * e] for j in range(t + 1)], [polar(.1, a, P[j][1]) - s * e * 2 for j in range(t + 1)], 60)
    if q == 0: K.ring(D, (0, yc, 0), (0, 1, 0), .268, .0085, 14, 3)
    L(D, [(.16, 3.57), (.277, 3.578), (.274, 3.6), (.2, 3.622), (.02, 3.655)] if q == 0 else [(.16, 3.57), (.286, 3.578), (.28, 3.6), (.1, 3.642), (.02, 3.655)] if q == 1 else [(.16, 3.57), (.275, 3.585), (.04, 3.65)], (14, 9, 7)[q], 30)
    if q < 2: K.blob(E, (0, 3.657, 0), (.03, .02, .03), (6, 4)[q], (3, 2)[q], (0, 1, 0))
    else: L(E, [(.05, 3.64), (0, 3.68)], 4)
    # Christmas dress: garland wound round the post, wreath, bow
    y0, y1, turns = 2.5, 1.33, 2.5; m = (22, 12, 9)[q]; path = lambda t: polar(r(mix(y0, y1, t)) + .022, 2 * pi * turns * t + .6, mix(y0, y1, t)); hs = [i / m for i in range(m + 1)]
    K.tube(G, [path(t) for t in hs], (.02, .024, .028)[q], 3, 130, False)
    if q == 0:
        for i in range(32):
            t = (i + .5) / 32; p = path(t); o = unit(V(p[0], 0, p[2])); d = unit(path(t + .005) - p); u = np.cross(o, d); b = 2.4 * i; e = unit(o * (.6 + .4 * abs(cos(b))) + u * sin(b) * 1.1 - d * .5); leaf(K, G2 if i % 2 else G, p + e * .008, .0165, p + e * .05)
    for i in range((7, 5, 0)[q]):
        t = (i + .6) / (7, 5, 1)[q]; p = path(t); o = unit(V(p[0], 0, p[2])); K.blob((R, Y)[i % 2], p + o * .03, .02, 4, 2, (0, 1, 0), crease=170)
    wy, wr = 2.15, .138; K.ring(G, (0, wy, 0), (0, 1, 0), wr, (.036, .042, .046)[q], (12, 8, 7)[q], (3, 3, 4)[q])
    c = (48, 12, 0)[q]
    for i in range(c):
        a = 2 * pi * i / c * (3 if q == 0 else 1) + (i // (c // 3) * .12 if q == 0 else 0); b = (.15, 1.15, -.85)[i // (c // 3)] if q == 0 else (.7, -.5)[i % 2]; o = polar(1, a, 0); s = V(cos(a), 0, -sin(a)); e = unit(o * cos(b) + V(0, sin(b), 0) + s * .35 * (-1) ** i); p = o * wr + V(0, wy, 0) + e * .022; leaf(K, G2 if (i + (i // 16)) % 2 else G, p, (.026, .034)[q], p + e * (.066, .06)[q])
    for i in range((7, 5, 0)[q]): a = 2 * pi * (i + .5) / (7, 5, 1)[q]; K.blob((Y, R)[i % 2] if q == 0 else Y, polar(wr + .04, a, wy + .02 * (-1) ** i), (.023, .024)[q], 4, 2, (0, 1, 0), crease=170)
    z = wr + .062
    for s in (1, -1):                                                                                                          # bow: two loops and two tails
        c0 = V(s * .006, wy, z)
        if q < 2:                                                                                                              # puffed loop
            f = [V(s * .01, wy + .012, z + .01), V(s * .062, wy + .05, z + .012), V(s * .118, wy + .058, z - .008), V(s * .13, wy + .012, z - .012), V(s * .112, wy - .034, z - .008), V(s * .058, wy - .026, z + .012), V(s * .01, wy - .012, z + .01)]; m = V(s * .078, wy + .012, z + .032)
            for i in range(7): K.face(R, [f[i], f[(i + 1) % 7], m], (0, 0, 1), 60)
        else: K.face(R, [c0, V(s * .12, wy + .065, z), V(s * .12, wy - .03, z)], (0, 0, 1))
        T = [V(s * .008, wy - .01, z + .008), V(s * .045, wy - .1, z + .02), V(s * .06, wy - .2, z - .015)]; w = [.012, .022, .027]
        if q < 2:
            K.sheet(R, [[p - V(x, 0, 0), p + V(x, 0, 0)] for p, x in zip(T, w)], (0, wy - .1, -1), 50); e = T[2]; K.face(R, [e - V(.027, 0, 0), e, e + V(-.027, -.03, 0)], (0, 0, 1)); K.face(R, [e, e + V(.027, 0, 0), e + V(.027, -.03, 0)], (0, 0, 1))
        else: K.face(R, [T[0], T[2] - V(.03, 0, 0), T[2] + V(.03, 0, 0)], (0, 0, 1))
    if q < 2: K.blob(R, (0, wy, z + .008), (.022, .024, .02), (6, 4)[q], (3, 2)[q], (0, 1, 0))
    return K

if __name__ == '__main__':
    for n in sys.argv[1:] or ['hex_lantern_post', 'lamp_post_harbor', 'lamp_post_xmas', 'lantern_festival', 'lantern_riverside']:
        for q, s in enumerate(('', '_mid', '_far')): save(globals()[n](q), n + s)
