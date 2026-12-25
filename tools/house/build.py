"""Parts of a Taiwanese townhouse (透天厝): styles/taiwan/lowpoly/house_parts/. All shapes are written here, nothing is imported.
  python3 tools/house/build.py        needs numpy
Metres. One house is a lot 4.5 wide (x -2.25..2.25) and 12 deep: the front of the upper floors is z = 0 and faces +z, the back is z = -12.
Stack: ground floor 3.6 high (its back wall with the shutter is at z = -3.2), every upper floor 3.3, then the roof. Where things attach is `sockets` in index.json.
Up to four nodes: tint_1 (nearly white, the game gives the colour, and may add a wall tile texture: uv is in metres), body_1 (own colours), metal_1, glass_1.
Dirt and rain streaks are vertex colours."""
import json, math, os, struct
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, 'styles/taiwan/lowpoly'); KIND = 'house_parts'
W, D, G, F, A = 2.25, 12., 3.6, 3.3, 3.2          # half width, depth, ground floor height, upper floor height, arcade depth
WHITE, CEMENT, SLAB, DARK, ALU, STEEL, RUST = '#f4f2ec', '#a9a69d', '#8f8d86', '#33373a', '#b9bec0', '#c3c8ca', '#7d5a45'
MATS = {'tint': (0, .82), 'body': (0, .85), 'metal': (.75, .34), 'glass': (.1, .12)}
lin = lambda h: np.array([(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))])
def noise(x, y, s=0): return .5 + .25 * (math.sin(x * 2.1 + y * 1.3 + s) + math.sin(x * 5.3 - y * 2.9 + s * 2.7) * .6 + math.sin(x * 11.7 + y * 4.1 + s * 5.1) * .4)

class Mesh:
    def __init__(s): s.v = {}; s.shade = None; s.sockets = {}
    def quad(s, mat, a, b, c, d, col, out=None, smooth=None):
        """counter-clockwise seen from outside; out: turn the quad to face this way; smooth: one normal per corner"""
        P = [np.asarray(p, float) for p in (a, b, c, d)]; n = np.cross(P[2] - P[0], P[3] - P[1])
        if np.linalg.norm(n) < 1e-10: return
        n /= np.linalg.norm(n)
        if out is not None and n @ np.asarray(out, float) < 0: P = P[::-1]; n = -n; smooth = smooth and smooth[::-1]
        N = [np.asarray(x, float) for x in smooth] if smooth else [n] * 4; ax = int(np.argmax(np.abs(n))); rgb = lin(col)
        for i in (0, 1, 2, 0, 2, 3):
            p = P[i]; k = s.shade(p, n) if s.shade else 1.; uv = [(p[2], -p[1]), (p[0], p[2]), (p[0], -p[1])][ax]
            s.v.setdefault(mat, []).append((*p, *(N[i] / np.linalg.norm(N[i])), *uv, *np.clip(rgb * k, 0, 1)))
    def box(s, mat, x0, y0, z0, x1, y1, z1, col, skip=''):
        """skip: faces left out, letters of l r b t k f (left right bottom top back front)"""
        X, Y, Z = (x0, x1), (y0, y1), (z0, z1)
        for f, n in zip('lrbtkf', ((-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1))):
            if f in skip: continue
            ax = next(i for i in range(3) if n[i]); q = []
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = [0, 0, 0]; e = 1 if n[ax] > 0 else 0; o = [k for k in range(3) if k != ax]; p[ax] = (X, Y, Z)[ax][e]; p[o[0]] = (X, Y, Z)[o[0]][i]; p[o[1]] = (X, Y, Z)[o[1]][j]; q.append(p)
            s.quad(mat, *q, col, n)
    def wall(s, mat, n, at, u0, u1, v0, v1, col, holes=(), step=.3, deep=0, side=None, up=None):
        """flat wall facing n ('x+', 'x-', 'z+', 'z-') cut into a grid so dirt shows; holes (u0, v0, u1, v1) get a reveal `deep` metres in"""
        sg = 1 if n[1] == '+' else -1; pt = (lambda u, v, d=0: (at - sg * d, v, u)) if n[0] == 'x' else (lambda u, v, d=0: (u, v, at - sg * d)); nv = (sg, 0, 0) if n[0] == 'x' else (0, 0, sg)
        def cuts(a, b, ks, step=step):
            K = sorted({a, b, *[k for k in ks if a < k < b]}); r = []
            for p, q in zip(K, K[1:]): m = max(1, round((q - p) / step)); r += [p + (q - p) * i / m for i in range(m)]
            return r + [b]
        U, V = cuts(u0, u1, [h[i] for h in holes for i in (0, 2)]), cuts(v0, v1, [h[i] for h in holes for i in (1, 3)], up or step)
        for a, b in zip(U, U[1:]):
            for c, d in zip(V, V[1:]):
                if any(h[0] < (a + b) / 2 < h[2] and h[1] < (c + d) / 2 < h[3] for h in holes): continue
                s.quad(mat, pt(a, c), pt(b, c), pt(b, d), pt(a, d), col, nv)
        for a, c, b, d in holes if deep else ():
            m, sc = np.array(pt((a + b) / 2, (c + d) / 2, deep / 2)), side or col
            for p, q in (((a, c), (b, c)), ((b, c), (b, d)), ((b, d), (a, d)), ((a, d), (a, c))):
                x = [pt(*p), pt(*q), pt(*q, deep), pt(*p, deep)]; s.quad(mat, *x, sc, m - np.mean(x, 0))
    def frame(s, a, b):
        d = b - a; d = d / np.linalg.norm(d); u = np.array([1., 0, 0]) if abs(d[1]) > .99 else np.array([0, 1., 0]); x = np.cross(u, d); x /= np.linalg.norm(x); return x, np.cross(d, x)
    def rod(s, mat, a, b, r, col, r2=None, k=8, caps=True):
        a, b = np.array(a, float), np.array(b, float); x, y = s.frame(a, b); r2 = r if r2 is None else r2; R = [math.cos(t) * x + math.sin(t) * y for t in np.linspace(0, 2 * math.pi, k + 1)]
        for u, v in zip(R, R[1:]):
            s.quad(mat, a + u * r, a + v * r, b + v * r2, b + u * r2, col, u + v, [u, v, v, u])
            if caps: s.quad(mat, b, b + u * r2, b + (u + v) / 2 * r2, b + v * r2, col, b - a); s.quad(mat, a, a + u * r, a + (u + v) / 2 * r, a + v * r, col, a - b)
    def bar(s, mat, a, b, w, col, h=None):
        a, b = np.array(a, float), np.array(b, float); x, y = s.frame(a, b); h = w if h is None else h; c = [x * i * w / 2 + y * j * h / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4): j = (i + 1) % 4; s.quad(mat, a + c[i], a + c[j], b + c[j], b + c[i], col, c[i] + c[j])
        s.quad(mat, *[b + q for q in c], col, b - a); s.quad(mat, *[a + q for q in c], col, a - b)
    def lathe(s, mat, c, prof, col, k=20):
        """profile [(radius, height)] around the vertical axis through c"""
        T = np.linspace(0, 2 * math.pi, k + 1); d = lambda t: np.array([math.sin(t), 0, math.cos(t)]); c = np.array(c, float)
        for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
            t = np.array([r1 - r0, h1 - h0]); t = t / np.linalg.norm(t); N = lambda q: d(q) * t[1] + np.array([0, -t[0], 0])
            for p, q in zip(T, T[1:]): s.quad(mat, c + d(p) * r0 + [0, h0, 0], c + d(q) * r0 + [0, h0, 0], c + d(q) * r1 + [0, h1, 0], c + d(p) * r1 + [0, h1, 0], col, N((p + q) / 2), [N(p), N(q), N(q), N(p)])
    def tin(s, a, b, down, n, col='#f2f3f1', mat='tint', pitch=.19, h=.028, two=True, bits=2):
        """corrugated sheet: ribs repeat from a to b, and run along `down`; n points outwards"""
        a, b, down, n = (np.array(v, float) for v in (a, b, down, n)); n /= np.linalg.norm(n); L = np.linalg.norm(b - a); e = (b - a) / L; m = max(1, round(L / pitch)); p = L / m; X = []
        for i in range(m): X += [(i * p, 0), ((i + .52) * p, 0), ((i + .64) * p, h), ((i + .88) * p, h)]
        X.append((L, 0)); P = [a + e * x + n * y for x, y in X]
        for i, (u, v) in enumerate(zip(P, P[1:])):
            for j in range(bits):
                q = [u + down * j / bits, v + down * j / bits, v + down * (j + 1) / bits, u + down * (j + 1) / bits]; s.quad(mat, *q, col, n)
            if two: s.quad(mat, *[x - n * .004 for x in (u, v, v + down, u + down)], '#9fa19e', -n)
    def save(s, name, sub):
        blobs, views, acc, meshes, nodes, mats, tris, lo, hi = b'', [], [], [], [], [], 0, [], []
        def add(b, comp, typ, **k):
            nonlocal blobs
            views.append({'buffer': 0, 'byteOffset': len(blobs), 'byteLength': b.nbytes}); blobs += b.tobytes(); blobs += b'\0' * (-len(blobs) % 4); acc.append({'bufferView': len(views) - 1, 'componentType': comp, 'count': len(b), 'type': typ, **k}); return len(acc) - 1
        for m in (m for m in MATS if m in s.v):
            rows, ix = np.unique(np.round(np.array(s.v[m]), 4), axis=0, return_inverse=True); ix = ix.reshape(-1).astype('<u2' if len(rows) < 65536 else '<u4'); r = rows.astype('<f4'); lo.append(r[:, :3].min(0)); hi.append(r[:, :3].max(0)); tris += len(ix) // 3
            at = {'POSITION': add(r[:, :3], 5126, 'VEC3', min=lo[-1].tolist(), max=hi[-1].tolist()), 'NORMAL': add(r[:, 3:6], 5126, 'VEC3'), 'TEXCOORD_0': add(r[:, 6:8], 5126, 'VEC2'), 'COLOR_0': add(r[:, 8:], 5126, 'VEC3')}
            i = add(ix, 5123 if ix.itemsize == 2 else 5125, 'SCALAR'); mats.append({'name': m, 'pbrMetallicRoughness': {'metallicFactor': MATS[m][0], 'roughnessFactor': MATS[m][1]}})
            meshes.append({'name': m, 'primitives': [{'attributes': at, 'indices': i, 'material': len(mats) - 1}]}); nodes.append({'mesh': len(meshes) - 1, 'name': m + '_1'})
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/house'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'materials': mats, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blobs)}]}
        t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); os.makedirs(os.path.join(OUT, KIND, sub), exist_ok=True)
        open(os.path.join(OUT, KIND, sub, name + '.glb'), 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(blobs)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(blobs), 0x4E4942) + blobs)
        return {'file': f'{KIND}/{sub}/{name}.glb', 'tris': tris, 'size': [round(float(v), 2) for v in np.max(hi, 0) - np.min(lo, 0)], **({'sockets': s.sockets} if s.sockets else {})}

