"""The battering ram (near, far, swinging beam) and the small cart wheel, with vertex colours and the game's 2 x 2 texture atlas.
Atlas cells: 0 wood (ten boards side by side, grain along v), 1 hide (three rows of two), 3 iron (left 70%), end grain (right, top) and rope (right, below).
The game's own atlas knows only wood, hide and iron, so every spot also works with that one; tools/siege/ram_tex.py paints the matching full one.
Colours below are display colours; the file stores linear ones. A bluish grey counts as iron: weather() gives it rust and wear. Timber is greyed by weather, hides are raw (pale) or have hair left on (dark).
Front is -z. The beam slides -0.33 .. +0.77 along z under fixed ropes, so its rope bands are as wide as that travel.
  python3 tools/siege/ram.py [name ...]      rebuilds games/army-at-the-walls/mods/<name>.glb"""
import json, math, os, random, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbkit import Mesh
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../games/army-at-the-walls/mods')
WOOD, HIDE, IRON = 0, 1, 3
CELL = {WOOD: (0, .5), HIDE: (.5, .5), IRON: (.5, 0)}
W1, W2, W3, FE, RP = '#6b6052', '#574d42', '#40382f', '#34383e', '#9c9078'
CUT, RUST, BRIGHT, MUD, CRACK = '#75664f', '#6b3a20', '#a9adb2', '#77654a', '#15110d'       # sawn end, rust, struck steel, dried loess, drying crack
HIDES = ['#8f8673', '#453930', '#7d7260', '#9b927e', '#5f4b3a', '#37332f', '#857a69']
HAIR = ('#453930', '#5f4b3a', '#37332f')
GRAIN, ROPE = ((.76, .73), (1, 1)), ((.76, 0), (1, .64))      # corners inside the iron cell
hexc = lambda c: np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]) if isinstance(c, str) else np.array(c, float)
mix = lambda a, b, t: hexc(a) * (1 - t) + hexc(b) * t
V = lambda *a: np.array(a, float)
unit = lambda v: np.array(v, float) / np.linalg.norm(v)

def noise(p, f, o=0):
    """smooth value noise in space, 0..1"""
    q = np.array(p, float) * f + o; i = np.floor(q).astype(int); t = q - i; t = t * t * (3 - 2 * t); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = math.sin((i[0] + a) * 127.1 + (i[1] + b) * 311.7 + (i[2] + c) * 74.7) * 43758.5453
                r += (h - math.floor(h)) * (t[0] if a else 1 - t[0]) * (t[1] if b else 1 - t[1]) * (t[2] if c else 1 - t[2])
    return r
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))
inside = lambda box, u, v: (box[0][0] + (box[1][0] - box[0][0]) * u, box[0][1] + (box[1][1] - box[0][1]) * v)

