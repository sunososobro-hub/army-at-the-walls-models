"""Ditch bridge (deck, rail) and the two arrow covers (mantlet = big hand shield, screen = hide curtain on the bridge front).
Origins, facing and outer sizes must stay: the deck top people walk on is y <= .175, the enemy side of both covers is -z.
TEXCOORD_0 of deck, rail and screen points into the game's 2 x 2 atlas (ART.tex): wood = 10 upright planks with the grain along v, hide, iron; TEXCOORD_1
<<<<<<< HEAD
points into mods/tex/bridge_kit.webp (same use: multiplied by the vertex colours). `mantlet`: TEXCOORD_0 points into mods/tex/mantlet.webp; until the
game loads that picture it draws the shield in ONE colour, so stains and holes are also in the normals. cover_tex.py paints both pictures.
Shapes of the covers are a reconstruction (推測).
  python3 tools/siege/cover.py [name ...]      rebuilds games/army-at-the-walls/mods/<name>.glb"""
=======
points into lowpoly/tex/bridge_kit.webp (same use: multiplied by the vertex colours). `mantlet`: TEXCOORD_0 points into lowpoly/tex/mantlet.webp; until the
game loads that picture it draws the shield in ONE colour, so stains and holes are also in the normals. cover_tex.py paints both pictures.
Shapes of the covers are a reconstruction (推測).
  python3 tools/siege/cover.py [name ...]      rebuilds <name>.glb at its place in styles/three-kingdoms/lowpoly"""
>>>>>>> origin/main
import json, math, os, random, struct, sys
import where
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbkit import Mesh
OUT = None
DOWN = (0, -1, 0)                                           # normal that gets almost no light: gaps and cracks
WOOD, WOOD_D, WORN, IRON, ROPE = (.170, .108, .062), (.085, .052, .030), (.235, .165, .100), (.060, .055, .052), (.300, .220, .120)
LOESS = (.330, .245, .150)
# rectangles in the pictures, pixels from the top left: x0, y0, x1, y1
KIT = {**{'plank%d' % k: (0, 80 * k, 1024, 80 * k + 80) for k in range(7)}, 'rope': (0, 560, 1024, 592), 'iron': (0, 592, 512, 624), 'end': (512, 592, 768, 624), 'mud': (768, 592, 1024, 624), 'hide0': (0, 624, 512, 1024), 'hide1': (512, 624, 1024, 1024)}
SHIELD = {'front': (0, 0, 512, 782), 'back': (512, 0, 1024, 782), **{'plank%d' % k: (0, 782 + 48 * k, 1024, 830 + 48 * k) for k in range(4)}, 'rope': (0, 974, 1024, 1000), 'iron': (0, 1000, 1024, 1024)}
BOARDS = [-.62, -.44, -.215, -.02, .215, .40, .62]           # joints of the shield boards
BOARD_HOLES = [(-.53, .013, .33, 0), (-.34, .012, .14, 1), (-.30, .015, .72, 0), (-.11, .013, .42, 0), (.09, .015, .20, 1), (.14, .012, -.30, 0), (.30, .014, .47, 0), (.52, .013, .16, 1), (-.52, .012, -.28, 1), (.33, .012, -.42, 0), (-.13, .012, -.45, 0), (.49, .015, .78, 0)]      # x, radius, y, broken shaft left in
HIDE_HOLES = [[(.22, .42, .017), (.47, .30, .014), (.63, .62, .018), (.36, .70, .013)], [(.20, .55, .016), (.44, .36, .018), (.70, .28, .014), (.82, .60, .017), (.55, .72, .013)]]      # u, v from the top, radius in m
def spot(box, u, v): return ((box[0] + 1.5 + (box[2] - box[0] - 3) * min(1, max(0, u))) / 1024, (box[1] + 1.5 + (box[3] - box[1] - 3) * min(1, max(0, v))) / 1024)
mul = lambda c, k: tuple(v * k for v in c)
mix = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))
V = lambda *a: np.array(a, float)

def tile(col, row, u, v): return (.5 * col + .02 + .46 * min(1, max(0, u)), .5 * row + .02 + .46 * min(1, max(0, v)))
def grain(strip, a, b):                                     # a 0..1 across one plank of the wood picture, b 0..1 along the grain
    return tuple((.5 * (strip + .10 + .80 * min(1, max(0, a))) / 10, .5 + .01 + .48 * min(1, max(0, b))))
iron = lambda u, v: tile(1, 0, u, v)
hide = lambda u, v: tile(1, 1, u, .37 + .31 * v)            # between the two sewn lines of the hide picture

class CMesh(Mesh):
    """Mesh with one colour per corner. self.c: a colour, or a function of the point"""
    def __init__(self): super().__init__(); self.c = WOOD; self.cols = []; self.t2 = None; self.kind = 'iron'; self.uv2 = []; self.R = KIT
    def poly(self, pts, uvs=None, crease=40, nrm=None):
        n = len(self.tris); super().poly([tuple(map(float, p)) for p in pts], uvs, crease, nrm)
        for t in self.tris[n:]: self.cols.append([self.c(p) if callable(self.c) else self.c for p in t[0]]); self.uv2.append([self.t2(p, uv) if self.t2 else self.cell(uv) for p, uv in zip(t[0], t[1])])
    def cell(self, uv):
        """place in the full picture for a place in the game's atlas"""
        if uv[0] < .5 and uv[1] > .5: n = sum(k.startswith('plank') for k in self.R); s = min(9, int(uv[0] * 20)); return spot(self.R['plank%d' % (s % n)], (uv[1] - .51) / .48, (uv[0] * 20 - s - .1) / .8)
        return spot(self.R[self.kind], (uv[0] * 6) % 1 if self.kind == 'rope' else uv[0] * 2 - 1, uv[1] * 2)
    def build(self):
        P = np.array([t[0] for t in self.tris]); fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ln = np.linalg.norm(fn, axis=1); keep = [i for i in range(len(P)) if ln[i] > 1e-9]
        near, key = {}, lambda p: tuple(np.round(np.array(p) * 1e4).astype(int)); un = fn / np.maximum(ln, 1e-12)[:, None]
        for i in keep:
            for p in P[i]: near.setdefault(key(p), set()).add(i)
        out, idx, vs = {}, [], []
        for i in keep:
            _, uv, crease, nrm = self.tris[i]; uv2 = self.uv2[i]; c = math.cos(math.radians(min(crease, 179)))
            for p, t, col, t2 in zip(P[i], uv, self.cols[i], uv2):
                n = V(*(nrm(p) if callable(nrm) else nrm)) if nrm is not None else sum(fn[j] for j in near[key(p)] if self.tris[j][3] is None and un[i] @ un[j] >= c - 1e-6)
                n = n / np.linalg.norm(n); k = (key(p), tuple(np.round(n, 2)), tuple(np.round(t, 4)), tuple(np.round(col, 3)), tuple(np.round(t2, 4)))
                if k not in out: out[k] = len(vs); vs.append((*p, *n, *col, *(t2 if self.R is SHIELD else t), *t2))
                idx.append(out[k])
        return np.array(vs, np.float32), np.array(idx, np.uint16)
    def save(self, path, name):
        v, I = self.build(); parts = [v[:, a:b].tobytes() for a, b in ((0, 3), (3, 6), (6, 9), (9, 11), (11, 13))[:4 if self.R is SHIELD else 5]] + [I.tobytes()]; views, off = [], 0; q = len(parts) - 1
        for i, b in enumerate(parts): views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), 'target': 34963 if i == q else 34962}); parts[i] = b + b'\0' * (-len(b) % 4); off += len(parts[i])
        A = lambda i, t, **k: {'bufferView': i, 'componentType': 5126, 'count': len(v), 'type': t, **k}; lo, hi = v[:, :3].min(0), v[:, :3].max(0)
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}],
             'materials': [{'name': 'Paint', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 1}}],
             'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2, 'TEXCOORD_0': 3, **({'TEXCOORD_1': 4} if q == 5 else {})}, 'indices': q, 'material': 0}]}],
             'accessors': [A(0, 'VEC3', min=lo.tolist(), max=hi.tolist()), A(1, 'VEC3'), A(2, 'VEC3'), A(3, 'VEC2'), *([A(4, 'VEC2')] if q == 5 else []), {'bufferView': q, 'componentType': 5123, 'count': len(I), 'type': 'SCALAR'}],
             'bufferViews': views, 'buffers': [{'byteLength': off}]}
        js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + off) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', off, b'BIN\0') + b''.join(parts))
        print(f'{name}: {len(I) // 3} triangles, {len(v)} vertices, box {lo.round(3)} {hi.round(3)}')

    # ---- parts
    def beam(self, a, b, w, t, up, rnd, ch=0, faces='lrtbse', uv=None, seg=1, bow=0):
        """squared timber from a to b; w across, t along `up`; ch: chamfer on the two upper edges; faces: left right top bottom start end"""
        a, b, up = V(*a), V(*b), V(*up); d = b - a; L = np.linalg.norm(d); d /= L; s = np.cross(up, d); s /= np.linalg.norm(s); up = np.cross(d, s); st, o = rnd.randrange(10), rnd.random() * max(0, 1 - L / 2.4)
        sec = [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2 - ch), (w / 2 - ch, t / 2), (-w / 2 + ch, t / 2), (-w / 2, t / 2 - ch)] if ch else [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)]
        kind = 'brtttl' if ch else 'brtl'; n = len(sec)
        ring = lambda k: [a + d * L * k / seg + s * x + up * (y + bow * math.sin(math.pi * k / seg)) for x, y in sec]
        R = [ring(k) for k in range(seg + 1)]; f = uv or grain
        for i in range(n):
            if kind[i] not in faces: continue
            for k in range(seg): q = [R[k][i], R[k][(i + 1) % n], R[k + 1][(i + 1) % n], R[k + 1][i]]; v0, v1 = o + L * k / seg / 2.4, o + L * (k + 1) / seg / 2.4; g = (lambda x, y: iron(x, y)) if uv else (lambda x, y: grain(st, x, y)); self.poly(q, [g(0, v0), g(1, v0), g(1, v1), g(0, v1)], 50)
        end = [(grain(st, .5 + x / w * .5, .5 + y / w * .1) if not uv else iron(.5, .5)) for x, y in sec]
        if 'e' in faces: self.poly(R[-1], end, 20)
        if 's' in faces: self.poly(R[0][::-1], end[::-1], 20)
    def log(self, pts, r, n, strip, caps=True, uv=None):
        """round pole through pts, radius r (number or list)"""
        pts = [V(*p) for p in pts]; r = r if isinstance(r, (list, tuple)) else [r] * len(pts); R = []; acc = 0; us = []
        d0 = pts[-1] - pts[0]; ref = V(0, 1, 0) if abs(d0[1]) < .8 * np.linalg.norm(d0) else V(0, 0, 1)
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.cross(ref, d); u /= np.linalg.norm(u); w = np.cross(d, u)
            R.append([p + r[i] * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * w) for k in range(n + 1)]); acc += 0 if i == 0 else np.linalg.norm(p - pts[i - 1]); us.append(acc)
        g = (lambda a, b: iron(a, b)) if uv else (lambda a, b: grain(strip, abs(2 * a - 1), b))
        for i in range(len(pts) - 1):
            for k in range(n): t0, t1 = us[i] / max(2.4, acc), us[i + 1] / max(2.4, acc); self.poly([R[i][k], R[i][k + 1], R[i + 1][k + 1], R[i + 1][k]], [g(k / n, t0), g((k + 1) / n, t0), g((k + 1) / n, t1), g(k / n, t1)], 75)
        if caps: self.poly(R[-1][:n], [g(.3, .5)] * n, 20); self.poly(R[0][:n][::-1], [g(.3, .5)] * n, 20)
    def wrap(self, loop, axis, w, turns=2, lift=0, tilt=(0, 0, 0), skip=()):
        """rope turns lying round a closed outline (counter-clockwise seen from +axis); w: rope width; lift: a ridge that makes each turn round; tilt: leans the turns"""
        loop = [V(*p) for p in loop]; self.kind = 'rope'; ax = V(*axis); mid = sum(loop) / len(loop); n = len(loop)
        for t in range(turns):
            o = (t - (turns - 1) / 2) * w; row = []
            for e, out in ((-w / 2, 0), (0, lift), (w / 2, 0)) if lift else ((-w * .46, 0), (w * .46, 0)): row.append([p + ax * (o + e + (p - mid) @ V(*tilt)) + (p - mid) / np.linalg.norm(p - mid) * out for i, p in enumerate(loop)])
            for r0, r1 in zip(row, row[1:]):
                for i in range(n):
                    if i in skip: continue
                    k = (i + 1) % n; self.poly([r0[i], r0[k], r1[k], r1[i]], [iron(.2 + .1 * i, .05), iron(.3 + .1 * i, .05), iron(.3 + .1 * i, .95), iron(.2 + .1 * i, .95)], 80)
        self.kind = 'iron'
    def nail(self, p, n, r, h=0, turn=0):
        """iron nail head: a small square, or a low pyramid when h > 0"""
        p, n = V(*p), V(*n); u = np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u); q = [p + r * (math.cos(turn + k * math.pi / 2) * u + math.sin(turn + k * math.pi / 2) * w) for k in range(4)]; c = self.c; self.c = IRON
        if h: [self.poly([q[k], q[(k + 1) % 4], p + n * h], [iron(.4, .4)] * 3, 30) for k in range(4)]
        else: self.poly(q, [iron(.4, .4)] * 4, 20)
        self.c = c