def grime(ledges=(), low=0., foot=.25, top=None, s=0, rough=.1):
    """dirt: darker at the foot, cloudy, and rain streaks below ledges (x0, x1, y)"""
    def f(p, n):
        if abs(n[1]) > .8: return .95 - .12 * noise(p[0] * 2, p[2] * 2, s)
        u = p[0] if abs(n[2]) > abs(n[0]) else p[2]; k = 1 - rough * noise(u, p[1], s) - foot * math.exp(-max(0, p[1] - low) / .35) * (.5 + noise(u * 2, 0, s) / 2)
        for a, b, y in ledges:
            if a - .06 < u < b + .06 and p[1] < y + .01: e = min(abs(u - a), abs(u - b)); k -= (.2 * math.exp(-e / .16) + .1 * noise(u * 4, 0, s + 3)) * math.exp(-(y - p[1]) / .75)
        if top is not None: k -= .5 * max(0, noise(u * 9, 0, s + 1) - .38) * math.exp(-(top - p[1]) / (.5 + 1.6 * noise(u * 6, 0, s + 5))) + .1 * math.exp(-(top - p[1]) / .12)
        return max(.35, k)
    return f

# ---- ground floor
def slabs(m, xs, zs, y, gap, cols, seam, up):
    """a floor or ceiling of squares with a thin strip of another colour between them; nothing overlaps, so nothing flickers"""
    n = (0, up, 0); q = lambda a, b, c, d, k: m.quad('body', (a, y, c), (b, y, c), (b, y, d), (a, y, d), k, n); g = gap / 2
    for z in zs[1:-1]: q(xs[0], xs[-1], z - g, z + g, seam)
    for j, (c, d) in enumerate(zip(zs, zs[1:])):
        c, d = c + g * (j > 0), d - g * (j < len(zs) - 2)
        for x in xs[1:-1]: q(x - g, x + g, c, d, seam)
        for i, (a, b) in enumerate(zip(xs, xs[1:])): q(a + g * (i > 0), b - g * (i < len(xs) - 2), c, d, cols[(i + j) % len(cols)])

def lamp(m, y, z, L=.62):               # fluorescent tube under a folded white reflector, hanging from the ceiling at y
    P = [(-.085, -.05), (-.03, 0), (.03, 0), (.085, -.05)]; white = '#e8e8e2'; o = m.shade; m.shade = None
    for (a, p), (b, q) in ((P[0], P[1]), (P[3], P[2])): m.quad('body', (-L, y + p, z + a), (L, y + p, z + a), (L, y + q, z + b), (-L, y + q, z + b), white, (0, .3, a))
    m.quad('body', (-L, y - .05, z - .085), (L, y - .05, z - .085), (L, y - .05, z + .085), (-L, y - .05, z + .085), '#d2d3cc', (0, -1, 0))
    for x in (-1, 1): m.quad('body', *[(x * L, y + p, z + a) for a, p in P], white, (x, 0, 0)); a, b = sorted((x * L, x * (L - .035))); m.box('body', a, y - .125, z - .022, b, y - .05, z + .022, '#c9cac2', 't')
    m.rod('body', (-L + .035, y - .1, z), (L - .035, y - .1, z), .017, '#fdfdf6', k=6, caps=False); m.shade = o