class Paint(Mesh):
    """Mesh with a colour per corner, an atlas cell per face, and smoothing that never crosses from one part to the next"""
    def __init__(self, seed=5): super().__init__(); self.meta = []; self.n = 0; self.rnd = random.Random(seed); self.shade = lambda p: 1.0; self.wear = lambda p: 0; self.mud = lambda p: 0
    def part(self): self.n += 1; return self
    def weather(self, c, p, cell):
        """what years outside do to a bare colour at this spot"""
        if c[2] >= c[0] + .01:                               # iron: rust in patches, hammer marks, bright where it strikes
            c = mix(c * (.78 + .5 * noise(p, 13)), RUST, .8 * step(.5, .78, .65 * noise(p, 4.3, 7) + .35 * noise(p, 17, 3))); w = self.wear(p)
            c = mix(c, BRIGHT, w * step(.25, .6, noise(p, 9, 5)))
        elif cell == WOOD: g = noise(p, 1.9, 11); c = mix(c * (.8 + .42 * noise(p, 5.5)), '#7f7a72', .34 * step(.45, .8, g)); c = mix(c, '#4a3626', .3 * step(.45, .8, 1 - g))
        return mix(c, MUD, self.mud(p))
    def poly(self, pts, uvs=None, crease=40, nrm=None, c=W1, cell=WOOD, cols=None):
        if uvs is None:
            f = np.array(pts, float); a = np.cross(f[1] - f[0], f[2] - f[0]); k = int(np.argmax(abs(a))); ax = [i for i in range(3) if i != k]
            uvs = [(.35 + math.sin(p[ax[0]] * 1.7) * .32, .5 + math.sin(p[ax[1]] * 1.7) * .45) for p in pts]
        cols = cols or [c] * len(pts); o = CELL[cell]; uv = [(o[0] + .02 + .46 * min(1, max(0, u)), o[1] + .02 + .46 * min(1, max(0, v))) for u, v in uvs]
        for i in range(1, len(pts) - 1):
            self.tris.append(([pts[0], pts[i], pts[i + 1]], [uv[0], uv[i], uv[i + 1]], crease, nrm)); self.meta.append(([hexc(cols[0]), hexc(cols[i]), hexc(cols[i + 1])], self.n, cell))
    def sheet(self, P, UV, C, cell, crease=60, flip=False):
        """rows of points with a colour each"""
        for i in range(len(P) - 1):
            for j in range(len(P[0]) - 1):
                ix = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                if (i + j) % 2: ix = ix[1:] + ix[:1]
                if not flip: ix = ix[::-1]
                self.poly([P[a][b] for a, b in ix], [UV[a][b] for a, b in ix], crease, None, cell=cell, cols=[C[a][b] for a, b in ix])
    def beam(self, a, b, w, h, c=W1, up=(0, 1, 0), ch=.025, seg=1, ends=(1, 1), taper=1, crack=0):
        """squared timber from a to b, long edges chamfered and rubbed pale; every face gets one board of the wood texture"""
        self.part(); a, b = V(*a), V(*b); d = unit(b - a); s = unit(np.cross(d, up)); u = np.cross(s, d); L = np.linalg.norm(b - a); r = self.rnd; c = hexc(c) * r.uniform(.9, 1.1)
        def ring(o, k):
            x, y = w / 2 * k, h / 2 * k
            q = [(x, -y + ch), (x, y - ch), (x - ch, y), (-x + ch, y), (-x, y - ch), (-x, -y + ch), (-x + ch, -y), (x - ch, -y)] if ch else [(x, -y), (x, y), (-x, y), (-x, -y)]
            return [o + s * i + u * j for i, j in q]
        R = [ring(a + (b - a) * i / seg, 1 + (taper - 1) * i / seg) for i in range(seg + 1)]; n = len(R[0]); v1 = min(1, L / seg / 2.6 + .15); v0 = r.uniform(0, 1 - v1); B = [r.randrange(10) for _ in range(n)]
        for k in range(n):
            edge = ch and k % 2 == 1; cc = c * (1.22 if edge else 1); u0, u1 = (B[k] + .1) / 10, (B[k] + (.3 if edge else .9)) / 10
            for i in range(seg):
                va, vb = (v0, v0 + v1) if i % 2 == 0 else (v0 + v1, v0)
                self.poly([R[i][k], R[i + 1][k], R[i + 1][(k + 1) % n], R[i][(k + 1) % n]][::-1], [(u0, va), (u0, vb), (u1, vb), (u1, va)][::-1], 20, c=cc)
        for _ in range(int(crack)):                                # drying cracks: long dark slivers just above the face
            x, y, o, q = r.choice([(w, h, s, u), (w, h, -s, u), (h, w, u, s)]); z = r.uniform(.12, .5); z1 = min(.93, z + r.uniform(.9, 2.2) / L); e = r.uniform(-.24, .24) * y; t = lambda k, j: a + d * L * (z + (z1 - z) * k) + o * (x / 2 * (1 + (taper - 1) * z) + .004) + q * (e + j)
            f = [t(0, 0), t(.4, -.009), t(1, .012), t(.55, .009)]; self.part(); self.poly(f if np.cross(d, q) @ o > 0 else f[::-1], None, 20, c=CRACK, cell=IRON)
        self.part()
        for e, q, f in ((ends[0], R[0], 1), (ends[1], R[-1][::-1], 0)):
            if e: self.poly(q, [inside(GRAIN, .5 + .47 * math.cos(2 * math.pi * (i + .5) / n), .5 + .47 * math.sin(2 * math.pi * (i + .5) / n)) for i in range(n)], 20, c=mix(c, CUT, .55), cell=IRON)
    def strap(self, o, d, w, h, L, c=FE, t=.014, up=(0, 1, 0), cell=IRON):
        """band with real thickness round a timber of section w x h, centred on o, running L along d"""
        self.part(); o, d = V(*o), unit(d); s = unit(np.cross(d, up)); u = np.cross(s, d); x, y = w / 2, h / 2
        R = [[o + d * z + s * i * (x + e) + u * j * (y + e) for i, j in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for z, e in ((-L / 2, 0), (-L / 2, t), (L / 2, t), (L / 2, 0))]
        for i in range(3):
            for k in range(4): self.poly([R[i + 1][k], R[i + 1][(k + 1) % 4], R[i][(k + 1) % 4], R[i][k]], None, 20, c=hexc(c) * (1.1 if i == 1 else .8), cell=cell)
    def nail(self, p, n, r=.022, c='#5b6066'):
        self.part(); p, n = V(*p), unit(n); a = unit(np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0))); b = np.cross(n, a); q = [p + r * (a * i + b * j) for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        for i in range(4): self.poly([q[i], q[(i + 1) % 4], p + n * r * .75], None, 100, c=c, cell=IRON)
    def turn(self, prof, n, axis, at=(0, 0, 0), crease=35, c=FE, cell=IRON, wob=None, board=False, tint=None, caps=True):
        """profile [(radius, height, colour?)], low to high, turned round an axis through `at`"""
        self.part(); at = V(*at); P, C, U = [], [], []; B = [self.rnd.randrange(10) for _ in range(n)]
        for i, q in enumerate(prof):
            row = []
            for k in range(n + 1):
                a = 2 * math.pi * (k % n) / n; r = q[0] * (wob(k % n, i) if wob else 1); x, z = r * math.sin(a), r * math.cos(a); row.append(at + {'y': V(x, q[1], z), 'x': V(q[1], z, x), 'z': V(z, x, q[1])}[axis])
            P.append(row)
        for i in range(len(prof) - 1):
            cc = hexc(prof[i][2] if len(prof[i]) > 2 else c)
            for k in range(n):
                q = [P[i][k], P[i][k + 1], P[i + 1][k + 1], P[i + 1][k]]; m = tint(k, i) if tint else 1
                if board: va, vb = (.02, .98) if i % 2 == 0 else (.98, .02); uv = [((B[k] + .1) / 10, va), ((B[k] + .9) / 10, va), ((B[k] + .9) / 10, vb), ((B[k] + .1) / 10, vb)]
                else: uv = [(a / n * .7, .05 + b * .9 / len(prof)) for a, b in ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))]
                self.poly(q, uv, crease, c=cc * m, cell=cell)
        if caps:
            for e, q in ((0, P[0][:n][::-1]), (-1, P[-1][:n])):
                if prof[e][0] > 1e-6: self.poly(q, [inside(GRAIN, .5 + .47 * math.cos(2 * math.pi * k / n), .5 + .47 * math.sin(2 * math.pi * k / n)) for k in range(n)] if board else None, crease, c=prof[e][2] if len(prof[e]) > 2 else c, cell=IRON)
    def rope(self, pts, r, c=RP, n=4, close=False):
        """rope through points; the light and dark corners wind round it like twisted strands"""
        self.part(); pts = [V(*p) for p in pts]; R = []; N = len(pts); u = None
        for i, p in enumerate(pts):
            d = unit(pts[(i + 1) % N] - pts[i - 1]) if close else unit(pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)])
            if u is None: u = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0))
            u = unit(u - d * (u @ d)); v = np.cross(d, u); R.append([p + r * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * v) for k in range(n)])
        for i in range(N if close else N - 1):
            A, B = R[i], R[(i + 1) % N]
            for k in range(n):
                l = (k + 1) % n; g = lambda i, k: hexc(c) * (.62 if (i + k) % 2 else 1.08)
                q, col = [A[k], A[l], B[l], B[k]], [g(i, k), g(i, l), g(i + 1, l), g(i + 1, k)]; uv = [inside(ROPE, a, b) for a, b in ((k / n, 0), ((k + 1) / n, 0), ((k + 1) / n, 1), (k / n, 1))]
                if (i + k) % 2: q, col, uv = q[1:] + q[:1], col[1:] + col[:1], uv[1:] + uv[:1]
                self.poly(q, uv, 100, cols=col, cell=IRON)
    def build(self):
        keep = [i for i, t in enumerate(self.tris) if np.linalg.norm(np.cross(np.subtract(t[0][1], t[0][0]), np.subtract(t[0][2], t[0][0]))) > 1e-9]
        T = [self.tris[i] for i in keep]; M = [self.meta[i] for i in keep]; FN = [np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0])) for p, *_ in T]; FU = [f / np.linalg.norm(f) for f in FN]; near = {}
        key = lambda p, g: (g, *np.round(np.array(p) * 1e4).astype(int))
        for i, t in enumerate(T):
            for p in t[0]: near.setdefault(key(p, M[i][1]), set()).add(i)
        out, idx, vs = {}, [], []
        for i, (P, UV, crease, nrm) in enumerate(T):
            cs = math.cos(math.radians(crease))
            for p, uv, c in zip(P, UV, M[i][0]):
                n = unit(nrm if nrm is not None else sum(FN[j] for j in near[key(p, M[i][1])] if FU[i] @ FU[j] >= cs - 1e-6)); c = np.clip(self.weather(c, p, M[i][2]) * 1.12 * self.shade(np.array(p)), 0, 1)
                lin = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); k = (*np.round(np.array(p) * 1e4).astype(int), *np.round(n, 2), *np.round(uv, 4), *np.round(lin, 3))
                if k not in out: out[k] = len(vs); vs.append((*p, *n, *uv, *lin))
                idx.append(out[k])
        return np.array(vs, np.float32), np.array(idx, np.uint16)
    def save(self, path, name, mat=None):
        A, I = self.build(); parts = [A[:, :3], A[:, 3:6], A[:, 6:8], A[:, 8:], I]; views, off, blob = [], 0, b''
        for i, q in enumerate(parts): b = q.tobytes(); views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), 'target': 34963 if i == 4 else 34962}); b += b'\0' * (-len(b) % 4); blob += b; off += len(b)
        ac = lambda v, t, **k: {'bufferView': v, 'componentType': 5126, 'count': len(A), 'type': t, **k}
        m = {'name': mat, 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 1}} if mat else {'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': .9}}
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege', 'copyright': 'CC BY 4.0, Army at the Walls by sunososobro-hub'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}], 'materials': [m],
             'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2, 'COLOR_0': 3}, 'indices': 4, 'material': 0}]}],
             'accessors': [ac(0, 'VEC3', min=A[:, :3].min(0).tolist(), max=A[:, :3].max(0).tolist()), ac(1, 'VEC3'), ac(2, 'VEC2'), ac(3, 'VEC3'), {'bufferView': 4, 'componentType': 5123, 'count': len(I), 'type': 'SCALAR'}], 'bufferViews': views, 'buffers': [{'byteLength': off}]}
        js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + off) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', off, b'BIN\0') + blob)
        print(f'{name}: {len(I) // 3} triangles, {len(A)} vertices, box {A[:, :3].min(0).round(3)} {A[:, :3].max(0).round(3)}')

