"""Builder for the textured, weathered street pieces (apocalypse.py): shapes in, glb out with one shared picture
(styles/modern/realistic/tex/debris_c.jpg, 16 tiles) and tint + soft shadow + grime in vertex colours.
  needs numpy, scipy, pillow"""
import json, math, os, struct
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); REAL = os.path.join(ROOT, 'styles/modern/realistic')
TILES = ['concrete', 'rust', 'paint', 'wood', 'cardboard', 'burlap', 'canvas', 'plastic', 'asphalt', 'brick', 'steel', 'paper', 'ribbed', 'tile', 'rubber', 'flat']
T, PAD, SPAN = 512, 8, 1.2            # tile pixels, margin, metres one tile covers

def noise(n, s, rng): a = gaussian_filter(rng.standard_normal((n, n)), s, mode='wrap'); return a / (a.std() + 1e-9)

def atlas(path):
    rng = np.random.default_rng(7); A = np.zeros((4 * T, 4 * T, 3)); n = T
    y, x = np.mgrid[0:n, 0:n] / n
    for i, k in enumerate(TILES):
        f = noise(n, 1, rng); m = noise(n, 7, rng); b = noise(n, 40, rng); v = np.ones((n, n)) * .86; c = np.ones((n, n, 3))
        stain = np.clip(noise(n, 22, rng) - .7, 0, 2)
        if k == 'concrete': v += .025 * f + .035 * m + .05 * b - .09 * stain - .25 * (noise(n, 2, rng) > 2.4)
        elif k == 'rust': r = np.clip(noise(n, 14, rng) * .8 + noise(n, 3, rng) * .5 + .1, 0, 1); v += .03 * f + .06 * m - .08 * stain; c = 1 - r[..., None] * (1 - np.array([.72, .45, .28]))
        elif k == 'paint': chip = (noise(n, 5, rng) + noise(n, 24, rng) > 3.0); v += .015 * f + .03 * b - .1 * stain; c[chip] = (.55, .38, .27); v -= .05 * gaussian_filter(rng.standard_normal((n, n)), (30, 1), mode='wrap') * 4
        elif k == 'wood': g = gaussian_filter(rng.standard_normal((n, n)), (1.2, 25), mode='wrap'); g /= g.std(); v += .09 * g + .03 * f + .05 * b; v -= .25 * ((y * 8) % 1 < .025)
        elif k == 'cardboard': v += .03 * f + .03 * b - .07 * stain + .012 * np.sin(x * 2 * math.pi * 64)
        elif k in ('burlap', 'canvas'): p = 48 if k == 'burlap' else 90; v += (.07 if k == 'burlap' else .045) * np.sin(x * 2 * math.pi * p) * np.sin(y * 2 * math.pi * p) + .035 * f + .06 * b + .03 * m - .08 * stain
        elif k == 'plastic': v += .10 * noise(n, 9, rng) * .6 + .05 * b + .02 * f
        elif k == 'asphalt': v += .12 * noise(n, 2, rng) + .05 * b
        elif k == 'brick':
            row = np.floor(y * 16); u = (x * 5 + .5 * (row % 2)) % 1; mortar = ((y * 16) % 1 < .12) | (u < .035); v += .03 * f + .07 * m + .05 * np.sin(row * 12.9 + np.floor(x * 5 + .5 * (row % 2)) * 7.7); v[mortar] = .97; c[~mortar] = (1, .9, .85)
        elif k == 'steel': v += .02 * f + .04 * b - .08 * stain + .025 * noise(n, (1), rng)
        elif k == 'paper': v += .08 + .012 * f + .02 * b - .06 * stain; lines = ((y * 40) % 1 < .3) & (noise(n, 2, rng) > 0) & (x > .1) & (x < .9) & (y > .12) & (y < .88); v[lines] -= .22
        elif k == 'ribbed': v += .16 * np.sin(y * 2 * math.pi * 14) + .025 * f - .12 * stain
        elif k == 'tile':
            seam = ((x * 14) % 1 < .07) | ((y * 14) % 1 < .07); v += .025 * f + .05 * np.sin(np.floor(x * 14) * 5.1 + np.floor(y * 14) * 3.3) - .12 * stain; v[seam] = .55
        elif k == 'rubber': v += .03 * f + .03 * b
        else: v = np.ones((n, n)) * .9 + .006 * f
        A[(i // 4) * T:(i // 4 + 1) * T, (i % 4) * T:(i % 4 + 1) * T] = np.clip(v[..., None] * c, 0, 1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray((A * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(path, quality=86)

lin = lambda h: np.array([(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))])

def rot(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])

