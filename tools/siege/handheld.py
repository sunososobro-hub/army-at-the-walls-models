"""Things people hold: bowl, box, broom, brush, camera (#127), low-poly, at most 400 triangles each. python3 tools/siege/handheld.py [name ...]
Node and material names come from the glb already on the shelf; a colour that was not there gets a new node (body_4) and a new material (c_<hex>).
The camera is one mesh with vertex colours, as before. Faces are single-sided, so every shape is closed or its back is buried."""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from festival import Kit, V, cos, mix, pi, read, sin

DIR = os.path.join(os.path.dirname(__file__), '../../styles/taiwan/lowpoly/handheld')
lin = lambda h: [((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(h[x:x + 2], 16) / 255 for x in (0, 2, 4))]

def save(K, name):
    """keys of K are ('body', '<hex>'); all colours in one mesh when the old file has vertex colours"""
    path = f'{DIR}/{name}.glb'; old = read(path); mats = old['materials']; blob, views, acc, meshes, nodes, tris = b'', [], [], [], [], 0; box = []
    painted = 'COLOR_0' in old['meshes'][0]['primitives'][0]['attributes']
    def put(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    def add(v, i, mat, col=None):
        nonlocal tris; p = v[:, :3]; box.extend([p.min(0), p.max(0)]); tris += len(i) // 3; at = {'POSITION': put(p, 'VEC3', 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962)}
        if col is not None: at['COLOR_0'] = put(col, 'VEC4', 34962, normalized=True)
        meshes.append({'primitives': [{'attributes': at, 'indices': put(i, 'SCALAR', 34963), 'material': mat}]}); nodes.append({'name': f'body_{len(nodes) + 1}', 'mesh': len(nodes)})
    got = {c: m.build() for (_, c), m in K.m.items()}
    if painted:
        n = 0; vs, ix, cs = [], [], []
        for c, (v, i) in got.items(): vs.append(v); ix.append(i.astype(np.uint16) + np.uint16(n)); cs.append(np.tile(np.array([*(round(x * 65535) for x in lin(c)), 65535], np.uint16), (len(v), 1))); n += len(v)
        add(np.concatenate(vs), np.concatenate(ix), 0, np.concatenate(cs))
    else:
        was = [mats[m['primitives'][0]['material']]['name'][2:] for m in old['meshes']]; first = [c for c in was if c in got]; assert len(first) == len(was) or len(was) > len(got), was
        for c in first + [c for c in got if c not in first]:
            k = next((i for i, m in enumerate(mats) if m['name'] == 'c_' + c), None)
            if k is None: mats.append({'name': 'c_' + c, 'pbrMetallicRoughness': {'baseColorFactor': [*lin(c), 1], 'roughnessFactor': .85, 'metallicFactor': 0}}); k = len(mats) - 1
            add(*got[c], k)
    j = {'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/handheld.py'}, 'scene': 0, 'scenes': [{'name': name, 'nodes': [len(nodes)]}], 'nodes': nodes + [{'name': name, 'children': list(range(len(nodes)))}], 'materials': mats, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {tris} tris, {os.path.getsize(path) / 1024:.1f} KB, from {np.min(box, 0).round(3)} to {np.max(box, 0).round(3)}')

def turn(K, col, prof, c, n, axis='y', crease=50, sx=1, sz=1, wob=None):
    """profile [(radius, height)] around a vertical (or z) axis through c, open ends; the outside is on the right hand going up, so a profile may fold over a rim and come down inside"""
    def at(r, h, k):
        a = 2 * pi * (k % n) / n; w = wob(k % n, h) if wob else 1; x, z = r * w * sin(a) * sx, r * w * cos(a) * sz
        return tuple(V(*c) + ((x, h, z) if axis == 'y' else (z, x, h)))
    K('body', col).grid([[at(r, h, k) for k in range(n + 1)] for r, h in prof], None, crease, True)
def disc(K, col, c, r, n, out=(0, 1, 0), sx=1, sz=1, a0=0):
    P = [V(*c) + ((r * sin(a) * sx, 0, r * cos(a) * sz) if out[1] else (r * cos(a), r * sin(a), 0)) for a in [a0 + 2 * pi * k / n for k in range(n)]]; K.face(('body', col), P, out, 20)

# ---------------------------------------------------------------- beef noodles
def bowl():
    K = Kit(); W, SOUP, STICK, RED, NOODLE, MEAT, LEAF, EDGE = 'f2efe8', 'b8784a', '8a5a3a', 'b8322a', 'f0d890', '6e3420', '4c9a3c', 'd8895c'; c = (0, 0, .13); n = 12
    turn(K, W, [(.036, -.35), (.034, -.341), (.054, -.332), (.067, -.316), (.0725, -.303)], c, n, crease=38); disc(K, W, (0, -.35, .13), .036, n, (0, -1, 0))
    turn(K, RED, [(.0725, -.303), (.0757, -.2955)], c, n, crease=60); turn(K, W, [(.0757, -.2955), (.0795, -.29), (.0745, -.2905), (.0685, -.304)], c, n, crease=60)
    disc(K, SOUP, (0, -.3015, .13), .071, n)
    for x, z, a, R, w in ((-.018, .012, .3, .034, 3.6), (-.014, .004, 1.2, .022, 4.2), (.012, .022, 3.4, .03, 3.2)):      # noodles: half-sunk loops
        P = [(x + R * cos(a + w * t), -.3015 + .0075 * sin(pi * t) ** .6 - .003, .13 + z + R * .8 * sin(a + w * t)) for t in [i / 6 for i in range(7)]]; K.tube(('body', NOODLE), P, .0046, 3, 120, False)
    for x, z, a in ((.03, -.03, .5), (-.006, -.044, -.25)):                                                                # beef: thick slices leaning on each other
        u, v, w = V(cos(a), .12, sin(a)), V(-sin(a), .3, cos(a)), V(0, 1, 0); o = V(x, -.2985, .13 + z); q = [o + u * i * .019 + v * j * .0125 for i, j in ((-1, -.7), (-.5, -1), (.8, -.9), (1, .3), (.4, 1), (-.8, .8))]
        K.face(('body', EDGE), [p + w * .008 for p in q], w); [K.face(('body', MEAT), [q[i], q[(i + 1) % 6], q[(i + 1) % 6] + w * .008, q[i] + w * .008], q[i] + q[(i + 1) % 6] - 2 * o) for i in range(6)]
    for x, z, a in ((.056, .022, 0), (-.05, -.018, 1), (.03, .05, 2), (-.036, .046, .6), (-.004, .06, 1.6)): disc(K, LEAF, (x, -.2985, .13 + z), .0062, 5, a0=a)
    for a, b in (((.004, -.306, .118), (.0745, -.181, .083)), ((.012, -.306, .128), (.0745, -.1815, .1))): K.tube(('body', STICK), [a, b], [.0022, .0036], 4, 30)
    return K

# ---------------------------------------------------------------- cardboard box
def box():
    K = Kit(); CARD, TAPE, DARK, PAPER, FLAP = 'b08850', '8a6a3a', '5a3e22', 'f2efe8', 'bc9560'; X, Y0, Y1, Z0, Z1, C, b = .13, -.47, -.293, .09, .29, .19, .004
    ring = [(X, Z0 + b), (X, Z1 - b), (X - b, Z1), (b - X, Z1), (-X, Z1 - b), (-X, Z0 + b), (b - X, Z0), (X - b, Z0)]
    for (x, z), (p, q) in zip(ring, ring[1:] + ring[:1]): K.face(('body', CARD), [V(x, Y0, z), V(p, Y0, q), V(p, Y1, q), V(x, Y1, z)], (x + p, 0, z + q - 2 * C), 50)
    K.face(('body', CARD), [V(x, Y0, z) for x, z in ring], (0, -1, 0))
    top = -.2845                                                                                                           # two flaps, bowed up a little, a dark gap between them
    for s in (-1, 1):
        e = lambda t: (C + s * mix(.1, .0022, t), Y1 + (top - Y1) * sin(t * pi / 2)); T = [e(t) for t in (0, .45, 1)]
        for (z, y), (w, h) in zip(T, T[1:]): K.face(('body', FLAP), [V(-X, y, z), V(X, y, z), V(X, h, w), V(-X, h, w)], (0, 1, 0), 40)
        z, y = T[2]; K.face(('body', DARK), [V(-X, y, z), V(X, y, z), V(X, y - .006, z), V(-X, y - .006, z)], (0, 0, -s))
        for x in (-X, X): K.face(('body', CARD), [V(x, y, z) for z, y in T] + [V(x, Y1, C + s * .0022)], (x, 0, 0))
    K.face(('body', DARK), [V(-X, top - .006, C - .003), V(X, top - .006, C - .003), V(X, top - .006, C + .003), V(-X, top - .006, C + .003)], (0, 1, 0))
    t = .0018; w = .021; P = [(-X - t, -.335), (-X - t, top + .001), (-X + .004, top + t), (X - .004, top + t), (X + t, top + .001), (X + t, -.335)]    # tape: folded over both ends, corners cut in a zigzag
    for i, ((x, y), (p, q)) in enumerate(zip(P, P[1:])):
        o = ((x + p), (1 if i in (1, 2, 3) else 0), 0); K.face(('body', TAPE), [V(x, y, C - w), V(x, y, C + w), V(p, q, C + w), V(p, q, C - w)], o, 20)
        for s in (-1, 1): d = V(0, -.003, 0) if i in (1, 2, 3) else V(-.003 * np.sign(x), 0, 0); K.face(('body', TAPE), [V(x, y, C + s * w), V(p, q, C + s * w), V(p, q, C + s * w) + d, V(x, y, C + s * w) + d], (0, 0, s))
    for s in (-1, 1):
        x = s * (X + .0016)
        for i in range(3): K.face(('body', TAPE), [V(x, -.335, C - w + i * .014), V(x, -.335, C - w + (i + 1) * .014), V(x, -.342, C - w + (i + .5) * .014)], (s, 0, 0))
        x = s * (X + .0006); K.face(('body', DARK), [V(x, -.372 + .0115 * sin(a), C + (.021 if cos(a) > 0 else -.021) + .0115 * cos(a)) for a in [pi / 8 + k * pi / 4 for k in range(8)]], (s, 0, 0))                # hand hole
    z = Z1 + .0007                                                                                                         # front: address label, two "this way up" arrows; back: arrows
    K.face(('body', PAPER), [V(-.105, -.335, z), V(-.02, -.335, z), V(-.02, -.395, z), V(-.105, -.395, z)], (0, 0, 1))
    for y, x in ((-.347, -.035), (-.36, -.045), (-.373, -.06)): K.face(('body', DARK), [V(-.097, y, z + .0006), V(x, y, z + .0006), V(x, y - .005, z + .0006), V(-.097, y - .005, z + .0006)], (0, 0, 1))
    for s, z in ((1, Z1 + .0007), (-1, Z0 - .0007)):
        for x in (.045, .085):
            x *= s; K.face(('body', DARK), [V(x - .015, -.42, z), V(x + .015, -.42, z), V(x, -.396, z)], (0, 0, s)); K.face(('body', DARK), [V(x - .0055, -.42, z), V(x + .0055, -.42, z), V(x + .0055, -.445, z), V(x - .0055, -.445, z)], (0, 0, s))
        K.face(('body', DARK), [V(s * .025, -.451, z), V(s * .105, -.451, z), V(s * .105, -.4545, z), V(s * .025, -.4545, z)], (0, 0, s))
    return K

# ---------------------------------------------------------------- bamboo broom
def broom():
    K = Kit(); POLE, TWIG, DARK, CORD, NODE = 'b08a52', 'c8a858', '9c7a34', 'a03a2a', '8c6a38'; c = (0, 0, .051)
    for i, (a, b) in enumerate(((-.82, -.60), (-.60, -.33), (-.33, -.05), (-.05, .15))):                                   # bamboo: each joint is a dark lip
        turn(K, POLE, [(.0098, a), (.0088, (a + b) / 2), (.0098, b - .008)] if i in (1, 2) else [(.0098, a), (.0098, b - .008)] if i < 3 else [(.0098, a), (.0098, b - .004), (.0075, b)], c, 6, crease=70)
        if i < 3: turn(K, NODE, [(.0098, b - .008), (.0122, b - .004), (.0098, b)], c, 6, crease=70)
    disc(K, NODE, (0, .15, .051), .0075, 6)
    n = 16; wob = lambda k, h: 1 if k % 2 else mix(.96, .74, min(1, (-.80 - h) / .16))                                      # the bundle: a ridged fan, flat front to back
    rows = [(.0135, .0135, -.79), (.0205, .017, -.835), (.05, .026, -.925), (.09, .036, -1.03)]; G = []
    for x, z, y in rows: G.append([(x * wob(k % n, y) * sin(2 * pi * k / n), y - (.02 * ((k * 7) % 5) / 4 if y < -1 else 0), .051 + z * wob(k % n, y) * cos(2 * pi * k / n)) for k in range(n + 1)])
    for k in range(n): K('body', DARK if k % 5 in (1, 3) else TWIG).grid([g[k:k + 2] for g in G], None, 25)                  # some strips darker, so it reads as straw
    K('body', TWIG).poly(G[0][:n], None, 20); m = (0, -.985, .051)
    for k in range(n): K('body', DARK).poly([G[-1][k + 1], G[-1][k], m], None, 20)
    for s in (-1, 1):                                                                                                      # loose twigs in front and behind, darker, some longer than the bundle
        for i, x in enumerate((-.088, -.052, -.018, .02, .055, .09)):
            y = -1.05 + .012 * ((i * 3 + (s > 0)) % 4) / 3; f = abs(x) / .09; a, b = V(x * .4, -.875, .051 + s * .017), V(x * 1.13, y, .051 + s * mix(.041, .012, f * f)); w = V(.0055, 0, 0); m = mix(a, b, .6) + V(0, 0, s * .006 * (1 - f)); w2 = V(.006, 0, 0)
            K.face(('body', DARK if i % 2 else TWIG), [a, m - w, m + w], (0, 0, s), 20); K.face(('body', DARK if i % 2 else TWIG), [m - w, b, m + w], (0, 0, s), 20); K.face(('body', DARK), [m + w, b, m - w], (0, 0, -s), 20)
    for y, x, z in ((-.812, .0185, .0175), (-.862, .0305, .0215)): turn(K, CORD, [(.93, y - .007), (1.06, y), (.93, y + .007)], c, 9, crease=70, sx=x, sz=z)
    return K

# ---------------------------------------------------------------- writing brush
def brush():
    K = Kit(); WOOD, INK, HORN, HAIR, CORD = '6a3a22', '1d1d22', 'e0cfa0', 'd8c8a8', 'b8322a'; c = (0, 0, .081); n = 10
    turn(K, WOOD, [(.0068, -.3585), (.0052, -.345), (.0049, -.28), (.0052, -.214)], c, n, crease=70)
    turn(K, HORN, [(.0074, -.373), (.0084, -.3675), (.0078, -.3595), (.0066, -.3575)], c, n, crease=50)
    turn(K, HORN, [(.0056, -.214), (.0062, -.2105), (.0045, -.206), (.0018, -.2045)], c, n, crease=50); disc(K, HORN, (0, -.214, .081), .0056, n, (0, -1, 0)); disc(K, HORN, (0, -.2045, .081), .0018, n)
    turn(K, HAIR, [(.0094, -.3835), (.0086, -.3775), (.007, -.3725)], c, n, crease=80)
    turn(K, INK, [(.0002, -.41), (.0019, -.4055), (.0062, -.396), (.0091, -.3875), (.0094, -.3835)], c, n, crease=80)
    P = [(.0052 * sin(a), -.1975 - .0068 * cos(a), .081) for a in [2 * pi * k / 8 for k in range(9)]]; K.tube(('body', CORD), P, .0009, 3, 90, False)
    return K

# ---------------------------------------------------------------- camera on a neck strap
def camera():
    K = Kit(); BLACK, GREY, SILVER, GLASS, SHINE, STRAP = '2b2b2d', '6a6a6c', 'cfcfcf', '1c3350', '9cc4e0', '3a3230'
    def slab(col, x0, x1, y0, y1, z0, z1, b, top=0, close=(1, 1)):
        R = lambda y, k: [V(x, y, z) for x, z in ((x1 - k, z0 + b), (x1 - k, z1 - b), (x1 - b, z1 - k), (x0 + b, z1 - k), (x0 + k, z1 - b), (x0 + k, z0 + b), (x0 + b, z0 + k), (x1 - b, z0 + k))]
        rows = [R(y0, 0), R(y1 - top, 0)] + ([R(y1, top)] if top else []); m = V((x0 + x1) / 2, 0, (z0 + z1) / 2)
        for A, B in zip(rows, rows[1:]):
            for i in range(8): q = (i + 1) % 8; K.face(('body', col), [A[i], A[q], B[q], B[i]], (A[i] + A[q]) / 2 - m - V(0, (A[i] + A[q])[1] / 2, 0), 35)
        if close[0]: K.face(('body', col), rows[0], (0, -1, 0))
        if close[1]: K.face(('body', col), rows[-1], (0, 1, 0))
    slab(BLACK, -.075, .075, 0, .073, -.009, .052, .012, 0, (1, 0)); slab(SILVER, -.075, .075, .073, .1, -.009, .052, .012, .004, (0, 1))
    P = [V(x, 0, z) for x, z in ((-.072, .045), (-.066, .061), (-.052, .061), (-.044, .05))]                                 # grip under the right hand
    for a, b in zip(P, P[1:]): K.face(('body', BLACK), [a + V(0, .006, 0), b + V(0, .006, 0), b + V(0, .07, 0), a + V(0, .07, 0)], (a + b) / 2 - V(-.058, 0, .03), 60)
    for y, o in ((.07, 1), (.006, -1)): K.face(('body', BLACK), [p + V(0, y, 0) for p in P], (0, o, 0))
    A = [V(x, .096, z) for x, z in ((-.03, -.012), (.03, -.012), (.03, .05), (-.03, .05))]; B = [V(x, .125, z) for x, z in ((-.018, -.008), (.018, -.008), (.018, .04), (-.018, .04))]      # viewfinder housing
    for i in range(4): q = (i + 1) % 4; K.face(('body', SILVER), [A[i], A[q], B[q], B[i]], (A[i] + A[q]) / 2 - V(0, .096, .02), 20)
    K.face(('body', GREY), B, (0, 1, 0)); K.face(('body', BLACK), [V(-.012, .104, -.0118), V(.012, .104, -.0118), V(.0105, .119, -.0098), V(-.0105, .119, -.0098)], (0, 0, -1))
    K.face(('body', GLASS), [V(-.05, .014, -.0096), V(.032, .014, -.0096), V(.032, .066, -.0096), V(-.05, .066, -.0096)], (0, 0, -1))
    turn(K, GREY, [(.0085, .1), (.0085, .108)], (-.054, 0, .026), 6); disc(K, GREY, (-.054, .108, .026), .0085, 6); turn(K, BLACK, [(.0125, .1), (.0125, .111)], (.053, 0, .022), 6); disc(K, GREY, (.053, .111, .022), .0125, 6)
    c = (0, .05, 0); n = 11
    turn(K, SILVER, [(.04, .05), (.04, .06)], c, n, 'z'); turn(K, BLACK, [(.04, .06), (.0345, .062), (.0345, .08)], c, n, 'z', 35); turn(K, GREY, [(.0345, .08), (.0385, .082), (.0385, .096), (.032, .096)], c, n, 'z', 35)
    turn(K, BLACK, [(.032, .096), (.024, .082)], c, n, 'z', 35)
    K.blob(('body', GLASS), (0, .05, .072), (.027, .027, .018), 8, 2, a1=75); K.face(('body', SHINE), [V(-.012, .059, .0895), V(-.004, .064, .0885), V(-.005, .058, .0905)], (0, 0, 1))
    for s in (-1, 1):
        Q = [(.0785, .082, .02), (.092, .16, .016), (.122, .29, .006), (.1435, .395, -.012), (.147, .4345, -.048), (.143, .408, -.0925)]; rows = []        # flat webbing: up from the lug, over the shoulder
        Q = [V(s * x, y, z) for x, y, z in Q]
        for i, p in enumerate(Q):
            d = Q[min(i + 1, 5)] - Q[max(i - 1, 0)]; d /= np.linalg.norm(d); f = min(1, i / 2.5); w = V(-s * f, 0, 1.02 - f); w = w - d * (w @ d); w = w / np.linalg.norm(w) * (.006 if i == 0 else .0115); t = np.cross(d, w); t = t / np.linalg.norm(t) * .0018; rows.append([p + w + t, p - w + t, p - w - t, p + w - t, p + w + t])
        K.sheet(('body', STRAP), rows, [(Q[i] + Q[min(i + 1, 5)]) / 2 for i in range(6)], 30); K.face(('body', STRAP), rows[-1][:4], Q[5] - Q[4])
        K.tube(('body', GREY), [(s * .072, .08, .02), (s * .083, .084, .02)], .0055, 3, 30)
    return K

if __name__ == '__main__':
    A = dict(bowl=bowl, box=box, broom=broom, brush=brush, camera=camera)
    for n in sys.argv[1:] or A: save(A[n](), n)