def bridge_deck_23():
    """hewn planks of uneven width, height and length over three beams; cross beams under them tied on with rope; trodden pale and muddy down the middle"""
    m = CMesh(); rnd = random.Random(23); HL = 11.5; SX = (-1.19, 0, 1.19); W = 1.8
    m.c = WOOD_D
    for x in SX:
        z0 = -HL
        for z1 in (2.2 * x + 1, HL): m.beam((x + rnd.uniform(-.015, .015), -.045, z0), (x + rnd.uniform(-.015, .015), -.045, z1), .26, .29, (0, 1, 0), rnd, faces='lrb' + ('s' if z0 == -HL else '') + ('e' if z1 == HL else '')); z0 = z1
    zs = [-HL + 1 + 2.8 * k for k in range(8)]
    for z in zs:
        y = -.24; m.c = mul(WOOD_D, rnd.uniform(.85, 1.2)); m.beam((-1.9, y, z + rnd.uniform(-.05, .05)), (1.9, y, z + rnd.uniform(-.05, .05)), .2, .14, (0, 1, 0), rnd)
        m.c = lambda p: mul(ROPE, 1.2)
        for s in (-1, 1):                                  # rope round cross beam and outer beam
            x = s * 1.385; m.wrap([(x, -.166, z + .122), (x, -.166, z - .122), (x, -.309, z - .122), (x, -.309, z + .122)], (1, 0, 0), .075, 1)
            for d in (-.115, .115): q = [(s * 1.336, .09, z + d - .035), (s * 1.336, .09, z + d + .035), (s * 1.345, -.2, z + d + .035), (s * 1.345, -.2, z + d - .035)]; m.poly(q if s > 0 else q[::-1], [iron(.3, .3)] * 4, 20)
    z, odd = -HL, 0
    while z < HL - .02:
        w = rnd.choice((.33, .4, .45, .5, .56)) * rnd.uniform(.94, 1.06); w = min(w, HL - z); w = w if HL - z - w > .2 else HL - z
        g = rnd.uniform(.008, .03); z0, z1 = z + (g / 2 if z > -HL else 0), z + w - (g / 2 if z + w < HL - .01 else 0); z += w
        n = odd; top = rnd.uniform(.150, .166); tl, tr, sk = rnd.uniform(-.006, .006), rnd.uniform(-.006, .006), rnd.uniform(-.007, .007); xl, xr = -W * rnd.uniform(.945, 1), W * rnd.uniform(.945, 1); odd += 1
        if odd in (9, 31): xr *= .86                       # two planks broken off short
        if odd in (20, 43): xl *= .90
        new = odd in (14, 31, 37); st = rnd.randrange(10); vo = rnd.random() * .2; b = .014
        base = mul((.34, .235, .135), rnd.uniform(.9, 1.05)) if new else mul(((.150, .084, .046), (.200, .196, .186), (.090, .060, .040), (.200, .128, .070), (.128, .126, .120), (.062, .046, .034))[(odd * 5 + rnd.randrange(3)) % 6], rnd.uniform(.85, 1.2))      # red, silvered, wet, plain, grey, dark boards
        grime = {k: rnd.uniform(0, .45 if new else .85) * (1 if abs(k) == 1 else .25) for k in (-2, -1, 1, 2)}; age = {k: rnd.uniform(.78, 1.2) for k in grime}
        def col(p, base=base, grime=grime, age=age):              # dried loess in the two wheel ruts, a different amount on every board
            k = (1 if abs(p[0]) < 1.2 else 2) * (1 if p[0] > 0 else -1); c = mix(mul(base, age[k]), LOESS, grime[k])
            return mul(c, .38 if p[1] < .13 else 1)
        m.c = col; xs = [xl, -.75, .75, xr]; h = lambda x: top + (tl if x < 0 else tr) * abs(x) / W; e = lambda z_, x: z_ + sk * x / W
        jl, jr = rnd.uniform(-.03, .03), rnd.uniform(-.03, .03); X = lambda x, side: x + (jl if x == xl else jr if x == xr else 0) * side
        uv = lambda x, a: grain(st, a, vo + (.55 * (-.75 - x) / 1.05 if x < -.75 else .74 - .55 * (x - .75) / 1.05 if x > .75 else .74 * (x + .75) / 1.5))
        k2 = KIT['plank%d' % rnd.randrange(7)]; fu, fv = rnd.random() < .5, rnd.random() < .5; along = lambda x: .5 + (-x if fu else x) / 3.6; zc = z0; zw = z1 - z0
        m.t2 = lambda p, uv: spot(k2, along(p[0]), (1 - (p[2] - zc) / zw) if fv else (p[2] - zc) / zw)
        for a, c in zip(xs, xs[1:]): m.poly([(X(a, -1), h(a), e(z0 + b, a)), (X(a, 1), h(a), e(z1 - b, a)), (X(c, 1), h(c), e(z1 - b, c)), (X(c, -1), h(c), e(z0 + b, c))], [uv(a, .08), uv(a, .92), uv(c, .92), uv(c, .08)], 25)
        for s, zz in ((1, z1), (-1, z0)):
            q = [(X(xl, s), h(xl), e(zz - s * b, xl)), (X(xl, s), h(xl) - b, e(zz, xl)), (X(xr, s), h(xr) - b, e(zz, xr)), (X(xr, s), h(xr), e(zz - s * b, xr))]; t = [uv(xl, .92), uv(xl, 1), uv(xr, 1), uv(xr, .92)]; m.poly(q if s > 0 else q[::-1], t if s > 0 else t[::-1], 50)
            if (s > 0 and z1 > HL - .02) or (s < 0 and z0 < -HL + .01): q = [q[1], (X(xl, s), .085, e(zz, xl)), (X(xr, s), .085, e(zz, xr)), q[2]]; t = [uv(xl, .0), uv(xl, .5), uv(xr, .5), uv(xr, 0)]; m.poly(q if s > 0 else q[::-1], t if s > 0 else t[::-1], 50)
        m.t2 = None; m.kind = 'end'
        for s, x in ((1, xr), (-1, xl)): q = [(X(x, 1), .085, e(z1, x)), (X(x, -1), .085, e(z0, x)), (X(x, -1), h(x), e(z0, x)), (X(x, 1), h(x), e(z1, x))]; m.poly(q if s > 0 else q[::-1], [grain(st, k, v) for k, v in ((1, .1), (0, .1), (0, .14), (1, .14))][::s], 20)
        m.kind = 'iron'
        if z < HL - .02:                                       # one dark strip closes the joint to the next plank
            m.c = (.012, .009, .007); q = [(-1.52, .118, z - .03), (-1.52, .118, z + .03), (1.52, .118, z + .03), (1.52, .118, z - .03)]; m.poly(q, [grain(st, .5, .5)] * 4, 20, DOWN)
        for x in (SX[0], SX[2]): zz = (z0 + z1) / 2 + rnd.uniform(-.3, .3) * (z1 - z0); m.nail((x + rnd.uniform(-.05, .05), h(x) + .0025, zz), (0, 1, 0), .021, 0, rnd.random())
        w = z1 - z0; flat = lambda x, zz, up=.003: (x, h(x) + up, zz); m.c = (.016, .011, .008)
        if n % 5 != 2:                                         # drying crack, open at one end or in the middle of the board
            x = rnd.choice((xl + .03, xr - .9, rnd.uniform(-1.2, .3))); L = rnd.uniform(.45, 1.0); zz = z0 + w * rnd.uniform(.25, .75); m.poly([flat(x, zz - .006), flat(x + L * .3, zz + .010), flat(min(x + L, xr - .02), zz + rnd.uniform(-.01, .01))], [grain(st, .5, .5)] * 3, 20)
        if n % 4 == 1:                                         # arrow hole, split along the grain
            x = rnd.uniform(-1.4, 1.4); zz = z0 + w * rnd.uniform(.3, .7); m.poly([flat(x - .055, zz), flat(x, zz + .012), flat(x + .065, zz), flat(x, zz - .012)], [grain(st, .5, .5)] * 4, 20)
        if n % 7 in (0, 3) and not new and w > .3:             # wet sole prints of the men who hauled it
            m.c = mul(mix(base, (.10, .072, .045), .35), .74); x = rnd.uniform(-.5, .5); zz = (z0 + z1) / 2; a = rnd.uniform(-.35, .35); T = lambda u, v: flat(x + u * math.cos(a) - v * math.sin(a), zz + u * math.sin(a) + v * math.cos(a), .0035)
            m.kind = 'mud'; m.poly([T(*q) for q in ((-.030, -.120), (-.032, -.045), (.030, -.045), (.030, -.120))], [grain(st, .5, .5)] * 4, 20); m.poly([T(*q) for q in ((-.036, -.030), (-.046, .06), (-.014, .130), (.032, .115), (.040, .0))], [grain(st, .5, .5)] * 5, 20); m.kind = 'iron'
    m.poly([(0, .175, 2), (.02, .165, 2.02), (-.02, .165, 2.02)], [grain(0, .5, .5)] * 3)   # one splinter keeps the outer size
    return m