def arcade():                           # 騎樓: open at both sides so a row of houses makes one covered walk
    m = Mesh(); o = 1.85; c = W - .32; dirt = m.shade = grime([(-W, W, G - .1)], low=.15, foot=.3, top=G); STONE, IRON = '#6f6a63', '#a3a8a8'; s = .015; h = .4
    for x in (-1, 1):
        a, b = sorted((x * W, x * c)); side, inner = ('x+', 'x-') if x > 0 else ('x-', 'x+')
        m.wall('tint', 'z+', 0, a, b, h, 2.95, WHITE, up=.45); m.wall('tint', 'z-', -.5, a, b, h, 3.25, WHITE, up=.5); m.wall('tint', inner, x * c, -.5, 0, h, 3.25, WHITE, up=.5); m.wall('tint', side, x * W, -.5, 0, h, 3.25, WHITE, step=.6)
        a, b = sorted((x * W, x * o)); m.wall('tint', 'z+', -A, a, b, h, 3.25, WHITE, up=.45)
    m.wall('tint', 'z+', 0, -W, W, 2.95, G - .1, WHITE, step=.45); m.wall('tint', 'z-', -.3, -c, c, 2.95, 3.25, WHITE, step=.7); m.quad('tint', (-c, 2.95, 0), (c, 2.95, 0), (c, 2.95, -.3), (-c, 2.95, -.3), WHITE, (0, -1, 0)); m.wall('tint', 'z+', -A, -o, o, 2.9, 3.25, WHITE, step=.62)
    for x in (-1, 1): m.quad('tint', (x * o, .15, -A), (x * o, .15, -A - .2), (x * o, 2.9, -A - .2), (x * o, 2.9, -A), WHITE, (-x, 0, 0))
    m.quad('tint', (-o, 2.9, -A), (o, 2.9, -A), (o, 2.9, -A - .2), (-o, 2.9, -A - .2), WHITE, (0, -1, 0))
    m.shade = lambda p, n: (.92 - .15 * noise(p[0] * 5, p[2] * 5 + p[1] * 3)) * (1 if p[1] > .3 else .72)                                           # stone foot around the posts
    for x in (-1, 1):
        a, b = sorted((x * W, x * (c - s))); m.box('body', a, .15 if x else 0, -.5 - s, b, h, s, STONE, 'b'); a, b = sorted((x * W, x * o)); m.box('body', a, .15, -A, b, h, -A + s, STONE, 'bk')
    m.shade = grime(foot=0, rough=.25); m.box('body', -W, G - .1, 0, W, G, .04, '#bdb9ae', 'klr')                                                     # concrete edge of the floor above
    m.shade = lambda p, n: .86 + .14 * noise(p[0] * 2, p[2] * 2) - .2 * math.exp(-min(abs(p[2] + A), abs(p[2] + .3)) / .25) - .1 * (abs(p[0]) > 2.2)
    slabs(m, [-W, -W / 3, W / 3, W], [-A, -2.23, -1.27, -.3], 3.25, .025, ['#d9d5ca', '#d3cfc2'], '#8b877c', -1)
    for x in (-1, 1): m.quad('body', (x * W, 3.25, -A), (x * W, G, -A), (x * W, G, 0), (x * W, 3.25, 0), CEMENT, (x, 0, 0))
    m.shade = lambda p, n: .8 + .26 * noise(p[0] * 2.3, p[2] * 2.3) + .1 * math.exp(-((p[2] + 1.5) / .7) ** 2) - .22 * math.exp(-(p[2] + A) / .2)      # terrazzo with brass strips, worn pale where people walk
    q = lambda a, b, k: m.quad('body', (-W, .15, a), (W, .15, a), (W, .15, b), (-W, .15, b), k, (0, 1, 0)); f0, f1 = -A + .16, -.3; q(-A - .2, f0 - .02, '#7a4f43'); q(f0 - .02, f0, '#b59a5c'); q(f1, f1 + .02, '#b59a5c'); q(f1 + .02, -.1, '#7a4f43')
    slabs(m, list(np.linspace(-W, W, 6)), list(np.linspace(f0, f1, 5)), .15, .018, ['#b3ab9b', '#9d9484'], '#b59a5c', 1)
    m.shade = grime(foot=.35); q(-.1, .1, '#a29f96'); m.quad('body', (-W, .15, .1), (W, .15, .1), (W, .125, .12), (-W, .125, .12), '#b4b1a7', (0, 1, 1)); m.quad('body', (-W, 0, .12), (W, 0, .12), (W, .125, .12), (-W, .125, .12), SLAB, (0, 0, 1))
    for x in (-1, 1): m.quad('body', (x * W, 0, -A), (x * W, 0, .12), (x * W, .15, .1), (x * W, .15, -A), CEMENT, (x, 0, 0)); m.quad('body', (x * .95, .15, .1), (x * .95, 0, .1), (x * .95, 0, .5), (x * .95, 0, .5), CEMENT, (x, 0, 0))
    K = np.linspace(0, 1, 12); r = lambda t: (.151 * (1 - t), .1 + .4 * t)                                                                            # ramp for scooters, with grip lines
    for i, (a, b) in enumerate(zip(K, K[1:])): (y0, z0), (y1, z1) = r(a), r(b); m.quad('body', (-.95, y0, z0), (.95, y0, z0), (.95, y1, z1), (-.95, y1, z1), ('#a9a69d', '#77746c')[i % 2], (0, 1, .3))
    m.shade = None; lamp(m, 3.25, -1.75)
    x, z = -c + .06, -.5 - .055; m.shade = lambda p, n: .95 - .2 * noise(p[1] * 3, 0); m.rod('body', (x, .15, z), (x, 3.25, z), .038, '#b9b4a4', k=6, caps=False); [m.box('body', x - .05, y, z - .045, x + .05, y + .03, z + .055, '#8d8a80', 'k') for y in (.75, 2.5)]    # rain pipe behind the left post
    z = -A; m.shade = None; m.box('body', 1.98, 1.35, z, 2.18, 1.75, z + .07, IRON, 'k'); m.box('body', 2.0, 1.37, z + .07, 2.16, 1.46, z + .085, '#7d8284', 'k')                                                            # electricity meter: base, terminal cover, dial under glass
    m.rod('body', (2.08, 1.6, z + .07), (2.08, 1.6, z + .1), .075, '#4a5052', k=8); m.quad('body', *[(2.08 + a * .05, 1.6 + b * .04, z + .1015) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], '#eceae0', (0, 0, 1)); m.quad('body', *[(2.08 + a * .034, 1.612 + b * .011, z + .1025) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], '#22282a', (0, 0, 1)); m.box('body', 2.065, 1.75, z, 2.095, 3.25, z + .03, '#c4c0b3', 'kbt')
    g = '#4c7d52'; m.box('body', 1.99, 1.0, z, 2.17, 1.22, z + .09, g, 'kt'); m.quad('body', (1.98, 1.21, z + .11), (2.18, 1.21, z + .11), (2.18, 1.28, z), (1.98, 1.28, z), '#5d9263', (0, 1, 1)); m.quad('body', (1.98, 1.21, z + .11), (2.18, 1.21, z + .11), (2.18, 1.21, z), (1.98, 1.21, z), '#2f5236', (0, -1, 0))   # letter box with a sloping lid
    m.quad('body', (2.015, 1.155, z + .0915), (2.145, 1.155, z + .0915), (2.145, 1.175, z + .0915), (2.015, 1.175, z + .0915), '#18221b', (0, 0, 1)); m.quad('body', (2.02, 1.03, z + .0915), (2.14, 1.03, z + .0915), (2.14, 1.12, z + .0915), (2.02, 1.12, z + .0915), '#6da373', (0, 0, 1))
    m.sockets = {'shutter': [[0, .15, -A]], 'room': [[0, 0, 0]], 'up': [[0, G, 0]]}; return m