def wheel(m, r, at, hub, rim, spokes, both, clamps=5):
    """spoked wheel, axle along x: five felloes held by iron clamps, iron tyre, tapered spokes, turned hub with iron bands. hub, rim: half widths. both: -1/1 = detail only on that side, 0 = on both"""
    N, ox = 20, at[0]; m.part(); lay = [(-rim * .82, r * .775), (-rim * .82, r * .955), (-rim, r), (rim, r), (rim * .82, r * .955), (rim * .82, r * .775)]; tone = [m.rnd.uniform(.86, 1.16) for _ in range(5)]
    pt = lambda x, q, a: V(ox + x, at[1] + q * math.cos(a), at[2] + q * math.sin(a))
    for i in range(6):
        (xa, ra), (xb, rb) = lay[i], lay[(i + 1) % 6]
        for k in range(N):
            a, b = 2 * math.pi * k / N, 2 * math.pi * (k + 1) / N; fe = i in (1, 2, 3); f = k // 4; bd = (f * 2 + .1) / 10; g = k % 4 / 4
            m.poly([pt(xa, ra, a), pt(xa, ra, b), pt(xb, rb, b), pt(xb, rb, a)][::-1], None if fe else [(bd, g), (bd, g + .25), (bd + .08, g + .25), (bd + .08, g)][::-1], 30, c=hexc(FE) * (1.15 if i == 2 else .85) if fe else hexc(W2) * tone[f] * (.7 if i == 5 else 1), cell=IRON if fe else WOOD)
    sides = (-1, 1) if both == 0 else (both,)
    for s in sides:                                         # clamps over the joints between felloes
        for k in range(clamps):
            a = 2 * math.pi * k / 5; t = V(0, -math.sin(a), math.cos(a)); o = pt(0, 0, 0); q = V(0, math.cos(a), math.sin(a)); m.part(); x = V(s, 0, 0) * rim
            A = [o + q * r * i + t * r * j * .085 + x * .8 for i, j in ((.80, -1), (.80, 1), (.935, 1), (.935, -1))]; B = [o + (p - o) * V(1, 1, 1) + V(s * .014, 0, 0) for p in A]
            if s > 0: A, B = A[::-1], B[::-1]
            for i in range(4): m.poly([A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]], None, 20, c=FE, cell=IRON)
            m.poly(B, None, 20, c=hexc(FE) * 1.2, cell=IRON)
    for k in range(spokes):
        a = 2 * math.pi * (k + .5) / spokes; q = V(0, math.cos(a), math.sin(a)); o = V(*at); m.beam(o + q * r * .17, o + q * r * .80, .075, .058, mix(W1, W2, .4), up=np.cross(q, (1, 0, 0)), ch=0, ends=(0, 0), taper=.72)
    h, R = hub, r * .245; prof = [(R * .62, -h * .96, FE), (R * .7, -h * .72, W2), (R, -h * .36, W1), (R, h * .36, W2), (R * .7, h * .72, FE), (R * .62, h * .96, FE)]
    m.turn(prof, 10 if both == 0 else 8, 'x', at, 40, cell=IRON)
    for s in sides:
        e = V(ox + s * h * .96, at[1], at[2]); m.beam(e - V(s * .01, 0, 0), e + V(s * h * .04, 0, 0), R * .7, R * .7, W3, ch=0, ends=(1, 1))

