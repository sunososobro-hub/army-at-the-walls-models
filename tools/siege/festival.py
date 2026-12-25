"""Lion dance, dragon dance and glove puppets (#107), low-poly. python3 tools/siege/festival.py [name ...]
Node and material names come from the glb that is already on the shelf; colours that were not there get a new node (head_7) and, if needed, a new material."""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from glbkit import Mesh

DIR = os.path.join(os.path.dirname(__file__), '../../styles/taiwan/lowpoly/festival')
sin, cos, pi, rad = math.sin, math.cos, math.pi, math.radians
V = lambda *a: np.array(a, float)
unit = lambda v: np.array(v, float) / (np.linalg.norm(v) or 1)
mix = lambda a, b, t: a + (b - a) * t
def step(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
spow = lambda v, p: math.copysign(abs(v) ** p, v)

class Kit:
    """meshes by (part, colour)"""
    def __init__(self): self.m = {}
    def __call__(self, part, col): return self.m.setdefault((part, col), Mesh())
    def sheet(self, key, P, ref, crease=50):
        """grid of points; faces point away from ref (a point, or one point per row)"""
        P = [[V(*q) for q in r] for r in P]; s = 0
        for i in range(len(P) - 1):
            c = V(*(ref[i] if np.ndim(ref) == 2 else ref))
            for j in range(len(P[0]) - 1):
                a, b, d, e = P[i][j], P[i][j + 1], P[i + 1][j + 1], P[i + 1][j]; s += np.cross(d - a, e - b) @ ((a + b + d + e) / 4 - c)
        self(*key).grid([[tuple(q) for q in r] for r in P], None, crease, flip=s > 0)
    def tube(self, key, pts, rs, n=6, crease=60, cap=True, flat=1, up=(0, 1, 0)):
        """round bar along points; radius 0 at an end makes a tip; flat squeezes it along `up`"""
        pts = [V(*p) for p in pts]; rs = [rs] * len(pts) if np.isscalar(rs) else rs; R = []; u = None
        for i, p in enumerate(pts):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            if u is None: u = np.cross(d, up); u = u if np.linalg.norm(u) > .3 else np.cross(d, (0, 0, 1) if abs(d[2]) < .8 else (1, 0, 0))
            u = unit(u - d * (u @ d)); w = np.cross(d, u)                                         # the frame is carried along, so the bar never twists
            R.append([p + rs[i] * (cos(2 * pi * k / n) * u + flat * sin(2 * pi * k / n) * w) for k in range(n + 1)])
        self.sheet(key, R, [(pts[i] + pts[i + 1]) / 2 for i in range(len(pts) - 1)] + [pts[-1]], crease)
        if cap:
            for i, o in ((0, pts[0] - pts[1]), (-1, pts[-1] - pts[-2])):
                if rs[i] > 1e-5: self.face(key, R[i][:n], o)
    def face(self, key, P, out, crease=30):
        nrm = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1)); P = list(P) if nrm @ V(*out) > 0 else list(P)[::-1]
        self(*key).poly([tuple(p) for p in P], None, crease)
    def blob(self, key, c, r, n=8, m=5, z=(0, 0, 1), a0=0, a1=180, crease=60):
        """ellipsoid; its pole points along z; a0..a1 cuts a cap out of it"""
        z = unit(z); x = np.cross((0, 1, 0), z); x = unit(x) if np.linalg.norm(x) > 1e-3 else V(1, 0, 0); y = np.cross(z, x); r = [r] * 3 if np.isscalar(r) else r; c = V(*c)
        P = [[c + x * r[0] * sin(t) * cos(p) + y * r[1] * sin(t) * sin(p) + z * r[2] * cos(t) for p in [2 * pi * k / n for k in range(n + 1)]] for t in [rad(mix(a0, a1, i / m)) for i in range(m + 1)]]
        self.sheet(key, P, c, crease)
    def tuft(self, key, a, b, w, thick=.4, side=(1, 0, 0), bend=(0, 0, 0)):
        """a lock of fur or a flame: widest near the root, pointed at b with a ridge on the side it bends to (9 triangles)"""
        a, b = V(*a), V(*b); d = unit(b - a); s = unit(V(*side) - d * (V(*side) @ d)); t = np.cross(d, s); o = V(*bend) if np.linalg.norm(bend) > 1e-6 else V(0, .5, 1); t = t if t @ o >= 0 else -t; m = mix(a, b, .34) + V(*bend)
        q = lambda c, k: [c + s * w * k, c + t * w * thick * 1.5 * k, c - s * w * k, c + s * w * k]
        self.sheet(key, [q(a, .55), q(m, 1), q(b, 0)], [mix(a, m, .5), mix(m, b, .4), b], 70)
    def ring(self, key, c, z, R, r, n=12, k=4, ry=None):
        z = unit(z); x = np.cross((0, 1, 0), z); x = unit(x) if np.linalg.norm(x) > 1e-3 else V(1, 0, 0); y = np.cross(z, x); c = V(*c); ry = ry or R
        C = [c + x * R * cos(a) + y * ry * sin(a) for a in [2 * pi * i / n for i in range(n + 1)]]
        P = [[p + r * (cos(b) * unit(p - c) + sin(b) * z) for b in [2 * pi * j / k + pi / 4 for j in range(k + 1)]] for p in C]
        self.sheet(key, P, [(C[i] + C[(i + 1) % n]) / 2 for i in range(n)] + [C[0]], 60)
    def tooth(self, key, c, w, tip):
        """4-triangle pyramid, no base"""
        c, tip = V(*c), V(*tip); d = unit(tip - c); s = unit(np.cross(d, (0, 0, 1)) if abs(d[2]) < .8 else (1, 0, 0)); t = np.cross(d, s); q = [c + w * v for v in (s, t, -s, -t)]
        for i in range(4): self.face(key, [q[i], q[(i + 1) % 4], tip], (q[i] + q[(i + 1) % 4]) / 2 - c)

def read(path):
    b = open(path, 'rb').read(); return json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])

