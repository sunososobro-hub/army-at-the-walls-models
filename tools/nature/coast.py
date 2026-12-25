"""Coconut palm, fern, pine, courtyard tree and shore rock of the Taiwan low-poly shelf: python3 tools/nature/coast.py <folder with the old files> [name]
Nodes, materials and vertex fields are read from the old file and kept; only the shapes are new. _mid and _far are drawn from the same random numbers as the near file, so they are whole and do not jump."""
import json, math, os, random, struct, sys
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/taiwan/lowpoly/nature')
A = lambda *v: np.array(v, float)
unit = lambda v: v / (np.linalg.norm(v) or 1)
around = lambda a: A(math.sin(a), 0, math.cos(a))
UP = A(0, 1, 0)

class Part:
    """triangles of one node: corners, smoothing group, corner colours. Corners of one group share a normal; group None is flat"""
    def __init__(self): self.t, self.n = [], 0
    def group(self): self.n += 1; return self.n
    def tri(self, a, b, c, g=None, col=None, out=None):
        """out: a direction the front must face"""
        P, C = [np.asarray(p, float) for p in (a, b, c)], list(col) if col is not None else [A(1, 1, 1)] * 3
        f = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(f) < 1e-9: return
        if out is not None and f @ out < 0: P, C = P[::-1], C[::-1]
        self.t.append((P, self.group() if g is None else g, C))
    def quad(self, a, b, c, d, g=None, col=None, out=None):
        g = self.group() if g is None else g; col = col if col is not None else [A(1, 1, 1)] * 4
        self.tri(a, b, c, g, [col[0], col[1], col[2]], out); self.tri(a, c, d, g, [col[0], col[2], col[3]], out)
    def tube(self, rows, n, col=None, cap=False, spin=0, flat=False):
        """rows [(centre, radius)] or [(centre, radius, wobble function)]; round unless flat"""
        R = [[np.asarray(c, float) + around(2 * math.pi * k / n + spin) * r * (w[0](k) if w else 1) for k in range(n)] for c, r, *w in rows]; g = self.group()
        for i in range(len(R) - 1):
            for k in range(n):
                o = (k + 1) % n; c = [col[i], col[i], col[i + 1], col[i + 1]] if col else None
                self.quad(R[i][k], R[i][o], R[i + 1][o], R[i + 1][k], None if flat else g, c)
        if cap:
            for k in range(n): self.tri(R[-1][k], R[-1][(k + 1) % n], np.mean(R[-1], 0), None, [col[-1]] * 3 if col else None)
    def build(self):
        N, near = {}, lambda p, g: (g, *np.round(p, 4))
        for P, g, _ in self.t:
            f = np.cross(P[1] - P[0], P[2] - P[0])
            for p in P: N[near(p, g)] = N.get(near(p, g), 0) + f
        seen, V, I = {}, [], []
        for P, g, C in self.t:
            for p, c in zip(P, C):
                v = np.concatenate([p, unit(N[near(p, g)]), c]); k = tuple(np.round(v, 4))
                if k not in seen: seen[k] = len(V); V.append(v)
                I.append(seen[k])
        return np.array(V), I

# ---- the two evergreens ----
def boughs(part, y0, r0, y1, r1, n, spin, rnd, q, droop=.16):
    """one whorl: n branches from the trunk (height y0, radius r0) out to drooping tips (y1, r1), each with a ridge, and a closed underside"""
    h = y0 - y1; tip, notch, top = [], [], []
    for k in range(n):
        a = spin + 2 * math.pi * k / n + rnd.uniform(-.09, .09); j, e = rnd.uniform(.86, 1.04), rnd.uniform(-.1, .1)
        tip.append((a, around(a) * r1 * j + UP * (y1 + h * (e * .8 - droop * .4)))); top.append(around(a) * r0 + UP * y0)
        b = spin + 2 * math.pi * (k + .5) / n; notch.append(around(b) * r1 * rnd.uniform(.60, .70) + UP * (y1 + h * rnd.uniform(.10, .20)))
    under = UP * (y1 + h * .42); low = part.group()
    for k in range(n):
        a, p = tip[k]; ridge = around(a) * (r0 + (r1 - r0) * .56) + UP * (y1 + h * (.50 + rnd.uniform(-.03, .05)))
        for m, o in ((k, (k + 1) % n), (k - 1, k - 1)):
            Q, W = notch[m], (top[k] + top[o]) / 2 - UP * h * .05; out = Q + UP * r1; g = part.group()
            if q == 0: part.tri(top[k], ridge, Q, g, out=out); part.tri(ridge, p, Q, g, out=out); part.tri(top[k], Q, W, g, out=out)
            else:
                part.tri(top[k], p, Q, g, out=out)
                if m == k: part.tri(top[k], Q, top[o], g, out=out)
            part.tri(p, Q, under, low, out=-UP)

