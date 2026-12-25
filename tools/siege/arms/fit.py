import json, struct, numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Ro
P0 = '/home/claude/orig/'
def load(p):
    d = open(p, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); return j, d[28 + n:]
def acc(j, b, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5123: '<u2', 5121: 'u1', 5125: '<u4'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); return np.frombuffer(b, t, a['count'] * k, o).reshape(-1, k)
j, b = load(P0 + 'army_armor.glb')
def mesh(j, b, n): m = next(m for m in j['meshes'] if m['name'] == n)['primitives'][0]; return {k: acc(j, b, i) for k, i in m['attributes'].items()} | {'F': acc(j, b, m['indices']).reshape(-1, 3)}
# known local points of the old shield (kit.py)
W, H, cz, cy = .46, .72, .052, .06; ys = np.array([-.5, -.485, -.43, -.2, .05, .3, .43, .485, .5]); hw = np.array([.30, .62, .93, 1., 1., .97, .84, .52, .22]) * W / 2; xs = np.linspace(-1, 1, 11)
g = lambda dz, lift=0.: np.array([[x * w, cy + y * H, cz + dz - .055 * abs(x) ** 1.8 * (w / (W / 2)) ** 2 + lift * (1 - abs(x))] for y, w in zip(ys, hw) for x in xs])
SH = np.concatenate([g(.012, .018), g(-.008)])
def icp(L, T, starts):
    best = (9,)
    for R0 in starts:
        R = R0; t = T.mean(0) - L.mean(0) @ R.T; k = cKDTree(T)
        for _ in range(60):
            q = L @ R.T + t; i = k.query(q)[1]; A, Bm = L, T[i]; U, _, Vt = np.linalg.svd((A - A.mean(0)).T @ (Bm - Bm.mean(0))); D = np.diag([1, 1, np.linalg.det(Vt.T @ U.T)]); R = Vt.T @ D @ U.T; t = Bm.mean(0) - A.mean(0) @ R.T
        e = k.query(L @ R.T + t)[0]
        if e.mean() < best[0]: best = (e.mean(), R, t, e.max())
    return best
starts = list(Ro.random(60, random_state=1).as_matrix())
def sword_frame(V):                                     # ring end, axis, edge direction from the mesh itself
    c = V.mean(0); a = np.linalg.svd(V - c, full_matrices=False)[2][0]; return a, (V - c) @ a