def room():                             # behind the shutter: outer walls and one empty room, so a half open shutter shows something and the player can walk in
    m = Mesh(); z = -A - .2; b = -D + .12; i = W - .1; back = [(-1.95, .15, -1.05, 2.2), (.5, 1., 1.7, 2.4)]; m.shade = grime([(.4, 1.8, 1.), (-2.1, -.9, .15)], low=0, foot=.35, s=2)
    m.wall('body', 'x+', W, -D, -A, 0, G, CEMENT, step=1.5, up=1.2); m.wall('body', 'x-', -W, -D, -A, 0, G, CEMENT, step=1.5, up=1.2); m.wall('body', 'z-', -D, -W, W, 0, G, CEMENT, back, .62, .12, '#c9c6ba')
    glow = lambda p: .3 * math.exp(-((p[0] - 1.1) / .8) ** 2 - ((p[2] - b - .9) / 1.1) ** 2) if p[1] < .2 else .16 * math.exp(-((p[0] - 1.1) ** 2 + (p[2] - b) ** 2) / 1.2)       # daylight from the back window
    m.shade = lambda p, n: (.92 - .14 * noise(p[0] + p[2], p[1]) - .14 * math.exp(-(3.25 - p[1]) / .2) * (n[1] == 0)) * (1 - .3 * min(1, max(0, (-A - p[2]) / 7))) + glow(p)
    for lo, hi, col in ((.15, .27, '#6b4c3f'), (.27, 1.2, '#8fae98'), (1.2, 1.235, '#5f8069'), (1.235, 3.25, '#dcd8c8')):                              # skirting, oil paint, line, whitewash
        for n, x in (('x-', i), ('x+', -i)): m.wall('body', n, x, b, z, lo, hi, col, step=1.75, up=2.1)
        cut = [(h[0], max(lo, h[1]), h[2], min(hi, h[3])) for h in back if h[1] < hi and h[3] > lo]; m.wall('body', 'z+', b, -i, i, lo, hi, col, cut, 1.5, up=2.1)
        if lo < 1.3: [m.quad('body', (x * 1.85, lo, z), (x * i, lo, z), (x * i, hi, z), (x * 1.85, hi, z), col, (0, 0, -1)) for x in (-1, 1)]
        else: m.wall('body', 'z-', z, -i, i, lo, hi, col, [(-1.85, lo, 1.85, 2.9)], 2., up=2.1)
    slabs(m, list(np.linspace(-i, i, 5)), list(np.linspace(b, z, 6)), .15, .02, ['#a59c8b', '#978d7d'], '#6f6656', 1)
    m.quad('body', (-i, .15, z), (i, .15, z), (i, .15, z + .01), (-i, .15, z + .01), '#6f6656', (0, 1, 0)); B = (-6.1, -9.); Z = [z, *[q for c in B for q in (c + .13, c - .13)], b]
    for p, q in zip(Z[::2], Z[1::2]): m.quad('body', (-i, 3.25, p), (i, 3.25, p), (i, 3.25, q), (-i, 3.25, q), '#d0cdc0', (0, -1, 0))
    for c in B: m.quad('body', (-i, 3., c - .13), (i, 3., c - .13), (i, 3., c + .13), (-i, 3., c + .13), '#c4c0b2', (0, -1, 0)); [m.quad('body', (-i, 3., c + k * .13), (i, 3., c + k * .13), (i, 3.25, c + k * .13), (-i, 3.25, c + k * .13), '#d0cdc0', (0, 0, k)) for k in (-1, 1)]
    m.shade = None; [lamp(m, 3.25, c) for c in (-4.7, -7.55)]
    x = i; m.box('body', x - .07, 1.45, -4.55, x, 1.9, -4.2, '#b9bdb8', 'r'); m.box('body', x - .08, 1.5, -4.51, x - .07, 1.85, -4.24, '#8f9a94', 'r'); m.box('body', x - .025, 1.9, -4.39, x, 3.25, -4.36, '#c4c0b3', 'rtb')                                 # fuse box and its pipe
    for x, c in ((-1, -5.2), (1, -8.2), (-1, -10.3)): a, e = sorted((x * i, x * (i - .012))); m.box('body', a, .45, c, e, .53, c + .13, '#efece0', 'r' if x > 0 else 'l')
    m.box('body', -i, 1.35, -3.62, -i + .012, 1.47, -3.54, '#efece0', 'l')
    m.shade = grime(foot=.1, rough=.2); m.box('body', .42, .93, -D - .06, 1.78, 1., -D, SLAB, 'f'); m.box('body', -2.1, 2.24, -D - .3, -.9, 2.31, -D, SLAB, 'f'); m.box('body', -2.05, 0, -D - .22, -.95, .13, -D, SLAB, 'fb'); m.shade = None      # sill, porch slab and step outside
    zd = -D + .055; m.box('metal', -1.89, .15, zd - .02, -1.11, 2.14, zd + .02, '#7f9a96', 'bt'); [m.box('metal', a, .15, zd - .035, e, 2.2, zd + .035, '#a8aeb0', 'bt') for a, e in ((-1.95, -1.89), (-1.11, -1.05))]; m.box('metal', -1.95, 2.14, zd - .035, -1.05, 2.2, zd + .035, '#a8aeb0', 'lr')                    # steel back door: frame, two pressed panels, handle
    for k in (-1, 1): [m.quad('metal', (-1.78, a, zd + k * .0215), (-1.22, a, zd + k * .0215), (-1.22, e, zd + k * .0215), (-1.78, e, zd + k * .0215), '#65807c', (0, 0, k)) for a, e in ((.32, 1.0), (1.2, 1.98))]; m.bar('metal', (-1.17, 1.1, zd + k * .05), (-1.29, 1.1, zd + k * .05), .025, STEEL)
    m.sockets = {'window_half': [[1.1, 1., -D, 180]]}; return m

def shutter(gap=0., bent=False):
    m = Mesh(); w, H, n = 1.85, 2.75, 28; sl = (H - .12) / n; r = np.random.default_rng(5); tone = r.uniform(.95, 1.02, n + 1); rust = np.array([.62, .4, .27])
    def dent(x, y):                     # a car backed into it: one deep hollow with a fold across, one small knock, the sheet around them pulled in
        if not bent: return 0.
        a = math.hypot((x - .35) / .78, (y - .78) / (.5 if y > .78 else .62)); c = math.hypot((x + .95) / .3, (y - 1.42) / .28); return -.15 * max(0, 1 - a) ** .85 - .06 * max(0, 1 - c) ** .9 - .012 * math.exp(-a * a)
    def shade(p, n):
        d = p[2] + .12 - dent(p[0], p[1]); u = noise(p[0] * 4, 0); k = (1 - .1 * noise(p[0] * 2, p[1])) * (.6 + .4 * min(1, max(0, d) / .02)) - .2 * math.exp(-max(0, 2.45 - p[1]) / .12); t = tone[min(n_of(p[1]), 28)]
        f = math.exp(-max(0, p[1] - gap - .12) / .22) * (.25 + .6 * u); e = min(1, -dent(p[0], p[1]) / .15) * .22; return (k * t - e) * (1 - f + f * rust)
    n_of = lambda y: max(0, int((y - .12) / sl)); X = [-1.8, -1.25, -.95, -.65, -.4, -.12, .12, .35, .58, .82, 1.1, 1.8] if bent else list(np.linspace(-w + .05, w - .05, 5))
    PR = [(0, 0, -.8), (.2, .019, -.3), (.8, .019, .3), (1, 0, .8)]; pt = lambda x, y, d: (x, y, -.12 + d + dent(x, y)); hold = shade
    def nv(x, y, t): e = .02; return (-(dent(x + e, y) - dent(x - e, y)) / (2 * e), t - (dent(x, y + e) - dent(x, y - e)) / (2 * e), 1)
    for i in range(n):
        y = .12 + i * sl
        if y < gap or y > H - .3: continue                                 # the last ones are inside the box
        m.shade = shade
        for a, b in zip(X, X[1:]):
            for (p, d, s), (q, e, t) in zip(PR, PR[1:]): p, q = y + sl * p, y + sl * q; m.quad('tint', pt(a, p, d), pt(b, p, d), pt(b, q, e), pt(a, q, e), '#f1f2f1', (0, 0, 1), [nv(a, p, s), nv(b, p, s), nv(b, q, t), nv(a, q, t)])
        m.shade = lambda p, n: .8 + .2 * noise(p[0], p[1] * 9)
        for a, b in zip(X, X[1:]) if bent else ((-1.8, 1.8),): m.quad('tint', pt(a, y, -.01), pt(b, y, -.01), pt(b, y + sl, -.01), pt(a, y + sl, -.01), ('#a5a7a5', '#9a9c9a')[i % 2], (0, 0, -1))
        m.shade = None
        if not gap and i in (19, 20, 21):                                  # air slots
            for x in np.linspace(-1.5, 1.5, 11): m.quad('body', *[(x + a * .055, y + sl * (.5 + b * .16), -.0995) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], '#1c2022', (0, 0, 1))
    for x, i, a, b in ((-1.32, 12, '#e8c63a', '#c23b30'), (-1.16, 12, '#f0eee4', '#2f6aa8'), (-1.3, 14, '#f0eee4', '#c23b30'), (1.38, 15, '#e8c63a', '#2b2b2b'), (1.52, 17, '#7fb58a', '#f0eee4')):       # small adverts people stick on every shutter
        y = .12 + i * sl + .021
        if y < gap: continue
        z = -.0998; m.quad('body', (x - .055, y, z), (x + .015, y, z), (x + .015, y + .052, z), (x - .055, y + .052, z), a, (0, 0, 1)); m.quad('body', (x + .015, y, z), (x + .055, y, z), (x + .055, y + .052, z), (x + .015, y + .052, z), b, (0, 0, 1))
    if bent:                            # scratches: paint gone to rust and bare steel, along the bumper
        for i, x0, x1, c in ((5, -.12, .5, '#7a4a32'), (6, -.25, .86, '#7a4a32'), (7, -.05, .95, '#d9dcdc'), (8, .1, .72, '#7a4a32'), (9, .3, .6, '#d9dcdc'), (4, .2, .42, '#d9dcdc')):
            y = .12 + i * sl; K = [x0, *[x for x in X if x0 < x < x1], x1]; L = lambda x: .021 * math.sin(math.pi * min(1, max(.0, (x - x0) / (x1 - x0)))) ** .5
            for a, b in zip(K, K[1:]): lo = y + sl * .32; m.quad('body', pt(a, lo, .0215), pt(b, lo, .0215), pt(b, lo + L(b), .0215), pt(a, lo + L(a), .0215), c, (0, 0, 1))
    g = gap; m.shade = lambda p, n: 1 - .25 * noise(p[0] * 5, p[1] * 5); m.box('metal', -w + .08, g + .02, -.15, w - .08, g + .12, -.085, '#9aa0a2'); m.box('metal', -w + .08, g + .108, -.085, w - .08, g + .125, -.075, '#b9bec0', 'klr'); m.shade = None      # bottom bar, rubber lip, lock and two bolts
    m.box('body', -w + .08, g, -.135, w - .08, g + .02, -.1, '#1d1f20', 't')
    m.box('metal', -.13, g + .03, -.085, .13, g + .095, -.066, '#5d6466', 'k'); m.quad('body', *[(a * .022, g + .062 + b * .022, -.0655) for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))], '#c9a94e', (0, 0, 1))
    for x in (-1.25, 1.25): m.box('metal', x - .07, g + .04, -.085, x + .07, g + .085, -.07, DARK, 'k')
    for x in (-1, 1): a, b = sorted((x * w, x * (w - .08))); m.box('metal', a, 0, -.17, b, H - .3, -.075, ALU, 'kt'); a, b = sorted((x * w, x * (w - .035))); m.box('metal', a, 0, -.075, b, H - .3, -.06, '#d3d7d8', 'kbt')
    m.shade = grime(foot=0, rough=.18); y = H - .3; C = [-w, -.62, .62, w]; P = [(-.2, y), (-.005, y), (.02, y + .035), (.02, H - .03), (-.005, H)]                # the box the roll sits in: three sheets, bent edges
    for a, b in zip(C, C[1:]):
        for (u, p), (v, q) in zip(P, P[1:]): m.quad('tint', (a + .006 * (a > -w), p, u), (b - .006 * (b < w), p, u), (b - .006 * (b < w), q, v), (a + .006 * (a > -w), q, v), '#e3e5e2', (0, u - .0 if p == q else p - H + .15, 1) if p != q else (0, -1, 0))
    for x in (-1, 1): m.quad('tint', (x * w, y, -.2), (x * w, y, 0), (x * w, H, 0), (x * w, H, -.2), '#d3d5d2', (x, 0, 0))
    m.shade = None
    for x in C[1:-1]: m.quad('tint', (x - .006, y, .008), (x + .006, y, .008), (x + .006, H, .008), (x - .006, H, .008), '#6e7170', (0, 0, 1))
    for x in (-1.78, -.69, -.55, .55, .69, 1.78): [m.quad('tint', *[(x + a * .011, v + b * .011, .0212) for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))], '#8d908e', (0, 0, 1)) for v in (y + .06, H - .055)]
    x0, x1 = w - .02, w + .1; m.box('body', x0, 1.05, 0, x1, 1.25, .035, '#d8d6cc', 'k'); m.box('body', w + .032, 1.25, 0, w + .052, y + .1, .018, '#c4c0b3', 'kbt')                                   # switch: up, stop, down; a pipe runs up to the motor
    for v, c in ((1.205, '#3c8f5a'), (1.15, '#c23b30'), (1.095, '#2f3436')): m.box('body', w + .02, v - .018, .035, w + .062, v + .018, .042, c, 'k')
    return m
