"""Low-poly statue builder: soft shapes are measured with rays (signed distances), then drawn as clean grids with vertex colours and baked shade.
Units are metres, front is +z, the figure's right hand is -x. Used by arhats.py and king.py."""
import json, math, struct
import numpy as np
from numba import njit, prange                                   # pip install numba

A = lambda *v: np.array(v, float)
unit = lambda v: np.asarray(v, float) / max(np.linalg.norm(v), 1e-12)
def lin(h):
    """'#rrggbb' -> linear rgb"""
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def rot(axis, deg):
    a = math.radians(deg); x, y, z = unit(axis); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K

# ---- signed distances (p: (..., 3)) ----
def ell(p, c, r):
    q = p - np.asarray(c, float); r = np.asarray(r, float) * np.ones(3); a = np.linalg.norm(q / r, axis=-1); b = np.linalg.norm(q / r ** 2, axis=-1); return a * (a - 1) / np.maximum(b, 1e-9)
def cap(p, a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k / 4
def join(k, *d):
    o = d[0]
    for x in d[1:]: o = smin(o, x, k)
    return o
def carve(a, b, k): return -smin(-a, b, k)
def reach(sdf, O, D, far=1.4, n=90):
    """distance along each ray to the last crossing out of the shape"""
    O, D = np.broadcast_arrays(O, D); T = np.linspace(0, far, n); S = np.stack([sdf(O + D * t) for t in T]); inside = S < 0
    k = n - 1 - np.argmax(inside[::-1], 0); k = np.where(inside.any(0), np.minimum(k, n - 2), 0); lo, hi = T[k], T[k + 1]
    for _ in range(12):
        m = (lo + hi) / 2; i = sdf(O + D * m[..., None]) < 0; lo, hi = np.where(i, m, lo), np.where(i, hi, m)
    return lo

class Fig:
    """triangle corners: position, normal, colour"""
    def __init__(self): self.P, self.N, self.C = [], [], []
    def tris(self, T, C, crease=50, N=None):
        """T (n, 3, 3) counter-clockwise from outside; C one colour, one per triangle or one per corner; normals are smooth inside this call up to the crease angle"""
        T = np.asarray(T, float).reshape(-1, 3, 3); C = np.asarray(C, float); C = np.broadcast_to(C if C.ndim != 2 else C[:, None], T.shape).copy()
        F = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(F, axis=1); ok = L > 1e-9; T, C, F = T[ok], C[ok], F[ok]; U = F / L[ok][:, None]
        if N is None:
            near = {}; key = np.round(T * 2e4).astype(int); c = math.cos(math.radians(crease)); N = np.zeros_like(T)
            for i in range(len(T)):
                for k in range(3): near.setdefault(tuple(key[i, k]), []).append((i, k))
            ang = np.zeros(T.shape[:2])
            for k in range(3): a, b = T[:, (k + 1) % 3] - T[:, k], T[:, (k + 2) % 3] - T[:, k]; ang[:, k] = np.arccos(np.clip((a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-12), -1, 1))
            for L_ in near.values():
                for i, k in L_:
                    n = sum(U[j] * ang[j, m] for j, m in L_ if U[i] @ U[j] >= c - 1e-6); N[i, k] = unit(n)
        else: N = np.asarray(N, float).reshape(-1, 3, 3)[ok]
        self.P.append(T); self.N.append(N); self.C.append(C); return T
    def grid(self, G, col, crease=50, loop=False, flip=False, extra=(), mul=None):
        """rows x columns of points: columns run counter-clockwise seen from above, rows run up; col: a colour or f(row, column) -> colour of that cell"""
        G = np.asarray(G, float); R, K = G.shape[:2]; T, C, M = [], [], np.ones((R, K)) if mul is None else np.asarray(mul)   # mul: brightness per point
        for i in range(R - 1):
            for j in range(K if loop else K - 1):
                a, b, c, d = G[i, j], G[i, (j + 1) % K], G[i + 1, (j + 1) % K], G[i + 1, j]; ix = [(i, j), (i, (j + 1) % K), (i + 1, (j + 1) % K), (i + 1, j)]; q = [(0, 1, 2), (0, 2, 3)] if np.linalg.norm(a - c) <= np.linalg.norm(b - d) else [(0, 1, 3), (1, 2, 3)]; e = np.asarray(col(i, j) if callable(col) else col)
                for t in q: t = t[::-1] if flip else t; T.append([G[ix[k]] for k in t]); C.append([e * M[ix[k]] for k in t])
        for t, c in extra: T.append(t); C.append([c] * 3)
        return self.tris(T, np.array(C), crease)
    def tube(self, pts, rad, n=6, col=None, crease=60, caps=(True, True), up=(0, 0, 1), phase=0):
        """rings along a path; rad: per station a radius, (across, along-up) or (across, up side, down side)"""
        pts = np.asarray(pts, float); G = []
        for i, p in enumerate(pts):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); u = np.asarray(up, float); u = unit(u - d * (u @ d)); s = np.cross(u, d); r = rad[i]; r = (r, r, r) if np.isscalar(r) else (r[0], r[1], r[-1])
            G.append([p + s * r[0] * math.cos(a) + u * (r[1] if math.sin(a) > 0 else r[2]) * math.sin(a) for a in (np.arange(n) + phase) * 2 * math.pi / n])
        G = np.array(G); f = col if callable(col) else (lambda i, j: col); ex = []
        if caps[0]: c = G[0].mean(0); ex += [([c, G[0][(j + 1) % n], G[0][j]], f(0, j)) for j in range(n)]
        if caps[1]: c = G[-1].mean(0); ex += [([c, G[-1][j], G[-1][(j + 1) % n]], f(len(G) - 2, j)) for j in range(n)]
        self.grid(G, f, crease, True, False, ex); return G
    def lathe(self, c, prof, n, col, crease=40, R=np.eye(3), sq=(1, 1), phase=0):
        """profile [(radius, height)]; a profile that comes back down makes the inside of a bowl"""
        a = (np.arange(n) + phase) * 2 * math.pi / n; G = [[np.asarray(c) + R @ A(r * math.sin(t) * sq[0], h, r * math.cos(t) * sq[1]) for t in a] for r, h in prof]; self.grid(G, col, crease, True)
    def box(self, c, s, col, R=np.eye(3)):
        x, y, z = np.asarray(s) / 2; q = [[(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [(x, -y, -z), (-x, -y, -z), (-x, y, -z), (x, y, -z)], [(x, -y, z), (x, -y, -z), (x, y, -z), (x, y, z)], [(-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z)], [(-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z)], [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)]]
        self.tris([[np.asarray(c) + R @ np.array(f[i], float) for i in t] for f in q for t in ((0, 1, 2), (0, 2, 3))], col, 10)
    def strip(self, L, Rr, col, crease=50): self.grid([L, Rr], col, crease)
    def merged(self): return [np.concatenate(x) for x in (self.P, self.N, self.C)]
    def add(self, other, R=np.eye(3), t=(0, 0, 0)):
        for P, N, C in zip(other.P, other.N, other.C): self.P.append(P @ np.asarray(R).T + np.asarray(t)); self.N.append(N @ np.asarray(R).T); self.C.append(C)
    def count(self): return sum(len(p) for p in self.P)

@njit(parallel=True, fastmath=True, cache=True)
def _cast(O, D, a, e1, e2, far):
    out = np.full(len(O), np.inf)
    for i in prange(len(O)):
        ox, oy, oz = O[i]; dx, dy, dz = D[i]; best = far
        for j in range(len(a)):
            ux, uy, uz = e2[j]; vx, vy, vz = e1[j]; hx, hy, hz = dy * uz - dz * uy, dz * ux - dx * uz, dx * uy - dy * ux; det = hx * vx + hy * vy + hz * vz
            if abs(det) < 1e-12: continue
            q0, q1, q2 = ox - a[j, 0], oy - a[j, 1], oz - a[j, 2]; u = (q0 * hx + q1 * hy + q2 * hz) / det
            if u < 0 or u > 1: continue
            rx, ry, rz = q1 * vz - q2 * vy, q2 * vx - q0 * vz, q0 * vy - q1 * vx; v = (dx * rx + dy * ry + dz * rz) / det
            if v < 0 or u + v > 1: continue
            t = (rx * ux + ry * uy + rz * uz) / det
            if 1e-4 < t < best: best = t; out[i] = t
    return out
def cast(O, D, T, far=9e9):
    """nearest hit distance of each ray on triangles T (inf when none)"""
    c = np.ascontiguousarray; return _cast(c(O).astype(float), c(D).astype(float), c(T[:, 0]), c(T[:, 1] - T[:, 0]), c(T[:, 2] - T[:, 0]), float(far))

def shade(P, N, C, strength=.6, dist=.45, rays=40, ground=True):
    """darken corners that see little sky (cloth folds, under the chin, inside sleeves)"""
    k = np.round(np.concatenate([P.reshape(-1, 3) * 1e4, N.reshape(-1, 3) * 20], 1)).astype(int); _, ix, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); p, n = P.reshape(-1, 3)[ix], N.reshape(-1, 3)[ix]
    i = np.arange(rays) + .5; r = np.sqrt(i / rays); f = i * 2.399963; h = np.stack([r * np.cos(f), r * np.sin(f), np.sqrt(1 - r * r)], 1)
    t = np.where(np.abs(n[:, 1:2]) < .9, A(0, 1, 0)[None], A(1, 0, 0)[None]); x = np.cross(t, n); x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(n, x); D = (h[None, :, :1] * x[:, None] + h[None, :, 1:2] * y[:, None] + h[None, :, 2:] * n[:, None]).reshape(-1, 3); O = np.repeat(p + n * .006, rays, 0)
    H = cast(O, D, P, dist)
    if ground: g = np.where(D[:, 1] < -1e-3, -O[:, 1] / np.minimum(D[:, 1], -1e-3), np.inf); H = np.minimum(H, np.where(g < dist, np.maximum(g, dist * .35), np.inf))
    occ = np.where(np.isfinite(H), 1 - H / dist * .7, 0).reshape(-1, rays).mean(1); s = 1 - strength * np.clip(occ * 1.25, 0, 1); return C * s[inv.reshape(-1)].reshape(-1, 3, 1)