def bridge_rail_23():
    """peeled poles: a top and a lower rail in overlapping lengths, tied to posts"""
    m = CMesh(); rnd = random.Random(5); HL = 11.5; PZ = [-HL + .3 + 2.3 * k for k in range(10)]
    wob = lambda k, a: rnd.uniform(-a, a)
    for y, r, n, cuts, c in ((.245, .044, 6, (-HL, -3.0, 4.1, HL), WOOD), (-.05, .034, 5, (-HL, .7, HL), mul(WOOD, .8))):
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            a -= .14 if i else 0; b += .14 if b < HL else 0; k = 2; tone = mul(((.205, .150, .098), (.150, .128, .104), (.185, .115, .062))[(i + (n == 5)) % 3], rnd.uniform(.9, 1.15) * (1 if n == 6 else .75)); m.c = (lambda p, t=tone: mix(t, (.36, .27, .175), .6) if p[1] > .26 else mul(t, .62) if p[1] < y - .02 else t); f = i % 2; dx = .012 if f else -.012
            m.log([(dx + (wob(0, .006) if 0 < t < k else 0), y + (wob(0, .012) if 0 < t < k else (-.008 if f else 0)), a + (b - a) * t / k) for t in range(k + 1)], [r, r * .93, r * .84][::1 if f else -1], n, rnd.randrange(10))
    for j, z in enumerate(PZ):
        m.c = lambda p, k=rnd.uniform(.8, 1.15): mix(mul(WOOD, k * 1.1), (.24, .18, .11), .75) if p[1] < -.2 else mul(WOOD, k * 1.15); t = .29 if j in (3,) else rnd.uniform(.272, .287); x = 0
        n = 5; m.log([(x, -.29, z), (x + wob(0, .004), t, z + wob(0, .012))], [.05, .043], n, rnd.randrange(10), caps=False); q = [(x + .043 * math.cos(2 * math.pi * k / 5), t - .004, z + .043 * math.sin(2 * math.pi * k / 5)) for k in range(5)]; m.poly(q[::-1], [grain(3, .5, .5)] * 5, 20)
        m.c = mul((.36, .275, .160), rnd.uniform(.8, 1.15))
        for y, sl in ((.235, .75), (-.05, -.6)): 
            for q in ((sl, -sl) if y > 0 else (sl,)): m.wrap([(.059, y, z - .055), (-.059, y, z - .055), (-.059, y, z + .055), (.059, y, z + .055)], (0, 1, 0), .030, 1, tilt=(0, 0, q), skip=() if y > 0 else (0, 2))
    return m