def shutter_half(): return shutter(1.25)
def shutter_dented(): return shutter(0, True)

# ---- upper floors
def shell():                            # the two side walls and the back of one floor; the front is a separate part
    m = Mesh(); H = [(-1.6, 1., -.4, 2.4), (.85, 1.75, 1.55, 2.35)]; m.shade = grime([(-1.7, -.3, 1.), (.75, 1.65, 1.75)], foot=.04, top=F + .9, s=4, rough=.14)
    for n, x in (('x+', W), ('x-', -W)): m.wall('body', n, x, -D, 0, 0, F, '#b3b0a7', step=.3, up=.83)
    m.wall('body', 'z-', -D, -W, W, 0, F, '#bdb9ae', H, .4, .12); m.shade = None; [m.box('body', a - .08, b - .07, -D - .09, c + .08, b, -D, SLAB, 'f') for a, b, c, d in H]
    m.rod('body', (2.0, 0, -D - .07), (2.0, F, -D - .07), .05, '#c9c5b6', k=8, caps=False); m.rod('body', (.3, 0, -D - .06), (.3, F, -D - .06), .035, '#b9b5a8', k=6, caps=False)
    m.sockets = {'window_half': [[-1., 1., -D, 180]], 'window_bath': [[1.2, 1.75, -D, 180]], 'ac': [[-1.9, .45, -D, 180]], 'up': [[0, F, 0]]}; return m

def band(m, z=0., out=.06, drain=True):
    m.shade = grime(foot=.1, rough=.2, s=7); m.box('body', -W, 0, z - .02, W, .16, z + out, '#c4c0b4', 'lrk')
    if drain: m.shade = None; m.rod('body', (W - .1, 0, .1), (W - .1, F, .1), .045, '#d2cebf', k=8, caps=False); [m.box('body', W - .16, y, 0, W - .04, y + .04, .15, '#a9a69a', 'k') for y in (.7, 2.6)]

def front_wide():                       # one wide window under a concrete rain ledge
    m = Mesh(); h = (-1.2, 1., 1.2, 2.4); m.shade = grime([(-1.35, 1.35, .93), (-1.5, 1.5, 2.55)], low=.16, foot=.12, top=F, s=1); m.wall('tint', 'z+', 0, -W, W, .0, F, WHITE, [h], .25, .2); band(m)
    m.shade = grime(foot=0, rough=.3, s=3); m.box('body', -1.5, 2.55, 0, 1.5, 2.65, .5, '#c4c0b4', 'k'); m.box('body', -1.32, .92, -.02, 1.32, 1., .1, '#c4c0b4', 'k')
    m.sockets = {'window_wide': [[0, 1., 0]], 'ac': [[1.62, .3, 0]], 'up': [[0, F, 0]]}; return m

def front_two():                        # two windows, vertical fins between them
    m = Mesh(); H = [(-1.65, 1., -.45, 2.4), (.45, 1., 1.65, 2.4)]; m.shade = grime([(-1.75, -.35, .93), (.35, 1.75, .93)], low=.16, foot=.12, top=F, s=5); m.wall('tint', 'z+', 0, -W, W, 0, F, WHITE, H, .25, .2); band(m)
    for a, b, c, d in H: m.shade = grime(foot=0, rough=.3, s=a); m.box('body', a - .1, .92, -.02, c + .1, 1., .1, '#c4c0b4', 'k'); m.box('body', a - .1, 2.4, -.02, c + .1, 2.49, .35, '#c4c0b4', 'k')
    m.shade = grime(foot=.1, top=F, s=9)
    for x in (-.27, 0, .27): m.box('body', x - .05, .16, 0, x + .05, F, .22, '#d6d1c3', 'kbt')
    m.sockets = {'window_half': [[-1.05, 1., 0], [1.05, 1., 0]], 'ac': [[-1.05, .22, 0]], 'up': [[0, F, 0]]}; return m

def front_balcony():                    # recessed balcony: low tiled wall, steel rail, sliding door behind
    m = Mesh(); d = -1.3; o = W - .3; h = (-1.2, .12, 1.2, 2.32); m.shade = grime([(-o, o, .9)], low=.16, foot=.12, top=F, s=8)
    m.wall('tint', 'z+', 0, -W, W, 0, F, WHITE, [(-o, .9, o, 2.85)], .25); m.shade = lambda p, n: .82 - .1 * noise(p[0] * 2, p[1] * 2)
    m.wall('tint', 'z-', -.14, -o, o, .1, .9, WHITE, step=1); m.wall('tint', 'z+', d, -o, o, .1, 2.95, WHITE, [h], .6, .15); [m.wall('tint', 'x-' if x > 0 else 'x+', x * o, d, 0, .1, 2.95, WHITE, step=.7) for x in (-1, 1)]
    m.quad('tint', (-o, 2.85, 0), (o, 2.85, 0), (o, 2.85, -.14), (-o, 2.85, -.14), WHITE, (0, -1, 0)); m.wall('tint', 'z-', -.14, -o, o, 2.85, 2.95, WHITE, step=5)
    m.quad('body', (-o, .1, d), (o, .1, d), (o, .1, -.14), (-o, .1, -.14), '#9a5f4a', (0, 1, 0)); m.quad('body', (-o, 2.95, d), (o, 2.95, d), (o, 2.95, -.1), (-o, 2.95, -.1), '#dedacf', (0, -1, 0)); band(m)
    m.shade = grime(foot=0, rough=.25); m.box('body', -o, .88, -.17, o, .94, .04, '#c4c0b4'); m.shade = None; [m.bar('metal', (-o, y, -.07), (o, y, -.07), .045, STEEL) for y in (1.06, 1.18)]; [m.bar('metal', (x, .94, -.07), (x, 1.18, -.07), .035, STEEL) for x in np.linspace(-o + .1, o - .1, 6)]
    m.rod('metal', (-o, 2.45, -.75), (o, 2.45, -.75), .016, STEEL, k=6, caps=False); m.sockets = {'door_balcony': [[0, .12, d]], 'ac': [[-1.4, .1, -1.05, 90]], 'up': [[0, F, 0]]}; return m