def evergreen(q, H, layers, n, trunk, seed):
    """layers: per node [(top height, bottom height, tip radius)]; the far tree keeps every layer marked with a 4th value"""
    P = {k: Part() for k in ('t1', 't2', 't3', 'trunk')}
    for name, L in layers.items():
        for i, (y0, y1, r, *far) in enumerate(L):
            if q == 1 and i == 3 and name == 't1': continue    # hidden under the darker whorls
            if q == 2:
                if not far: continue
                y0, y1, r = far[0]
            rnd = random.Random(seed + i * 7 + ord(name[1]) * 31); boughs(P[name], y0, r * .10 if y0 < H - .01 else .012, y1, r, n if q < 2 else n - 1, i * 1.1 + ord(name[1]) * .5, rnd, q)
    trunk(P['trunk'], q); return P

def pine(q):
    """short and broad, branches almost to the ground"""
    def trunk(p, q):
        n = (8, 5, 5)[q]; w = lambda k: 1 + .12 * math.cos(k * 2.4)
        p.tube([(A(0, 0, 0), .36, w), (A(0, .16, 0), .25, w), (A(.02, .9, 0), .19), (A(.02, 1.8, 0), .13)][::1 if q < 2 else 3], n)
    return evergreen(q, 3.9, {
        't1': [(1.45, .82, 1.54, (1.95, .84, 1.54)), (1.86, 1.16, 1.38), (2.2, 1.55, 1.16)],
        't2': [(2.12, 1.40, 1.19, (2.75, 1.52, 1.18)), (2.62, 1.84, 1.02), (3.05, 2.27, .82)],
        't3': [(2.92, 2.12, .84, (3.9, 2.30, .84)), (3.36, 2.60, .66), (3.9, 2.98, .47)]}, 8, trunk, 11)

def court_tree(q):
    """tall and narrow over a bare trunk with a few broken limbs"""
    def trunk(p, q):
        n = (9, 7, 5)[q]; w = lambda k: 1 + (0.24 if k % 3 == 0 else -.10) * (q < 2); c = lambda y: A(.10 * math.sin(y * .55), y, .05 * math.sin(y * .8))
        rows = [(c(0), .58, w), (c(.16), .44, w), (c(.55), .335), (c(2.2), .285), (c(4.0), .24), (c(5.43), .18)]
        p.tube(rows if q == 0 else [rows[0], rows[2], rows[5]] if q == 1 else [rows[0], rows[5]], n)
        for a, y, l in ((1.4, 3.75, .85), (4.5, 3.55, .95), (3.0, 4.15, .75)):       # dead limbs under the crown
            if q == 2: break
            s = c(y); e = s + around(a) * l + UP * l * .75; u = np.cross(unit(e - s), UP); v = np.cross(u, unit(e - s)); g = p.group(); m = 3
            for k in range(m):
                d = [u * math.cos(2 * math.pi * i / m) + v * math.sin(2 * math.pi * i / m) for i in (k, k + 1)]; p.quad(s + d[0] * .09, s + d[1] * .09, e + d[1] * .035, e + d[0] * .035, g, out=d[0] + d[1])
    return evergreen(q, 10.5, {
        't1': [(5.7, 4.50, 2.02, (6.7, 4.50, 2.02)), (6.35, 5.05, 1.92), (7.05, 5.75, 1.72), (7.5, 6.35, 1.50)],
        't2': [(6.8, 5.42, 1.62, (8.4, 5.98, 1.58)), (7.75, 6.4, 1.52), (8.4, 7.1, 1.30), (9.0, 7.75, 1.08)],
        't3': [(8.25, 6.95, 1.05, (10.5, 7.48, 1.08)), (8.95, 7.6, 1.05), (9.6, 8.3, .84), (10.5, 9.0, .60)]}, 8, trunk, 5)

