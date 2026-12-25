"""Round, shop, street and temple lanterns and the large stone lantern (#165), low-poly: near, _mid, _far (level q = 0, 1, 2; the stone one has no _far). python3 tools/siege/lighting_more.py [name ...]
Node and material names come from the glb already on the shelf; a colour that was not there gets a new node (body_2) and a new material (c_<hex>). The stone of the stone lantern is one mesh with vertex colours."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from festival import Kit, V, cos, mix, pi, read, sin, unit
from handheld import lin
from lighting import hook, polar, tassel
DIR = os.path.join(os.path.dirname(__file__), '../../styles/taiwan/lowpoly/lighting')

short = lambda a: [float(str(x)) for x in a]                                                                                    # shortest text that is still exactly this float32
def save(K, name):
    """keys of K are (node, 0), (node_2, hex) for a colour the old file did not have, (node, hex) for a node with vertex colours"""
    path = f'{DIR}/{name}.glb'; old = read(path); mats = [m for m in old['materials'] if not m['name'].startswith('c_')]; mats = json.loads(json.dumps(mats), parse_float=lambda x: round(float(x), 5)); blob, views, acc, meshes, nodes, tris, box = b'', [], [], [], [], 0, []
    def put(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    known = {n['name']: old['meshes'][n['mesh']]['primitives'][0]['material'] for n in old['nodes'] if n['name'] != 'body_2'}
    assert set(known) <= {k[0] for k in K.m}, known
    for part in dict.fromkeys([*known, *(k[0] for k in K.m)]):
        n, vs, ix, cs = 0, [], [], []; mat = known.get(part); painted = mat is not None and mats[mat]['name'] == 'vcolor'
        for (p, c), m in K.m.items():
            if p != part: continue
            v, i = weld(*m.build(), .7 if name.endswith('_far') else .92 if name.endswith('_mid') else .955); vs.append(v); ix.append(i.astype(np.uint16) + np.uint16(n)); n += len(v)
            if painted: cs.append(np.tile(np.array([*(round(x * 65535) for x in lin(c)), 65535], np.uint16), (len(v), 1)))
        v, i = np.concatenate(vs), np.concatenate(ix); p = v[:, :3]; box.extend([p.min(0), p.max(0)]); tris += len(i) // 3
        if mat is None:
            h = next(c for q, c in K.m if q == part); mats.append({'name': 'c_' + h, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [*(round(x, 4) for x in lin(h)), 1], 'roughnessFactor': .6, 'metallicFactor': 0}}); mat = len(mats) - 1
        at = {'POSITION': put(p, 'VEC3', 34962, min=short(p.min(0)), max=short(p.max(0))), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962)}
        if painted: at['COLOR_0'] = put(np.concatenate(cs), 'VEC4', 34962, normalized=True)
        meshes.append({'name': part, 'primitives': [{'attributes': at, 'indices': put(i, 'SCALAR', 34963), 'material': mat}]}); nodes.append({'name': part, 'mesh': len(nodes)})
    j = {'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/lighting_more.py'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'materials': mats, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {tris} tris, {os.path.getsize(path)} B, from {np.min(box, 0).round(3)} to {np.max(box, 0).round(3)}')

def weld(v, i, near=.955):
    """corners in the same spot whose normals are nearly the same (cosine > near) become one vertex"""
    at, new, keep = {}, np.zeros(len(v), int), []
    for k, x in enumerate(v):
        L = at.setdefault(tuple(np.round(x[:3] * 1e4).astype(int)), []); m = next((o for o in L if v[keep[o]][3:6] @ x[3:6] > near), None)
        if m is None: m = len(keep); keep.append(k); L.append(m)
        new[k] = m
    return v[keep], new[i]

def fit(K, x, z):
    """scale to the old outer box"""
    for m in K.m.values(): m.tris = [([(p[0] * x, p[1], p[2] * z) for p in t[0]], *t[1:]) for t in m.tris]
    return K

# ---------------------------------------------------------------- brush characters: each stroke is (x0, y0, w0, x1, y1, w1, ...) in a box from -1 to 1
def loop(x0, y0, x1, y1, w): return [(x0, y0 + w / 2, w, x0, y1 - w / 2, w), (x1, y0 + w / 2, w, x1, y1 - w / 2, w), (x0, y0, w * .85, x1, y0, w * .85), (x0, y1, w * .85, x1, y1, w * .85)]
CHAR = {
    '大': [(-.92, .3, .17, .92, .4, .2), (.02, .98, .24, -.08, .2, .22, -.88, -.92, .06), (.0, .3, .12, .35, -.4, .2, .95, -.9, .26)],
    '吉': [(-.9, .6, .16, .9, .66, .19), (0, 1, .22, 0, .2, .2), (-.62, .16, .16, .62, .18, .18), *loop(-.55, -.84, .55, -.2, .2)],
    '平': [(-.74, .82, .16, .74, .86, .18), (-.58, .6, .2, -.34, .26, .1), (.6, .62, .2, .32, .26, .08), (-.96, .02, .17, .96, .06, .2), (0, .84, .2, 0, -.98, .2)],
    '安': [(-.05, 1, .22, .06, .78, .14), (-.86, .68, .15, .88, .68, .17), (-.86, .7, .19, -.9, .36, .1), (.88, .7, .2, .72, .38, .06), (-.08, .48, .2, -.46, -.32, .17, .68, -.94, .2), (.42, .14, .18, .0, -.55, .15, -.8, -.94, .05), (-.96, .06, .15, .96, .08, .18)],
    '國': [*loop(-.88, -.92, .88, .92, .16), (-.62, .56, .13, .62, .58, .13), *loop(-.5, -.12, -.06, .26, .11), (-.62, -.52, .13, .02, -.4, .1), (.14, .76, .15, .26, -.1, .15, .64, -.62, .14), (.5, .16, .13, -.02, -.66, .05), (.42, .82, .13, .56, .68, .1)],
    '泰': [(-.64, .76, .13, .64, .78, .14), (-.5, .48, .13, .5, .5, .13), (-.92, .2, .14, .92, .22, .16), (0, 1, .18, -.2, .24, .17, -.94, -.38, .05), (.14, .3, .1, .92, -.34, .22), (0, .04, .17, 0, -.96, .17), (-.42, -.2, .16, -.22, -.4, .1), (-.56, -.86, .15, -.12, -.6, .06), (.5, -.12, .14, .18, -.4, .06), (.16, -.5, .1, .6, -.86, .18)],
    '民': [*loop(-.62, .4, .6, .86, .16), (-.62, .4, .2, -.62, -.84, .2), (-.66, -.88, .2, -.04, -.56, .06), (-.6, -.06, .15, .86, -.02, .17), (.04, .4, .18, .3, -.4, .18, .86, -.9, .18), (.9, -.92, .16, .92, -.56, .05)]}
def write(K, key, ch, x, y, h, R, lift, a0=0, few=0, seg=.05):
    """character ch, 2h tall, centred at arc length x and height y of the round body R(y); strokes are cut every seg metres so that they follow the curve; few drops the short ones"""
    on = lambda p: (lambda yy: polar(R(yy) + lift, a0 + (x + p[0] * h * .92) / R(y), yy))(y + p[1] * h)
    for s in CHAR[ch]:
        P = [(V(s[i], s[i + 1]), s[i + 2] / 2) for i in range(0, len(s), 3)]
        if few and sum(np.linalg.norm(a[0] - b[0]) for a, b in zip(P, P[1:])) < few: continue
        Q = [P[0]]
        for a, b in zip(P, P[1:]): m = max(1, round(np.linalg.norm(a[0] - b[0]) * h / seg)); Q += [(mix(a[0], b[0], i / m), mix(a[1], b[1], i / m)) for i in range(1, m + 1)]
        P = Q
        side = []
        for i, (p, w) in enumerate(P): d = unit(P[min(i + 1, len(P) - 1)][0] - P[max(i - 1, 0)][0]); side.append(V(-d[1], d[0]) * w)
        for i in range(len(P) - 1):
            a, b, u, v = P[i][0], P[i + 1][0], side[i], side[i + 1]; q = [on(a - u), on(b - v), on(b + v), on(a + u)]; m = sum(q); K.face(key, q, V(m[0], 0, m[2]), 75)

egg = lambda r, y0, y1, p, e: lambda y: r * max(0, 1 - abs((y - (y0 + y1) / 2) / (.5 * (y1 - y0))) ** p) ** e
def bellows(K, key, R, y0, y1, h, n, sink, crease=30):
    """paper folded between h + 1 bamboo hoops"""
    P = []
    for i in range(h + 1):
        y = mix(y0, y1, i / h); P.append((R(y), y))
        if i < h and sink: m = mix(y0, y1, (i + .5) / h); P.append((R(m) - sink, m))
    K(*key).lathe([(.055, y0), *P, (.055, y1)], n, crease=crease, caps=False)
    return lambda y: float(np.interp(y, [p[1] for p in P], [p[0] for p in P]))                                                 # radius of the folded paper at height y
def leaves(K, key, R, y, h, n, lift, up, a0=0, part=.96):
    """ring of n lotus petals on the body, from height y towards the middle"""
    for k in range(n):
        a = 2 * pi * k / n + a0; w = pi / n * part; on = lambda x, t, z=0: polar(R(y + up * h * t) + lift + z, a + w * x, y + up * h * t)
        f = [on(-1, 0), on(1, 0), on(1, .45), on(.62, .78), on(0, 1), on(-.62, .78), on(-1, .45)]; m = on(0, .42, lift)
        for i in range(1, 7): K.face(key, [f[i], f[(i + 1) % 7], m], (m[0], 0, m[2]), 170)

# ---------------------------------------------------------------- round lantern: pumpkin of ten red lobes, gold cords in the seams
def lantern_round(q):
    K = Kit(); B, C, G = ('body', 0), ('caps', 0), ('body_2', 'd9a441'); N = (10, 10, 10)[q]; M = (4, 2, 1)[q]; H = (10, 7, 4)[q]; Y0, Y1 = .052, .528
    R = egg(.206, Y0, Y1, 2.3, .5); dent = (.13, .1, 0)[q]; puff = lambda a: 1 - dent * abs(sin(a * N / 2)) ** 3; off = pi / N
    ys = [mix(Y0, Y1, .5 - .5 * cos(pi * mix(.1, .9, i / H))) for i in range(H + 1)]
    K.sheet(B, [[polar(R(y) * puff(a), a, y) for a in [2 * pi * k / (N * M) + off for k in range(N * M + 1)]] for y in ys], (0, .29, 0), (75, 75, 75)[q])
    if q < 2:
        for k in range(N): a = 2 * pi * k / N + off; K.tube(G, [polar(R(y) * (1 - dent) + .001, a, y) for y in ys], (.0062, .0075)[q], 3, 130, False)
    n = (18, 12, 6)[q]
    if q == 0:
        for s, y in ((1, .5), (-1, .08)):                                                                                       # turned wooden caps with a gold line
            f = lambda P: K(*C).lathe(P if s > 0 else [(r, 2 * y - h) for r, h in P][::-1], n, crease=35, caps=False)
            f([(.07, y - .006), (.104, y - .004), (.108, y + .006), (.108, y + .016), (.1, y + .024), (.074, y + .03), (.074, y + .038), (.066, y + .046)] + ([(.036, y + .05), (.036, y + .06), (.052, y + .064), (.052, y + .074), (.034, y + .08), (0, y + .08)] if s > 0 else [(.05, y + .058), (.026, y + .066), (.018, y + .08), (0, y + .08)]))
            K(*G).lathe([(.1085, y + s * .011 - .004), (.1115, y + s * .011), (.1085, y + s * .011 + .004)], n, crease=70, caps=False)
    else:
        K(*C).lathe([(.108, .494), (.108, .516), (.07, .534), (.036, .55), (.052, .566), (.04, .58), (0, .58)] if q == 1 else [(.112, .49), (.108, .516), (.045, .54), (.045, .58), (0, .58)], n, crease=35, caps=False)
        K(*C).lathe([(0, 0), (.026, .012), (.07, .04), (.108, .062), (.108, .086)] if q == 1 else [(0, 0), (.108, .06), (.112, .09)], n, crease=35, caps=False)
        for y in (.505, .074): K(*G).lathe([(.1115, y - .006), (.1115, y + .006)], n, crease=70, caps=False)
    if q == 2:
        for k in range(0, N): a = 2 * pi * k / N + off; K.sheet(G, [[polar(R(y) + .005, a + w, y) for w in (-.035, .035)] for y in ys], (0, .29, 0), 170)
    return fit(K, (1.03, 1.04, 1)[q], (1, 1.01, 1)[q])

# ---------------------------------------------------------------- shop lantern: folded paper, white caps, big white characters
def lantern_shop(q):
    K = Kit(); B, C = ('body', 0), ('caps', 0); n = (16, 10, 8)[q]; Y0, Y1 = .042, .447; m = (.02, .02, .002)[q]; R = egg(.165, Y0 - m, Y1 + m, 3, .45)
    skin = bellows(K, B, R, Y0, Y1, (10, 6, 4)[q], n, (.0055, .007, 0)[q], (24, 30, 60)[q])
    for c, y in (('大', .324), ('吉', .172)):
        for a in (0, pi): write(K, C, c, 0, y, .07, R, (.0035, .006, .012)[q], a, 0, (.045, .07, .2)[q])
    if q < 2:
        for y in (.4205, .0705) if q == 0 else (): K(*C).lathe([(skin(y - .005) - .001, y - .005), (skin(y) + .004, y), (skin(y + .005) - .001, y + .005)], n, crease=70, caps=False)
        K(*C).lathe([(.082, .438), (.09, .442), (.09, .456), (.082, .462), (.05, .463), (.046, .474), (.055, .478), (.055, .488), (.05, .492), (0, .492)] if q == 0 else [(.09, .44), (.09, .458), (.046, .464), (.055, .48), (.05, .492), (0, .492)], n, crease=35, caps=False)
        K(*C).lathe([(0, 0), (.04, 0), (.046, .006), (.05, .018), (.082, .024), (.09, .03), (.09, .044), (.082, .05)] if q == 0 else [(0, 0), (.046, 0), (.05, .018), (.09, .026), (.09, .048)], n, crease=35, caps=False)
    else: K(*C).lathe([(.09, .438), (.09, .458), (.05, .466), (.05, .492), (0, .492)], 6, crease=60, caps=False); K(*C).lathe([(0, 0), (.05, .004), (.09, .026), (.09, .048)], 6, crease=60, caps=False)
    return fit(K, (1, 1.03, 1.01)[q], (.955, .955, .91)[q])

# ---------------------------------------------------------------- old street lantern: strong bamboo hoops, dark wood, gold characters
def lantern_street(q):
    K = Kit(); B, C, G = ('body', 0), ('caps', 0), ('body_2', 'e0b04a'); n = (16, 10, 8)[q]; Y0, Y1 = .042, .447; m = (.012, .012, .002)[q]; R = egg(.166, Y0 - m, Y1 + m, 2.5, .5); H = (8, 5, 4)[q]
    skin = bellows(K, B, R, Y0, Y1, H, n, (.011, .011, 0)[q], (24, 30, 60)[q])
    for c, y in (('平', .316), ('安', .172)):
        for a in (0, pi): write(K, G, c, 0, y, .064, R, (.004, .006, .012)[q], a, 0, (.045, .07, .2)[q])
    if q < 2:
        for y in (.41, .079): K(*C).lathe([(skin(y - .008) - .001, y - .008), (skin(y) + .0055, y), (skin(y + .008) - .001, y + .008)], n, crease=70, caps=False)
        K(*C).lathe([(.08, .438), (.09, .443), (.09, .457), (.076, .464), (.042, .466), (.038, .474), (.054, .479), (.054, .488), (.046, .492), (0, .492)] if q == 0 else [(.09, .44), (.09, .458), (.038, .468), (.054, .482), (.046, .492), (0, .492)], n, crease=35, caps=False)
        K(*C).lathe([(0, 0), (.03, 0), (.046, .008), (.05, .018), (.08, .024), (.09, .031), (.09, .045), (.08, .05)] if q == 0 else [(0, 0), (.046, .004), (.05, .018), (.09, .028), (.09, .048)], n, crease=35, caps=False)
        for y in (.45, .038) if q == 0 else (): K(*G).lathe([(.0905, y - .0032), (.093, y), (.0905, y + .0032)], n, crease=70, caps=False)
    else: K(*C).lathe([(.092, .436), (.09, .458), (.05, .466), (.05, .492), (0, .492)], 6, crease=60, caps=False); K(*C).lathe([(0, 0), (.05, .004), (.09, .026), (.092, .05)], 6, crease=60, caps=False)
    return fit(K, (1, 1.03, 1)[q], (.945, .945, .885)[q])

# ---------------------------------------------------------------- temple lantern: lotus petals, four characters for peace in the land, silk tassel
def lantern_temple(q):
    K = Kit(); B, G, F, T, W = ('body', 0), ('brass', 0), ('finial', 0), ('post', 0), ('body_2', 'f2c14e'); n = (20, 12, 9)[q]; Y0, Y1 = .33, .96; R = egg(.288, Y0 - .045, Y1 + .045, 2.5, .47)
    bellows(K, B, R, Y0, Y1, (9, 5, 4)[q], n, (.0055, .008, 0)[q], (26, 30, 60)[q])
    l = (.004, .008, .013)[q]
    for c, x, y in (('國', 1, 1), ('泰', 1, -1), ('民', -1, 1), ('安', -1, -1)):
        for a in (0, pi): write(K, W, c, x * .104, .645 + y * .102, .092, R, l, a, (0, .4, 1.15)[q], (.1, .2, .4)[q])
    if q < 2:
        for s, y in ((-1, Y1 - .012), (1, Y0 + .012)): leaves(K, G, R, y, .085, (12, 7)[q], l, s, pi / 12 if q == 0 else 0)
    m = (18, 10, 6)[q]; L = lambda k, P, c=45, m=m: K(*k).lathe(P, m, crease=c, caps=False)
    L(G, [(.15, .945), (.196, .948), (.2, .956), (.2, .968), (.186, .976), (.15, .984), (.105, .996), (.07, 1.012), (.02, 1.02)] if q == 0 else [(.16, .945), (.2, .952), (.2, .968), (.11, .994), (.02, 1.02)] if q == 1 else [(.2, .948), (.2, .97), (0, 1.02)])
    L(G, [(.06, .268), (.11, .272), (.15, .284), (.186, .302), (.2, .314), (.2, .328), (.188, .336), (.15, .338)] if q == 0 else [(.06, .268), (.13, .276), (.2, .312), (.2, .33), (.15, .338)] if q == 1 else [(.06, .268), (.2, .31), (.2, .335)])
    # hanger: gourd, rod, ring
    if q == 0: L(F, [(.032, 1.015), (.036, 1.03), (.02, 1.045), (.03, 1.065), (.03, 1.078), (.014, 1.095), (.02, 1.108), (.008, 1.12)], 50, 10)
    elif q == 1: L(F, [(.036, 1.015), (.02, 1.045), (.03, 1.07), (.008, 1.115)], 50, 6)
    hook(K, F, 1.02 if q == 2 else 1.1, 1.344, (.009, .01, .012)[q], .036, q)
    # knot and tassel
    if q == 2: K.tube(T, [(0, .3, 0), (0, .15, 0)], .05, 4, 80, False)
    if q < 2: K.blob(T, (0, .245, 0), (.042, .03, .042), (9, 6)[q], (5, 4)[q], (0, 1, 0)); L(G, [(.05, .208), (.056, .215), (.05, .222)] if q == 0 else [(.05, .205), (.05, .225)], 60, (12, 7)[q])
    tassel(K, T, (0, 0, 0), (.225, .225, .3)[q], 0, .13, (12, 7, 4)[q], q < 2)
    return fit(K, (1, 1.02, 1.04)[q], (.95, .97, .97)[q])

# ---------------------------------------------------------------- large stone lantern: lotus foot, waisted post, windows, swept roof with ridges
def stone_lantern_large(q):
    K = Kit(); N = 'Mesh_0'; D, M, L, S = (N, '7d786e'), (N, '99948a'), (N, 'b5ada1'), (N, '5f5b52'); c6 = [pi / 6 + pi / 3 * k for k in range(7)]                # one flat side faces the front
    six = lambda key, P, cr=25: K.sheet(key, [[polar(r, a, y) for a in c6] for r, y in P], [(0, (p[1] + s[1]) / 2 + (1e-3 if p[1] == s[1] else 0) + (s[0] - p[0]) * 9, 0) for p, s in zip(P, P[1:])] + [(0, P[-1][1], 0)], cr)
    hexa = lambda key, P, cr=25: [K.face(key, [polar(r0, a, y0), polar(r0, b, y0), polar(r1, b, y1), polar(r1, a, y1)][slice(0, 4)] if r1 > 1e-6 else [polar(r0, a, y0), polar(r0, b, y0), V(0, y1, 0)], polar(y1 - y0, (a + b) / 2, r0 - r1), cr) for (r0, y0), (r1, y1) in zip(P, P[1:]) for a, b in zip(c6, c6[1:])]
    n = (16, 16)[q]
    # paved round slab with a raised rim
    K(*D).lathe([(.88, 0), (.88, .018), (.8, .03)], n, crease=30, caps=False); K(*S).lathe([(.8, .03), (.785, .022)], n, crease=30, caps=False) if q == 0 else None
    r = (.785, .8)[q]; y = (.022, .03)[q]; K(*D).lathe([(r, y), (.37 if q == 0 else 0, .034)], n, crease=60, caps=False)
    if q == 0:                                                                                                                 # joints between the paving stones
        for k in range(8): a = 2 * pi * k / 8 + pi / 8; s = V(cos(a), 0, -sin(a)) * .007; K.face(S, [polar(.46, a, .035) - s, polar(.46, a, .035) + s, polar(.785, a, .0245) + s, polar(.785, a, .0245) - s], (0, 1, 0), 20)
    # foot: plinth with a sunk panel, then lotus petals hanging down
    hexa(D, [(.44, .03), (.44, .135), (.37, .15)])
    def panel(key, r, y0, y1, w, z=.004, r1=None):
        for a, b in zip(c6, c6[1:]):
            m = (a + b) / 2; o = polar(1, m, 0); t = V(cos(m), 0, -sin(m)); f = lambda x, y: o * (mix(r, r1 or r, (y - y0) / (y1 - y0)) * cos(pi / 6) + z) + t * x + V(0, y, 0); K.face(key, [f(-w, y0), f(w, y0), f(w, y1), f(-w, y1)], o, 20)
    if q == 0: panel(S, .44, .055, .108, .165)
    def lotus(key, r0, y0, r1, y1, n, bulge, edge=None):
        """ring of rounded petals; tips at (r0, y0), roots at (r1, y1)"""
        u = 1 if y1 > y0 else -1
        for k in range(n):
            a = pi / 6 + 2 * pi * (k + .5) / n; w = pi / n; p = lambda x, t, z=0: polar(mix(r0, r1, t) + z, a + w * x, mix(y0, y1, t) + z * .5); f = [p(0, 0), p(.95, .3), p(.95, 1), p(-.95, 1), p(-.95, .3)] if q == 0 else [p(-.5, 0), p(.5, 0), p(.98, 1), p(-.98, 1)]; m = p(0, .35, bulge)
            for i in range(len(f)):
                if i == (3, 2)[q]: continue                                                                                     # the root is buried
                K.face(key, [f[i], f[(i + 1) % len(f)], m], polar(1, a, .6 * u), 170)
    K(*M).lathe([(.375, .148), (.2, .335)], 12, crease=40, caps=False) if q == 0 else hexa(M, [(.37, .15), (.2, .335)]); q or lotus(M, .366, .16, .205, .333, 12, .03)
    # post: round bands, waist, a carved panel on each side
    hexa(L, [(.2, .33), (.205, .36), (.17, .38)] if q == 0 else [(.2, .335), (.205, .365), (.17, .38)])
    hexa(M, [(.17, .38), (.158, .5), (.172, .7), (.2, .9), (.192, 1.05), (.165, 1.2)] if q == 0 else [(.17, .38), (.16, .52), (.2, .9), (.165, 1.2)], 50)
    hexa(L, [(.158, .585), (.185, .597), (.185, .633), (.165, .645)]) if q == 0 else None
    if q == 0: panel(D, .1765, .72, .9, .055, .004, .2); panel(D, .2, .9, 1.05, .055, .004, .192)
    hexa(L, [(.165, 1.195), (.195, 1.205), (.195, 1.235), (.17, 1.25)] if q == 0 else [(.165, 1.195), (.195, 1.22), (.17, 1.25)])
    # tray: hollow moulding and a rim
    hexa(M, [(.17, 1.25), (.255, 1.285), (.31, 1.33), (.335, 1.385)] if q == 0 else [(.17, 1.25), (.365, 1.39)], 50)
    hexa(L, [(.3, 1.375), (.365, 1.395), (.365, 1.445), (.33, 1.457), (.33, 1.49), (.2, 1.492)] if q == 0 else [(.365, 1.39), (.365, 1.445), (.33, 1.49), (.2, 1.492)])
    if q == 0: panel(M, .365, 1.407, 1.433, .14, .003)
    # light and window frames
    for a, b in zip(c6, c6[1:]): K.face(('Mesh_1', 0), [polar(.23, a, 1.51), polar(.23, b, 1.51), polar(.23, b, 1.91), polar(.23, a, 1.91)], polar(1, (a + b) / 2, 0), 20)
    for k in range(6):
        a, b = c6[k], c6[k + 1]; m = (a + b) / 2; o = polar(1, m, 0); t = V(cos(m), 0, -sin(m)); R0 = .29; h = R0 * cos(pi / 6); half = R0 / 2; P = lambda x, y, z=0: o * (h + z) + t * x + V(0, y, 0)
        y0, y1 = 1.488, 1.925; w = half - .04; B, U = 1.55, 1.865
        if q == 0:                                                                                                             # opening with cut corners, real depth
            I = [(-w, B), (w, B), (w, U - .05), (w - .04, U), (-w + .04, U), (-w, U - .05)]; O = [(-half, y0), (half, y0), (half, U - .05), (half, y1), (-half, y1), (-half, U - .05)]
        else: I = [(-w, B), (w, B), (w, U), (-w, U)]; O = [(-half, y0), (half, y0), (half, y1), (-half, y1)]
        for i in range(len(I)):
            j = (i + 1) % len(I); K.face(M, [P(*O[i]), P(*O[j]), P(*I[j]), P(*I[i])], o, 20); c = V((I[i][0] + I[j][0]) / 2, (I[i][1] + I[j][1]) / 2 - 1.7); K.face(D, [P(*I[i]), P(*I[j]), P(*I[j], -.05), P(*I[i], -.05)], -(t * c[0] + V(0, c[1], 0)), 20)
        z = -.022                                                                                                              # stone lattice in the window
        for x0, y, x1, yy in (((0, B, 0, U), (-w, 1.77, w, 1.77), (-w, 1.645, w, 1.645)) if q == 0 else ((0, B, 0, U), (-w, 1.71, w, 1.71))):
            e = V(.008, 0) if x0 == x1 else V(0, .008); f = [P(x0 - e[0], y - e[1], z), P(x1 - e[0] if x0 != x1 else x0 + e[0], yy - e[1], z), P(x1 + e[0], yy + e[1], z), P(x0 + e[0] if x0 != x1 else x0 - e[0], y + e[1], z)]; K.face(D, f, o, 20)
    hexa(L, [(.29, 1.918), (.38, 1.925), (.38, 1.955), (.34, 1.965)] if q == 0 else [(.29, 1.918), (.38, 1.93), (.38, 1.965)])
    # roof: hollow slope, corners swept up, round tiles and ridges
    nu, nv = ((4, 3), (2, 2))[q]; lift = lambda x, v: .085 * abs(x) ** 2.6 * (1 - v) ** 2; rr = lambda v: mix(.655, .1, v); yy = lambda v: 1.985 + .245 * v ** 1.5
    for a, b in zip(c6, c6[1:]):
        A, Bb = polar(1, a, 0), polar(1, b, 0); o = unit(A + Bb); t = unit(Bb - A)
        roof = lambda x, v, up=0: (lambda dip: (A + Bb) / 2 * rr(v) * dip + (Bb - A) / 2 * rr(v) * x * dip + V(0, yy(v) + lift(x, v) + up, 0))(1 - .05 * (1 - x * x) * (1 - v))
        G = [[roof(-1 + 2 * i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]; K.sheet(D, G, (0, 1.2, 0), 35); e = [p - V(0, .035, 0) for p in G[0]]; c = [V(0, 1.96, 0) + polar(.37, x, 0) for x in (a, b)]
        for i in range(nu):
            K.face(M, [G[0][i], G[0][i + 1], e[i + 1], e[i]], o, 35); s = [mix(c[0], c[1], i / nu), mix(c[0], c[1], (i + 1) / nu)]; K.face(S, [e[i], e[i + 1], s[1], s[0]], (0, -1, 0), 40)
        if q == 0:
            for x in (-.56, 0, .56):                                                                                            # tile rolls, shorter towards the corners
                top = .82 - abs(x) * .7; p = [roof(min(1, x * .655 / rr(v)), v, .004) if x > 0 else roof(max(-1, x * .655 / rr(v)), v, .004) for v in (0, .55 * top)]
                K.tube(M, [p[0] + o * .012, p[1]], [.024, .014], 3, 130, False); K.face(L, [p[0] + o * .016 + t * .032 * cos(g) + V(0, .032 * sin(g) - .004, 0) for g in [pi / 2 + 2 * pi * i / 5 for i in range(5)]], o, 20)
        ridge = [A * rr(v) + V(0, yy(v) + lift(1, v) + .008, 0) for v in ((0, .2, .5, 1) if q == 0 else (0, .4, 1))]
        K.tube(L, [A * .65 + V(0, 2.16, 0), *ridge] if q == 0 else [A * .655 + V(0, 2.15, 0), *ridge], [.006, .03, .028, .025, .02] if q == 0 else [.006, .028, .025, .022], (4, 3)[q], 80, False)
    # jewel on a small lotus
    n = (7, 5)[q]
    K(*L).lathe([(.13, 2.215), (.135, 2.235), (.07, 2.265), (.15, 2.31), (.155, 2.325), (.09, 2.335)] if q == 0 else [(.12, 2.215), (.07, 2.265), (.155, 2.32)], n, crease=40, caps=False)
    K(*L).lathe([(.08, 2.33), (.112, 2.365), (.075, 2.425), (.028, 2.46), (0, 2.49)] if q == 0 else [(.155, 2.32), (.1, 2.38), (0, 2.49)], n, crease=60, caps=False)
    return K

if __name__ == '__main__':
    for n in sys.argv[1:] or ['lantern_round', 'lantern_shop', 'lantern_street', 'lantern_temple', 'stone_lantern_large']:
        for q, s in enumerate(('', '_mid') if n[0] == 's' else ('', '_mid', '_far')): save(globals()[n](q), n + s)