# ---- windows: origin is the bottom middle of the opening, on the wall face
def pane(w, h, n, mull=.045, z=-.13, col=ALU, tint=None, rail=None):
    m = Mesh(); a = -w / 2; f = .05; r = np.random.default_rng(int(w * 100 + h * 10)); C = tint or ('#33454b', '#2c3d43', '#3a4c50', '#30424a')
    m.box('metal', a, 0, z - .06, -a, f, z + .05, col, 'kb'); m.box('metal', a, h - f, z - .06, -a, h, z + .05, col, 'kt'); m.box('metal', a, 0, z - .06, a + f, h, z + .05, col, 'kl'); m.box('metal', -a - f, 0, z - .06, -a, h, z + .05, col, 'kr'); s = (w - 2 * f) / n
    for i in range(n):
        x, zz = a + f + i * s, z - .02 - .025 * (i % 2); k = C[i % len(C)]; m.shade = lambda p, q: 1.1 - .35 * (p[1] / h) - .1 * noise(p[0] * 3, p[1] * 2)
        m.quad('glass', (x, f, zz), (x + s, f, zz), (x + s, h - f, zz), (x, h - f, zz), k, (0, 0, 1)); m.shade = None
        for u in (x, x + s - mull): m.box('metal', u, f, zz, u + mull, h - f, zz + .025, col, 'kbt')
        for v in (f, h - f - mull): m.box('metal', x, v, zz, x + s, v + mull, zz + .024, col, 'klr')
        if rail: m.box('metal', x, rail, zz, x + s, rail + mull, zz + .024, col, 'klr')
    return m
def window_wide(): return pane(2.4, 1.4, 4)
def window_half(): return pane(1.2, 1.4, 2)
def window_bath(): return pane(.7, .6, 2, .03, col='#d9dbd8', tint=('#8fa3a0', '#859a98'))
def door_balcony(): return pane(2.4, 2.2, 3, .06, z=-.08, rail=.85)

def grille(w):                          # 鐵窗: a steel cage outside the window with a small tin roof
    m = Mesh(); a, h, d = w / 2 + .1, 1.6, .55; b0 = -.12; m.shade = lambda p, n: 1 - .25 * noise(p[0] * 6, p[1] * 5); c = '#dfe1de'; t = .022
    for y in (b0, b0 + .5, h - .35, h): m.bar('tint', (-a, y, d), (a, y, d), .032, c); [m.bar('tint', (x * a, y, .0), (x * a, y, d), .032, c) for x in (-1, 1)]
    n = round(2 * a / .125); [m.bar('tint', (x, b0, d), (x, h, d), t if abs(x) < a - .01 else .034, c) for x in np.linspace(-a, a, n + 1)]
    for x in (-a, a): [m.bar('tint', (x, b0, z), (x, h, z), t, c) for z in np.linspace(.02, d, 5)[:-1]]
    for z in np.linspace(.06, d - .06, 4): m.bar('tint', (-a, b0, z), (a, b0, z), t, c)
    for i in range(round(w / 1.2)):     # hoop pattern in the middle row, one per window sash
        cx = -w / 2 + .6 + i * 1.2; T = np.linspace(0, 2 * math.pi, 13); [m.bar('tint', (cx + .2 * math.cos(p), .82 + .2 * math.sin(p), d + .02), (cx + .2 * math.cos(q), .82 + .2 * math.sin(q), d + .02), .02, c) for p, q in zip(T, T[1:])]
    m.shade = lambda p, n: 1 - .2 * noise(p[0] * 3, p[2] * 4); m.tin((-a - .08, h + .3, .0), (a + .08, h + .3, .0), (0, -.24, d + .2), (0, 1, .32), '#a8b8b0', 'body', .16, .018, bits=1); m.shade = None
    m.rod('body', (-w * .3, b0 + .02, .3), (-w * .3, b0 + .2, .3), .08, '#9a5a40', .11, 8); r = np.random.default_rng(3)
    for i in range(7): t0 = i * .9; m.quad('body', (-w * .3, b0 + .18, .3), (-w * .3 + .05 * math.cos(t0 + 1), b0 + .38, .3 + .05 * math.sin(t0 + 1)), (-w * .3 + .2 * math.cos(t0), b0 + .48, .3 + .15 * math.sin(t0)), (-w * .3 + .05 * math.cos(t0 - 1), b0 + .36, .3 + .05 * math.sin(t0 - 1)), ('#4f7d3c', '#6a9450')[i % 2], (0, 1, .4)); m.quad('body', (-w * .3, b0 + .175, .3), (-w * .3 + .05 * math.cos(t0 + 1), b0 + .375, .3 + .05 * math.sin(t0 + 1)), (-w * .3 + .2 * math.cos(t0), b0 + .475, .3 + .15 * math.sin(t0)), (-w * .3 + .05 * math.cos(t0 - 1), b0 + .355, .3 + .05 * math.sin(t0 - 1)), '#44692f', (0, -1, -.4))
    return m
def grille_wide(): return grille(2.4)
def grille_half(): return grille(1.2)

# ---- air conditioners: origin on the wall, bottom of the unit
def ac_split():
    m = Mesh(); w, h, z0, z1 = .41, .56, .12, .44; m.shade = grime(foot=.18, rough=.2, s=2); m.box('body', -w, 0, z0, w, h, z1, '#dedcd2'); m.shade = None; c = np.array([-.11, .28, z1 + .004]); R = .225
    P = [c + R * np.array([math.cos(t), math.sin(t), 0]) for t in np.linspace(0, 2 * math.pi, 21)]
    for p, q in zip(P, P[1:]): m.quad('body', c, p, (p + q) / 2, q, '#2d3133', (0, 0, 1))
    for r in (.06, .12, .175, .228): Q = [c + [r * math.cos(t), r * math.sin(t), .012] for t in np.linspace(0, 2 * math.pi, 17)]; [m.bar('body', p, q, .009, '#c9c8c0') for p, q in zip(Q, Q[1:])]
    for t in np.arange(0, 2 * math.pi, math.pi / 4): m.bar('body', c + [0, 0, .014], c + [.228 * math.cos(t), .228 * math.sin(t), .014], .01, '#c9c8c0')
    for y in np.arange(.08, .5, .05): m.box('body', .2, y, z1, .36, y + .02, z1 + .008, '#9b9a92', 'k')
    for x in (-.3, .3): m.bar('metal', (x, -.02, 0), (x, -.02, .5), .035, RUST); m.bar('metal', (x, -.34, .01), (x, -.03, .42), .028, RUST); m.bar('metal', (x, -.36, .015), (x, 0, .015), .035, RUST)
    m.rod('body', (w, .15, .25), (w + .09, .15, .22), .03, '#e6e4da', k=6); m.rod('body', (w + .08, .16, .2), (w + .08, .16, 0), .03, '#e6e4da', k=6); m.rod('body', (w + .08, .13, .22), (w + .08, -.3, .05), .012, '#b9b7ac', k=5); return m