# ---- feather leaves ----
DARK, MIDG, LITE, YOUNG = (.0466, .1946, .0343), (.0742, .2625, .0578), (.0976, .2831, .0497), (.16, .36, .07)
STEM = (.16, .20, .05)
def feather(part, root, a, L, W, e0, e1, n, col, lean=.55, sag=.5, pinch=0, twist=0):
    """a frond: a bent rib with n pointed leaflets on either side that hang and lean towards the tip"""
    o, s = around(a), around(a + math.pi / 2); p = np.array(root, float); R, D = [p], []
    for i in range(n): e = e0 + (e1 - e0) * ((i + .5) / n) ** .85; d = o * math.cos(e) + UP * math.sin(e) + s * twist * i / n; p = p + d * L / n; R.append(p); D.append(d)
    col = np.array(col)
    for side in (1, -1):
        g = part.group()
        for i in range(n):
            t = (i + .5) / n; w = W * max(.22, math.sin(math.pi * min(1, .20 + .80 * t)) ** .6) * (1 - pinch * (1 - t)); d = D[i]; up = unit(np.cross(d, s)) * (1 if np.cross(d, s)[1] > 0 else -1)
            q = R[i] + (R[i + 1] - R[i]) * .6 + s * side * w + d * w * lean - UP * w * sag; k = .74 + .36 * t
            a0 = R[i] - (R[i] - R[i - 1]) * .75 if i else R[0]        # every leaflet starts under the one before it: no daylight along the rib
            part.tri(a0, R[i + 1], q, g, [col * k * .72, col * k * .72, col * k * 1.18], up + s * side * .3)
    e = R[-1] + unit(D[-1]) * L / n * .9; part.tri(R[-1] + s * W * .10, R[-1] - s * W * .10, e, None, [col, col, col * 1.2], UP + o)

def palm(q):
    P = Part(); rnd = random.Random(8); c = lambda t: A(-.42 + .72 * t ** 1.5, 7.62 * t, .10 * math.sin(3 * t)); n = 6; rows, col = [], []
    pale, dark = A(.27, .205, .128), A(.147, .102, .062)
    for i in range(6):                                         # leaf scars: every joint steps in and changes tone
        t, u = i / 6, (i + 1) / 6; r = .165 + .13 * (1 - t) ** 5; rows += [(c(t), r * 1.12), (c(u), r * .92)]; k = pale if i % 2 else pale * .72; col += [k * .62, k]
    P.tube(rows, n, col); top = c(1)
    for k in range(5):
        a = 2 * math.pi * k / 5 + .3; m = top + around(a) * .25 - UP * (.20 + .06 * (k % 2)); r = .175; v = [m + UP * r * 1.2, m - UP * r * 1.2] + [m + around(a + j * 2 * math.pi / 3) * r for j in range(3)]; g = P.group(); C = A(.30, .20, .05) if k % 2 else A(.13, .19, .035)
        for j in range(3):
            for e in (0, 1): P.tri(v[e], v[2 + j], v[2 + (j + 1) % 3], g, [C * (1.2 if e == 0 else .6), C, C], (v[2 + j] + v[2 + (j + 1) % 3]) / 2 - m + (UP if e == 0 else -UP) * .1)
    F = [(k * 2 * math.pi / 8 + rnd.uniform(-.14, .14), rnd.uniform(3.6, 3.95), .92, .52, -1.30, DARK if k % 2 else MIDG, 8) for k in range(8)]
    F += [(k * 2 * math.pi / 5 + .35 + rnd.uniform(-.15, .15), rnd.uniform(3.1, 3.5), .82, 1.05, -.75, LITE if k % 2 else MIDG, 7) for k in range(5)]
    for a, l, w, e0, e1, col, k in F: feather(P, top + around(a) * .08 + UP * (.02 if e0 < 1 else .08), a, l, w, e0, e1, k, col, .6, .55, .25, rnd.uniform(-.25, .25))
    return {'body_1': P}