def seen(P, rays=160, ground=True):
    """True for triangles that can be seen from somewhere outside: ten points on each look out in many directions"""
    w = np.array([(a, b, 1 - a - b) for a, b in ((.34, .33), (.05, .05), (.9, .05), (.05, .9), (.47, .47), (.47, .06), (.06, .47), (.2, .2), (.6, .2), (.2, .6))]); F = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); F /= np.linalg.norm(F, axis=1)[:, None]; i = np.arange(rays) + .5; z = 1 - i / rays; r = np.sqrt(1 - z * z); f = i * 2.399963; h = np.stack([r * np.cos(f), r * np.sin(f), z], 1)
    t = np.where(np.abs(F[:, 1:2]) < .9, A(0, 1, 0)[None], A(1, 0, 0)[None]); x = np.cross(t, F); x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(F, x); D = h[None, :, :1] * x[:, None] + h[None, :, 1:2] * y[:, None] + h[None, :, 2:] * F[:, None]; ok = np.zeros(len(P), bool)
    for q in w:
        left = np.flatnonzero(~ok); O = np.repeat((P[left] * q[None, :, None]).sum(1) + F[left] * 2e-4, rays, 0); d = D[left].reshape(-1, 3); ok[left] = (np.isinf(cast(O, d, P)) & ((d[:, 1] > -.15) if ground else True)).reshape(-1, rays).any(1)
    return ok