def ac_window():                        # sits in the wall under a small tin roof
    m = Mesh(); w = .33; m.shade = grime(foot=.2, rough=.2, s=6); m.box('body', -w, 0, 0, w, .43, .42, '#d3cfc1', 'k'); m.shade = None; m.quad('body', (-w + .04, .05, .423), (w - .04, .05, .423), (w - .04, .38, .423), (-w + .04, .38, .423), '#3a3d3c', (0, 0, 1))
    for x in np.linspace(-w + .05, w - .05, 14): m.bar('body', (x, .05, .43), (x, .38, .43), .012, '#c2beb1')
    for x in (-1, 1): [m.box('body', *((x * w, y, .1) if x > 0 else (x * w - .006, y, .1)), *((x * w + .006, y + .02, .36) if x > 0 else (x * w, y + .02, .36)), '#8f8c80') for y in np.arange(.08, .36, .05)]; m.bar('metal', (x * .27, -.02, 0), (x * .27, -.02, .44), .035, RUST); m.bar('metal', (x * .27, -.33, .01), (x * .27, -.03, .36), .025, RUST)
    m.tin((-w - .08, .66, 0), (w + .08, .66, 0), (0, -.13, .56), (0, 1, .23), '#a5b0ac', 'body', .13, .015, bits=1); return m

# ---- roof
def roof_flat():                        # green waterproof floor inside a one metre wall; everything on the roof stands on y = 0
    m = Mesh(); h, t = 1.0, .15; m.shade = grime([(-W, W, h)], foot=.1, top=h, s=11); m.wall('tint', 'z+', 0, -W, W, 0, h, WHITE, step=.25); m.shade = grime(foot=0, top=h, s=4, rough=.14)
    m.wall('body', 'z-', -D, -W, W, 0, h, '#bdb9ae', step=.3); [m.wall('body', n, x, -D, 0, 0, h, '#b3b0a7', step=.3) for n, x in (('x+', W), ('x-', -W))]
    m.shade = grime(foot=.4, top=h, s=13, rough=.2); m.wall('body', 'z-', -t, -W + t, W - t, 0, h, '#c0bcb0', step=.6); m.wall('body', 'z+', -D + t, -W + t, W - t, 0, h, '#c0bcb0', step=.6); [m.wall('body', n, x, -D + t, -t, 0, h, '#c0bcb0', step=.8) for n, x in (('x-', W - t), ('x+', -W + t))]
    m.shade = grime(rough=.3, foot=0, s=14); m.box('body', -W, h, -t - .02, W, h + .06, .05, '#a5a299', 'lr'); m.box('body', -W, h, -D - .04, W, h + .06, -D + t + .02, '#a5a299', 'lr'); [m.box('body', *sorted((x * W, x * (W - t - .02)))[:1], h, -D + t, sorted((x * W, x * (W - t - .02)))[1], h + .06, -t, '#a5a299', 'kf') for x in (-1, 1)]
    m.shade = lambda p, n: 1.05 - .42 * noise(p[0] * 1.4, p[2] * 1.1, 2) - .25 * math.exp(-min(W - t - abs(p[0]), -t - p[2], p[2] + D - t) / .3); X, Z = np.linspace(-W + t, W - t, 9), np.linspace(-D + t, -t, 21)
    for a, b in zip(X, X[1:]):
        for c, d in zip(Z, Z[1:]): m.quad('body', (a, .004, c), (b, .004, c), (b, .004, d), (a, .004, d), '#5f8a74', (0, 1, 0))
    m.sockets = {'stair_house': [[0, 0, -8.6]], 'water_tank': [[-1., 0, -10.6], [1., 0, -10.6]], 'roof_tin': [[0, 0, 0]], 'tin_room': [[0, 0, -4.2]]}; return m

def stair_house():                      # 樓梯間: 2.8 wide, 3.2 deep, 2.4 high, flat top holds a water tank
    m = Mesh(); w, d, h = 1.4, 3.2, 2.4; hole = (-.95, .05, -.05, 2.05); m.shade = grime([(-w, w, h)], foot=.25, top=h, s=15); m.wall('tint', 'z+', 0, -w, w, 0, h, WHITE, [hole, (.35, 1.2, 1.05, 1.8)], .3, .12); m.wall('tint', 'z-', -d, -w, w, 0, h, WHITE, step=.5); [m.wall('tint', n, x, -d, 0, 0, h, WHITE, step=.5) for n, x in (('x+', w), ('x-', -w))]
    m.shade = grime(rough=.35, foot=0, s=16); m.box('body', -w - .18, h, -d - .18, w + .18, h + .14, .45, '#a5a299'); m.shade = grime(low=.05, foot=.3, rough=.2, s=17); m.box('body', -.95, .05, -.12, -.05, 2.05, -.07, '#5b7f86', 'kbt'); m.shade = None
    m.box('body', -.85, 1.15, -.07, -.15, 1.9, -.055, '#4b6c73', 'k'); m.box('body', -.85, .2, -.07, -.15, .95, -.055, '#4b6c73', 'k'); m.rod('metal', (-.17, 1.03, -.07), (-.17, 1.03, 0), .025, STEEL, k=6); m.box('body', -1.05, 0, 0, .05, .05, .3, CEMENT, 'kb')
    m.sockets = {'window_bath': [[.7, 1.2, 0]], 'water_tank': [[0, h + .14, -1.7]]}; return m

def roof_tin():                         # 鐵皮屋頂: open steel frame over the whole roof, gable to the street; eaves 2.4, ridge 3.4
    m = Mesh(); e, r, x1, z0, z1 = 2.4, 3.4, W + .12, -D - .25, .35; m.shade = lambda p, n: 1 - .16 * noise(p[0] * 3, p[2] * .8) - .14 * min(1, abs(p[0]) / W) * noise(p[2] * 6, 0)
    for s in (-1, 1): m.tin((0, r, z0), (0, r, z1), (s * x1, e - r, 0), (s * (r - e), x1, 0), pitch=.24)
    m.shade = None; m.bar('tint', (0, r + .03, z0), (0, r + .03, z1), .3, '#dfe2df', .03); P, B = '#6f7b80', '#7d888c'
    for z in np.linspace(-D + .3, -.3, 5):
        for s in (-1, 1): m.bar('body', (s * (W - .25), 0, z), (s * (W - .25), e + .06, z), .09, P); m.bar('body', (s * (W + .05), e - .06, z), (0, r - .07, z), .07, B)
        m.bar('body', (-W + .2, e, z), (W - .2, e, z), .07, B); m.bar('body', (0, e, z), (0, r - .08, z), .05, B)
    for s in (-1, 1): [m.bar('body', (s * (W + .05) * k, r + (e - r) * k - .05, z0 + .1), (s * (W + .05) * k, r + (e - r) * k - .05, z1 - .1), .05, B) for k in (.2, .6, .97)]
    m.shade = lambda p, n: 1 - .2 * noise(p[0] * 3, p[1] * 3); n = 24                 # closed gable triangles
    for z, o in ((z1 - .15, 1), (z0 + .15, -1)):
        for i in range(n):
            a, b = -W + 2 * W * i / n, -W + 2 * W * (i + 1) / n; ya, yb = (r - (r - e) * abs(v) / x1 - .03 for v in (a, b)); k, q = .03 * (i % 2), .03 * (1 - i % 2); [m.quad('tint', (a, e, z + k), (b, e, z + q), (b, yb, z + q), (a, ya, z + k), c, (0, 0, f)) for c, f in (('#eef0ed', o), ('#a4a6a3', -o))]
    return m