def wheel_55():
    m = Paint(2); m.mud = lambda p: .55 * step(.44, .56, math.hypot(p[1], p[2])) * noise(p, 5, 2); wheel(m, .56, (0, 0, 0), .2, .068, 10, 0); return m

def ram_beam():
    """one trunk, adzed to ten faces, iron-shod nose, rope bands where the slings rub"""
    m = Paint(9); N = 10; w = [m.rnd.uniform(.965, 1.03) for _ in range(N * 9)]; t = [m.rnd.uniform(.82, 1.12) for _ in range(N)]
    rad = lambda z: .31 - (z + 4.7) / 9.6 * .035
    m.turn([(rad(z), z, '#5c554c') for z in (-4.5, -2.6, -.2, 2.2, 4.86)] + [(rad(4.9) - .02, 4.9, CUT)], N, 'z', crease=15, cell=WOOD, wob=lambda k, i: w[k + min(i, 4) * 2], board=True, tint=lambda k, i: t[k])
    f, b, d = '#383c42', '#464b52', '#262a2f'                # nose: sleeve, two raised hoops, blunt forged point
    m.turn([(.0, -5.7, b), (.11, -5.665, b), (.27, -5.36, f), (.335, -5.2, d), (.358, -5.2, b), (.358, -5.08, d), (.335, -5.08, f), (.335, -4.62, d), (.355, -4.62, b), (.352, -4.5, d), (.30, -4.5, d)], 12, 'z', crease=28, caps=False)
    m.wear = lambda p: step(-5.2, -5.5, p[2]) * .9 + .25 * step(.345, .356, math.hypot(p[0], p[1])) * (p[2] < -4.4)      # the point is beaten bright, hoops rubbed
    for k in range(12):                                     # bright gouges from the gate's iron studs
        a, t, l, w = k * 2.4 + m.rnd.uniform(-.4, .4), m.rnd.uniform(.2, .7), m.rnd.uniform(.05, .11), m.rnd.uniform(.006, .012); P0, P1 = V(.11, -5.665, 0), V(.27, -5.36, 0); o = V(0, 0, 0)
        def at(t, a): q = P0 + (P1 - P0) * t; h = math.pi / 6; e = (a % h) - h / 2; q0 = q[0] * math.cos(h / 2) / math.cos(e); return V(q0 * math.sin(a), q0 * math.cos(a), q[1]) + unit(V(math.sin(a) * .305, math.cos(a) * .305, -.16)) * .005
        u, v = l / .35, w / .2; q = [at(t - u, a - v), at(t, a + v * 1.6), at(t + u, a + v), at(t, a - v * .4)]; f = np.cross(q[1] - q[0], q[2] - q[0]); m.part(); m.poly(q if f @ V(math.sin(a), math.cos(a), -.5) > 0 else q[::-1], None, 20, c='#c9ccce' if k % 3 else '#1c1d1f', cell=IRON)
    for z, n in ((-4.95, 6), (-4.75, 6)):
        for k in range(n):
            a = 2 * math.pi * (k + .5 + (.5 if z > -4.9 else 0)) / n; q = V(math.cos(a), math.sin(a), 0); m.nail(q * .328 + V(0, 0, z), q, .032)
    for k in range(4):                                      # straps nailed back along the trunk
        a = math.pi / 4 + k * math.pi / 2; q = V(math.cos(a), math.sin(a), 0); m.beam(q * .312 + V(0, 0, -4.5), q * .305 + V(0, 0, -3.62), .085, .03, FE, up=q, ch=0, ends=(0, 1))
        for z in (-4.25, -3.75): m.nail(q * .326 + V(0, 0, z), q, .022)
    for z in (-3.55, .1, 1.45, 4.45): r = rad(z); m.turn([(r * .96, z - .055, d), (r + .016, z - .05, b), (r + .016, z + .05, d), (r * .96, z + .055)], N, 'z', crease=30, caps=False)
    for z0, z1 in ((-3.42, -2.2), (1.78, 2.98)):            # wound rope
        n = 9; p = []
        for i in range(n): z = z0 + (z1 - z0) * i / (n - 1); p.append((rad(z) + (.022 if i % 2 else .004), z, mix(RP, W2, .25 if i % 2 else .5)))
        m.turn([(rad(z0) - .02, z0 - .01, W2)] + p[1:-1] + [(rad(z1) - .02, z1 + .01, W2)], N, 'z', crease=100, caps=False, tint=lambda k, i: 1.06 if (k + i) % 2 else .92)
    return m