def fit(P, box):
    """move and stretch onto the old outline (origin and size are what the game relies on)"""
    lo, hi = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0); b0, b1 = np.array(box[0]), np.array(box[1]); s = (b1 - b0) / (hi - lo); return (P - lo) * s + b0, s

def weld(P, N, C=None):
    p, n = P.reshape(-1, 3), N.reshape(-1, 3); k = [np.round(p * 1e4), np.round(n * 50)] + ([np.round(C.reshape(-1, 3) * 1500)] if C is not None else []); _, ix, inv = np.unique(np.concatenate(k, 1).astype(int), axis=0, return_index=True, return_inverse=True)
    return p[ix], n[ix], (C.reshape(-1, 3)[ix] if C is not None else None), inv.reshape(-1)

def save(path, name, meshes, mats):
    """meshes: [(node name, material index, P, N, C or None)]"""
    B, V, ac, ms, nodes = [], [], [], [], []
    def put(a, typ, ct, target, **k): b = a.tobytes(); V.append({'buffer': 0, 'byteOffset': sum(map(len, B)), 'byteLength': len(b), 'target': target}); B.append(b + b'\0' * (-len(b) % 4)); ac.append({'bufferView': len(V) - 1, 'componentType': ct, 'count': len(a), 'type': typ, **k}); return len(ac) - 1
    n = 0
    for node, m, P, N, C in meshes:
        p, q, c, I = weld(P, N, C); p = p.astype(np.float32); q = (q / np.linalg.norm(q, axis=1)[:, None]).astype(np.float32); at = {'POSITION': put(p, 'VEC3', 5126, 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), 'NORMAL': put(q, 'VEC3', 5126, 34962)}
        if c is not None: at['COLOR_0'] = put(np.round(np.clip(np.c_[c, np.ones(len(c))], 0, 1) * 65535).astype(np.uint16), 'VEC4', 5123, 34962, normalized=True)
        i = put(I.astype(np.uint16), 'SCALAR', 5123, 34963); ms.append({'primitives': [{'attributes': at, 'indices': i, 'material': m}]}); nodes.append({'mesh': len(ms) - 1, 'name': node}); n += len(I) // 3
    nodes.append({'name': name, 'children': list(range(len(nodes)))}); b = b''.join(B)
    js = json.dumps({'asset': {'version': '2.0', 'generator': 'meshmoor tools/temple', 'copyright': 'CC0 1.0, sunososobro-hub'}, 'scene': 0, 'scenes': [{'nodes': [len(nodes) - 1]}], 'nodes': nodes, 'materials': mats, 'meshes': ms, 'accessors': ac, 'bufferViews': V, 'buffers': [{'byteLength': len(b)}]}, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    raw = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(b)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(b), b'BIN\0') + b
    open(path, 'wb').write(raw); return n, len(raw)
