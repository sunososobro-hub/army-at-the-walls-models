"""Small tools for painting pictures by numbers: noise, colour mixing, height to normals, filling triangles."""
import numpy as np, cv2, numba as nb
from scipy.ndimage import gaussian_filter as gf, distance_transform_edt as edt
rng = np.random.default_rng(228)
def seed(n):
    global rng
    rng = np.random.default_rng(n)
def noise(h, w, s): n = gf(rng.standard_normal((h, w)), s, mode='wrap'); return n / (n.std() + 1e-9)
def fbm(h, w, s, o=4): return sum(noise(h, w, tuple(np.atleast_1d(s) / 2 ** i) if np.ndim(s) else s / 2 ** i) * .5 ** i for i in range(o)) / 1.6
def mix(a, b, t): return a + (np.asarray(b) - a) * np.asarray(t)[..., None]
def col(*c): return np.array(c, float) / 255
def hexc(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
def lin(c): c = np.asarray(c, float); return np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4)
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bump(x, at, w): return np.exp(-((x - at) / w) ** 2)
def nrm(H, mm_px):
    """height in mm -> normals, green up"""
    gx = np.gradient(H, axis=1) / mm_px; gy = np.gradient(H, axis=0) / mm_px; N = np.stack([-gx, gy, np.ones_like(H)], -1); return N / np.linalg.norm(N, axis=-1, keepdims=True)
def add_n(a, b): N = np.stack([a[..., 0] + b[..., 0], a[..., 1] + b[..., 1], a[..., 2] * b[..., 2]], -1); return N / np.linalg.norm(N, axis=-1, keepdims=True)
@nb.njit
def _raster(uv, F, A, pr, w, h, o, z, own):
    for t in range(len(F)):
        x0, y0 = uv[t, 0]; x1, y1 = uv[t, 1]; x2, y2 = uv[t, 2]; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-9: continue
        for y in range(max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1) + 1):
            for x in range(max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1) + 1):
                u = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / d; v = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / d
                if u < -.02 or v < -.02 or u + v > 1.02: continue
                p = (1 - u - v) * pr[t, 0] + u * pr[t, 1] + v * pr[t, 2]
                if p > z[y, x]:
                    z[y, x] = p; own[y, x] = t
                    for k in range(A.shape[2]): o[y, x, k] = (1 - u - v) * A[t, 0, k] + u * A[t, 1, k] + v * A[t, 2, k]
def raster(uv, A, w, h, order=None):
    """uv (t,3,2) in pixels, A (t,3,k) corner values -> picture (h,w,k), where it is filled, which triangle"""
    o = np.zeros((h, w, A.shape[2])); z = np.full((h, w), -1e9); own = np.full((h, w), -1); _raster(uv.astype(float) - .5, np.zeros((len(uv), 3), int), A.astype(float), (np.zeros((len(uv), 3)) if order is None else order).astype(float), w, h, o, z, own); return o, own >= 0, own
def fill(I, M):
    j = edt(~M, return_distances=False, return_indices=True); return I[j[0], j[1]]