EAVE, RISE, HALF = 2.25, 1.6, 4.45
def slope(s, z, v, up=0):
    """hide stretched over rafters 1.64 m apart: it hangs between them and between eave and ridge"""
    b = .5 - .5 * math.cos((z + 4.1) / 1.64 * 2 * math.pi); n = unit((s * RISE, EAVE, 0)); y = 2.86 + RISE * v - math.sin(max(0, min(1, v)) * math.pi) * (.05 + .085 * b) - (.03 * b if v < .3 else 0)
    return V(s * EAVE * (1 - v), y, z) + n * up

def hide_uv(r):
    """one of the six painted hides, either way round; the rows stay clear of the seams in the game's own texture"""
    v0, v1 = r.choice([(.01, .26), (.32, .64), (.70, .99)]); u0 = r.choice([0, .5]); f, g = r.random() < .5, r.random() < .5
    return lambda u, v: (u0 + .015 + .47 * (1 - u if f else u), v0 + (v1 - v0) * (1 - v if g else v))

def arrows(m, start, r, hair, n=2):
    """holes punched through the hide just added (torn pale lip, dark middle); a few keep a snapped shaft"""
    T = [t[0] for t in m.tris[start:]]; r.shuffle(T); k = 0
    for A, B, C in T:
        w = unit(np.cross(B - A, C - A)); o = (A + B + C) / 3; a = unit(B - A); b = np.cross(w, a)
        if k >= n or min(np.linalg.norm(B - A), np.linalg.norm(C - A), np.linalg.norm(C - B)) < .2: continue
        for R, up, col in ((.044, .004, '#6e6250' if hair else '#a2967d'), (.03, .007, CRACK)):
            m.part(); m.poly([o + w * up + (a * math.cos(q) * (1.35 if i % 2 else .8) + b * math.sin(q)) * R * r.uniform(.8, 1.2) for i, q in enumerate(np.arange(4) * math.pi / 2 + .5)], None, 20, c=col, cell=IRON)
        if r.random() < .22:
            d = unit(w + V(0, .5, r.uniform(-.3, .3))); e = o + d * r.uniform(.12, .24); m.part(); q = [a * math.cos(i * 2.094) + b * math.sin(i * 2.094) for i in range(3)]
            for i in range(3): j = (i + 1) % 3; m.poly([o + q[i] * .011, o + q[j] * .011, e + q[j] * .011, e + q[i] * .011], None, 100, c='#8a7859', cell=WOOD)
        k += 1