def fern(q):
    P = Part(); rnd = random.Random(3)
    for k in range(7): feather(P, around(k * .9) * .03, k * 2 * math.pi / 7 + rnd.uniform(-.15, .15), rnd.uniform(1.0, 1.12), .30, .92, -.45, 6, (DARK, MIDG, LITE)[k % 3], .5, .25, .1, rnd.uniform(-.2, .2))
    for k in range(3): feather(P, A(0, .02, 0), k * 2 * math.pi / 3 + .5, .62, .17, 1.35, .75, 4, YOUNG, .5, .1)
    return {'body_1': P}

# ---- the rock ----
def crag(part, at, corners, slabs, rnd, dip, q, spin=0, chip=0):
    """a stack of tilted beds: corners [(angle, radius)] stay on the same lines, so the upright faces read as joints; slabs [(top height, scale, shift x, shift z)]"""
    m = len(corners); rows = []; y = 0
    tilt = lambda p: p + UP * (dip[0] * p[0] + dip[1] * p[2]) * min(1, max(0, p[1]) / 1.2)
    def ring(y, s, dx, dz, J): return [np.asarray(at) + tilt(A(math.sin(a + spin) * r * s * j + dx, y, math.cos(a + spin) * r * s * j + dz)) for (a, r), j in zip(corners, J)]
    for i, (h, s, dx, dz) in enumerate(slabs):
        J = [rnd.uniform(.93, 1.06) - chip * (rnd.random() < .4) for _ in corners]; t = h - y
        if q == 0: rows += [ring(y, s * .97, dx, dz, J), ring(y + t * .16, s * 1.01, dx, dz, J), ring(y + t * .84, s, dx, dz, J), ring(h, s * .95, dx, dz, J)]
        else: rows += [ring(y, s, dx, dz, J), ring(h, s * .955, dx, dz, J)]
        y = h
    for r, o in zip(rows, rows[1:]):
        for k in range(m):
            c = (k + 1) % m; f1, f2 = np.cross(r[c] - r[k], o[c] - r[k]), np.cross(o[c] - r[k], o[k] - r[k])
            if unit(f1) @ unit(f2) > .97: part.quad(r[k], r[c], o[c], o[k])
            else: part.tri(r[k], r[c], o[c]); part.tri(r[k], o[c], o[k])
    top = rows[-1]; mid = np.mean(top, 0) + UP * .12
    for k in range(m): part.tri(top[k], top[(k + 1) % m], mid)

def corners(m, rnd, rx, rz):
    A0 = sorted(2 * math.pi * (k + rnd.uniform(-.3, .3)) / m for k in range(m)); return [(a, rnd.uniform(.86, 1.08) / math.hypot(math.sin(a) / rx, math.cos(a) / rz)) for a in A0]

def sea_rock(q):
    """sheer on one side, stepping down on the other, beds dipping to the sea"""
    P = Part(); dip = (.24, -.20); C = [(.15, 2.35), (.75, 2.95), (1.35, 2.45), (2.0, 2.85), (2.75, 2.3), (3.5, 2.75), (4.2, 2.35), (4.85, 2.8), (5.6, 2.55)]
    beds = [(1.25, 1.0, 0, 0), (1.62, 1.05, -.05, .04), (3.05, .90, -.22, -.12), (3.5, .80, -.50, -.20), (5.1, .60, -.85, -.50)]
    crag(P, A(0, 0, -.25), C, beds if q < 2 else [beds[0], beds[2], beds[4]], random.Random(3), dip, q, chip=.20)
    crag(P, A(1.75, 0, 1.75), [(.2, 1.22), (1.1, 1.35), (2.0, 1.2), (3.0, 1.1), (4.0, 1.3), (5.2, 1.25)], [(.95, 1, 0, 0), (1.95, .80, -.16, -.10)], random.Random(4), dip, q)
    for x, z, r, h, s in ((-2.05, 2.1, .85, .85, 1), (.0, 2.65, .5, .45, 2), (2.75, -1.2, .62, .62, 3), (-2.8, .6, .45, .4, 4), (-1.1, -2.75, .5, .5, 5)):
        if q == 2 and s != 1: continue
        crag(P, A(x, 0, z), corners(6 if q < 2 else 5, random.Random(s), r, r * .85), [(h * .6, 1, 0, 0), (h, .8, 0, 0)] if q == 0 and s in (1, 3) else [(h, 1, 0, 0)], random.Random(s), (.2, .1), 1 if q == 0 else 2)
    return {'rock': P}