def mantlet():
    """the big shield (櫓): six thick hewn boards, cracked and worn, battens nailed through; behind it two uprights, two tied grips and a folded prop frame"""
    m = CMesh(); m.R = SHIELD; rnd = random.Random(8); m.c = (.16, .10, .055); E = BOARDS; tops = [.90, .935, .95, .93, .945, .895]; F, B = -.045, .012; ch = .013
    face = lambda side: lambda p, uv: spot(SHIELD[side], (p[0] + .625) / 1.25, (.96 - p[1]) / 1.91)
    blot = [(rnd.uniform(-.6, .6), rnd.uniform(-.75, .9), rnd.uniform(.12, .3), rnd.uniform(-1.3, 1.0)) for _ in range(16)]
    stain = lambda p: sum(k * math.exp(-((p[0] - x) ** 2 * 2.5 + (p[1] - y) ** 2) / r ** 2) for x, y, r, k in blot)      # leans the shading: up is lighter, down is darker
    for i in range(6):
        m.t2 = face('front'); a, b = E[i] + (.005 if i else 0), E[i + 1] - .005; T = tops[i]; bot = -.947 + (0 if i == 2 else rnd.uniform(0, .03)); f = F + rnd.uniform(-.006, .008); ys = [bot] + [-.92 + 1.8 * (k + 1 + rnd.uniform(-.3, .3)) / 6 for k in range(5)] + [T]; st = rnd.randrange(10); sl = rnd.uniform(-.02, .02) if 0 < i < 5 else (.05 if i == 0 else -.05)
        def pt(x, y, z): return (x, y + (sl * (x - (a + b) / 2) / (b - a) if y > T - .04 else 0), z)
        mid = a + (b - a) * rnd.uniform(.35, .65); rows = []                               # facets left by the adze
        for y in ys: w = lambda: rnd.uniform(-.005, .004) if y not in (bot, T) else 0; rows.append([pt(a, y, f + ch), pt(a + ch + w() * .6, y, f + w()), pt(mid + 3 * w(), y, f + w() - .004), pt(b - ch - w() * .6, y, f + w()), pt(b, y, f + ch)])
        uv = [[grain(st, (p[0] - a) / (b - a), .5 + p[1] * .4) for p in r] for r in rows]; n0 = len(m.tris); m.grid(rows, uv, 4); bias = (.55, .10, .80, .30, .0, .65)[i]                    # hewn front
        for k in range(n0, len(m.tris)):                   # this side stands in the shade: only sky light tells the boards apart, so each leans its shading up by its own amount
            q, t, c, _ = m.tris[k]; n = np.cross(V(*q[1]) - V(*q[0]), V(*q[2]) - V(*q[0])); n /= np.linalg.norm(n)
            if n[2] < -.95: m.tris[k] = (q, t, c, lambda p, n=n, bias=bias: (n[0], bias + n[1] * 5 + 1.1 * stain(p) - 1.6 * max(0, (-.55 - p[1]) / .4), n[2]))
        hi, lo = rows[-1], rows[0]; m.poly([hi[4], hi[3], hi[2], hi[1], hi[0], pt(a, T, B), pt(b, T, B)], [grain(st, .5, .5)] * 7, 20)
        for x, s in ((a, -1), (b, 1)): q = [pt(x, bot, f + ch), pt(x, T, f + ch), pt(x, T, B), pt(x, bot, B)]; m.poly(q if s > 0 else q[::-1], [grain(st, .5, .5)] * 4, 20)
        m.t2 = face('back'); L = [bot, -.52 + rnd.uniform(-.08, .08), T]
        for y0, y1 in zip(L, L[1:]): m.poly([pt(a, y0, B), pt(b, y0, B), pt(b, y1, B), pt(a, y1, B)], [grain(st, .5, .5)] * 4, 20, lambda p, bias=bias: (.6 * stain(p), bias * 1.3 - .5 + 1.1 * stain(p) - (1.6 if p[1] < -.8 else 0), 1))
        m.t2 = face('front')
        m.poly([lo[0], lo[1], lo[3], lo[4], pt(b, bot, B), pt(a, bot, B)], [grain(st, .5, .5)] * 6, 20)
        x = a + (b - a) * rnd.choice((.28, .72)); up = False; y0, y1 = (T, T - rnd.uniform(.2, .38)) if up else (bot, bot + rnd.uniform(.18, .34)); z = f - .007 if not up else f - .004; w = .007; tip = (x + .012, y1, z)   # drying crack from one end
        q = [(x - w, y0, z + (.012 if up else 0)), (x + w, y0, z + (.012 if up else 0)), tip]; m.poly(q if up else q[::-1], [grain(st, .5, .5)] * 3, 20, DOWN)
    for x, r, y, stub in BOARD_HOLES:                      # arrow holes, split along the grain
        zz = F - .0125; m.poly([(x - r * .8, y, zz), (x, y + r * 3.2, zz), (x + r * .8, y, zz), (x, y - r * 3.8, zz)], [grain(0, .5, .5)] * 4, 20, DOWN)
    m.t2 = face('back')                                    # behind: joints, drying cracks, three points that came through
    for x in E[1:-1]: m.poly([(x - .005, -.92, B + .0012), (x + .005, -.92, B + .0012), (x + .004, .89, B + .0012), (x - .004, .89, B + .0012)], [grain(0, .5, .5)] * 4, 20, DOWN)
    for i in range(6): x = E[i] + (E[i + 1] - E[i]) * rnd.uniform(.3, .7); y = rnd.choice((.90, -.93)); m.poly([(x, y * .99, B + .0015), (x + (.011 if y < 0 else -.011), y * .99, B + .0015), (x + rnd.uniform(-.02, .02), y - math.copysign(rnd.uniform(.35, .75), y), B + .0015)], [grain(0, .5, .5)] * 3, 20, DOWN)
    for x, r, y, stub in [q for q in BOARD_HOLES if q[1] > .0142]: m.poly([(x - r * .7, y, B + .0015), (x, y - r * 2.6, B + .0015), (x + r * .7, y, B + .0015), (x, y + r * 2.6, B + .0015)], [grain(0, .5, .5)] * 4, 20, DOWN)
    m.t2 = None
    for y, w in ((.60, .085), (-.02, .075), (-.66, .09)):  # front battens and their nails
        d = rnd.uniform(-.012, .012); m.beam((-.625, y + d, -.052), (.625, y - d, -.052), w, .034, (0, 0, -1), rnd, ch=.006)
        for i in range(6):
            for k in ((-1, 1) if y != -.02 else (.4 - .8 * (i % 2),)): m.nail((E[i] + (E[i + 1] - E[i]) * (.5 + .2 * k) + rnd.uniform(-.012, .012), y + k * w * .2 + rnd.uniform(-.006, .006), -.0668), (0, 0, -1), .016, .007, rnd.random())
    U = .36
    for y in (.62, -.62): m.beam((-.56, y, .027), (.56, y + .01, .027), .09, .032, (0, 0, 1), rnd, ch=.008, faces='lrtse')
    for s in (-1, 1): m.beam((s * U, -.90, .042), (s * U, .84, .042), .075, .062, (0, 0, 1), rnd, ch=.012, faces='lrtse')
    for y in (.24, -.12):                                  # two grips, worn thinner in the middle, tied to the uprights
        m.log([(-U - .07, y, .086), (-.14, y + .004, .084), (.14, y + .004, .084), (U + .07, y, .086)], [.020, .0165, .0165, .020], 8, 2)
        for s in (-1, 1):
            x = s * U; a, d = .046, .024; m.wrap([(x + a, y - d, .02), (x + a, y - d, .086), (x, y - d, .1055), (x - a, y - d, .086), (x - a, y - d, .02)][::-1], (0, 1, 0), .024, 1, .005, (.5, 0, 0), skip=(4,)); m.wrap([(x + a, y + d, .02), (x + a, y + d, .086), (x, y + d, .1055), (x - a, y + d, .086), (x - a, y + d, .02)][::-1], (0, 1, 0), .024, 1, .005, (-.5, 0, 0), skip=(4,))
    for s in (-1, 1):                                      # prop legs: turn on a pin through a cleat, folded flat, iron shoe
        m.beam((s * .235, .50, .035), (s * .235, .66, .035), .06, .062, (0, 0, 1), rnd, ch=.01, faces='lrtse'); m.log([(s * .185, .575, .085), (s * .285, .575, .085)], .011, 6, 1)
        m.log([(s * .20, .60, .068), (s * .16, -.25, .062), (s * .11, -.80, .062)], [.022, .021, .018], 7, 4); m.log([(s * .11, -.78, .062), (s * .102, -.90, .062)], [.022, .006], 7, 0, uv=1)
    m.log([(-.185, -.42, .070), (.185, -.42, .070)], .015, 6, 5)
    for s in (-1, 1): x = s * .148; m.wrap([(x + .028, -.42, .045), (x + .028, -.42, .085), (x - .028, -.42, .085), (x - .028, -.42, .045)][::-1], (0, 1, 0), .015, 3, .003, skip=(3,))
    for x in E[1:-1]: m.poly([(x - .02, -.93, B - .002), (x - .02, .90, B - .002), (x + .02, .90, B - .002), (x + .02, -.93, B - .002)], [grain(0, .5, .5)] * 4, 20, DOWN)   # no light through the joints
    return m