def ram_near():
    m = Paint(21); r = m.rnd
    for s in (-1, 1):
        x = s * 1.65; m.beam((x, .95, -4.3), (x, .95, 4.3), .3, .32, W1, seg=4, ch=.03, crack=5)
        for z in (-3.7, -1.2, 1.2, 3.7): m.beam((x, 1.1, z), (x, 2.82, z), .24, .24, W1, up=(0, 0, 1), ends=(0, 0), crack=1)
        m.beam((x, 2.9, -4.1), (x, 2.9, 4.1), .26, .22, W2, seg=3, ch=.025)
        for a, b in ((-3.6, -1.3), (1.3, 3.6)):
            for p, q in ((a, b), (b, a)): m.beam((x, 1.15, p), (x, 2.82, q), .11, .12, W2, ch=0, ends=(0, 0))
        for z in (-3.7, 3.7):                               # iron on the corner joints
            m.strap((x, 1.24, z), (0, 1, 0), .24, .24, .09, up=(0, 0, 1)); m.strap((x, 2.66, z), (0, 1, 0), .24, .24, .09, up=(0, 0, 1)); m.strap((x, .95, z * 1.13), (0, 0, 1), .3, .32, .1)
            for y in (.88, 1.02): m.nail((s * 1.814, y, z * 1.13), (s, 0, 0), .026)
        for z in (-3.9, -2.9, -1.2, 1.2, 2.9, 3.9): m.beam((s * 1.78, .95, z), (s * 1.9, .95, z), .13, .15, W2, ch=0, ends=(s < 0, s > 0))      # tenons through the sill
        for z in (-3.9, 3.9): m.beam((s * 1.845, .83, z), (s * 1.845, 1.07, z), .05, .035, CUT, up=(1, 0, 0), ch=0)       # and their wedges
    for z in (-3.9, -2.9, -1.2, 1.2, 2.9, 3.9): m.beam((-1.52, .95, z), (1.52, .95, z), .24, .22, W2, up=(0, 1, 0), ch=.02 if abs(z) > 3 else 0, ends=(0, 0), crack=abs(z) > 3)
    for z in (-3.7, -2.6, 0, 2.6, 3.7): m.beam((-1.62, 3.02, z), (1.62, 3.02, z), .22, .22, W2, ch=.02 if abs(z) > 3 else 0)
    for z in (-3.7, 3.7): m.beam((0, 3.12, z), (0, 4.24, z), .17, .17, W2, up=(0, 0, 1), ch=0, ends=(0, 0))
    for z in (-2.9, 2.9):
        m.beam((-1.9, .66, z), (1.9, .66, z), .16, .16, W3, ch=0, ends=(0, 0))
        for s in (-1, 1): m.beam((s * 1.65, .8, z - .17), (s * 1.65, .8, z + .17), .2, .12, W3, ch=0); wheel(m, .662, (s * 2, .665, z), .19, .085, 10, s)
    for k in range(6):                                      # rafters; the end pairs cross above the ridge
        z = -4.1 + k * 1.64; end = k in (0, 5)
        for s in (-1, 1):
            a, b = V(s * 2.14, 2.70, z + s * .055), V(0, 4.19, z + s * .055); q = b + unit(b - a) * (.36 if end else .02); m.beam(a, q, .1, .13, W2, ch=.02 if end else 0, ends=(1, end))
    for s in (-1, 1):
        zs = [-HALF + 2 * HALF * i / 11 for i in range(12)]; vs = (0, .3, .65, 1); m.part()
        vs = (0, .5, 1); P = [[slope(s, z, v) for z in zs] for v in vs]; U = [[(i / 11, v) for i in range(12)] for v in vs]
        m.sheet([[p - V(0, .03, 0) for p in q] for q in P], U, [['#33261b'] * 12 for _ in vs], HIDE, flip=s > 0)
        for row, (v0, v1) in enumerate(((-.035, .55), (.44, .985))):
            for k in range(5):                              # raw ox hides, overlapping like big shingles
                wd = 2 * HALF / 5; hi = (k + row) % 2; zc = -HALF + wd * (k + .5); half = wd / 2 + (.10 if hi else .02); z0, z1 = max(-HALF - .05, zc - half), min(HALF + .05, zc + half); c0 = HIDES[(k * 2 + row * 3 + 4 * (s > 0)) % 7]; hair = c0 in HAIR; c = hexc(c0) * r.uniform(.92, 1.1)
                nu, nv = 6, 3; off = .02 + .03 * hi + .065 * row; J = [[r.uniform(-1, 1) for _ in range(nu + 1)] for _ in range(nv + 1)]; uv = hide_uv(r); run = [r.uniform(0, 1) for _ in range(nu + 1)]; P, C, U = [], [], []; at0 = len(m.tris)
                for j in range(nv + 1):
                    a, b, cc = [], [], []
                    for i in range(nu + 1):
                        g, h = i / nu, j / nv; e = abs(2 * g - 1); z = z0 + (z1 - z0) * g; v = v0 + (v1 - v0) * h
                        if j == 0: v += .05 * e ** 4 + .034 * J[j][i]                              # rounded, ragged lower edge
                        if i in (0, nu) and -4.3 < z < 4.3: z += .05 * J[j][i] - (.05 if j == 0 else 0) * (1 if g > .5 else -1)
                        rim = i in (0, nu) or j == 0; a.append(slope(s, z, v, off + (0 if rim else .012 * J[j][i]))); b.append(uv(g, h))
                        q = a[-1]; wet = step(.35, .9, run[i] * (1 - .55 * h) + .35 * (noise(q, 2.3, 4) - .5)); x = mix(c * (.86 + .34 * noise(q, 3.1, 9)), '#3f3427', .5 * wet); x = mix(x, '#b3a88f', (.0 if hair else .45) * step(.55, .8, noise(q, 1.4, 21)) * (1 - wet)); cc.append(x * (.68 if rim else 1))
                    P.append(a); C.append(cc); U.append(b)
                m.part(); m.sheet(P, U, C, HIDE, flip=s < 0); arrows(m, at0, r, hair, 1 + r.randrange(2)); n = unit((s * RISE, EAVE, 0)); edge = [P[0]]
                if hi: edge = [[q[0] for q in P[::-1]] + P[0][1:] + [q[-1] for q in P[1:]]]
                for E in edge:                              # cut edge of the hide
                    D = [p - n * (off + .005) for p in E]; m.part(); m.sheet([D, E], [[(i / len(E), .1) for i in range(len(E))], [(i / len(E), .13) for i in range(len(E))]], [['#1f1a15'] * len(E), ['#6d6252' if hair else '#a99d84'] * len(E)], HIDE, flip=s < 0)
                for i in (1, 5): p = (P[0][i] + P[1][i] * .16) / 1.16; m.nail(p, n, .03, '#6d737a')
        for k in range(5):                                  # hanging side curtains of the same hide, in folds
            z0 = -4.2 + k * 1.72; drop = 1.22 + .28 * ((k * 37) % 5) / 5; nu = 8; P, C, U = [], [], []; c0 = HIDES[(k * 3 + 2 * (s > 0)) % 7]; c = hexc(c0) * r.uniform(.8, .95); ph = r.random(); uv = hide_uv(r); fold = [r.uniform(.35, 1.25) for _ in range(nu + 1)]; at0 = len(m.tris)
            for j in range(4):
                h = j / 3; a, b, cc = [], [], []
                for i in range(nu + 1):
                    g = i / nu; f = 1 if i % 2 else -1; a.append(V(s * (2.25 + (.018 + .035 * h) * f * fold[i]), 2.84 - drop * h * (1 - .07 * math.sin(g * 7 + ph * 6)), z0 + 1.62 * g + .02 * h * math.sin(i * 2.3 + k))); b.append(uv(g, 1 - h)); q = a[-1]; x = c * (1.1 if f > 0 else 1.1 - .42 * min(1, fold[i])) * (.84 + .36 * noise(q, 2.7, 9)); tide = h - .55 - .3 * noise(q, 1.7, 13); x = mix(x, '#3a3024', .55 * step(0, .12, tide)); x = mix(x, '#b0a48a', .3 * step(-.16, -.04, tide) * (1 - step(-.02, .06, tide))); cc.append(x)
                P.append(a); C.append(cc); U.append(b)
            m.part(); m.sheet(P, U, C, HIDE, 50, flip=s > 0); arrows(m, at0, r, c0 in HAIR, 1 + k % 2); P, U = P[::3], U[::3]; m.part(); m.sheet([[p - V(s * .03, 0, 0) for p in q] for q in P], U, [['#2e2820'] * (nu + 1) for _ in P], HIDE, 50, flip=s < 0)
    m.part(); w = [r.uniform(.93, 1.05) for _ in range(40)]     # ridge pole, lashed down over the hides
    m.turn([(.115, -4.5, CUT), (.125, -4.48, W2), (.12, -1.5, W2), (.125, 1.5, W2), (.125, 4.48, W2), (.115, 4.5, CUT)], 7, 'z', (0, 4.43, 0), 20, cell=WOOD, wob=lambda k, i: w[k + i * 5], board=True)
    for z in (-3.28, -1.64, 0, 1.64, 3.28):
        for d in (-.045, .045): m.rope([(.142 * math.sin(a), 4.43 + .142 * math.cos(a), z + d + .02 * math.sin(a)) for a in np.linspace(-2.2, 2.2, 5)], .032, n=3)
        for s in (-1, 1): p = slope(s, z, .955, .11); m.rope([(s * .115, 4.38, z), p, slope(s, z + .04, .87, .12)], .03, n=3)
    for z in (-2.6, 2.6):                                   # slings: over the tie beam, down, round the ram
        for s in (-1, 1): m.strap((s * .42, 3.02, z), (1, 0, 0), .24, .24, .15, RP, .035, up=(0, 1, 0)); m.rope([V(s * .42, 2.9, z) * (1 - t) + V(s * .335, 2.24, z) * t + V(0, 0, .012 * (-1) ** i) for i, t in enumerate(np.linspace(0, 1, 5))], .038, n=3)
        m.rope([(.365 * math.sin(a), 2.2 + .365 * math.cos(a), z) for a in np.linspace(math.pi * .47, math.pi * 1.53, 8)], .038, n=3)
    def shade(p):                                           # daylight fades under the roof, mud climbs the lower frame
        k = 1 - .2 * max(0, min(1, (1.25 - p[1]) / 1.25)); inside = abs(p[0]) < 2.15 and p[1] < slope(1, p[2], 1 - min(1, abs(p[0]) / EAVE))[1] - .02
        return k * (1 - .45 * max(0, min(1, (4.5 - abs(p[2])) / 2.2)) * (max(0, min(1, (p[1] - .7) / .8))) if inside else 1)
    m.shade = shade; m.mud = lambda p: .7 * step(1.25, .1, p[1]) * (.35 + .65 * noise(p, 4, 2)); return m

