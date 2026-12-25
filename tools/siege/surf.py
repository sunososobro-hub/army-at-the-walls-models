"""Surfboard (#215), low-poly. python3 tools/siege/surf.py
One mesh, one material, colour per vertex, same nodes and material as the file on the shelf. The nose is +z; the deck stays at the old height, a rider stands on it.
The whole board is one skin, so the shading runs on under the painted lines: the colour travels in the uv slot and is split off only when saving."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import rides
from festival import V, cos, pi, sin
from glbkit import Mesh

rides.COL.update(foam='f3efe4', blue2='1c93b2', line='175f86', stringer='8a5a2c', pad='34424d', groove='222c35', fin='17506e', cord='e8743b', cuff='2a3038', plug='4b5660')
NAMES = ['foam', 'blue2', 'line', 'stringer', 'pad', 'groove', 'fin', 'cord', 'cuff', 'plug']
#        z      half width  deck middle  bottom middle: tail narrow and cut square, nose round, both ends lifted
ST = [(-1.175, .118, .2500, .2230), (-1.150, .142, .2480, .2100), (-1.02, .189, .2440, .1900), (-.76, .238, .2420, .1755), (-.36, .272, .2420, .1700), (.06, .280, .2420, .1700),
      (.46, .272, .2420, .1705), (.78, .240, .2430, .1770), (.96, .198, .2465, .1880), (1.07, .152, .2500, .2005), (1.14, .096, .2530, .2140), (1.175, .030, .2550, .2280)]
at = lambda z, k: float(np.interp(z, [s[0] for s in ST], [s[k] for s in ST]))
DOME = .013                                                                       # how far the deck falls from the middle to the painted line

class Board(rides.Ride):
    """one shared mesh; build() of a colour hands out only its own triangles"""
    def __init__(self): self.one = Mesh(); self.m = {}
    def tri(self, col, P, out, crease=50):
        P = [V(*p) for p in P]; n = np.cross(P[1] - P[0], P[2] - P[0]) if len(P) == 3 else np.cross(P[2] - P[0], P[3] - P[1])
        if n @ V(*out) < 0: P = P[::-1]
        self.one.poly([tuple(p) for p in P], [(NAMES.index(col), 0)] * len(P), crease)
    def split(self):
        v, i = self.one.build(); t = i.reshape(-1, 3); c = v[t[:, 0], 6].round().astype(int)
        for k in sorted(set(c)):
            u, j = np.unique(t[c == k], return_inverse=True); p = Mesh(); p.tris = [0] * int((c == k).sum()); p.build = lambda a=v[u], b=j.reshape(-1): (a, b); self.m['body', NAMES[k]] = p

def deck(x, z): w = at(z, 1); return at(z, 2) - DOME * min(1, abs(x) / (w * .88)) ** 2

def surfboard():
    K = Board(); n = len(ST)
    def half(i):
        """from the middle of the deck around the rail to the middle of the bottom"""
        z, w, t, b = ST[i]; y = lambda x: t - DOME * (x / (w * .88)) ** 2; X = [min(.008, w * .2), min(.050, w * .42), w * .80, w * .88]; h = t - DOME - b
        return [(x, y(x), z) for x in X] + [(w, b + h * .56, z), (w * .80, b + h * .08, z), (0, b, z)]
    R = [half(i) for i in range(n)]
    for i in range(n - 1):
        a, b = R[i], R[i + 1]; dip = i >= n - 4
        K.tri('stringer', [(-a[0][0], *a[0][1:]), a[0], b[0], (-b[0][0], *b[0][1:])], (0, 1, 0))
        for s in (1, -1):
            f = lambda p: (s * p[0], p[1], p[2])
            for k, col, out in ((0, 'blue2', (0, 1, 0)), (1, 'blue2' if dip else 'foam', (0, 1, 0)), (2, 'line', (0, 1, 0)), (3, 'foam', (s, .6, 0)), (4, 'foam', (s, -.8, 0)), (5, 'foam', (0, -1, 0))):
                K.tri(col, [f(a[k]), f(a[k + 1]), f(b[k + 1]), f(b[k])], out)
    for e, d in ((0, -1), (n - 1, 1)):                                            # square tail, blunt tip
        r = R[e]
        for s in (1, -1): K.tri('foam', [(s * p[0], p[1], p[2]) for p in r[3:5]] + [(0, *r[4][1:]), (0, *r[3][1:])], (0, 0, d), 30); K.tri('foam', [(s * r[4][0], *r[4][1:]), (s * r[5][0], *r[5][1:]), r[6], (0, *r[4][1:])], (0, 0, d), 30)
        K.tri('foam', [(-r[3][0], *r[3][1:]), (-r[0][0], *r[0][1:]), (r[0][0], *r[0][1:]), (r[3][0], *r[3][1:])], (0, 0, d), 30)
    # foot pad at the tail: three grooved pieces, the back one kicks up
    up = .004
    for x0, x1, z0, z1 in ((-.145, -.052, -.98, -.72), (-.046, .046, -1.0, -.68), (.052, .145, -.98, -.72)):
        g = [z0, z0 + .05, z0 + .095, z0 + .11, z0 + .165, z0 + .18, z1]
        L = [.007, 0, 0, 0, 0, 0, 0]; q = lambda x, z, l: (x, deck(x, z) + up + l, z)
        for k in range(6): K.tri('groove' if k in (2, 4) else 'pad', [q(x0, g[k], L[k]), q(x1, g[k], L[k]), q(x1, g[k + 1], L[k + 1]), q(x0, g[k + 1], L[k + 1])], (0, 1, 0), 15)
        K.tri('groove', [q(x0, z0, .007), q(x1, z0, .007), (x1, deck(x1, z0), z0), (x0, deck(x0, z0), z0)], (0, 0, -1), 10)
    # leash: plug behind the pad, cord along the right side, cuff
    C = [(.0, -1.10), (.07, -1.095), (.135, -1.05), (.168, -.95), (.180, -.80), (.165, -.66), (.125, -.60)]; C = [V(x, deck(x, z) + .005, z) for x, z in C]
    for i in range(len(C) - 1):
        a, b = C[i], C[i + 1]; d = lambda j: np.cross((0, 1, 0), (lambda t: t / np.linalg.norm(t))(C[min(j + 1, len(C) - 1)] - C[max(j - 1, 0)])) * .0065
        for s in (1, -1): K.tri('cord', [a + V(0, .005, 0), a + s * d(i) - V(0, .004, 0), b + s * d(i + 1) - V(0, .004, 0), b + V(0, .005, 0)], s * d(i) + V(0, .004, 0), 80)
    p = [V(.022 * cos(2 * pi * k / 6), 0, -1.10 + .022 * sin(2 * pi * k / 6)) for k in range(6)]
    top = [V(q[0], deck(q[0], q[2]) + .003, q[2]) for q in p]
    K.one.poly([tuple(q) for q in top[::-1]], [(NAMES.index('plug'), 0)] * 6, 10)
    c = V(.10, 0, -.575); y = deck(.1, -.575)                                     # cuff: a strap folded flat
    for z0, z1, h0, h1 in ((-.035, -.02, 0, .010), (-.02, .02, .010, .010), (.02, .035, .010, 0)):
        K.tri('cuff', [(c[0] - .052, y + h0, c[2] + z0), (c[0] + .052, y + h0 - .002, c[2] + z0), (c[0] + .052, y + h1 - .002, c[2] + z1), (c[0] - .052, y + h1, c[2] + z1)], (0, 1, 0), 10)
    # three fins, swept back, thick in the middle
    for x, z, L, H, lean in ((0, -.86, .20, 0, 0), (.150, -.70, .13, .080, .022), (-.150, -.70, .13, .080, -.022)):
        y0 = at(z - L / 2, 3) + .004; h = y0 - H; P = lambda u, v: V(x + lean * v, y0 - h * v, z - L * u)
        F, B, M, T = [P(0, 0), P(.34, .5), P(.74, .88)], [P(1, 0), P(1.0, .5), P(1.18, .88)], [P(.42, 0), P(.62, .5), P(.93, .88)], P(1.2, 1); th = [.010, .007, .003]
        for s in (1, -1):
            m = [q + V(s * t, 0, 0) for q, t in zip(M, th)]; o = (s, 0, 0)
            for k in (0, 1): K.tri('fin', [F[k], m[k], m[k + 1], F[k + 1]], o, 25); K.tri('fin', [m[k], B[k], B[k + 1], m[k + 1]], o, 25)
            K.tri('fin', [F[2], m[2], T], o, 25); K.tri('fin', [m[2], B[2], T], o, 25)
    K.split(); return K

if __name__ == '__main__': surfboard().save('vehicles/surfboard', lambda p, n, c: 1.0 if n[1] > -.2 else .82)
