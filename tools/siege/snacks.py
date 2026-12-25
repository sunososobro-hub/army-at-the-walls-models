"""Things people hold, second half (#132): helmet, wine jar, cup of snacks, candied haws, ice lolly; low-poly, at most 400 triangles each. python3 tools/siege/snacks.py [name ...]
Node and material names come from the glb already on the shelf. The game paints every `tint` node (balls, fruit, ice) itself, so nothing here may depend on that colour.
A colour that was not there gets a new node (body_3) and a new material (c_<hex>). Faces are single-sided, so every shape is closed or its back is buried."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from festival import Kit, V, cos, mix, pi, read, sin, unit
from handheld import DIR, disc, lin, save as save_painted, turn

def save(K, name):
    """keys of K are (part, '<hex>'). The old nodes keep their name, order and material; new colours follow as body_N"""
    path = f'{DIR}/{name}.glb'; old = read(path); mats = old['materials']; got = {k: m.build() for k, m in K.m.items()}; todo = []; blob, views, acc, meshes, nodes = b'', [], [], [], []
    for n in old['nodes']:
        if 'mesh' not in n: continue
        m = old['meshes'][n['mesh']]['primitives'][0]['material']; k = (n['name'].split('_')[0], mats[m]['name'][2:])
        if k in got: todo.append((n['name'], m, got.pop(k)))
        else: assert n['name'].split('_')[1] != '1', (name, n['name'])          # an added colour of an earlier run may go, an original may not
    for (part, c), g in got.items():
        i = next((i for i, m in enumerate(mats) if m['name'] == 'c_' + c), None)
        if i is None: mats.append({'name': 'c_' + c, 'pbrMetallicRoughness': {'baseColorFactor': [*lin(c), 1], 'roughnessFactor': .85, 'metallicFactor': 0}}); i = len(mats) - 1
        used = {t[0] for t in todo}; todo.append((next(f'{part}_{q}' for q in range(1, 99) if f'{part}_{q}' not in used), i, g))
    def put(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    for n, m, (v, i) in todo:
        p = v[:, :3]; at = {'POSITION': put(p, 'VEC3', 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962)}
        meshes.append({'primitives': [{'attributes': at, 'indices': put(i, 'SCALAR', 34963), 'material': m}]}); nodes.append({'name': n, 'mesh': len(nodes)})
    keep = sorted({t[1] for t in todo}); [q['primitives'][0].update(material=keep.index(q['primitives'][0]['material'])) for q in meshes]
    j = {'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/snacks.py'}, 'scene': 0, 'scenes': [{'name': name, 'nodes': [len(nodes)]}], 'nodes': nodes + [{'name': name, 'children': list(range(len(nodes)))}], 'materials': [mats[i] for i in keep], 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    P = np.concatenate([t[2][0][:, :3] for t in todo]); print(f'{name}: {sum(len(t[2][1]) for t in todo) // 3} tris, {os.path.getsize(path) / 1024:.1f} KB, from {P.min(0).round(3)} to {P.max(0).round(3)}, {[(t[0], mats[t[1]]["name"]) for t in todo]}')

# ---------------------------------------------------------------- scooter helmet, the half-shell kind
def helmet():
    K = Kit(); BLUE, DEEP, BLACK, WHITE, METAL = '2a5fa0', '1d4478', '2a2a2a', 'f2efe8', 'c2c6ca'; n = 16
    ring = lambda r, y, a: V(r * sin(a), y, r * cos(a) * (.9 if cos(a) > 0 else .955)); an = [2 * pi * k / n for k in range(n + 1)]     # shorter in front, so the peak fits in the old box
    turned = lambda col, prof, A=an, cr=60: K('body', col).grid([[tuple(ring(r, y, a)) for a in A] for r, y in prof], None, cr, True)
    prof = [(.1265, .012), (.129, .04), (.121, .08), (.096, .1165), (.054, .1415), (0, .1495)]
    turned(BLUE, prof); turned(BLACK, [(.1235, .009), (.1275, 0), (.132, .0085), (.1275, .0165)])               # shell, rubber edge
    turned(BLACK, [(.1235, .009), (.104, .095), (0, .137)], an[::-1])                                          # lining
    w = .0135; rows = []                                                                                                   # white band over the crown, laid on the facets of the shell
    for back in (0, 1):
        q = []
        for r, y in prof[1 if back else 2:5]:
            o = ring(r, y, pi * back); e = ring(r, y, pi * back + 2 * pi / n) - o; e = e / abs(e[0]) * w; m = e * V(-1, 1, 1); up = unit((0, y - .02, o[2])) * .0013; q.append([o + (e if e[0] < 0 else m) + up, o + up, o + (m if e[0] < 0 else e) + up])
        rows += q + [[V(x, .1505 - abs(x) * .06, 0) for x in (-w, 0, w)]] if not back else q[::-1]
    K.sheet(('body', WHITE), rows, (0, 0, 0), 60)
    A = [mix(-.86, .86, i / 8) for i in range(9)]; E = [max(0, cos(a / .86 * pi / 2)) ** .55 for a in A]                       # peak: springs from the shell, dips forward
    up = [[ring(.1265, .053, a) for a in A], [ring(.1295, .046, a) + unit((sin(a) * .5, 0, 1)) * .0165 * e - V(0, .011 * e, 0) for a, e in zip(A, E)]]
    lo = [[ring(.1265, .044, a) for a in A], [p - V(0, .0045, 0) for p in up[1]]]
    K.sheet(('body', DEEP), up, (0, -.4, .1), 50); K.sheet(('body', DEEP), lo, (0, .5, .12), 50); K.sheet(('body', DEEP), [up[1], lo[1]], (0, .035, 0), 50)
    for a, y, r in ((-.5, .064, .0052), (0, .064, .0052), (.5, .064, .0052), (pi / 2, .05, .0075), (-pi / 2, .05, .0075)):      # snaps above the peak, a rivet on each side
        f = ring(np.interp(y, [.04, .08], [.129, .121]), y, a); o = unit((sin(a), .2, cos(a))); u = unit(np.cross((0, 1, 0), o)); v = np.cross(o, u); K.face(('body', METAL), [f + o * .0024 + (u * cos(b) + v * sin(b)) * r for b in [2 * pi * i / 6 for i in range(6)]], o, 20)
    return K

# ---------------------------------------------------------------- wine jar
def jar():
    K = Kit(); CLAY, RED, GLAZE, ROPE, PAPER, INK = 'b87a3a', 'c4302a', '6e3a1c', 'd8b878', 'd8402e', '241814'; c = (0, 0, .09); n = 12
    drip = (.012, .003, .021, .008, 0, .023, .014, .004, .019, .022, .002, .017); clay = lambda y: np.interp(y, [-.378, -.35], [.0862, .082]) + .0012
    turn(K, CLAY, [(.055, -.48), (.073, -.435), (.0862, -.378), (.082, -.35)], c, n, crease=50); disc(K, CLAY, (0, -.48, .09), .056, n, (0, -1, 0))
    A = [[(R * sin(2 * pi * k / n), y, .09 + R * cos(2 * pi * k / n)) for k in range(n + 1) for R, y in [(clay(-.354 - drip[k % n]), -.354 - drip[k % n]) if i == 0 else q]] for i, q in enumerate((0, (.0833, -.35), (.0755, -.33), (.05, -.311), (.041, -.302), (.0405, -.29)))]
    K('body', GLAZE).grid(A, None, 60, True)                                                                               # dark glaze run down from the neck
    f = lambda k, h: 1 + (.07 if k % 2 else -.05) * (h < -.3)
    turn(K, RED, [(.054, -.3085), (.0425, -.29), (.049, -.274), (.04, -.265), (.018, -.2615)], c, n, crease=60, wob=f); disc(K, RED, (0, -.2615, .09), .018, n)
    turn(K, ROPE, [(.043, -.2935), (.0468, -.289), (.043, -.2845)], c, 10, crease=80)
    # red paper on the belly with the character for wine; it follows the curve of the jar
    def at(x, y, off): h = -.402 + y; R = np.interp(h, [-.48, -.435, -.378, -.35], [.055, .073, .0862, .082]) + off; a = x / .085; return V(R * sin(a), h, .09 + R * cos(a))
    s = .043; G = [[(0, s)], [(-s / 2, s / 2), (0, s / 2), (s / 2, s / 2)], [(-s, 0), (-s / 2, 0), (0, 0), (s / 2, 0), (s, 0)], [(-s / 2, -s / 2), (0, -s / 2), (s / 2, -s / 2)], [(0, -s)]]
    out = (0, 0, 1); face = lambda col, q, o=.0022: K.face(('body', col), [at(x, y, o) for x, y in q], out, 60)
    for sx in (-1, 1):
        for sy in (-1, 1): h = s / 2; face(PAPER, [(0, 0), (sx * h, 0), (sx * h, sy * h), (0, sy * h)]); face(PAPER, [(sx * h, 0), (sx * s, 0), (sx * h, sy * h)]); face(PAPER, [(0, sy * h), (sx * h, sy * h), (0, sy * s)])
    w = .0016
    def ink(a, b, w=w): a, b = np.array(a), np.array(b); d = (b - a) / np.linalg.norm(b - a); q = np.array([-d[1], d[0]]) * w; face(INK, [a - q, b - q, b + q, a + q], .0036)
    for a, b in (((-.0185, .0135), (-.0145, .0095)), ((-.0205, .004), (-.0165, .0005)), ((-.0195, -.0145), (-.0145, -.0045)), ((-.0085, .0135), (.0185, .0135)), ((-.0065, .006), (-.0065, -.0155)), ((.0165, .006), (.0165, -.0155)), ((-.0065, .0055), (.0165, .0055)), ((-.0065, -.0145), (.0165, -.0145)), ((-.0065, -.0075), (.0165, -.0075)), ((.0022, .0135), (.0004, -.002)), ((.0078, .0135), (.0082, -.002))): ink(a, b)
    return K

# ---------------------------------------------------------------- paper cup of fried balls
def snack_cup():
    K = Kit(); WHITE, FOOD, STICK, RED, SHADE = 'f2efe8', 'c88a4a', 'b89a5a', 'c4382e', 'c9c2b4'; m = 8; c = V(0, 0, .05); A = []
    for k in range(m): a = 2 * pi * k / m; A += [(a - .27, WHITE), (a + .27, RED)]                                       # wide white, narrow red
    at = lambda a, r, y: c + V(r * sin(a), y, r * cos(a)); N = len(A)
    for i, (a, col) in enumerate(A):
        b = A[(i + 1) % N][0] + (2 * pi if i == N - 1 else 0); K('body', col).poly([tuple(at(a, .0315, -.31)), tuple(at(b, .0315, -.31)), tuple(at(b, .0432, -.253)), tuple(at(a, .0432, -.253))], None, 50)
    turn(K, WHITE, [(.0432, -.254), (.0452, -.2525), (.0445, -.2495), (.0415, -.2505)], tuple(c), 12, crease=80); turn(K, SHADE, [(.0415, -.2505), (.037, -.268)], tuple(c), 12, crease=80); disc(K, WHITE, (0, -.31, .05), .0315, 12, (0, -1, 0)); K.face(('tint', FOOD), [at(2 * pi * i / 10, .0385, -.262) for i in range(10)], (0, 1, 0))   # more food below
    B = [(.003, -.243, .049, .0175)] + [(.0255 * sin(a), -.2565 + d, .05 + .0255 * cos(a), r) for a, d, r in ((.3, 0, .0152), (1.55, .003, .0158), (2.75, -.001, .0148), (4.05, .002, .016), (5.3, .004, .0145))]
    for i, (x, y, z, r) in enumerate(B): K.blob(('tint', FOOD), (x, y, z), (r, r * .97, r * .92), 7, 4 if i == 0 else 3, V(.35 * sin(i * 2), 1, .35 * cos(i * 2)), 0, 125 if i == 0 else 110, 80)
    K.tube(('body', STICK), [(.004, -.25, .05), (.0215, -.1795, .056)], [.0022, .0024], 5, 40)
    return K

# ---------------------------------------------------------------- candied haws
def snack_haw():
    K = Kit(); STICK, FRUIT, SYRUP, SHINE, CROWN = 'c8a46a', 'c8202a', 'e09a4a', 'fff0e6', '7a1a1c'
    K.tube(('body', STICK), [(0, -.37, .05), (0, -.03, .05), (0, -.0125, .05)], [.0045, .0042, .0006], 5, 40)
    F = [(-.0012, -.2, .0508, .0262, .02), (.0014, -.1475, .0492, .0255, 2.2), (-.0008, -.097, .0506, .0248, 4.1), (.0006, -.0485, .0498, .0232, 5.6)]
    for x, y, z, r, a in F:
        ax = unit((.16 * sin(a), 1, .16 * cos(a))); K.blob(('tint', FRUIT), (x, y, z), (r * 1.02, r * 1.02, r * 1.03), 9, 5, ax, 0, 180, 80); o = V(x, y, z)
        for s, el in ((.62, .75), (.62 + pi, .7)):                                                                         # window light on the sugar coat, front and back
            d = lambda p, q: o + (r * 1.04) * unit((sin(p) * cos(q), sin(q), cos(p) * cos(q)))
            K.face(('body', SHINE), [d(s - .22, el - .16), d(s + .03, el - .3), d(s + .3, el - .02), d(s + .05, el + .16)], d(s, el) - o, 60)
        t = a + 1.2; q = unit((sin(t), -.35, cos(t))); u = unit(np.cross((0, 1, 0), q)); w = np.cross(q, u); e = o + q * r * 1.035                                  # dried flower end of the haw
        for i in range(5): b = 2 * pi * i / 5; g = lambda b, k: e + (u * cos(b) + w * sin(b)) * r * k - q * r * (.09 if k > .2 else 0); K.face(('body', CROWN), [g(b - .55, .14), g(b + .55, .14), g(b, .38)], q, 60)
    turn(K, SYRUP, [(.0002, -.2435), (.0052, -.2395), (.0078, -.2325), (.0145, -.224), (.0215, -.2165)], (0, 0, .05), 6, crease=80, wob=lambda k, h: 1 + .12 * (k % 2))   # sugar that ran down and set
    return K

# ---------------------------------------------------------------- ice lolly
def snack_ice():
    K = Kit(); STICK, ICE = 'c8a46a', 'e8a0b8'; X, H = .0255, .0122; Y0 = -.18
    S = [(X, 0, 0), (X, .0075, 0), (.0212, H, 0), (.0118, H, 0), (.0078, H, 1), (.0038, H, 0)]; half = S + [(-x, z, g) for x, z, g in S[::-1]][:-1]; full = half + [(-X, 0, 0)] + [(-x, -z, g) for x, z, g in half[1:]]; rows = []
    for y, sx, sz, dip in ((Y0, .9, .8, .6), (Y0 + .004, 1, 1, 1), (-.114, 1, 1, 1), (-.107, 1, 1, 0), (-.0945, .9, 1, 0), (-.0855, .68, .93, 0), (-.0803, .34, .66, 0)):
        rows.append([(x * sx, y, .05 + z * sz * (1 - .42 * dip * g)) for x, z, g in full])
    K.sheet(('tint', ICE), [r + r[:1] for r in rows], (0, -.13, .05), 50); n = len(full); 
    for R, o in ((rows[-1], 1), (rows[0], -1)):
        for i in range(n): K.face(('tint', ICE), [V(0, R[0][1], .05), V(*R[i]), V(*R[(i + 1) % n])], (0, o, 0), 30)
    K.blob(('tint', ICE), (.013, -.1815, .052), (.0036, .0036, .0062), 5, 3, (0, -1, 0), 0, 100, 80)                           # about to drip
    w, t = .0062, .0022; O = [(w, -.175), (w, -.366), (.0035, -.3705), (-.0035, -.3705), (-w, -.366), (-w, -.175)]           # flat wooden stick, round end
    for s in (-1, 1): K.face(('body', STICK), [V(x, y, .05 + s * t) for x, y in O], (0, 0, s), 20)
    for (x, y), (p, q) in zip(O, O[1:]): K.face(('body', STICK), [V(x, y, .05 - t), V(p, q, .05 - t), V(p, q, .05 + t), V(x, y, .05 + t)], (x + p, y + q + .54, 0) if abs(y - q) > .1 else (x + p, -.01, 0), 40)
    return K

if __name__ == '__main__':
    A = dict(helmet=helmet, jar=jar, snack_cup=snack_cup, snack_haw=snack_haw, snack_ice=snack_ice)
    for n in sys.argv[1:] or A: (save_painted if n == 'helmet' else save)(A[n](), n)