def ram_far():
    """same outline and tones in under 300 triangles"""
    m = Paint(4)
    for s in (-1, 1):
        m.beam((s * 1.65, .95, -4.3), (s * 1.65, .95, 4.3), .3, .32, W1, ch=0)
        for z in (-3.7, 3.7): m.beam((s * 1.65, 1.1, z), (s * 1.65, 2.95, z), .24, .24, W2, up=(0, 0, 1), ch=0, ends=(0, 0))
        zs = [-HALF + 2 * HALF * i / 5 for i in range(6)]; vs = (0, .5, 1)
        for j in range(2):
            for k in range(5):
                q = [slope(s, z, v, .04) for z, v in ((zs[k], vs[j]), (zs[k + 1], vs[j]), (zs[k + 1], vs[j + 1]), (zs[k], vs[j + 1]))]; q = [V(p[0], 2.9 + RISE * v - (.09 if v == .5 else 0), p[2]) for p, v in zip(q, (vs[j], vs[j], vs[j + 1], vs[j + 1]))]
                m.part(); m.poly(q if s < 0 else q[::-1], [(k / 5, 0), (k / 5 + .2, 0), (k / 5 + .2, .5), (k / 5, .5)] if s < 0 else [(k / 5, .5), (k / 5 + .2, .5), (k / 5 + .2, 0), (k / 5, 0)], 30, c=mix(HIDES[(k * 2 + j * 3 + 4 * (s > 0)) % 7], '#6a5f4e', .2), cell=HIDE)
        q = [(s * EAVE, 2.86, -HALF), (s * EAVE, 2.86, HALF), (0, 4.4, HALF), (0, 4.4, -HALF)]; m.part(); m.poly(q if s > 0 else q[::-1], None, 20, c='#241a12', cell=HIDE)
        for k in range(5):
            z0 = -4.2 + k * 1.72; d = 1.22 + .28 * ((k * 37) % 5) / 5; q = [(s * EAVE, 2.86, z0), (s * EAVE, 2.86, z0 + 1.62), (s * EAVE, 2.86 - d, z0 + 1.62), (s * EAVE, 2.86 - d, z0)]
            m.part(); m.poly(q if s > 0 else q[::-1], None, 20, c=hexc(HIDES[(k * 3 + 2 * (s > 0)) % 7]) * .75, cell=HIDE); m.part(); m.poly([(s * 2.23, y, z) for _, y, z in (q[::-1] if s > 0 else q)], None, 20, c='#2e2218', cell=HIDE)
        for z in (-2.9, 2.9):
            n = 10; ring = lambda x: [V(x, .665 + .665 * math.cos(2 * math.pi * k / n), z + .665 * math.sin(2 * math.pi * k / n)) for k in range(n)]; a, b = ring(s * 1.9), ring(s * 2.1); m.part()
            for k in range(n): q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]; m.poly(q if s < 0 else q[::-1], None, 30, c=hexc(FE) * .6, cell=IRON)
            m.poly(b[::-1] if s < 0 else b, None, 20, c=hexc(W3) * .55, cell=IRON)
    for z in (-3.7, 3.7): m.beam((-1.6, 3.02, z), (1.6, 3.02, z), .22, .22, W2, ch=0, ends=(0, 0))
    m.beam((0, 4.4, -HALF), (0, 4.4, HALF), .23, .23, W2, ch=0); return m

if __name__ == '__main__':
    for n in sys.argv[1:] or ['ram_near', 'ram_beam', 'ram_far', 'wheel_55']: globals()[n]().save(os.path.join(OUT, n + '.glb'), n, 'Paint' if n == 'wheel_55' else None)
