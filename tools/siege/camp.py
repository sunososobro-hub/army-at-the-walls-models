"""Camp and roof shapes: tent, war drum, millstone, gable roof, hip roof. Sizes and origins must stay as games/army-at-the-walls/README.md says.
<<<<<<< HEAD
The game gives tent, drum and millstone ONE colour until it loads mods/tex/<name>.webp (painted by camp_tex.py); so relief is also in shape and normals.
TEXCOORD_0: tent, war_drum, millstone point into their own picture (v = 0 top row, flipY = false); the roofs lay a tile sheet that repeats 3 x 3
(the game's own, or mods/tex/roof_tile.webp). COLOR_0 (roofs only): age, moss and dirt, multiplied with the tile sheet; linear, as in all files here.
  python3 tools/siege/camp.py [name ...]      rebuilds games/army-at-the-walls/mods/<name>.glb"""
import json, math, os, random, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbkit import Mesh
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../games/army-at-the-walls/mods')
=======
The game gives tent, drum and millstone ONE colour until it loads lowpoly/tex/<name>.webp (painted by camp_tex.py); so relief is also in shape and normals.
TEXCOORD_0: tent, war_drum, millstone point into their own picture (v = 0 top row, flipY = false); the roofs lay a tile sheet that repeats 3 x 3
(the game's own, or lowpoly/tex/roof_tile.webp). COLOR_0 (roofs only): age, moss and dirt, multiplied with the tile sheet; linear, as in all files here.
  python3 tools/siege/camp.py [name ...]      rebuilds <name>.glb at its place in styles/three-kingdoms/lowpoly"""
import json, math, os, random, struct, sys
import where
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbkit import Mesh
OUT = None
>>>>>>> origin/main
DARK = (0, -1, 0)      # a normal that faces the ground gets almost no light: openings and gaps
lerp = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))
px = lambda x, y: (x / 1024, y / 1024)
def vnoise(x, z, f, o=0.):
    """smooth noise 0..1 over a plane"""
    x, z = x * f + o + 50, z * f + 1.7 * o + 50; i, j = math.floor(x), math.floor(z); a, b = x - i, z - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); h = lambda i, j: (math.sin(i * 127.1 + j * 311.7) * 43758.5453) % 1
    return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b

def tent():
    """round army tent, 8 poles: cloth hangs between the poles and is pulled tight at them, valance, open door with tied-back flaps, guy ropes. Radius 1, height 1."""
    m = Mesh(); N, S = 8, 2; R, EAVE, WALL, TOP = .76, .82, .43, .94; off = math.pi / N; n = N * S; chord = 1 - math.cos(math.pi / N)
    rope, wood, dark = [px(170, 990)] * 9, [px(500, 990)] * 9, [px(850, 995)] * 9
    def ring(r, y, sag, ysag=0): return [((r * (1 - sag * (k % S))) * math.sin(off + 2 * math.pi * k / n), y - ysag * (k % S), (r * (1 - sag * (k % S))) * math.cos(off + 2 * math.pi * k / n)) for k in range(n + 1)]
    def rows(P, V, crease, nrm=None, skip=()):                 # the picture holds four panels, so it goes round twice
        for a, b, va, vb in zip(P, P[1:], V, V[1:]):
            for k in range(n):
                if k in skip: continue
                u = [(k % 8 + i) * 128 for i in (0, 1)]; m.poly([a[k], a[k + 1], b[k + 1], b[k]], [px(u[0], va), px(u[1], va), px(u[1], vb), px(u[0], vb)], crease, nrm)
    roof = [ring(EAVE, WALL - .005, chord, .012), ring(.64, .515, chord + .07, .022), ring(.40, .655, chord + .075, .016), ring(.19, .81, chord + .05, .008), ring(.055, TOP, chord)]
    rows(roof, [558, 440, 285, 130, 2], 24); m.poly(ring(.055, TOP, chord)[:-1], wood[:1] * n, 20)
    val = ring(EAVE + .008, WALL - .078, chord, -.020); rows([val, roof[0]], [638, 570], 40)
    door = n - 1; lo, hi = ring(R + .05, 0, chord + .02), ring(R, WALL - .02, chord)
    rows([lo, hi], [958, 650], 24, skip=(door, door - 1))
    L, T = lo[door - 1], lo[(door + 1) % n]; HL, HT = hi[door - 1], hi[(door + 1) % n]; back = lambda p: (p[0] * .72, p[1], p[2] * .72)
    m.poly([back(L), back(T), back(HT), back(HL)], dark[:4], 10, DARK); m.poly([L, back(L), back(HL), HL], dark[:4], 10, DARK); m.poly([back(T), T, HT, back(HT)], dark[:4], 10, DARK)
    mid = lerp(HL, HT, .5)
    for a, h, s in ((L, HL, 1), (T, HT, -1)):               # flaps, tied back at a third of the height
        tie = lerp(lerp(a, h, .42), lerp(L, T, .5), .16); foot = lerp(a, lerp(L, T, .5), .34); out = lambda p, d: (p[0] * (1 + d), p[1], p[2] * (1 + d))
        q = [h, out(lerp(h, mid, .8), .01), out(tie, .07), out(foot, .06), a, out(lerp(a, h, .42), .03)]; U = [px(520 + s * 4 + x, y) for x, y in ((0, 660), (110, 660), (40, 790), (70, 950), (0, 950), (0, 790))]
        for t in ((0, 5, 2), (0, 2, 1), (5, 4, 3), (5, 3, 2)): t = t if s == 1 else t[::-1]; m.poly([q[i] for i in t], [U[i] for i in t], 30)
        c = np.array(out(tie, .055)); d = np.array(lerp(L, T, .5)) - np.array(a); d /= np.linalg.norm(d); o = np.array(a) * [1, 0, 1]; o /= np.linalg.norm(o)      # the tie round the bunched flap
        b = [tuple(c - d * .055 + [0, y, 0]) for y in (-.012, .012)] + [tuple(c + d * .012 + o * .03 + [0, y, 0]) for y in (.012, -.012)]; m.poly(b[::-1] if s == 1 else b[::-1], rope[:4], 20)
    def rod(a, b, r0, r1, k, uv): i = len(m.tris); m.rod(a, b, r0, r1, k); m.tris[i:] = [(p, [px(uv[0] + 30 * j, uv[1]) for j in range(3)], c, q) for p, _, c, q in m.tris[i:]]
    rod((0, TOP - .02, 0), (0, 1, 0), .014, .008, 4, (440, 990))
    for k in range(N):                                      # ropes from each pole to its stake
        a = off + 2 * math.pi * k / N; s, c = math.sin(a), math.cos(a)
        rod((EAVE * s, WALL, EAVE * c), (.985 * s, .085, .985 * c), .0045, .0045, 3, (100, 990)); rod((.965 * s, .04, .965 * c), (.99 * s, .12, .99 * c), .008, .01, 3, (500, 990))
    return m

def war_drum():
    """barrel of 14 staves, skins turned over the edge and held by two rows of nails, two iron ring handles. Axis y, radius .42, length .55."""
    m = Mesh(); N = 56; r = lambda y: .42 - .062 * (y / .275) ** 2 - .012; circ = lambda f, u: lambda P: [f(p) for p in P]
    ys = [-.215, -.165, -.11, -.055, 0, .055, .11, .165, .215]; wob = lambda k: .975 if k % 4 == 0 else 1 + .004 * math.sin(k // 4 * 2.4)
    at = lambda q, y, k: (q * math.sin(2 * math.pi * k / N), y, q * math.cos(2 * math.pi * k / N))
    m.grid([[at(r(y) * wob(k % N), y, k) for k in range(N + 1)] for y in ys], [[px(k / N * 1024, 428 - (y + .215) / .43 * 426) for k in range(N + 1)] for y in ys], 9, True)
    for s in (-1, 1):
        n = 28; a2 = lambda q, y, k: (q * math.sin(2 * math.pi * k / n), y * s, q * math.cos(2 * math.pi * k / n)); lap = lambda k: .004 * math.sin(k * 2.7) + .003 * math.sin(k * 5.1)      # the cut edge of the hide is not straight
        side = [(r(.2) - .02, .2, 505), (r(.215) + .014, .205, 500), (r(.24) + .016, .24, 470), (r(.262) + .010, .262, 445), (r(.27) - .012, .272, 437)]
        m.grid([[a2(q, y + (lap(k % n) if i < 2 else 0), k) for k in range(n + 1)] for i, (q, y, v) in enumerate(side)], [[px(k / n * 1024, v) for k in range(n + 1)] for q, y, v in side], 35, s > 0)
        cx = 256 if s > 0 else 768; disc = [(side[-1][0], .272), (.30, .2695), (.12, .2745), (0, .275)]; P = [[a2(q, y, k) for k in range(n + 1)] for q, y in disc]
        m.grid(P, [[px(cx + p[0] / side[-1][0] * 244, 768 + p[2] / side[-1][0] * 244) for p in row] for row in P], 35, s > 0)
        for y, h in ((.222, 0), (.248, .5)):
            for k in range(28):
                a = 2 * math.pi * (k + h) / 28; c = r(y) + .014; q = np.array([math.sin(a), 0, math.cos(a)]); u = np.array([math.cos(a), 0, -math.sin(a)]); w = np.array([0, 1, 0]); o = q * c + w * y * s; e = .0135
                R = [(math.cos(j * math.pi / 2), math.sin(j * math.pi / 2)) for j in range(4)]; ring = [tuple(o + e * (i * u + j * w)) for i, j in R]; tip = tuple(o + q * .011)
                for j in range(4): i = (j + 1) % 4; m.poly([ring[j], ring[i], tip], [px(512 + 24 * R[j][0], 542 - 24 * R[j][1]), px(512 + 24 * R[i][0], 542 - 24 * R[i][1]), px(505, 535)], 80)
    i0 = len(m.tris)
    for s in (-1, 1):                                       # ring handles on the two sides
        c = np.array([0, 0, s * (r(0) + .012)]); R = .055; pts = [c + np.array([R * math.sin(t), -.045 + R * math.cos(t), s * .012]) for t in [2 * math.pi * k / 14 for k in range(15)]]
        for a, b in zip(pts, pts[1:]): m.rod(a, b, .0075, .0075, 4)
        m.box((0, .012, s * (r(0) + .006)), (.03, .03, .03)); m.lathe([(.034, r(0) - .004), (.030, r(0) + .004), (.0, r(0) + .005)] if s > 0 else [(.0, -r(0) - .005), (.030, -r(0) - .004), (.034, -r(0) + .004)], 10, 'z', caps=False)
    m.tris[i0:] = [(p, [px(488 + (abs(q[0]) * 700) % 48, 970 + (abs(q[1]) * 700) % 48) for q in p], c, k) for p, _, c, k in m.tris[i0:]]
    return m

def millstone():
    """grindstone used as a drop weight: eye, raised rim round it, ten cut grooves, worn and chipped edge. Axis y, radius .62, thickness .3."""
    m = Mesh(); N = 40; rnd = random.Random(3); chip = [1 - (rnd.random() ** 5) * .07 for _ in range(N)]; wear = [rnd.uniform(-.006, .006) for _ in range(N)]
    at = lambda r, h, k: (r * math.sin(2 * math.pi * k / N), h, r * math.cos(2 * math.pi * k / N)); hit = lambda i, k: ((i * 37 + (k % N) * 53) % 11 / 11 - .5) * .010
    side = [(.60, -.128), (.62, -.098), (.618, .0), (.62, .098), (.60, .128)]
    rows = [[at(r * chip[k % N] + (0 if r < .61 else wear[k % N] - .006 + (hit(i, k) if i == 2 else 0)), h, k) for k in range(N + 1)] for i, (r, h) in enumerate(side)]
    for q in range(4): m.grid([row[q * 10:q * 10 + 11] for row in rows], [[px(k * 102.4, 710 - h / .128 * 188) for k in range(11)] for r, h in side], 32, True)      # the rim strip of the picture goes round four times
    for s in (-1, 1):
        def y(r, k): g = k % 4 == 0 and .2 < r < .6; return s * ((.15 if r < .2 else .137 if r < .59 else .128) - (.021 if g else 0) + (hit(3 + int(r * 9), k) * .35 if .2 < r < .58 and not g else 0))
        cx = 256 if s > 0 else 768; R = [[at(r * (chip[k % N] if r > .55 else 1), y(r, k % N), k) for k in range(N + 1)] for r in (.075, .185, .205, .56, .60)]
        m.grid(R, [[px(cx + p[0] / .62 * 246, 256 + p[2] / .62 * 246) for p in row] for row in R], 18, s < 0)
    m.grid([[at(.075, h, k) for k in range(N + 1)] for h in (-.15, .15)], [[px(512, 970)] * (N + 1)] * 2, 30, False, DARK)
    return m

# ---- roofs
class Roof(Mesh):
    """Mesh with one colour per corner (display colours); self.c: function of the point"""
    def __init__(self): super().__init__(); self.cols = []; self.c = lambda p: (1, 1, 1)
    def poly(self, pts, uvs=None, crease=40, nrm=None, c=None):
        n = len(self.tris); super().poly(pts, uvs, crease, nrm); f = c or self.c
        for t in self.tris[n:]: self.cols.append([f(p) for p in t[0]])
    def build(self):
        """as in glbkit, and a colour for each vertex"""
        area = lambda t: np.cross(np.subtract(t[0][1], t[0][0]), np.subtract(t[0][2], t[0][0])); keep = [i for i, t in enumerate(self.tris) if np.linalg.norm(area(t)) > 1e-10]
        T = [self.tris[i] for i in keep]; C = [self.cols[i] for i in keep]; F = [area(t) for t in T]; U = [f / np.linalg.norm(f) for f in F]; near = {}; key = lambda p: tuple(np.round(np.array(p) * 1e4).astype(int))
        for i, t in enumerate(T):
            for p in t[0]: near.setdefault(key(p), set()).add(i)
        out, idx, V = {}, [], []
        for i, (P, UV, crease, nrm) in enumerate(T):
            for p, uv, c in zip(P, UV, C[i]):
                n = np.array(nrm, float) if nrm is not None else sum(F[j] for j in near[key(p)] if T[j][3] is None and U[i] @ U[j] >= math.cos(math.radians(crease)) - 1e-6); n = n / np.linalg.norm(n)
                c = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in np.clip(c, 0, 1)]; k = (key(p), *np.round(n, 2), *np.round(uv, 4), *np.round(c, 3))
                if k not in out: out[k] = len(V); V.append((*p, *n, *uv, *c))
                idx.append(out[k])
        return np.array(V, np.float32), np.array(idx, np.uint16)
    def save(self, path, name):
        A, I = self.build(); blob, views = b'', []
        for i, q in enumerate((A[:, :3], A[:, 3:6], A[:, 6:8], A[:, 8:], I)): b = q.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(b), 'target': 34963 if i == 4 else 34962}); blob += b + b'\0' * (-len(b) % 4)
        ac = lambda v, t, **k: {'bufferView': v, 'componentType': 5126, 'count': len(A), 'type': t, **k}
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}], 'materials': [{'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': .9}}],
             'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2, 'COLOR_0': 3}, 'indices': 4, 'material': 0}]}],
             'accessors': [ac(0, 'VEC3', min=A[:, :3].min(0).tolist(), max=A[:, :3].max(0).tolist()), ac(1, 'VEC3'), ac(2, 'VEC2'), ac(3, 'VEC3'), {'bufferView': 4, 'componentType': 5123, 'count': len(I), 'type': 'SCALAR'}], 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
        js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
        print(f'{name}: {len(I) // 3} triangles, {len(A)} vertices, box {A[:, :3].min(0).round(3)} {A[:, :3].max(0).round(3)}')
def age(p, eave):
    """tile colour at a spot: pale where the sun bleaches it, dark and green where water stays. eave: 0 ridge .. 1 eave"""
    a, b = vnoise(p[0], p[2], 5, 3), vnoise(p[0], p[2], 9, 8); k = .76 + .30 * a + .10 * b - .14 * max(0, eave - .7) / .3; g = max(0, min(1, (vnoise(p[0], p[2], 6.5, 21) + .28 * eave - .72) * 3)); c = np.array([1.0, .985, .95]) * k
    return tuple(c * (1 - .5 * g) + np.array([.62, .70, .46]) * .5 * g)
WOODC, SHADE = (.50, .40, .31), (.20, .17, .15)
flat = lambda c: (lambda p: c)

def roof_gable():
    """two sagging slopes with real thickness, a ridge with raised ends, boards on the gable ends. Base 1 x 1 at y = 0, height 1. Used for tile, thatch and planks."""
    m = Roof(); RID, TH = .90, .075; NX, NY = 4, 4
    dip = lambda x: -.028 * (1 - (2 * x) ** 2); hgt = lambda t: .045 + (RID - .045) * (t * .82 + .18 * t * t)            # the ridge of an old house hangs a little; slopes slightly hollow
    bump = lambda i, j, s: 0 if i in (0, NX) or j in (0, NY) else .022 * (vnoise(i * .9 + s * 3, j * .9, 1, 5) - .5)        # laths give way here and there
    m.c = lambda p: age(p, abs(p[2]) * 2)
    for s in (-1, 1):
        P = [[(-.5 + i / NX, hgt(j / NY) + dip(-.5 + i / NX) * j / NY + bump(i, j, s), s * .5 * (1 - j / NY)) for i in range(NX + 1)] for j in range(NY + 1)]
        U = [[(i / NX, j / NY * RID) for i in range(NX + 1)] for j in range(NY + 1)]; m.grid(P, U, 30, s < 0)
        low = [(x, y - TH, z * .985) for x, y, z in P[0]]; f = [(i / NX, .0) for i in range(NX + 1)]; g = [(i / NX, .05) for i in range(NX + 1)]
        m.grid([low, P[0]], [f, g], 20, s < 0); old, m.c = m.c, flat(SHADE); m.grid([[(x, 0.0, s * .40) for x, _, _ in P[0]], low], None, 10, s < 0, DARK); m.c = flat((.62, .55, .47))
        for e in (-1, 1):                                  # thickness of the roof seen from the gable end
            k = 0 if e < 0 else NX; A = [r[k] for r in P]; B = [(x, y - TH * 1.25, z) for x, y, z in A]; u = lambda p: (p[2] + .5, p[1])
            for j in range(NY): q = [A[j], A[j + 1], B[j + 1], B[j]]; q = q if s * e < 0 else q[::-1]; m.poly(q, [u(p) for p in q], 20)
        m.c = old
    old, m.c = m.c, lambda p: tuple(np.array((.60, .52, .43)) * (1 - .45 * max(0, p[1])))
    for e in (-1, 1):                                      # gable wall, set back under the roof
        x = e * .465; Z = [(s_ * .5 * (1 - j / NY), hgt(j / NY) - .03) for s_, js in ((1, range(1, NY + 1)), (-1, range(NY - 1, 0, -1))) for j in js]; Z = [(z, y + dip(x) * (1 - abs(z) * 2)) for z, y in Z]
        for (za, ya), (zb, yb) in zip(Z, Z[1:]): q = [(x, 0, za), (x, 0, zb), (x, yb, zb), (x, ya, za)]; m.poly(q if e > 0 else q[::-1], [(p[2] + .5, p[1]) for p in q], 20)
    m.c = lambda p: tuple(np.array((.80, .79, .76)) * (.85 + .3 * vnoise(p[0], 0, 9, 4)))
    xs = [-.5, -.44, -.2, .2, .44, .5]; top = [1, .955, .925, .925, .955, 1]; W = .026
    for s in (-1, 1): m.grid([[(x, RID - .05 + dip(x), s * W * 1.5) for x in xs], [(x, t + dip(x) * .5, s * W) for x, t in zip(xs, top)]], [[(x + .5, .0) for x in xs], [(x + .5, .06) for x in xs]], 30, s < 0)
    m.grid([[(x, t + dip(x) * .5, W) for x, t in zip(xs, top)], [(x, t + dip(x) * .5, -W) for x, t in zip(xs, top)]], [[(x + .5, .06) for x in xs], [(x + .5, .09) for x in xs]], 30, False)
    for e in (-1, 1): q = [(e * .5, RID - .05, W * 1.5), (e * .5, RID - .05, -W * 1.5), (e * .5, 1, -W), (e * .5, 1, W)]; m.poly(q if e > 0 else q[::-1], None, 20)
    return m

def roof_hip():
    """gate-tower hip roof: hollow slopes that sag a little, corners that lift, a row of round tile ends along the eaves (one per tile row of the sheet), stepped main ridge with upright end tiles, four hip ridges, rafter ends. Base +-.7071, height 1."""
    m = Roof(); C = .70711; RX = .30; RID = .86; N = 8; NY = 5; TH = .05; ROW = 1 / (.95 * 3 * 12)
    lift = lambda u: .085 * abs(u) ** 5; prof = lambda t: .07 + (RID - .07) * (.62 * t + .38 * t * t)
    def pt(side, u, t):                                    # side 0/2: long slopes (+z/-z), 1/3: ends (+x/-x); u -1..1 along the eave, t 0 eave..1 ridge
        y = prof(t) + lift(u) * (1 - t) ** 3 + (.020 * (vnoise(u * 2.2 + side * 7, t * 3, 1, 2) - .5) * (1 - u ** 4) * math.sin(math.pi * t))
        if side in (0, 2): s = 1 if side == 0 else -1; return (s * u * (C + (RX - C) * t), y, s * C * (1 - t))
        s = 1 if side == 1 else -1; return (s * (C + (RX - C) * t), y, -s * u * C * (1 - t))
    tile = lambda p: age(p, max(abs(p[0]) - .0, abs(p[2])) / C)
    for side in range(4):
        P = [[pt(side, -1 + 2 * i / N, j / NY) for i in range(N + 1)] for j in range(NY + 1)]; ax = 0 if side % 2 == 0 else 2; m.c = tile
        m.grid(P, [[(p[ax] * .95, j / NY * .72) for p in r] for j, r in enumerate(P)], 30)
        low = [(x * .985, y - TH, z * .985) for x, y, z in P[0]]; inn = [(x * .80, .02, z * .80) for x, y, z in P[0]]; m.c = flat((.42, .36, .31))
        m.grid([low, P[0]], [[(q[ax] * .95, 0) for q in low], [(q[ax] * .95, .04) for q in P[0]]], 20); m.c = flat(SHADE); m.grid([inn, low], None, 10, False, DARK)
        o = np.array(pt(side, 0, 0)) * [1, 0, 1]; o /= np.linalg.norm(o); w = np.cross([0, 1, 0], o)      # out, and along the eave
        for k in range(-23, 24):                           # half-round ends of the cover tiles
            g = k * ROW; e = np.array(pt(side, g / C * (1 if side in (0, 1) else -1) * (1 if side % 2 == 0 else -1), 0)); a = .0112; ty = .86 + .22 * ((k * 7 + side * 3) % 5) / 4 - .25 * ((k * 5 + side) % 9 == 0)
            q = [tuple(e + w * a * math.cos(t) - [0, .034 * math.sin(t), 0] + o * .003 * math.sin(t)) for t in (math.pi * i / 4 for i in range(5))]; m.poly(q[::-1], [(e[ax] * .95 + .004 * math.cos(i), .06) for i in range(5)], 20, c=flat((ty * .98, ty * .95, ty * .90)))
        for i in range(1, 18):                             # rafter ends under the eave
            u = -1 + 2 * i / 18; p = pt(side, u, 0); a = (p[0] * .965, p[1] - TH - .012, p[2] * .965); b = (p[0] * .84 if side % 2 else p[0], .045, p[2] if side % 2 else p[2] * .84); m.c = flat(tuple(v * (.85 + .3 * (i * 7 % 5) / 4) for v in WOODC)); m.rod(b, a, .0115, .0115, 3)
    m.c = lambda p: tuple(np.array((.84, .83, .80)) * (.80 + .35 * vnoise(p[0], p[2], 14, 4)))
    def bar(P, w, h, foot=.02):                            # ridge of square section following points P
        P = [np.array(p, float) for p in P]; rows = [[], [], [], []]
        for i, p in enumerate(P):
            d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; n = np.array([-d[2], 0, d[0]]); n /= np.linalg.norm(n); k = h[i]
            for r, q in zip(rows, (p + n * w * 1.25 - [0, foot, 0], p + n * w + [0, k, 0], p - n * w + [0, k, 0], p - n * w * 1.25 - [0, foot, 0])): r.append(tuple(q))
        m.grid(rows, [[(i / 3, v) for i in range(len(P))] for v in (0, .05, .08, .13)], 30, True); a = [r[0] for r in rows]; b = [r[-1] for r in rows]; m.poly(a, None, 20); m.poly(b[::-1], None, 20)
    for sx in (-1, 1):
        for sz in (-1, 1): side = 0 if sz > 0 else 2; bar([pt(side, sx * sz, t) for t in (0, .10, .102, .3, .5, .75, 1)], .013, [.075, .060, .040, .036, .036, .036, .036])      # raised end tile on each hip
    bar([(x, RID, 0) for x in (-RX - .035, -RX + .02, -.12, .12, RX - .02, RX + .035)], .026, [.045, .038, .030, .030, .038, .045], .03)       # wide lower course
    bar([(x, RID + .02, 0) for x in (-RX - .035, -RX - .01, -RX + .03, -.12, .12, RX - .03, RX + .01, RX + .035)], .015, [.12, .10, .062, .040, .040, .062, .10, .12])
    return m

if __name__ == '__main__':
<<<<<<< HEAD
    for n in sys.argv[1:] or ['tent', 'war_drum', 'millstone', 'roof_gable', 'roof_hip']: globals()[n]().save(os.path.join(OUT, n + '.glb'), n)
=======
    for n in sys.argv[1:] or ['tent', 'war_drum', 'millstone', 'roof_gable', 'roof_hip']: globals()[n]().save(where.put(n, OUT), n)
>>>>>>> origin/main
