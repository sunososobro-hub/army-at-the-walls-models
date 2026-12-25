"""Carved low-poly statues: a signed distance shape -> fine mesh -> few triangles, most of them where `weight` is high. Used by maitreya.py and moai.py.
pip install numba scikit-image pymeshlab   (plus apt install libopengl0, without it pymeshlab has no simplify filter)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arhats import *
import pymeshlab
from skimage.measure import marching_cubes

def rbox(p, c, h, r):
    q = np.abs(p - np.asarray(c, float)) - (np.asarray(h, float) - r); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def smax(a, b, k): return -smin(-a, -b, k)
def mirror(p): m = p.copy(); m[..., 0] = np.abs(m[..., 0]); return m

def low(sdf, lo, hi, step, target, weight=None, half=False):
    """triangles (n, 3, 3) of a closed shape inside the box; half: cut at x = 0 afterwards and mirrored, so both sides match"""
    lo, hi = A(*lo), A(*hi)
    ax = [np.linspace(a, b, max(4, int(math.ceil((b - a) / step)) + 1)) for a, b in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); D = np.stack([sdf(g) for g in G]); V, F, _, _ = marching_cubes(D, 0, spacing=[a[1] - a[0] for a in ax]); V = V + lo
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); c = V[F].mean(1); e = 1e-3; g = np.stack([sdf(c + d) - sdf(c - d) for d in np.eye(3) * e], -1)
    if (n * g).sum() < 0: F = F[:, ::-1]
    w = np.ones(len(V)) if weight is None else np.asarray(weight(V), float)
    ms = pymeshlab.MeshSet(verbose=False); ms.add_mesh(pymeshlab.Mesh(vertex_matrix=V, face_matrix=F, v_scalar_array=w)); ms.meshing_remove_unreferenced_vertices(); ms.meshing_decimation_quadric_edge_collapse(targetfacenum=int(target), preservenormal=True, optimalplacement=True, planarquadric=True, planarweight=1e-4, qualityweight=weight is not None, qualitythr=.35)
    m = ms.current_mesh(); V, F = m.vertex_matrix().copy(), m.face_matrix()
    T = V[F]
    if half: V[np.abs(V[:, 0]) < step * .8, 0] = 0; T = cut(V[F], lambda t: t[:, 0], 0)[0]
    return np.concatenate([T, (T * A(-1, 1, 1))[:, ::-1]]) if half else T

def cut(T, fn, eps=.12):
    """split triangles along fn = 0; returns (part where fn > 0, part where fn < 0); corners almost on the line are taken as on it"""
    pos, neg = [], []
    for t in T:
        v = np.array(fn(t)); L = max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[1])); m = np.abs(v).max(); v = np.where(np.abs(v) < eps * min(m, L), 0, v)
        if (v >= 0).all(): pos.append(t); continue
        if (v <= 0).all(): neg.append(t); continue
        for sgn, out in ((1, pos), (-1, neg)):
            q = []
            for i in range(3):
                a, b, x, y = t[i], t[(i + 1) % 3], v[i] * sgn, v[(i + 1) % 3] * sgn
                if x >= 0: q.append(a)
                if x * y < 0: q.append(a + (b - a) * x / (x - y))
            out += [[q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1)]
    f = lambda x: np.array(x, float).reshape(-1, 3, 3); return f(pos), f(neg)
