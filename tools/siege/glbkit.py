"""Small mesh builder for shapes made by code: polygons in, one smooth-shaded glb out (separate buffers, as three r128 needs)."""
import json, math, struct
import numpy as np

class Mesh:
    def __init__(self): self.tris = []                       # (3 points, 3 uvs, crease degrees, forced normals or None)
    def poly(self, pts, uvs=None, crease=40, nrm=None):
        """convex polygon, counter-clockwise seen from outside; crease: edges sharper than this stay sharp; nrm: one fixed normal for every corner"""
        uvs = uvs or [(0, 0)] * len(pts)
        for i in range(1, len(pts) - 1): self.tris.append(([pts[0], pts[i], pts[i + 1]], [uvs[0], uvs[i], uvs[i + 1]], crease, nrm))
    def grid(self, P, UV=None, crease=40, flip=False, nrm=None):
        """rows of points; row direction x column direction faces out"""
        for i in range(len(P) - 1):
            for j in range(len(P[0]) - 1):
                ix = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                if not flip: ix = ix[::-1]
                self.poly([P[a][b] for a, b in ix], [UV[a][b] for a, b in ix] if UV else None, crease, nrm)
    def lathe(self, prof, n, axis='y', crease=40, uv=(1, 1), caps=True, wob=None):
        """profile [(radius, height)] from bottom to top, turned around the axis"""
        def at(r, h, k):
            a = 2 * math.pi * k / n; w = wob(k % n, h) if wob else 1; x, z = r * w * math.sin(a), r * w * math.cos(a)
            return {'y': (x, h, z), 'x': (h, z, x), 'z': (z, x, h)}[axis]
        P = [[at(r, h, k) for k in range(n + 1)] for r, h in prof]
        self.grid(P, [[(k / n * uv[0], i / (len(prof) - 1) * uv[1]) for k in range(n + 1)] for i in range(len(prof))], crease, True)
        if caps:
            if prof[-1][0] > 1e-6: self.poly([P[-1][k] for k in range(n)], None, crease)
            if prof[0][0] > 1e-6: self.poly([P[0][k] for k in range(n)][::-1], None, crease)
    def box(self, c, s, rot=None, bevel=0, uv=None):
        x, y, z = [v / 2 for v in s]; F = [((1,0,0),(0,1,0),(0,0,1)), ((-1,0,0),(0,0,1),(0,1,0)), ((0,1,0),(0,0,1),(1,0,0)), ((0,-1,0),(1,0,0),(0,0,1)), ((0,0,1),(1,0,0),(0,1,0)), ((0,0,-1),(0,1,0),(1,0,0))]
        H = np.array([x, y, z]); R = np.eye(3) if rot is None else np.array(rot)
        for n, u, v in F:
            n, u, v = map(np.array, (n, u, v)); Q = [(n + u * a + v * b) * H for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            self.poly([tuple(R @ q + np.array(c)) for q in Q], uv, 20)
    def rod(self, a, b, r0, r1, n=5):
        a, b = np.array(a, float), np.array(b, float); d = b - a; d /= np.linalg.norm(d); u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(d, u)
        ring = lambda c, r: [tuple(c + r * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * v)) for k in range(n + 1)]
        A, B = ring(a, r0), ring(b, r1); self.grid([A, B], None, 80, True); self.poly(B[:n], None, 20)
    def build(self):
        T = [t for t in self.tris if np.linalg.norm(np.cross(np.subtract(t[0][1], t[0][0]), np.subtract(t[0][2], t[0][0]))) > 1e-10]
        FN = [np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0])) for p, *_ in T]; near = {}; key = lambda p: tuple(np.round(np.array(p) * 1e4).astype(int))
        for i, t in enumerate(T):
            for p in t[0]: near.setdefault(key(p), []).append(i)
        out, idx, V = {}, [], []
        for i, (P, UV, crease, nrm) in enumerate(T):
            fi = FN[i] / np.linalg.norm(FN[i]); c = math.cos(math.radians(min(crease, 179)))
            for p, uv in zip(P, UV):
                if nrm is not None: n = np.array(nrm, float)
                else: n = sum(FN[j] for j in set(near[key(p)]) if T[j][3] is None and fi @ FN[j] / np.linalg.norm(FN[j]) >= c - 1e-6)
                n = n / np.linalg.norm(n); k = (key(p), tuple(np.round(n, 2)), tuple(np.round(uv, 4)))
                if k not in out: out[k] = len(V); V.append((*p, *n, *uv))
                idx.append(out[k])
        return np.array(V, np.float32), np.array(idx, np.uint16 if len(V) < 65535 else np.uint32)
    def save(self, path, name):
        V, I = self.build(); parts = [V[:, :3].tobytes(), V[:, 3:6].tobytes(), V[:, 6:].tobytes(), I.tobytes()]; views, off = [], 0
        for i, b in enumerate(parts): views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), 'target': 34963 if i == 3 else 34962}); parts[i] = b + b'\0' * (-len(b) % 4); off += len(parts[i])
        A = lambda v, n, t, **k: {'bufferView': v, 'componentType': 5126, 'count': n, 'type': t, **k}
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}],
             'materials': [{'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': .9}}],
             'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3, 'material': 0}]}],
             'accessors': [A(0, len(V), 'VEC3', min=V[:, :3].min(0).tolist(), max=V[:, :3].max(0).tolist()), A(1, len(V), 'VEC3'), A(2, len(V), 'VEC2'), {'bufferView': 3, 'componentType': 5123 if I.dtype == np.uint16 else 5125, 'count': len(I), 'type': 'SCALAR'}],
             'bufferViews': views, 'buffers': [{'byteLength': off}]}
        js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + off) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', off, b'BIN\0') + b''.join(parts))
        print(f'{name}: {len(I) // 3} triangles, {len(V)} vertices, box {V[:, :3].min(0).round(3)} {V[:, :3].max(0).round(3)}')