def screen():
    """board front of the bridge with raw hides hung over it: rope loops and iron hooks on a pole, folds, uneven lower edge, mud; battens and push bar behind"""
    m = CMesh(); rnd = random.Random(31); HW, H = 1.9, 1.0987; N = 9; bw = 2 * HW / N; P = 1.0
    for k in range(N):                                     # boards
        a, b = -HW + k * bw + rnd.uniform(.004, .016), -HW + (k + 1) * bw - rnd.uniform(.004, .016); lo = -H * (1 if k == 4 else rnd.uniform(.93, .99)); hi = rnd.uniform(.90, .96); t = rnd.uniform(.75, 1.15); wd = ((.19, .125, .072), (.185, .165, .138), (.130, .086, .054), (.225, .150, .085))[(k * 3 + 1) % 4]
        m.c = lambda p, t=t, wd=wd: mix(mul(wd, t), mul(LOESS, .8), .7) if p[1] < -.8 else mul(wd, t); m.beam(((a + b) / 2, lo, .0), ((a + b) / 2 + rnd.uniform(-.006, .006), hi, .0), b - a, rnd.uniform(.07, .09), (0, 0, 1), rnd, faces='lrtbse')
    for y, w in ((.62, .15), (-.62, .17)):                 # battens behind, nailed
        m.c = mul(WOOD_D, 1.25); m.beam((-1.95, y - .01, .068), (1.95, y + .01, .068), w, .06, (0, 0, 1), rnd, ch=.012)
        for k in range(N): x = -HW + (k + .5) * bw; s = 1 if k % 2 else -1; m.nail((x + s * .06, y + s * .03, .0985), (0, 0, 1), .021, .009, rnd.random())
    for s in (-1, 1):                                      # upright posts carry the pole; push bar tied to them
        m.c = WOOD; m.beam((s * 1.42, -1.0, .09), (s * 1.42, 1.0987, .09), .11, .06, (0, 0, 1), rnd, ch=.012)
        m.c = mul(ROPE, .8); x = s * 1.42; m.wrap([(x + .062, -.02, .055), (x + .062, -.02, .118), (x - .062, -.02, .118), (x - .062, -.02, .055)][::-1], (0, 1, 0), .04, 2, .004, skip=(3,))
    m.c = mul(WORN, .8); m.log([(-1.6, -.02, .098), (0, -.035, .096), (1.6, -.02, .098)], .030, 7, 6)
    m.c = WOOD; pole = lambda x: .985 - .012 * math.cos(x * 1.1); PZ = -.052; m.log([(x, pole(x), PZ) for x in (-1.93, -.9, .9, 1.93)], [.047, .044, .042, .046], 8, 7)
    # two hides side by side, the right one lapping over the left
    hooks = []
    for (x0, x1, z0, c0, sd, side) in ((-1.86, .12, -.066, (.250, .125, .060), 1, -1), (-.10, 1.86, -.066, (.62, .50, .345), 5, 1)):
        r = random.Random(sd); nx, ny = 14, 6; hk = [x0 + .07 + (x1 - x0 - .14) * k / 4 for k in range(5)]; ph = r.random() * 6; a, b, c = (r.uniform(0, 6) for _ in range(3))
        low = lambda u: -.70 + .05 * math.sin(u * 5 + a) + .03 * math.sin(u * 13 + b) - .13 * math.exp(-((u - .13) / .07) ** 2) - .11 * math.exp(-((u - .87) / .07) ** 2)      # leg flaps
        G = []
        for j in range(ny + 1):
            for i in range(nx + 1):
                u, v = i / nx, j / ny; x = x0 + (x1 - x0) * u + (.018 * math.sin(v * 5 + ph) if i in (0, nx) else 0); near = min(1, min(abs(x - h) for h in hk) / ((x1 - x0) / 8)); top = .885 - .075 * near ** 1.5; y = top + (low(u) - top) * v
                f = abs(math.sin(x * 5.6 + ph + .7 * math.sin(v * 2.6 + x * 2))) ** 1.4 * .8 + .2 * r.random()                                                  # upright folds, sharp in the valleys
                g = max(0, 1 - abs(v - .16 - .16 * (1 - near)) / .12) * (1 - .3 * near); f = max(f, g * .9); z = z0 - .012 - .078 * f * (.55 + .45 * v)
                if side < 0 and x > -.17: z, f = max(z, -.086), min(f, .4)
                if side > 0 and x < .19: z = min(z, -.104)
                G.append(((x, y, max(-.157, z)), f, v))
        Pn = [[G[j * (nx + 1) + i][0] for i in range(nx + 1)] for j in range(ny + 1)]; shade = {tuple(np.round(q[0], 5)): q[1:] for q in G}; spots = [(r.uniform(x0, x1), r.uniform(-.5, .8), r.uniform(.15, .35)) for _ in range(5)]
        def col(p, c0=c0, shade=shade, spots=spots):
            f, v = shade.get(tuple(np.round(p, 5)), (0, 1)); c = c0
            for sx, sy, sr in spots: c = mix(c, (.40, .23, .12) if c0[0] < .4 else (.40, .27, .16), .75 * max(0, 1 - math.hypot(p[0] - sx, p[1] - sy) / sr))
            return mul(mix(c, LOESS, .8 * max(0, v - .6) / .4), .34 + .95 * f)
        m.c = col; h2 = KIT['hide1' if side > 0 else 'hide0']; m.t2 = lambda p, uv, x0=x0, x1=x1, h2=h2: spot(h2, (p[0] - x0) / (x1 - x0), (.89 - p[1]) / 1.75); m.grid(Pn, [[hide((p[0] - x0) / (x1 - x0), .5 + p[1] * .45) for p in row] for row in Pn], 120, True)
        bk = lambda p: (p[0], p[1] + .004, -.042); m.c = lambda p, c0=c0: mul(c0, .7 if p[2] < -.05 else .3); g = lambda e: [[hide(.5, .5)] * len(e)] * 2                                                # thickness of the rim
        e = Pn[-1]; m.grid([e, [bk(p) for p in e]], g(e), 60, True); i = 0; e = [row[0 if side > 0 else 0] for row in Pn]; m.grid([e, [bk(p) for p in e]], g(e), 60, True)
        if side > 0: e = [row[nx] for row in Pn]; m.grid([e, [bk(p) for p in e]], g(e), 60, False)
        m.c = (.010, .007, .005)
        for u, v, hr in HIDE_HOLES[side > 0]:                  # arrow holes in the hide, torn downwards; laid on the triangle they sit in
            hx, hy = x0 + (x1 - x0) * u, .89 - 1.75 * v
            for i, j in ((i, j) for j in range(ny) for i in range(nx)):
                for tri in ((Pn[j][i], Pn[j][i + 1], Pn[j + 1][i + 1]), (Pn[j][i], Pn[j + 1][i + 1], Pn[j + 1][i])):
                    A, B, C = (V(*q) for q in tri); M = np.array([[B[0] - A[0], C[0] - A[0]], [B[1] - A[1], C[1] - A[1]]])
                    if abs(np.linalg.det(M)) < 1e-9: continue
                    w = np.linalg.solve(M, [hx - A[0], hy - A[1]])
                    if min(*w, 1 - w.sum()) < 0: continue
                    g = np.linalg.solve(M.T, [B[2] - A[2], C[2] - A[2]]); at = lambda dx, dy: (hx + dx, hy + dy, A[2] + g[0] * (hx + dx - A[0]) + g[1] * (hy + dy - A[1]) - .005)
                    m.poly([at(-hr, 0), at(0, hr), at(hr, 0), at(0, -hr * 2.4)], [hide(.5, .5)] * 4, 20, DOWN)
        m.t2 = None
        hooks += [(h, min(Pn[0], key=lambda p: abs(p[0] - h))[2]) for h in (hk if side > 0 else hk[:4])]
    for x, z in hooks:                                     # rope round the pole, hook through the hide
        y = pole(x); a = .053; m.c = ROPE; m.wrap([(x, y + a * math.sin(t), PZ + a * math.cos(t)) for t in [2 * math.pi * k / 6 for k in range(6)]][::-1], (1, 0, 0), .034, 1)
        m.c = IRON; zf = z - .012; h = [(y - .04, -.104), (y - .10, min(zf, -.106)), (y - .15, zf), (y - .165, z + .004)]
        for (ya, za), (yb, zb) in zip(h, h[1:]): m.poly([(x - .011, ya, za), (x + .011, ya, za), (x + .011, yb, zb), (x - .011, yb, zb)], [iron(.5, .5)] * 4, 60)
    return m

if __name__ == '__main__':
    for n in sys.argv[1:] or ['bridge_deck_23', 'bridge_rail_23', 'mantlet', 'screen']: globals()[n]().save(where.put(n, OUT), n)