def save(kit, name, new={}):
    """colour keys are material numbers of the old file, or names in `new` {key: (hex, glow)}"""
    path = f'{DIR}/{name}.glb'; old = read(path); mats = old['materials']; root = next(n for n in old['nodes'] if 'children' in n); have = {}
    for k, (h, glow) in new.items():
        mn = 'c_' + h; i = next((i for i, m in enumerate(mats) if m['name'] == mn), None)
        if i is None:
            c = [((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(h[x:x + 2], 16) / 255 for x in (0, 2, 4))]
            mats.append({'name': mn, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1], 'roughnessFactor': .85, 'metallicFactor': 0}, **({'emissiveFactor': [v * .1 for v in c]} if glow else {})}); i = len(mats) - 1
        have[k] = i
    want = {(p, have.get(c, c)): m for (p, c), m in kit.m.items()}; assert len(want) == len(kit.m); order = []
    for n in old['nodes']:
        if n is root: continue
        k = (n['name'].rsplit('_', 1)[0], old['meshes'][n['mesh']]['primitives'][0]['material']); assert k in want, f'{name}: nothing for {n["name"]} {mats[k[1]]["name"]}'; order.append((n['name'], k, want.pop(k)))
    for k, m in want.items(): order.append((f'{k[0]}_{1 + max([int(o[0].rsplit("_", 1)[1]) for o in order if o[1][0] == k[0]], default=0)}', k, m))
    blob, views, acc, meshes, nodes, tris = b'', [], [], [], [], 0; lo, hi = V(9, 9, 9), -V(9, 9, 9)
    def put(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    for nn, k, m in order:
        v, i = m.build(); p = v[:, :3]; lo, hi = np.minimum(lo, p.min(0)), np.maximum(hi, p.max(0)); tris += len(i) // 3
        meshes.append({'primitives': [{'attributes': {'POSITION': put(p, 'VEC3', 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962)}, 'indices': put(i, 'SCALAR', 34963), 'material': k[1]}]}); nodes.append({'name': nn, 'mesh': len(nodes)})
    j = {'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/festival.py'}, 'scene': 0, 'scenes': [{'name': name, 'nodes': [len(nodes)]}], 'nodes': nodes + [{'name': name, 'children': list(range(len(nodes)))}], 'materials': mats, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {tris} tris, {os.path.getsize(path) // 1024} KB, size {(hi - lo).round(3)} from {lo.round(3)} to {hi.round(3)}'); return {k: len(m.tris) for k, m in kit.m.items()}

# ---------------------------------------------------------------- lion
def lion(name, BODY, BAND, SKIN, TRIM, WHITE, BLACK, METAL, GLASS, RED):
    K = Kit(); H = 'head'
    # head: a round basket shell; `at(az, y)` is its surface, az 0 = front
    CY, TOP = 1.07, 1.44
    def at(az, y, k=1, low=False):
        d = (y - CY) / (TOP - CY) if y > CY else (CY - y) / .62
        s = max(0, 1 - min(1, d) ** 2.3) ** (1 / 2.1); a = rad(az); x, z = .425 * s * k * spow(sin(a), .85), .32 * s * k * spow(cos(a), .85)
        z += k * (.105 * math.exp(-(az / 48) ** 4) * (1 - step(1.08, 1.24, y)) if not low else .06 * math.exp(-(az / 55) ** 4)); return V(x, y, .70 + z)
    lip = lambda az: .90 + .125 * max(0, cos(rad(min(90, abs(az)) * 1.0))) ** .6 - .12 * step(86, 105, abs(az))
    jaw = lambda az: .90 - .085 * max(0, cos(rad(min(90, abs(az)) * 1.0))) ** .6
    def on(x, y):
        az = min(np.linspace(0, 100, 201), key=lambda a: abs(at(a, y)[0] - abs(x))); p = at(az, y); p[0] = x
        n = np.cross(at(az + 2, y) - at(az - 2, y), at(az, y - .01) - at(az, y + .01)); n = unit(n if n[2] > 0 else -n)
        if x < 0: n[0] = -abs(n[0])
        return p, n
    AZ = [-180, -140, -105, -84, -64, -44, -22, 0, 22, 44, 64, 84, 105, 140, 180]
    K.sheet((H, SKIN), [[at(a, mix(lip(a), TOP, t)) for a in AZ] for t in (0, .2, .42, .64, .83, .95, 1)], (0, CY, .7), 70)
    JA = [-110, -85, -62, -40, -20, 0, 20, 40, 62, 85, 110]
    K.sheet((H, SKIN), [[at(a, jaw(a), .93, True) if t == 0 else at(a, mix(jaw(a), .71, t), k, True) for a in JA] for t, k in ((0, .93), (.55, .86), (1, .45))], (0, .9, .6), 70)
    MA = [-84, -62, -36, -12, 12, 36, 62, 84]
    K.sheet((H, BLACK), [[at(a, lip(a) - .0, .95) for a in MA], [V(at(a, .92)[0] * .75, .93, .66) for a in MA], [at(a, jaw(a), .9, True) for a in MA]], (0, .92, -2), 70)
    LA = [-88, -66, -44, -22, 0, 22, 44, 66, 88]
    K.tube((H, TRIM), [at(a, lip(a) + .004 + .014 * (a == 0), 1.02) for a in LA], [.02] + [.034] * 7 + [.02], 4)
    K.tube((H, TRIM), [at(a, jaw(a), .95, True) for a in LA], [.018] + [.027] * 7 + [.018], 4)
    for a in (-48, -34, -11, 11, 34, 48): p = at(a, lip(a) - .015, .985); K.tooth((H, WHITE), p, .026, p - V(0, .085 if abs(a) == 34 else .052, 0))
    for a in (-38, -13, 13, 38): p = at(a, jaw(a) + .015, .92, True); K.tooth((H, WHITE), p, .024, p + V(0, .045, 0))
    K.blob((H, RED), (0, .865, .93), (.12, .035, .15), 7, 4, (0, .25, 1))                              # tongue
    # nose, eyes, brows
    p, n = on(0, 1.115); K.blob((H, TRIM), p + V(0, .005, -.005), (.105, .062, .06), 8, 4, n)
    for s in (-1, 1):
        p, n = on(s * .085, 1.09); K.blob((H, TRIM), p + n * .012, (.05, .045, .05), 6, 3, n, 0, 120)
        p, n = on(s * .205, 1.225); n = unit(n + V(0, .05, .5)); c = p + n * .008
        K.blob((H, WHITE), c, .088, 9, 3, n, 0, 95); K.ring((H, TRIM), c + n * .006, n, .094, .021, 10, 3)
        q = unit(n + V(-s * .12, -.1, 0)); K.blob((H, BLACK), c + q * .062, (.046, .046, .034), 8, 3, q, 0, 100)
        for k, (dx, dy, tx, ty) in enumerate([(-.075, .085, -.03, .165), (-.01, .115, .05, .215), (.06, .10, .135, .19), (.105, .05, .20, .125)]):
            p, n = on(s * (.205 + dx), 1.225 + dy); K.tuft((H, WHITE), p - n * .02, V(s * (.205 + tx * 1.12), 1.225 + ty * 1.05, p[2] - .025 * k), .046, .5, np.cross(n, (tx, ty, 0)), n * .035)
        # cheek curl
        C = []
        for i in range(7): r = .066 * (1 - i / 7.6); t = i * 1.1; p, n = on(s * (.335 + r * cos(t) * .55), 1.075 + r * sin(t)); C.append(p + n * .008)
        K.tube((H, TRIM), C, [.012] + [.017] * 5 + [.02], 3, up=(.2, .1, 1))
        # ears
        a, b = V(s * .30, 1.31, .62), V(s * .415, 1.545, .60); K.tuft((H, SKIN), a, b, .085, .45, (s * .8, -.4, .5), (s * .03, 0, 0)); K.tuft((H, TRIM), a + V(0, .02, .05), mix(a, b, .8) + V(0, 0, .035), .05, .4, (s * .8, -.4, .3), (s * .03, 0, .01))
    # forehead mirror with petals, horn, crest
    p, n = on(0, 1.315); n = unit(n + V(0, 0, .25)); p = p + n * .012; x = V(1, 0, 0); y = np.cross(n, x)
    K.face((H, GLASS), [p + n * .024 + .066 * (cos(a) * x + sin(a) * y) for a in [2 * pi * i / 12 for i in range(12)]], n); K.ring((H, METAL), p + n * .014, n, .074, .017, 12, 3)
    for i in range(8): a = 2 * pi * (i + .5) / 8; d = cos(a) * x + sin(a) * y; K.tuft((H, TRIM), p + d * .065, p + d * .135, .03, .5, np.cross(n, d))
    K.tube((H, METAL), [(0, 1.40, .76), (0, 1.50, .79), (0, 1.60, .795), (0, 1.709, .775)], [.062, .045, .026, 0], 6)
    K.ring((H, TRIM), (0, 1.43, .765), (0, 1, .1), .06, .022, 8, 3)
    # beard and mane
    for i, a in enumerate(range(-64, 65, 16)): p = at(a, .80, .92, True); l = (.15, .11)[i % 2]; K.tuft((H, WHITE), p, p + V(p[0] * .1, -l, .03), .042, .5, (cos(rad(a)), 0, -sin(rad(a))), (0, 0, .015))
    for row, (z, k, l, N) in enumerate([(.575, .93, .20, 14), (.47, .90, .19, 13)]):
        for i in range(N):
            a = mix(-128, 128, (i + .5 * row) / (N - 1 + row)); c = V(.43 * k * spow(sin(rad(a)), .8), 1.07 + .36 * k * spow(cos(rad(a)), .8), z); o = unit(c - V(0, 1.07, z)); o[1] *= .7
            t = c + o * l * .42 + V(0, 0, -l); t[0] = max(-.46, min(.46, t[0])); K.tuft((H, WHITE), c - o * .03 + V(0, 0, .03), t, .075, .4, np.cross(o, (0, 0, 1)), o * .04)
    # body: cloth over two dancers
    top = lambda z: 1.215 + .045 * cos((z - .30) * 2 * pi / 1.0) - .02 * step(-.5, -.9, z)
    def cloth(z, t, off=0):
        e = min(step(-1.10, -.86, z) * .62 + .38, .80 + .20 * step(.60, .44, z)); a = t * pi / 2; hem = .575 + .018 * cos(z * 25)
        s, c = spow(sin(a), .62), max(0, cos(a)) ** .72; f = (1 - c) ** 2; w = (.385 + .035 * f) + .024 * f * sin(z * 25) * (1 if t > 0 else -1) * math.copysign(1, t)
        y = hem + (top(z) - hem) * c; return V((w + off) * s * e, y * e + 1.0 * (1 - e) * (c > .15) + y * (1 - e) * (c <= .15) + off * c, z)
    Z = [.60, .48, .36, .22, .06, -.10, -.26, -.42, -.58, -.74, -.88, -1.0, -1.06]; T = [-1, -.84, -.62, -.34, 0, .34, .62, .84, 1]
    K.sheet(('body', BODY), [[cloth(z, t) for t in T] for z in Z], (0, .8, -.2), 75)
    e = [cloth(-1.06, t) for t in T]; K.face(('body', BODY), e, (0, 0, -1)); K.face(('body', BODY), [cloth(.60, t) for t in T], (0, 0, 1))
    for i in range(0, len(Z) - 1, 3):
        j = min(i + 3, len(Z) - 1); q = lambda z, t: cloth(z, t) * V(.97, 1, 1) + V(0, .015, 0); K.face(('body', BODY), [q(Z[i], -1), q(Z[i], 1), q(Z[j], 1), q(Z[j], -1)], (0, -1, 0))
    # bands sewn across the back, a spine of round scales, fringe
    for c in (.30, .02, -.26, -.54, -.82):
        TT = [-.62, -.40, -.18, .18, .40, .62]; half = lambda t: .052 * (1 - abs(t) / .62) ** .5 + .004; bow = lambda t: c - .13 * (t / .62) ** 2 + .06
        K.sheet(('body', BAND), [[cloth(bow(t) + k * half(t), t, o) for t in TT] for k, o in ((1, .0), (.8, .02), (-.8, .02), (-1, .0))], (0, .7, c), 40)
    def fringe(a, b, o):
        a, b, o = V(*a), V(*b), unit(o); m = (a + b) / 2; u = V(0, .04, 0); lo = [a + o * .02 - V(0, .025, 0), b + o * .02 - V(0, .025, 0)]
        K.face(('body', WHITE), [a + u + o * .004, b + u + o * .004, lo[1], lo[0]], o, 60); K.face(('body', WHITE), [lo[0], lo[1], m + o * .008 - V(0, .095, 0)], o, 60); K.face(('body', WHITE), [a - o * .012, b - o * .012, m + o * .001 - V(0, .097, 0)], -o, 60)
    n = 18; zz = [mix(.60, -1.05, i / n) for i in range(n + 1)]
    for s in (-1, 1):
        for i in range(n): fringe(cloth(zz[i], s), cloth(zz[i + 1], s), (s, 0, 0))
    A, B = cloth(-1.06, -1), cloth(-1.06, 1)
    for i in range(5): fringe(mix(A, B, i / 5), mix(A, B, (i + 1) / 5), (0, 0, -1))
    # tail plume
    for dx, dy, dz, w in ((0, .17, -.05, .06), (-.09, .12, -.045, .05), (.09, .12, -.045, .05), (0, .05, -.075, .055), (-.07, 0, -.055, .045), (.07, 0, -.055, .045)): K.tuft(('body', WHITE), (dx * .3, 1.10, -1.03), (dx * 1.2, 1.10 + dy * 1.3, -1.066 + dz), w, .6, (1, 0, 0), (dx * .3, dy * .2, -.02))
    # four legs of two people: baggy trousers, fur cuff, cloth shoes
    for L, x, z in (('legA', -.2, .338), ('legB', .2, .338), ('legC', -.2, -.662), ('legD', .2, -.662)):
        K.tube((L, BODY), [(x, .61, z), (x, .44, z + .012), (x, .25, z + .014), (x, .14, z)], [.085, .100, .098, .055], 6, 70, False)
        K.tube((L, WHITE), [(x, .19, z), (x, .155, z), (x, .085, z)], [.064, .084, .098], 6, 70, False)
        S = [(-.055, .036, .10), (.02, .05, .10), (.075, .05, .07), (.115, .022, .045)]
        K.sheet((L, BLACK), [[V(x + w * sx, h * hy, z + dz) for sx, hy in ((-1, 0), (-.8, 1), (.8, 1), (1, 0))] for dz, w, h in S], (x, .02, z), 60)
        for i, o in ((0, -1), (-1, 1)): dz, w, h = S[i]; K.face((L, BLACK), [V(x + w * sx, h * hy, z + dz) for sx, hy in ((-1, 0), (-.8, 1), (.8, 1), (1, 0))], (0, 0, o))
    return save(K, name)

# ---------------------------------------------------------------- dragon
GREEN, RED, WHITE, BLACK, METAL, GOLD, WOOD, GLOW = range(8)
def scale_ring(K, key, fin, c, s, d=(0, 0, 1), n=12):
    """one body segment: two rows of scallops on a barrel, so that it joins its neighbours at any angle; the game repeats segA and segB"""
    d = unit(d); x = unit(np.cross((0, 1, 0), d)); y = np.cross(d, x); c = V(*c); P = []
    for r, z, zig in ((0, .385, 0), (.283, .20, 0), (.316, -.02, .045), (.285, .0, .0), (.300, -.20, .045), (0, -.385, 0)):
        P.append([c + s * (r * (cos(a) * x + sin(a) * y) * V(1, 1, 1) + d * (z + (zig if k % 2 else -zig))) for k, a in [(k, 2 * pi * k / n) for k in range(n + 1)]])
    K.sheet(key, P, c, 38)
    f = lambda z, h, w=0: c + s * (d * z + y * h + x * w)                                          # back fin: a flame leaning backwards
    A, B, C, T1, T2 = f(.17, .27), f(-.17, .285), f(0, .27, .05), f(-.10, .475), f(-.235, .375); D = f(0, .27, -.05)
    for q in (C, D):
        o = q - f(0, .27)
        for t in ((A, q, T1), (q, T2, T1), (q, B, T2)): K.face(fin, t, o)

def dragon():
    K = Kit(); H = 'head'; X = -.0218; J = json.load(open(os.path.join(os.path.dirname(__file__), 'festival_dragon.json')))
    path = J['path']                                                                              # [x, y, z, scale, gold?] from head to tail, measured on the first model
    for i, (x, y, z, s, g) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]; d = V(*a[:3]) - V(*b[:3]) if i > 1 else V(0, 0, 1); part = ('segA', 'segB')[i] if i < 2 else 'pose'
        scale_ring(K, (part, GOLD if g else GREEN), (part, RED), (x, y, z), s, d)
    for i, (x, y, z) in enumerate(J['poles']): K.tube(('pole' if i == 0 else 'pose', WOOD), [(x, 0, z), (x, y - .22, z), (x, y - .16, z), (x, y, z)], [.021, .021, .034, .026], 6, 40)
    # tail: flames
    x, y, z = path[-1][:3]; e = V(-.447, 2.088, -4.6877)
    K.tuft(('tail', RED), (x, y, z - .12), e, .13, .45, (0, 1, 0), (0, -.02, 0))
    for dy, dz, dx in ((.185, -.47, 0), (-.19, -.50, 0), (.02, -.44, .19), (.02, -.44, -.19)): K.tuft(('tail', RED), (x, y, z - .10), (e[0] + dx, e[1] + dy, z + dz), .09, .45, (0, 1, .2) if dx == 0 else (1, 0, .3), (dx * .3, dy * .35, 0))
    # skull: rings along z: z, middle y, half width, up, down
    S = [(2.80, 2.21, .25, .24, .20), (2.98, 2.24, .30, .25, .20), (3.16, 2.26, .315, .235, .16), (3.33, 2.25, .27, .205, .11), (3.46, 2.22, .205, .13, .08), (3.60, 2.20, .185, .115, .07), (3.73, 2.205, .20, .14, .07), (3.82, 2.20, .16, .10, .055)]
    def ring(z, m, w, u, d, n=12): return [V(X + w * spow(sin(a), .8), m + (u if cos(a) > 0 else d) * spow(cos(a), .8), z) for a in [2 * pi * k / n for k in range(n + 1)]]
    K.sheet((H, GREEN), [ring(*s) for s in S], [V(X, s[1], s[0]) for s in S], 60); K.face((H, GREEN), ring(*S[-1])[:12], (0, 0, 1))
    # lower jaw, dropped open; red gum, tongue
    J2 = [(3.12, 2.08, .24, .05, .09), (3.30, 2.045, .215, .035, .075), (3.48, 2.005, .185, .03, .07), (3.64, 1.975, .165, .035, .055), (3.74, 1.975, .11, .03, .035)]
    K.sheet((H, GREEN), [ring(*s, 8) for s in J2], [V(X, s[1], s[0]) for s in J2], 60); K.face((H, GREEN), ring(*J2[-1], 8)[:8], (0, 0, 1))
    g = lambda z, y, w: [V(X - w, y - .012, z), V(X - w * .5, y, z), V(X + w * .5, y, z), V(X + w, y - .012, z)]
    gum = [g(3.16, 2.13, .17), g(3.30, 2.095, .195), g(3.48, 2.045, .165), g(3.64, 2.02, .14), g(3.725, 2.015, .08)]
    roof = [[p - V(0, .02, 0) for p in g(z, y, w)] for z, y, w in ((3.14, 2.11, .19), (3.33, 2.14, .175), (3.46, 2.145, .15), (3.62, 2.135, .14), (3.78, 2.145, .11))]
    for P in (gum, roof):
        for y in (1.6, 2.7): K.sheet((H, RED), [[p + V(0, .004 if y < 2 else 0, 0) for p in q] for q in P], (X, y, 3.4), 50)
    K.tube((H, RED), [(X, 2.10, 3.22), (X, 2.085, 3.45), (X, 2.065, 3.66), (X, 2.10, 3.80), (X, 2.15, 3.85)], [.07, .075, .06, .04, 0], 6, 70, False, .35)
    for s in (-1, 1):
        for z, w, l in ((3.77, .115, .05), (3.70, .178, .115), (3.58, .165, .05), (3.47, .178, .05), (3.36, .215, .045)): K.tooth((H, WHITE), (X + s * w, 2.145, z), .024, (X + s * w, 2.145 - l, z))
        for z, w, l, y in ((3.69, .115, .085, 2.005), (3.57, .145, .045, 2.02), (3.45, .16, .045, 2.045)): K.tooth((H, WHITE), (X + s * w, y, z), .022, (X + s * w, y + l, z))
        # nostrils, lip curl, eyes under heavy gold brows
        K.blob((H, GOLD), (X + s * .085, 2.325, 3.765), (.062, .05, .07), 7, 4, (s * .3, .3, 1)); K.blob((H, BLACK), (X + s * .095, 2.335, 3.822), (.026, .02, .014), 6, 2, (s * .3, .3, 1), 0, 90)
        c, n = V(X + s * .205, 2.385, 3.36), unit((s * .62, .12, 1)); K.blob((H, WHITE), c, .088, 10, 6, n); K.blob((H, BLACK), c + n * .062, (.042, .046, .034), 8, 3, n, 0, 95)
        K.tube((H, GOLD), [(X + s * .075, 2.415, 3.47), (X + s * .18, 2.485, 3.44), (X + s * .30, 2.475, 3.33), (X + s * .37, 2.53, 3.18)], [.03, .042, .034, 0], 5)
        # horns with one branch, whiskers, ears
        K.tube((H, METAL), [(X + s * .13, 2.42, 3.20), (X + s * .17, 2.56, 3.13), (X + s * .235, 2.67, 3.00), (X + s * .235, 2.814, 2.93)], [.045, .036, .026, 0], 6); K.tube((H, METAL), [(X + s * .19, 2.60, 3.09), (X + s * .15, 2.70, 3.07), (X + s * .145, 2.775, 3.10)], [.024, .018, 0], 5)
        K.tube((H, WHITE), [(X + s * .15, 2.235, 3.77), (X + s * .27, 2.20, 3.88), (X + s * .335, 2.27, 4.00), (X + s * .33, 2.36, 4.08), (X + s * .375, 2.42, 4.15)], [.024, .021, .017, .012, 0], 4)
        K.tuft((H, GREEN), (X + s * .27, 2.35, 3.10), (X + s * .385, 2.50, 2.88), .062, .45, (0, 1, .5), (s * .03, 0, 0))
        for y, z, tx, ty, tz in ((2.28, 3.10, .38, 2.30, 2.80), (2.16, 3.12, .37, 2.12, 2.80), (2.08, 3.14, .31, 1.96, 2.86)): K.tuft((H, RED), (X + s * .27, y, z), (X + s * tx, ty, tz), .072, .4, (0, 1, 0), (s * .035, 0, 0))
        for z, w, l in ((3.24, .17, .13), (3.42, .14, .11), (3.60, .10, .10)): K.tuft((H, GOLD), (X + s * w, 2.00, z), (X + s * (w + .03), max(1.92, 1.985 - l * .7), z - .13), .045, .5, (0, .3, 1))
        for y, tx, ty in ((2.44, .20, 2.56), (2.34, .33, 2.42)): K.tuft((H, GOLD), (X + s * (y < 2.4) * .22 + s * .08, y, 3.02), (X + s * tx, ty, 2.79), .07, .4, (1, -.4 * s, 0), (0, .03, 0))
    K.tuft((H, GOLD), (X, 1.96, 3.70), (X, 1.92, 3.60), .06, .5)
    for z, h in ((3.42, .05), (3.30, .09), (3.16, .13), (3.02, .15)): K.tuft((H, RED), (X, 2.42, z), (X, 2.47 + h, z - .14), .045, .5, (0, 0, 1))
    K.blob((H, GOLD), (X, 2.34, 3.70), (.07, .055, .09), 7, 4)
    # pearl in flames
    c = V(X, 2.35, 4.502); K.blob(('pearl', GLOW), c, .150, 12, 8, (0, 1, 0)); K.ring(('pearl', GOLD), c, (0, .25, 1), .158, .017, 12, 4)
    for i in range(5): a = pi / 2 + 2 * pi * i / 5; d = V(cos(a), sin(a), 0); t = V(-sin(a), cos(a), 0); K.tuft(('pearl', GOLD), c + d * .14, c + d * .185 + t * .06, .04, .5, t)
    return save(K, 'dragon_dance')

# ---------------------------------------------------------------- glove puppets
def puppet(name, y0, C, look, new):
    """C: colour of robe, trim, skin, eye...; y0 = bottom of the robe. The head turns on the neck and each arm on its shoulder in the game: keep them there."""
    K = Kit(); B, H = 'body', 'head'; ROBE, TRIM, SKIN, EYE, GOLD, INNER = (C[k] for k in ('robe', 'trim', 'skin', 'eye', 'gold', 'inner')); N = 24
    PR = [(0, .297), (.05, .288), (.16, .246), (.28, .186), (.345, .150), (.375, .146), (.43, .150), (.50, .142), (.555, .108), (.585, .070), (.612, .062)]
    def rr(h):
        for (a, r), (b, q) in zip(PR, PR[1:]):
            if h <= b: return mix(r, q, (h - a) / (b - a))
        return PR[-1][1]
    def robe(a, h, o=0):
        r = rr(h) + o; f = max(0, 1 - h / .33); r *= 1 + .03 * f * cos(12 * a); dz = .92 if h > .33 else mix(1, .92, h / .33); return V(r * sin(a), y0 + h, r * cos(a) * dz)
    A = [2 * pi * k / N for k in range(N + 1)]; A2 = A[::2]
    K.sheet((B, ROBE), [[robe(a, h) for a in A] for h in (0, .16, .345)], (0, y0 + .1, 0), 75); K.sheet((B, ROBE), [[robe(a, h) for a in A2] for h in (.33, .44, .51, .56, .60)], (0, y0 + .4, 0), 75)
    K.face((B, TRIM), [robe(a, 0) * V(.96, 1, .96) + V(0, .012, 0) for a in A2[:-1]], (0, -1, 0))
    K.sheet((B, TRIM), [[robe(a, h, o) for a in A] for h, o in ((-.0, .009), (.054, .010), (.062, .001))], (0, y0 + .03, 0), 40)      # hem border
    for k in range(12): a = 2 * pi * (k + .5) / 12; c = robe(a, .112, .004); u = unit(robe(a, .15) - robe(a, .08)); t = V(cos(a), 0, -sin(a)); o = V(sin(a), .3, cos(a)) * .006; K.face((B, GOLD), [c + o - u * .026, c + o + t * .02, c + o + u * .026, c + o - t * .02], o); 
    K.sheet((B, GOLD), [[robe(a, h, o) for a in A2] for h, o in ((.060, .009), (.078, .003))], (0, y0 + .07, 0), 40)
    # sash with a knot and two hanging ends
    K.sheet((B, TRIM), [[robe(a, h, o) for a in A2] for h, o in ((.325, .004), (.342, .016), (.402, .006))], (0, y0 + .37, 0), 40)
    c = robe(0, .367, .02); K.blob((B, GOLD), c, (.028, .026, .018), 6, 3)
    def strip(key, pts, wids, o, lift=.012):
        """ribbon lying on the robe: [(angle, height)]"""
        P = [robe(a, h, o) for a, h in pts]; R = []
        for i, p in enumerate(P):
            d = unit(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); n = unit(V(sin(pts[i][0]), .25, cos(pts[i][0]))); s = np.cross(d, n) * wids[i]; R.append([p - s - n * lift, p - s, p + s, p + s - n * lift])
        K.sheet(key, R, (0, y0 + .3, -.1), 30)
    for s in (-1, 1): strip((B, TRIM), [(s * .06, .35), (s * .10, .27), (s * .13, .19), (s * .15, .13)], [.014, .017, .02, .022], .014)
    # crossed collar, left over right; undershirt in the V
    for s, o in ((-1, .008), (1, .014)): strip((B, INNER), [(s * 2.2, .575), (s * 1.3, .578), (s * .75, .548), (s * .30, .49), (-s * .12, .40)], [.018, .02, .021, .021, .019], o, .018)
    # shoulders
    look['body'](K, robe, strip, y0)
    # arms: wide sleeve, border, small hand
    for s, L in ((-1, 'armL'), (1, 'armR')):
        sh, el, cu = V(s * .125, y0 + .535, .0), V(s * .185, y0 + .43, .012), V(s * .197, y0 + .305, .040); d = unit(cu - el)
        K.tube((L, ROBE), [sh, mix(sh, el, .45) + V(s * .012, .010, 0), mix(el, cu, .15), cu], [.034, .050, .056, .074], 8, 70, False)
        q = cu - d * .012; K.tube((L, TRIM), [q - d * .024, q - d * .02, q + d * .014, cu - d * .01], [.066, .079, .081, .03], 8, 40, False)
        h = cu + d * .030; K.blob((L, SKIN), h, (.026, .036, .036), 6, 3, d)                         # palm, fingers, thumb
        for k in range(4): b = h + d * .018 + V(0, 0, (k - 1.5) * .0145); K.tube((L, SKIN), [b, b + d * .032 + V(-s * .004, 0, 0), b + d * (.055 if 0 < k < 3 else .046) + V(-s * .016, 0, .0)], [.0095, .009, 0], 3, 80, False)
        K.tube((L, SKIN), [h + V(-s * .012, 0, .026), h + V(-s * .022, -.02, .046), h + V(-s * .026, -.036, .046)], [.011, .010, 0], 3, 80, False)
    # head
    hy = y0 + .715; R = V(.138, .150, .140)
    def fp(a, e, o=0):
        """point on the face: a = angle to the side, e = angle up"""
        a, e = rad(a), rad(e); k = 1 - .16 * max(0, -sin(e)) ** 1.5 * (1 - .2 * abs(sin(a))); return V(0, hy, 0) + V(sin(a) * cos(e) * k, sin(e), cos(a) * cos(e) * k) * (R + o)
    HA = range(-180, 181, 30); K.sheet((H, SKIN), [[fp(a, e) for a in HA] for e in (-90, -62, -40, -20, 0, 20, 45, 70)], (0, hy, 0), 80)
    K.tube((H, SKIN), [(0, y0 + .567, 0), (0, y0 + .61, 0)], .05, 8, 80, False)
    K.sheet((H, SKIN), [[fp(-7, 8, -.004), fp(0, 10, .006), fp(7, 8, -.004)], [fp(-9, -9, -.002), fp(0, -9, .030), fp(9, -9, -.002)], [fp(-6, -14, -.004), fp(0, -14, .004), fp(6, -14, -.004)]], (0, hy, 0), 70)   # nose
    for s in (-1, 1):
        K.blob((H, SKIN), fp(s * 90, -2, .004), (.014, .034, .022), 5, 3, (s, 0, .3))
        P = lambda pts, o: [fp(s * a, e, o) for a, e in pts]; al, ai = look['eye']
        E = [(13, 0 - ai), (20, 6 * al), (28, 7 * al), (37, 3 + ai), (29, -4 * al), (20, -5 * al)]; f = P(E, .005); K.face((H, 'white'), f, f[0] - V(0, hy, 0), 80)
        c = (25.5, 1.2 * al); K.face((H, EYE), P([(c[0] + 5.2 * cos(t), c[1] + 5.6 * al * sin(t)) for t in [2 * pi * k / 8 for k in range(8)]], .0075), f[0] - V(0, hy, 0), 80)
        lid = P([(11, -ai - 1), (19, 6.5 * al), (28, 8 * al), (40, 4.5 + ai * 1.3)], .0085); K.tube((H, EYE), lid, [.002, .0045, .005, .001], 3, 80, False)
        BR = look['brow']; K.tube((H, BR[0]), P(BR[1], .008), BR[2], 3, 80, False)
    K.tube((H, C['lip']), [fp(a, e, .004) for a, e in look['mouth']], [.002, .008, .009, .008, .002], 3, 80, False)
    look['head'](K, fp, hy, y0); return save(K, name, new)

def elder():
    hat = 1; W = 'white'; C = dict(robe=0, trim=1, skin=2, eye=3, gold='red2', inner=W, lip='lip')
    def body(K, robe, strip, y0):
        for k in range(8):                                                                       # round cloud collar
            a = 2 * pi * k / 8; Q = [robe(a + da, h, .012) for da, h in ((-.36, .56), (-.33, .525), (0, .49), (.33, .525), (.36, .56), (.2, .59), (-.2, .59))]; K.face(('body', 1), Q, V(sin(a), .5, cos(a)), 60)
    def head(K, fp, hy, y0):
        for s in (-1, 1): K.blob(('head', 5), fp(s * 40, -17, -.012), (.03, .026, .022), 6, 2, fp(s * 40, -17) - V(0, hy, 0), 0, 100)
        # beard, moustache, white hair at the temples
        for a, e, dx, dy, w in ((-52, -30, -.075, -.13, .034), (-30, -40, -.045, -.19, .038), (0, -46, 0, -.225, .044), (30, -40, .045, -.19, .038), (52, -30, .075, -.13, .034)): p = fp(a, e, -.004); K.tuft(('head', W), p, (dx * 1.1, p[1] + dy, p[2] + .055), w, .55, (cos(rad(a)), 0, -sin(rad(a))), (0, 0, .03))
        for s in (-1, 1): K.tuft(('head', W), fp(s * 4, -17, .006), fp(s * 34, -42, .05), .017, .7, (0, 1, 0), (s * .012, .006, .01)); K.tuft(('head', W), fp(s * 74, 26, .0), fp(s * 78, -34, .02), .032, .5, (0, 0, 1), (s * .008, 0, 0))
        K.sheet(('head', W), [[fp(a, e, o) for a in range(72, 289, 27)] for e, o in ((34, .010), (20, .012), (0, .012), (-20, .012), (-34, .002))], (0, hy, 0), 80)
        # scholar's square-backed cap on a wide brim, gold band, red bead
        t = lambda r, y, z=1: [V(r * sin(a), y0 + y, r * cos(a) * z) for a in [2 * pi * k / 14 for k in range(15)]]
        K.sheet(('head', 1), [t(.12, .802), t(.193, .808), t(.198, .820), t(.146, .836), t(.152, .884), t(.112, .888), t(.104, .922), t(.0, .926)], [(0, y0 + .75 + .01 * i, 0) if i > 1 else (0, y0 + .83, 0) for i in range(8)], 40)
        K.sheet(('head', 0), [t(.146, .836), t(.156, .840), t(.156, .856), t(.146, .860)], (0, y0 + .85, 0), 40); K.blob(('head', 'jade'), (0, y0 + .858, .158), (.026, .026, .012), 8, 2, (0, 0, 1), 0, 90)
        K.blob(('head', 4), (0, y0 + .938, 0), .034, 8, 5, (0, 1, 0)); K.ring(('head', 0), (0, y0 + .924, 0), (0, 1, 0), .032, .008, 8, 3)
    look = dict(body=body, head=head, eye=(.62, -1.5), mouth=[(-13, -24), (-6, -26), (0, -26.5), (6, -26), (13, -24)], brow=('white', [(9, 14), (21, 19), (33, 16), (46, 2)], [.006, .012, .011, .001]))
    return puppet('puppet_elder', 0, C, look, {'white': ('f4efe2', 1), 'red2': ('c8261c', 1), 'lip': ('b5503c', 1), 'jade': ('4f9a78', 1)})

def hero():
    C = dict(robe=0, trim='navy', skin=2, eye=3, gold='gold', inner=1, lip='lip')
    def body(K, robe, strip, y0):
        for s in (-1, 1): strip(('body', 1), [(s * .42, .33), (s * .46, .24), (s * .5, .15), (s * .52, .085)], [.012, .013, .014, .015], .006)
        for s in (-1, 1): strip(('body', 'navy'), [(s * 2.5, .57), (s * 1.75, .545), (s * 1.2, .50)], [.03, .034, .012], .012, .02)
    def head(K, fp, hy, y0):
        L = lambda a: mix(40, -34, step(38, 92, abs(a))); HA = range(-180, 181, 30); K.sheet(('head', 4), [[fp(a, mix(L(a), 90, t), o) for a in HA] for t, o in ((0, .003), (.12, .016), (.4, .020), (.72, .016), (1, .012))], (0, hy, 0), 70)
        for s in (-1, 1): K.tuft(('head', 4), fp(s * 34, 44, .012), fp(s * 66, -26, .020), .026, .5, (0, 0, 1), (s * .02, .02, .025)); K.tuft(('head', 4), fp(s * 6, 48, .010), fp(s * 26, 24, .014), .022, .5, (1, .2, 0))
        # headband with a jade plate, tails blowing back; tied topknot and long hair
        K.sheet(('head', 1), [[fp(a, 33 + d - 8 * step(40, 140, abs(a)), o) for a in HA] for d, o in ((-5, .014), (-4, .025), (4, .025), (5, .014))], (0, hy + .08, 0), 40); K.blob(('head', 'jade'), fp(0, 33, .026), (.022, .018, .010), 8, 2, fp(0, 33) - V(0, hy, 0), 0, 90)
        for s in (-1, 1): K.tube(('head', 1), [fp(180 + s * 6, 24, .02), (s * .035, hy - .02, -.19), (s * .07, hy - .11, -.205)], [.012, .018, .014], 4, 60, True, .3, (0, 0, 1))
        K.tube(('head', 4), [(0, hy + .02, -.12), (0, hy - .08, -.145), (0, hy - .19, -.15), (0, hy - .27, -.165)], [.075, .085, .06, 0], 8, 70, True, .4, (0, 0, 1))
        K.ring(('head', 'gold'), (0, y0 + .884, -.01), (0, 1, 0), .036, .012, 10, 4); K.blob(('head', 4), (0, y0 + .922, -.01), (.05, .05, .042), 8, 4, (0, 1, 0))
        K.tube(('head', 'gold'), [(-.085, y0 + .905, -.01), (.085, y0 + .905, -.01)], [.006, .009], 4)
        # sword in the right hand: guard, grip, blade down to the ground
        g = V(.200, y0 + .262, .078); t = V(.298, .0, .285); d = unit(t - g); x = V(1, 0, 0); w = np.cross(d, x); r = lambda p, a, b: [p + w * a, p + x * b, p - w * a, p - x * b, p + w * a]
        K.sheet(('armR', 5), [r(g + d * .03, .017, .006), r(t - d * .04, .015, .005), r(t, 0, 0)], [g, t, t], 20)
        K.tube(('armR', 'gold'), [g + d * .022 - w * .045, g + d * .03, g + d * .022 + w * .045], [.007, .013, .007], 5); K.tube(('armR', 'navy'), [g + d * .02, g - d * .075], .0105, 6); K.blob(('armR', 'gold'), g - d * .085, .017, 6, 4)
    look = dict(body=body, head=head, eye=(.95, 1), mouth=[(-10, -29), (-5, -30.5), (0, -30), (5, -30.5), (10, -28)], brow=(4, [(9, 14), (20, 18), (31, 20), (43, 17)], [.003, .008, .007, .001]))
    return puppet('puppet_hero', .2423, C, look, {'white': ('f4efe2', 1), 'navy': ('223c62', 1), 'gold': ('e8a820', 1), 'lip': ('b5503c', 1), 'jade': ('4f9a78', 1)})

def rival():
    C = dict(robe=0, trim=1, skin=2, eye=3, gold='gold', inner=1, lip='lip')
    def body(K, robe, strip, y0):
        for s in (-1, 1):                                                                        # winged shoulder plates
            for i, (l, u) in enumerate(((.20, .0), (.165, -.035))): K.tuft(('body', (1, 'gold')[i]), (s * .07, y0 + .565 + u * .6, 0), (s * (.075 + l), y0 + .60 + u, -.01), (.085, .07)[i], .32, (0, 0, 1), (s * .02, .028, 0))
        for k in range(5): a = pi + (k - 2) * .42; p = robe(a, .57, .0); K.tuft(('body', 1), p, V(sin(a) * .20, y0 + .665, cos(a) * .165), .045, .3, V(cos(a), 0, -sin(a)))     # standing collar
    def head(K, fp, hy, y0):
        L = lambda a: mix(36 - 12 * max(0, 1 - abs(a) / 14), -30, step(42, 90, abs(a))); HA = range(-180, 181, 30); K.sheet(('head', 4), [[fp(a, mix(L(a), 90, t), o) for a in HA] for t, o in ((0, .003), (.12, .020), (.4, .026), (.72, .020), (1, .012))], (0, hy, 0), 70)
        for s in (-1, 1): K.tuft(('head', 4), fp(s * 52, 38, .002), (s * .162, hy - .20, .075), .03, .5, (0, 0, 1), (s * .022, .03, .02)); K.tuft(('head', 4), fp(s * 110, 6, -.012), (s * .165, hy - .19, -.09), .05, .5, (0, 0, 1), (s * .01, 0, 0))
        K.tube(('head', 4), [(0, hy + .02, -.12), (0, hy - .09, -.15), (0, hy - .21, -.165), (0, hy - .30, -.175)], [.09, .10, .07, 0], 8, 70, True, .4, (0, 0, 1))
        # high bun in a black and gold crown, red pin and plume
        t = lambda r, y, z=-.02: [V(r * sin(a), y0 + y, r * cos(a) + z) for a in [2 * pi * k / 10 for k in range(11)]]
        K.sheet(('head', 1), [t(.055, .862), t(.062, .868), t(.056, .902), t(.045, .902)], (0, y0 + .88, -.02), 40); K.blob(('head', 4), (0, y0 + .925, -.02), (.05, .05, .05), 8, 4, (0, 1, 0))
        for k in range(-2, 3): a = k * .5; K.tuft(('head', 'gold'), (.056 * sin(a), y0 + .868, .056 * cos(a) - .02), (.074 * sin(a), y0 + (.955 if k == 0 else .925), .074 * cos(a) - .02), .017, .4, (cos(a), 0, -sin(a)))
        K.tube(('head', 5), [(-.095, y0 + .895, -.02), (.095, y0 + .915, -.02)], [.005, .009], 4); K.blob(('head', 5), (.102, y0 + .916, -.02), .015, 6, 4)
        # red mark on the brow, painted eye corners, thin black moustache and goatee
        f = [fp(a, e, .005) for a, e in ((0, 10), (3.5, 18), (0, 25), (-3.5, 18))]; K.face(('head', 5), f, (0, 0, 1), 80)
        for s in (-1, 1): K.face(('head', 5), [fp(s * a, e, .004) for a, e in ((36, 2), (44, 8), (56, 16), (46, 3))], fp(s * 45, 6) - V(0, hy, 0), 80); K.tube(('head', 3), [fp(s * 3, -19, .006), fp(s * 14, -22, .010), fp(s * 22, -36, .012)], [.005, .006, 0], 4)
        K.tuft(('head', 3), fp(0, -40, .002), fp(0, -62, .06), .018, .6)
        # folding fan, red with gold sticks, held open in the right hand
        o = V(.196, y0 + .245, .125); R = lambda a, r, z=0: o + V(-sin(rad(a)) * r, cos(rad(a)) * r, .02 + z)
        FA = [-34 + 13 * i for i in range(9)]
        for zz in (1, -1): K.sheet(('armR', 6), [[R(a, r, (.004 if i % 2 else -.004) + zz * .0045) for i, a in enumerate(FA)] for r in (.05, .172)], (o[0], o[1] + .1, o[2] + .02 - zz), 20)
        K.sheet(('armR', 'gold'), [[R(a, r, (.004 if i % 2 else -.004) + .008) for i, a in enumerate(FA)] for r in (.158, .176)], (o[0], o[1] + .1, o[2] - 1), 20); K.sheet(('armR', 'gold'), [[R(a, r, (.004 if i % 2 else -.004) - .008) for i, a in enumerate(FA)] for r in (.158, .176)], (o[0], o[1] + .1, o[2] + 1), 20)
        for a in (-34, 18, 70): K.tube(('armR', 1), [o + V(0, -.02, .015), R(a, .06), R(a, .176)], [.008, .007, .004], 4)
    look = dict(body=body, head=head, eye=(.75, 3), mouth=[(-11, -27), (-5, -29), (0, -29), (6, -28), (13, -25)], brow=(3, [(8, 9), (19, 15), (31, 22), (44, 29)], [.006, .010, .008, .001]))
    return puppet('puppet_rival', .018, C, look, {'white': ('f4efe2', 1), 'gold': ('e8a820', 1), 'lip': ('8e2f2a', 1)})

ALL = {'lion_dance': lambda: lion('lion_dance', 0, 2, 2, 0, 1, 3, 4, 5, 2), 'lion_dance_red': lambda: lion('lion_dance_red', 0, 2, 2, 0, 1, 3, 4, 5, 0),
       'dragon_dance': dragon, 'puppet_elder': elder, 'puppet_hero': hero, 'puppet_rival': rival}
if __name__ == '__main__':
    for n in sys.argv[1:] or ALL: r = ALL[n](); print('  ', {f'{a}/{b}': v for (a, b), v in r.items()})