# ---- file ----
def load(f): b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), len(b)
def oldbox(f):
    j, _ = load(f); a = [j['accessors'][m['primitives'][0]['attributes']['POSITION']] for m in j['meshes']]; return np.min([x['min'] for x in a], 0), np.max([x['max'] for x in a], 0)

def fit(parts, lo, hi):
    """stretch sideways and upwards to the old outer box; the origin stays"""
    X = np.concatenate([p for k in parts.values() for P, *_ in k.t for p in [np.array(P)]]); a, b = X.min(0), X.max(0); f = lambda p: A(p[0] * (hi[0] / b[0] if p[0] > 0 else lo[0] / a[0]), p[1] * hi[1] / b[1], p[2] * (hi[2] / b[2] if p[2] > 0 else lo[2] / a[2]))
    print('   stretch', (hi / b).round(2), (lo[[0, 2]] / a[[0, 2]]).round(2))
    for k in parts.values(): k.t = [([f(p) for p in P], g, C) for P, g, C in k.t]
    return parts

def save(name, src, parts, lim):
    j, was = load(f'{src}/{name}.glb'); acc, views, blob, tris = [], [], b'', 0
    def add(a, kind, comp, target, **k):
        nonlocal blob
        raw = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw), 'target': target}); blob += raw + b'\0' * (-len(raw) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': comp, 'count': a.size if kind == 'SCALAR' else len(a), 'type': kind, **k}); return len(acc) - 1
    old = sum(j['accessors'][m['primitives'][0]['indices']]['count'] // 3 for m in j['meshes'])
    for node in j['nodes']:
        if 'mesh' not in node: continue
        V, I = parts[node['name']].build(); pr = j['meshes'][node['mesh']]['primitives'][0]; X = V[:, :3].astype('<f4'); tris += len(I) // 3; keys = pr['attributes']
        pr['indices'] = add(np.array(I, '<u2'), 'SCALAR', 5123, 34963); at = {'POSITION': add(X, 'VEC3', 5126, 34962, min=X.min(0).tolist(), max=X.max(0).tolist()), 'NORMAL': add(V[:, 3:6].astype('<f4'), 'VEC3', 5126, 34962)}
        if 'COLOR_0' in keys: at['COLOR_0'] = add((np.c_[V[:, 6:9], np.ones(len(V))].clip(0, 1) * 65535).round().astype('<u2'), 'VEC4', 5123, 34962, normalized=True)
        pr['attributes'] = at
    j.update(accessors=acc, bufferViews=views, buffers=[{'byteLength': len(blob)}]); j['asset']['generator'] = 'meshmoor tools/nature/coast.py'
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    d = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob
    open(f'{OUT}/{name}.glb', 'wb').write(d); most = lim or old * 1.5; big = 2.2 if lim else 1.5
    print(f"{name}: {old} -> {tris} triangles (most {most:.0f}), {was} -> {len(d)} bytes ({len(d) / was:.2f}x)", 'OVER' if tris > most or (len(d) > was * big and not lim) else '')

if __name__ == '__main__':
    for f, tails, lim in ((palm, 1, 400), (fern, 1, 120), (pine, 3, 0), (court_tree, 3, 0), (sea_rock, 3, 0)):
        if len(sys.argv) > 2 and f.__name__ not in sys.argv[2:]: continue
        for q, tail in enumerate(('', '_mid', '_far')[:tails]): save(f.__name__ + tail, sys.argv[1], fit(f(q), *oldbox(f'{sys.argv[1]}/{f.__name__}.glb')), lim)