def tin_room():                         # 頂樓加蓋: a closed tin room 4.2 wide, 5.2 deep, roof slopes to the back
    m = Mesh(); w, d, hf, hb = 2.1, 5.2, 2.75, 2.3; m.shade = grime(foot=.35, top=2.6, s=20, rough=.15); Y = lambda z: hf + (hb - hf) * (-z / d)
    def sheet(a, b, y0, ya, yb, n):     # upright ribbed wall between two ground points
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); k = max(1, round(L / .2)); nn = np.array(n, float)
        for i in range(k):
            for t0, t1, o0, o1 in ((0, .55, 0, 0), (.55, .65, 0, 1), (.65, .9, 1, 1), (.9, 1, 1, 0)):
                p, q = (i + t0) / k, (i + t1) / k; P, Q = a + (b - a) * p + nn * .025 * o0, a + (b - a) * q + nn * .025 * o1; tp, tq = ya + (yb - ya) * p, ya + (yb - ya) * q
                for u in range(2): m.quad('tint', *[(X[0], y0 + (T - y0) * v / 2, X[1]) for X, T, v in ((P, tp, u), (Q, tq, u), (Q, tq, u + 1), (P, tp, u + 1))], '#eef0ed', (n[0], 0, n[1]))
    sheet((-w, 0), (-1.25, 0), 0, hf, hf, (0, 1)); sheet((-.35, 0), (.1, 0), 0, hf, hf, (0, 1)); sheet((1.7, 0), (w, 0), 0, hf, hf, (0, 1)); sheet((-1.25, 0), (-.35, 0), 2.05, hf, hf, (0, 1)); sheet((.1, 0), (1.7, 0), 0, 1., 1., (0, 1)); sheet((.1, 0), (1.7, 0), 2., hf, hf, (0, 1))
    sheet((-w, -d), (w, -d), 0, hb, hb, (0, -1)); sheet((w, 0), (w, -d), 0, hf, hb, (1, 0)); sheet((-w, 0), (-w, -d), 0, hf, hb, (-1, 0)); m.shade = None
    for x, y, u, v in ((.1, 1., 1.7, 2.),): m.box('metal', x, y, -.06, u, v, .03, ALU, 'kf'); m.quad('glass', (x, y, 0), (u, y, 0), (u, v, 0), (x, v, 0), '#33454b', (0, 0, 1)); [m.box('metal', a, y, 0, a + .05, v, .04, ALU, 'k') for a in (x, (x + u) / 2 - .025, u - .05)]; [m.box('metal', x, b, 0, u, b + .05, .04, ALU, 'k') for b in (y, v - .05)]
    m.shade = grime(foot=.3, rough=.2, s=22); m.box('body', -1.25, 0, -.04, -.35, 2.05, .01, '#8c9698', 'kbt'); m.shade = None; m.rod('metal', (-.47, 1.0, 0), (-.47, 1.0, .07), .025, STEEL, k=6)
    for x in (-w, w): m.bar('body', (x, 0, .01), (x, hf, .01), .06, '#d5d8d5')
    m.shade = lambda p, n: 1 - .28 * noise(p[0] * 3, p[2] * 1.2, 4); m.tin((-w - .2, hf + .06, .4), (w + .2, hf + .06, .4), (0, (hb - hf) * (d + .7) / d, -d - .7), (0, d, hf - hb)); return m

# ---- water tanks
def water_tank():                       # stainless steel, upright, on a steel stand
    m = Mesh(); y, R, H = .75, .55, 1.35; m.shade = lambda p, n: 1 - .15 * noise(p[0] * 4, p[1] * 6); P = [(0, 0), (R * .55, 0), (R, .1)]; n = 5; s = (H - .1) / n
    for i in range(n): b = .1 + i * s; P += [(R, b + s * .35), (R + .022, b + s * .5), (R, b + s * .65), (R, b + s)]
    P += [(R * .93, H + .06), (R * .42, H + .25), (R * .4, H + .3), (0, H + .33)]; m.lathe('metal', (0, y, 0), P, '#dfe3e4', 24); m.lathe('metal', (0, y + H + .3, 0), [(.17, 0), (.17, .07), (.12, .1), (0, .11)], '#c5cacc', 14)
    L = .42; c = '#7f8a8e'; m.shade = lambda p, n: 1 - .4 * noise(p[0] * 9, p[1] * 7)
    for x in (-L, L):
        for z in (-L, L): m.bar('body', (x, 0, z), (x, y + .05, z), .06, c); m.box('body', x - .08, 0, z - .08, x + .08, .04, z + .08, CEMENT, 'b')
    for q in (y - .03, .25):
        for u in (-L, L): m.bar('body', (-L, q, u), (L, q, u), .05, c); m.bar('body', (u, q, -L), (u, q, L), .05, c)
    for u in (-L, L): m.bar('body', (-L, .25, u), (L, y - .05, u), .03, c)
    m.shade = None; m.rod('body', (.3, y + .02, 0), (.3, 0, 0), .028, '#c9c5b6', k=6); m.rod('body', (0, y + 1.25, -R - .03), (0, 0, -R - .03), .022, '#5f7fa0', k=6); m.rod('body', (0, y + 1.25, -R - .03), (0, y + 1.25, -R + .05), .022, '#5f7fa0', k=6); return m

def water_tank_flat():                  # stainless steel, lying on its side
    m = Mesh(); R, L, y = .48, .85, .95; m.shade = lambda p, n: 1 - .15 * noise(p[0] * 5, p[1] * 5); T = np.linspace(0, 2 * math.pi, 23); P = [(0, -L - .2), (.25, -L - .17), (.42, -L - .08), (R, -L)]
    for i in range(6): b = -L + 2 * L * i / 6; s = 2 * L / 6; P += [(R, b + s * .35), (R + .02, b + s * .5), (R, b + s * .65), (R, b + s)]
    P += [(.42, L + .08), (.25, L + .17), (0, L + .2)]; d = lambda t: np.array([0, math.cos(t), math.sin(t)]); c = np.array([0, y, 0])
    for (r0, a), (r1, b) in zip(P, P[1:]):
        t = np.array([r1 - r0, b - a]); t = t / np.linalg.norm(t); N = lambda q: d(q) * t[1] + np.array([-t[0], 0, 0])
        for p, q in zip(T, T[1:]): m.quad('metal', c + d(p) * r0 + [a, 0, 0], c + d(q) * r0 + [a, 0, 0], c + d(q) * r1 + [b, 0, 0], c + d(p) * r1 + [b, 0, 0], '#dfe3e4', N((p + q) / 2), [N(p), N(q), N(q), N(p)])
    m.lathe('metal', (0, y + R - .02, 0), [(.17, 0), (.17, .1), (.12, .13), (0, .14)], '#c5cacc', 14); g = '#7f8a8e'
    for x in (-.6, .6):
        for z in (-.36, .36): m.bar('body', (x, 0, z), (x, y - .22, z), .06, g)
        m.bar('body', (x, y - .5, -.4), (x, y - .5, .4), .06, g); m.bar('body', (x, y - .5, 0), (x, y - .46, 0), .3, g)
    for z in (-.36, .36): m.bar('body', (-.6, .2, z), (.6, .2, z), .05, g)
    m.rod('body', (.3, y - R, 0), (.3, 0, 0), .028, '#c9c5b6', k=6); return m

PARTS = [(arcade, '騎樓', 'wall_tile'), (room, '一樓空屋', None), (shutter, '鐵捲門', None), (shutter_half, '鐵捲門（半開）', None), (shutter_dented, '鐵捲門（撞凹）', None),
         (shell, '樓層側牆和後牆', None), (front_wide, '外牆：一扇大窗', 'wall_tile'), (front_two, '外牆：兩扇窗', 'wall_tile'), (front_balcony, '外牆：陽台', 'wall_tile'),
         (window_wide, '鋁窗（四片）', None), (window_half, '鋁窗（兩片）', None), (window_bath, '浴室氣窗', None), (door_balcony, '陽台落地門', None), (grille_wide, '鐵窗（大）', None), (grille_half, '鐵窗（小）', None),
         (ac_split, '分離式冷氣室外機', None), (ac_window, '窗型冷氣', None),
         (roof_flat, '頂樓和女兒牆', 'wall_tile'), (stair_house, '樓梯間', None), (roof_tin, '鐵皮屋頂', None), (tin_room, '頂樓加蓋鐵皮屋', None), (water_tank, '水塔（直立）', None), (water_tank_flat, '水塔（橫躺）', None)]
FOLDER = {n: d for d, names in {'ground_floor': 'arcade room shutter shutter_half shutter_dented', 'walls': 'shell front_wide front_two front_balcony', 'windows': 'window_wide window_half window_bath door_balcony grille_wide grille_half', 'utilities': 'ac_split ac_window water_tank water_tank_flat', 'roofs': 'roof_flat stair_house roof_tin tin_room'}.items() for n in names.split()}
if __name__ == '__main__':
    f = os.path.join(OUT, 'index.json'); raw = open(f, encoding='utf8').read(); ix = json.loads(raw); items = {}
    for fn, zh, tex in PARTS: n = fn.__name__; items[n] = {'zh': zh, **fn().save(n, FOLDER[n]), **({'tint_texture': f'base/textures/surface/{tex}_c.webp'} if tex else {})}; print(n, items[n]['tris'], items[n]['size'])
    ix['categories'][KIND] = {'zh': '房屋零件', 'items': items}; open(f, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