class Kit:
    def __init__(s, seed=1): s.F = []; s.rng = np.random.default_rng(seed)      # (3x3 points, 3x3 normals, tile, colour, gloss)
    def tri(s, p, col, tile='flat', n=None, gloss=False):
        p = np.array(p, float); f = np.cross(p[1] - p[0], p[2] - p[0]); l = np.linalg.norm(f)
        if l < 1e-9: return
        s.F.append((p, np.array(n, float) if n is not None else np.tile(f / l, (3, 1)), TILES.index(tile), lin(col), gloss))
    def poly(s, pts, col, tile='flat', gloss=False, n=None):
        for i in range(1, len(pts) - 1): s.tri([pts[0], pts[i], pts[i + 1]], col, tile, None if n is None else [n[0], n[i], n[i + 1]], gloss)
    def hull(s, pts, col, tile, gloss=False, smooth=False):
        from scipy.spatial import ConvexHull
        P = np.array(pts, float); H = ConvexHull(P); mid = P[H.vertices].mean(0)
        for ix, eq in zip(H.simplices, H.equations):
            a, b, c = P[ix]
            if np.cross(b - a, c - a) @ eq[:3] < 0: b, c = c, b
            s.tri([a, b, c], col, tile, None, gloss)
    def box(s, c, size, col, tile='paint', R=None, bev=.012, gloss=False):
        h = np.array(size, float) / 2; b = min(bev, h.min() * .6); R = np.eye(3) if R is None else R; pts = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    q = np.array([sx, sy, sz]) * h
                    for k in range(3):
                        e = q.copy()
                        for j in range(3):
                            if j != k: e[j] -= np.sign(e[j]) * b
                        pts.append(R @ e + np.array(c, float))
        s.hull(pts, col, tile, gloss)
    def rings(s, P, col, tile, cap=(True, True), gloss=False, smooth=True, closed=True):
        """loft: list of rings (same length), counter-clockwise seen looking back along the run"""
        P = [np.array(r, float) for r in P]; m = len(P[0])
        N = []
        for i, r in enumerate(P):
            a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; along = b.mean(0) - a.mean(0); row = []
            for k in range(m):
                t = r[(k + 1) % m] - r[k - 1]; al = P[min(i + 1, len(P) - 1)][k] - P[max(i - 1, 0)][k]; n = np.cross(t, al)
                if np.linalg.norm(n) < 1e-9: n = r[k] - r.mean(0)
                if n @ (r[k] - r.mean(0)) < 0: n = -n
                row.append(n / (np.linalg.norm(n) + 1e-12))
            N.append(row)
        for i in range(len(P) - 1):
            for k in range(m if closed else m - 1):
                j = (k + 1) % m; q = [P[i][k], P[i][j], P[i + 1][j], P[i + 1][k]]; nn = [N[i][k], N[i][j], N[i + 1][j], N[i + 1][k]]
                for ix in ((0, 1, 2), (0, 2, 3)):
                    p = [q[t] for t in ix]; f = np.cross(p[1] - p[0], p[2] - p[0]); avg = sum(nn[t] for t in ix)
                    if f @ avg < 0: ix = ix[::-1]; p = [q[t] for t in ix]
                    s.tri(p, col, tile, [nn[t] for t in ix] if smooth else None, gloss)
        for end, on in ((0, cap[0]), (-1, cap[1])):
            if on:
                r = P[end]; out = r.mean(0) - P[1 if end == 0 else -2].mean(0); c = r.mean(0)
                for k in range(m):
                    p = [c, r[k], r[(k + 1) % m]]
                    if np.cross(p[1] - p[0], p[2] - p[0]) @ out < 0: p = [c, p[2], p[1]]
                    s.tri(p, col, tile, None, gloss)
    def tube(s, path, r, col, tile='steel', k=8, cap=True, gloss=False):
        path = np.array(path, float); rr = np.broadcast_to(np.array(r, float), (len(path),)); P = []; u = None
        for i, p in enumerate(path):
            d = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; d /= np.linalg.norm(d)
            if u is None: u = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0])
            u = u - d * (u @ d); u /= np.linalg.norm(u); v = np.cross(d, u)
            P.append([p + rr[i] * (math.cos(t) * u + math.sin(t) * v) for t in np.arange(k) * 2 * math.pi / k])
        s.rings(P, col, tile, (cap, cap), gloss)
    def mark(s): return len(s.F)
    def move(s, since, R=np.eye(3), t=(0, 0, 0)):
        for i in range(since, len(s.F)):
            p, n, tl, c, g = s.F[i]; s.F[i] = (p @ R.T + np.array(t, float), n @ R.T, tl, c, g)
    def ground(s, since, y=0.):
        low = min(f[0][:, 1].min() for f in s.F[since:]); s.move(since, t=(0, y - low, 0))

    # ---------- out ----------
    def split(s, mx=.42):
        out = []; todo = list(s.F)
        while todo:
            p, n, tl, c, g = todo.pop(); e = [np.linalg.norm(p[(i + 1) % 3] - p[i]) for i in range(3)]; i = int(np.argmax(e))
            if e[i] <= mx: out.append((p, n, tl, c, g)); continue
            j, k = (i + 1) % 3, (i + 2) % 3; m, mn = (p[i] + p[j]) / 2, n[i] + n[j]; mn = mn / (np.linalg.norm(mn) + 1e-12)
            todo += [(np.array([p[i], m, p[k]]), np.array([n[i], mn, n[k]]), tl, c, g), (np.array([m, p[j], p[k]]), np.array([mn, n[j], n[k]]), tl, c, g)]
        return out

    def save(s, rel, name, tex, grime=.35, ao=True, mx=.42):
        F = s.split(mx); P = np.array([f[0] for f in F]).reshape(-1, 3); N = np.array([f[1] for f in F]).reshape(-1, 3); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
        C = np.repeat([f[3] for f in F], 3, axis=0).astype(float)
        # picture coordinates: flat projection on the face's main axis, kept inside its tile
        UV = np.zeros((len(P), 2))
        for i, (p, n, tl, c, g) in enumerate(F):
            fn = np.abs(np.cross(p[1] - p[0], p[2] - p[0])); ax = int(np.argmax(fn)); uv = p[:, [(2, 1), (0, 2), (0, 1)][ax][0:2]] / SPAN
            if ax == 1: uv = p[:, [0, 2]] / SPAN
            uv = uv * [1, -1]; uv -= np.floor(uv.min(0)); hi = uv.max(0); uv -= np.maximum(hi - 1, 0); uv = np.clip(uv, 0, 1)
            m = PAD / T; UV[i * 3:i * 3 + 3] = (np.array([tl % 4, tl // 4]) + m + uv * (1 - 2 * m)) / 4
        # soft shadows: rays from every corner against the triangles near it and the ground
        if ao:
            tri = P.reshape(-1, 3, 3); cen = tri.mean(1); tree = cKDTree(cen); reach = .7
            key = np.round(np.hstack([P, N]) * 500).astype(np.int64); U, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
            D = []
            for k in range(20):
                z = (k + .5) / 20; r = math.sqrt(1 - z * z); a = k * 2.39996; D.append((r * math.cos(a), r * math.sin(a), z))
            D = np.array(D); occ = np.zeros(len(U))
            for u, i in enumerate(first):
                n = N[i]; t = np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0]); t /= np.linalg.norm(t); d = D @ np.array([t, np.cross(n, t), n]); o = P[i] + n * .006
                near = tree.query_ball_point(o + n * reach * .4, reach * .75)
                best = np.full(20, reach)
                if near:
                    T3 = tri[near]; e1 = T3[:, 1] - T3[:, 0]; e2 = T3[:, 2] - T3[:, 0]; tv = o - T3[:, 0]; q = np.cross(tv, e1)
                    pv = np.cross(d[:, None, :], e2[None]); det = (pv * e1[None]).sum(2); det[np.abs(det) < 1e-9] = 1e-9
                    bu = (pv * tv[None]).sum(2) / det; bv = d @ q.T / det; dist = (e2 * q).sum(1)[None] / det
                    hit = (bu >= 0) & (bv >= 0) & (bu + bv <= 1) & (dist > .004)
                    best = np.minimum(best, np.where(hit, dist, reach).min(1))
                gd = np.where(d[:, 1] < -1e-3, o[1] / -np.minimum(d[:, 1], -1e-3), reach)
                best = np.minimum(best, np.clip(gd, 0, reach)); occ[u] = (1 - best / reach).mean()
            C *= np.clip(1 - .95 * occ[back.ravel()], .3, 1)[:, None]
        # grime: blotches and a dusty foot
        q = P * 3.1; blot = (np.sin(q[:, 0] * 1.7 + np.sin(q[:, 2] * 2.3)) + np.sin(q[:, 1] * 2.9 + q[:, 0]) + np.sin(q[:, 2] * 1.3 - q[:, 1] * 1.1)) / 3
        C *= (1 - grime * np.clip(blot, 0, 1))[:, None]
        foot = np.clip(1 - P[:, 1] / .35, 0, 1) * grime; C = C * (1 - foot[:, None]) + lin('#6d6253') * foot[:, None] * (C.mean(1)[:, None] > .02)
        gl = np.repeat([f[4] for f in F], 3)
        return write(rel, name, P, N, UV, np.clip(C, 0, 1), gl, tex)

def write(rel, name, P, N, UV, C, gl, tex):
    blob = b''; views = []; acc = []; prims = []; mats = []
    def put(a, typ, ct, target, **kw):
        nonlocal blob
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': target}); blob += a.tobytes(); blob += b'\0' * (-len(blob) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': ct, 'count': len(a), 'type': typ, **kw}); return len(acc) - 1
    tris = 0
    for g, rough, mn in ((False, .9, 'debris'), (True, .28, 'debris_gloss')):
        m = gl == g
        if not m.any(): continue
        rows, ix = np.unique(np.round(np.hstack([P[m], N[m], UV[m], C[m]]), 4).astype('<f4'), axis=0, return_inverse=True)
        ix = ix.ravel().astype('<u2' if len(rows) < 65536 else '<u4'); tris += len(ix) // 3
        at = {'POSITION': put(np.ascontiguousarray(rows[:, :3]), 'VEC3', 5126, 34962, min=rows[:, :3].min(0).tolist(), max=rows[:, :3].max(0).tolist()),
              'NORMAL': put(np.ascontiguousarray(rows[:, 3:6]), 'VEC3', 5126, 34962), 'TEXCOORD_0': put(np.ascontiguousarray(rows[:, 6:8]), 'VEC2', 5126, 34962),
              'COLOR_0': put(np.ascontiguousarray(rows[:, 8:11]), 'VEC3', 5126, 34962)}
        prims.append({'attributes': at, 'indices': put(ix, 'SCALAR', 5123 if ix.itemsize == 2 else 5125, 34963), 'material': len(mats)})
        mats.append({'name': mn, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0, 'roughnessFactor': rough}})
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/street/kitbash.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}], 'meshes': [{'name': name, 'primitives': prims}],
         'materials': mats, 'textures': [{'source': 0, 'sampler': 0}], 'samplers': [{'magFilter': 9729, 'minFilter': 9987}], 'images': [{'uri': tex}], 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); path = os.path.join(REAL, rel, name + '.glb'); os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(blob)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    size = [round(float(v), 2) for v in P.max(0) - P.min(0)]
    print(name, tris, 'tris', size, 'low', round(float(P[:, 1].min()), 3), os.path.getsize(path) // 1024, 'KB')
    return {'file': f'{rel}/{name}.glb', 'tris': tris, 'size': size}
