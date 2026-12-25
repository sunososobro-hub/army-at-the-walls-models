"""The liner's other four walls: panelled mahogany, crew-deck steel, tiled galley, riveted deckhouse (#172). python3 tools/cruise/bulkheads.py [name ...]
1.6 m wide, 3.4 m high, back at z = 0, facing +z; everything that reaches x = -.8 / .8 carries on in the next piece. The game shows 70 to 400 of each, so only faces one can see are made:
steel, tile and deck walls stay under 400 triangles, mahogany under 632."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; import kit, ship
from shopfronts import mould, face, run, ROOT
W, HT, X0 = 1.6, 3.4, .8; pi, lin = np.pi, np.linspace

class Wall(Model):
    """adds shading the lamps of the game cannot give: a face that looks down is darker, one that looks up lighter"""
    def bake(s, **kw):
        out = super().bake(**kw)
        for mats in out.values():
            for k, (U, i, ao) in mats.items():
                if k == 'Mahogany': ao = ao * np.where((U[:, 5] > .99) & (U[:, 2] < .0205), .6, 1)          # the ground is darker wood than the mouldings
                if k != 'Lamp': mats[k] = (U, i, np.clip(ao * (1 + np.where(U[:, 4] < 0, .38, .10) * U[:, 4]), .12, 1))
        return out

def rect(m, mat, x0, y0, x1, y1, z, k=None, o=(0, 0)): k = k or MATS[mat].get('m', 1); q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; m.quads(mat, [[(x, y, z) for x, y in q]], [[(o[0] + x / k, o[1] + y / k) for x, y in q]])
def col(m, mat, prof, y0, y1, ang=40):
    """a profile [(x, z) ...] from left to right, drawn upwards"""
    k = MATS[mat].get('m', 1); p = np.array(prof, float); c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))] / k + p[0, 0] / k; m.grid(mat, [[(x, y, z) for x, z in prof] for y in (y0, y1)], uv=np.array([[(q, y / k) for q in c] for y in (y0, y1)]), ang=ang)
def pipe(m, mat, pts, r, seg=6, half=None, cap=False):
    """an open pipe; half = (from, to) degrees, 0 = towards the viewer, leaves out the side at the wall. Straight pieces along x or y only."""
    p = np.array(pts, float); t = p[-1] - p[0]; t /= np.linalg.norm(t); a = np.radians(lin(*(half or (0, 360)), seg + 1)); s = V(1, 0, 0) if abs(t[1]) > .5 else V(0, -1, 0); s = s if abs(t[1]) > .5 else V(0, 1, 0) * -1
    m.grid(mat, [[q + r * (np.cos(b) * V(0, 0, 1) + np.sin(b) * s) for b in a] for q in p], ang=70, flip=t @ np.cross(V(0, 0, 1), s) < 0)
    if cap:
        for q, d in ((p[0], -t), (p[-1], t)):
            R = [q + r * (np.cos(b) * V(0, 0, 1) + np.sin(b) * s) for b in (a[:-1] if abs(a[-1] - a[0]) > 6.2 else a)]; T = [(R[0], R[i], R[i + 1]) for i in range(1, len(R) - 1)]; T = T if np.cross(R[1] - R[0], R[2] - R[0]) @ d > 0 else [e[::-1] for e in T]; m.tris(mat, T, np.zeros((len(T), 3, 2)), 10)
def ends(m, mat, prof, z0=0):
    """closes both sides back to the wall, for the corners that stick out into a room; prof = [(y, z) ...] upwards"""
    Q = [[(X0, a, z), (X0, a, z0), (X0, b, z0), (X0, b, w)] for (a, z), (b, w) in zip(prof, prof[1:]) if b > a]; Q += [[(-x, y, z) for x, y, z in q[::-1]] for q in Q]; m.quads(mat, Q, [[(q[2], q[1]) for q in t] for t in Q], 10)
def studs(m, mat, P, r, h, seg=5):
    """rivet heads: little cones shaded round"""
    a = np.arange(seg) / seg * 2 * pi + .3; T = []; k = MATS[mat].get('m', 1)
    for x, y, z in P: R = [(x + r * np.cos(b), y + r * np.sin(b), z) for b in a]; T += [(R[i], R[(i + 1) % seg], (x, y, z + h)) for i in range(seg)]
    m.tris(mat, T, [[(q[0] / k, q[1] / k) for q in t] for t in T], 100)
def disc(m, mat, prof, x, y, z, seg): m.lathe(mat, prof, seg, x, y, z, rot('x', 90), ang=50)
def crate(m, mat, x0, y0, x1, y1, z0, z1, c=.004): mould(m, mat, x0, y0, x1, y1, [(0, z0), (0, z1 - c), (c, z1)], 30); rect(m, mat, x0 + c, y0 + c, x1 - c, y1 - c, z1)

# ---------- mahogany: pilasters on the joints, a silk field in a bolection frame, two raised panels below, dentils
def wall_mahogany(m):
    M = 'Mahogany'; Z = .02; fx, fy0, fy1 = .635, 1.17, 2.95; dy0, dy1 = .27, .87
    for g in (-1, 1): face(m, M, *((-X0, .16) if g < 0 else (fx, .16)), *((-fx, 3.25) if g < 0 else (X0, 3.25)), Z)
    for a, b in ((.16, dy0), (dy1, fy0), (fy1, 3.25)): face(m, M, -fx, a, fx, b, Z, along='x')
    face(m, M, -.045, dy0, .045, dy1, Z)
    run(m, M, [(0, .06), (.145, .06), (.155, .052), (.165, .05), (.185, .034), (.19, Z)], ang=35)                                                    # plinth
    run(m, M, [(.935, Z), (.95, .034), (.965, .036), (.975, .052), (.998, .058), (1.012, .05), (1.018, Z)], ang=35)                                    # chair rail
    run(m, M, [(3.10, Z), (3.112, .036), (3.13, .036), (3.14, .044), (3.215, .044), (3.215, .072), (3.24, .074), (3.262, .082), (3.30, .10), (3.335, .108), (3.345, .118), (3.4, .12), (3.4, 0)], ang=35)   # cornice
    ends(m, M, [(0, .06), (.15, .06), (.19, .044), (.94, .044), (.965, .044), (.975, .055), (1.012, .055), (1.02, .044), (3.10, .044), (3.215, .044), (3.215, .072), (3.262, .082), (3.335, .108), (3.4, .12)])
    n = 14; Q = []                                                                                                                                   # dentils
    for i in range(n):
        x = -X0 + (i + .5) * W / n; a, b, c, d, z, w = x - .03, x + .03, 3.155, 3.215, .066, .044; Q += [[(a, c, z), (b, c, z), (b, d, z), (a, d, z)], [(a, c, w), (a, c, z), (a, d, z), (a, d, w)], [(b, c, z), (b, c, w), (b, d, w), (b, d, z)], [(a, c, w), (b, c, w), (b, c, z), (a, c, z)]]
    m.quads(M, Q, [[(p[0] / .7 + p[2], p[1] / .7) for p in q] for q in Q])
    mould(m, M, -fx - .012, fy0 - .012, fx + .012, fy1 + .012, [(0, Z), (.006, .040), (.022, .048), (.040, .040), (.050, .026), (.062, .022)], 35)       # bolection frame
    i = .046; x, y0, y1, z = fx - i, fy0 + i, fy1 - i, .0215; e = .10; kx, ky, yc = .76, .69, (fy0 + fy1) / 2; f = lambda p: (.25 + p[0] / kx, .75 + (p[1] - yc) / ky)   # silk: one flower exactly in the middle
    O = [(-x, y0, z), (x, y0, z), (x, y1, z), (-x, y1, z)]; N = [(-x + e, y0 + e, z), (x - e, y0 + e, z), (x - e, y1 - e, z), (-x + e, y1 - e, z)]; Q = [N] + [[O[a], O[(a + 1) % 4], N[(a + 1) % 4], N[a]] for a in range(4)]; m.quads('Damask', Q, [[f(p) for p in q] for q in Q])
    x, y0, y1, c = fx - .085, fy0 + .085, fy1 - .085, .075                                                                                               # gilt line, corners stepped in
    L = [(-x + c, y0), (x - c, y0), (x - c, y0 + c), (x, y0 + c), (x, y1 - c), (x - c, y1 - c), (x - c, y1), (-x + c, y1), (-x + c, y1 - c), (-x, y1 - c), (-x, y0 + c), (-x + c, y0 + c)]; R = []; n = len(L)
    for w, z in ((-.006, .022), (0, .030), (.006, .022)):
        r = []
        for j in range(n): p, a, b = (np.array(L[k % n]) for k in (j, j - 1, j + 1)); d, e = (p - a) / np.linalg.norm(p - a), (b - p) / np.linalg.norm(b - p); q = p + w * (V(-d[1], d[0]) + V(-e[1], e[0])); r.append((*q, z))
        R.append(r)
    m.grid('Brass', R, True, ang=30)
    for g in (-1, 1):
        for h in (y0 + c / 2 - .004, y1 - c / 2 + .004): disc(m, 'Brass', [(.021, 0), (.013, .008), (0, .013)], g * (x - c / 2 + .004), h, .022, 6)
        a, b = (-fx, -.045) if g < 0 else (.045, fx); mould(m, M, a, dy0, b, dy1, [(-.012, Z), (-.004, .036), (.010, .036), (.022, .014), (.034, .014), (.085, .034)], 30); face(m, M, a + .085, dy0 + .085, b - .085, dy1 - .085, .034, along='x')
        P = [(.715, Z), (.715, .040), (.735, .044), (.752, .044), (.765, .034), (.785, .034), (.8, .044)]; col(m, M, P if g > 0 else [(-u, w) for u, w in P[::-1]], 1.075, 3.02, 30)                                          # half a fluted pilaster
        for u, v in ((1.018, 1.075), (3.02, 3.10)): P = [(.708, Z), (.708, .052), (.8, .052)]; P = P if g > 0 else [(-a, w) for a, w in P[::-1]]; col(m, M, P, u, v, 30); q = [(a, v if u < 2 else u, w) for a, w in ((.708, .052), (.8, .052), (.8, Z), (.708, Z))]; q = [(a * g, b, w) for a, b, w in q]; q = q if (g > 0) == (u < 2) else q[::-1]; m.quads(M, [q], [[(p[0], p[2]) for p in q]])

# ---------- crew deck: ribbed steel plate, an angle-iron frame, hand rail on brackets, pipes and cables overhead
def wall_crew(m):
    C = 'CrewWhite'; Z = .02; ys = [.2, .5, 1.6, 3.4]
    m.grid(C, [[(x, y, Z) for x in (-X0, X0)] for y in ys], uv=np.array([[(x / 3.4, y / 3.4) for x in (-X0, X0)] for y in ys]))
    ends(m, 'Navy', [(0, .045), (.2, .045)], .01); ends(m, C, [(.2, Z), (HT, Z)], .01)
    d, z = .024, .050                                                                                                                                  # pressed ribs
    for y0, y1 in ((.30, 1.52), (1.72, 2.96)):
        for x in (-.47, -.135, .20, .535): w = .052; mould(m, C, x - w, y0, x + w, y1, [(0, Z), (d, z)], 20); rect(m, C, x - w + d, y0 + d, x + w - d, y1 - d, z)
    run(m, C, [(1.588, Z), (1.588, .048), (1.594, .054), (1.646, .054), (1.652, .048), (1.652, Z)], ang=35)                                               # stringer
    run(m, 'Navy', [(0, .045), (.185, .045), (.2, .036), (.2, Z)], ang=30); m.quads('Navy', [[(-X0, .245, .0215), (X0, .245, .0215), (X0, .265, .0215), (-X0, .265, .0215)]], [[(0, 0)] * 4])
    m.quads(C, [[(-X0, HT, Z), (X0, HT, Z), (X0, HT, .01), (-X0, HT, .01)]], [[(0, 0)] * 4])
    a, b, w, z0, z1 = -.80, -.68, -.745, .092, .104; ys = (0, HT)                                                                                         # frame: a flange on a web, shadow behind
    col(m, C, [(a, z0), (a, z1), (b, z1), (b, z0), (w, z0), (w, Z)], *ys, 20)
    studs(m, C, [(-.71, y, z1) for y in (.35, .85, 1.35, 1.9, 2.4, 2.9)], .013, .009)
    for y, s in ((.2, 1), (2.96, -1)): p = [(w + .004, y, Z), (w + .15, y, Z), (w + .004, y + s * .17, Z)]; q = [(u, v, .034) for u, v, _ in p]; t = q if s > 0 else q[::-1]; m.tris(C, [t], [[(e[0] / 3.4, e[1] / 3.4) for e in t]]); e = [p[1], p[2], q[2], q[1]]; e = e if s < 0 else e[::-1]; m.quads(C, [e], [[(k[0] / 3.4, k[1] / 3.4) for k in e]])
    pipe(m, C, [(-X0, .95, .13), (X0, .95, .13)], .024, 8, cap=True)                                                                                             # hand rail
    for x in (-.3, .37): crate(m, C, x - .035, .87, x + .035, .97, Z, .030); m.grid(C, [[(x - .012, .90, .03), (x - .012, .925, .12)], [(x + .012, .90, .03), (x + .012, .925, .12)]], flip=False); m.grid(C, [[(x - .012, .925, .12), (x - .012, .90, .03)], [(x - .012, .955, .12), (x - .012, .955, .03)]], flip=True); m.grid(C, [[(x + .012, .925, .12), (x + .012, .90, .03)], [(x + .012, .955, .12), (x + .012, .955, .03)]])
    pipe(m, C, [(-X0, 3.22, .098), (X0, 3.22, .098)], .045, 8, (-120, 180), cap=True)                                                                                # water main with blue bands and a flange
    for x in (.02, .10): pipe(m, 'Navy', [(x - .02, 3.22, .098), (x + .02, 3.22, .098)], .0465, 7, (-120, 150))
    for y in (3.075, 3.115): pipe(m, 'Iron', [(-X0, y, .036), (X0, y, .036)], .012, 4, (-100, 100))                                                         # cables
    for x in (-.30, .37): crate(m, C, x - .015, 3.05, x + .015, 3.14, Z, .052)
    pipe(m, 'Iron', [(.37, 1.90, .040), (.37, 3.05, .040)], .012, 4, (-100, 100)); crate(m, C, .31, 1.74, .43, 1.90, Z, .062, .008); disc(m, 'Iron', [(.028, 0), (.024, .010), (0, .012)], .37, 1.82, .062, 6)

# ---------- galley: tiles that meet across the joint, a green band, a rounded cap, painted wall above
def wall_tile(m):
    k = W / 3; t = k / 4; Z = .025; y0 = .16; y1 = y0 + 12 * t; y2 = y1 + .085; y3 = y2 + 2 * t; G = 'GreenMarble'
    def tiles(a, b, ys): m.grid('Tile', [[(x, y, Z) for x in (-X0, X0)] for y in ys], uv=np.array([[((x + X0) / k, (y - a) / k) for x in (-X0, X0)] for y in ys]))
    tiles(y0, y1, [y0, y0 + t, y1 - t, y1]); tiles(y2, y3, [y2, y3])
    run(m, G, [(0, .055), (.125, .055), (.145, .05), (.157, .038), (.16, Z)], ang=50)
    run(m, G, [(y1, Z), (y1 + .003, .034), (y1 + .010, .037), (y2 - .010, .037), (y2 - .003, .034), (y2, Z)], ang=35)
    ends(m, G, [(0, .055), (.145, .05), (.16, Z)], .015); ends(m, 'Tile', [(.16, Z), (y3, Z)], .015); ends(m, 'CrewWhite', [(y3, .045), (y3 + .046, .028), (3.2, .028), (3.35, .044), (3.4, .055)], .015)
    n = 12; s = .026; T = []                                                                                                                         # diamonds in the band
    for i in range(n): x, y = -X0 + (i + .5) * W / n, (y1 + y2) / 2; R = [(x - s * 1.7, y, .0372), (x, y - s, .0372), (x + s * 1.7, y, .0372), (x, y + s, .0372)]; T += [(R[j], R[(j + 1) % 4], (x, y, .049)) for j in range(4)]
    m.tris('Steel', T, [[(p[0] / .9, p[1] / .9) for p in q] for q in T], 10)
    run(m, 'Steel', [(y3, Z), (y3 + .004, .042), (y3 + .016, .050), (y3 + .032, .048), (y3 + .042, .036), (y3 + .046, .02)], ang=50); yb = y3 + .046
    ys = [yb, yb + .12, 3.2]; m.grid('CrewWhite', [[(x, y, .02) for x in (-X0, X0)] for y in ys], uv=np.array([[(x / W, y / 3.4) for x in (-X0, X0)] for y in ys]))
    run(m, 'CrewWhite', [(3.2, .02), (3.206, .032), (3.225, .034), (3.24, .028), (3.30, .032), (3.35, .044), (3.372, .053), (3.4, .055), (3.4, .015)], ang=50)
    for g in (-1, 1): a, b = sorted((g * X0, g * (X0 - .035))); P = [(a, .02), (a, .028), (b, .028)] if g > 0 else [(a, .028), (b, .028), (b, .02)]; col(m, 'CrewWhite', P, yb, 3.2, 20)       # cover strip on the joint
    studs(m, 'Steel', [(g * (X0 - .018), y, .028) for g in (-1, 1) for y in (2.35, 2.7, 3.05)], .009, .006)
    pipe(m, 'Steel', [(-X0, 3.10, .036), (X0, 3.10, .036)], .013, 5, (-110, 110))
    for x in (-.4, .4): crate(m, 'Steel', x - .013, 3.075, x + .013, 3.125, .02, .053, .003)

# ---------- deckhouse: lapped plates and rivets, a brass rail, a caged lamp
def wall_deck(m):
    C = 'White'; Z = .02; L = .033; yl = 1.36
    def plate(ys, z): m.grid(C, [[(x, y, z) for x in (-X0, X0)] for y in ys], uv=np.array([[(x, y) for x in (-X0, X0)] for y in ys]))
    plate([.15, .4, yl], L); plate([yl, yl + .06, 3.24], Z); run(m, C, [(yl, L), (yl + .008, L - .003), (yl + .010, Z)], ang=20)
    run(m, C, [(0, .060), (.075, .060), (.08, .056)], ang=30); run(m, 'Brass', [(.08, .044), (.08, .064), (.088, .068), (.112, .068), (.12, .062), (.12, L)], ang=35); run(m, C, [(.12, .05), (.145, .046), (.15, L)], ang=30)
    run(m, C, [(3.215, Z), (3.222, .034), (3.24, .036), (3.27, .042), (3.305, .062), (3.33, .088), (3.336, .10), (3.4, .10), (3.4, 0)], ang=40)
    for g in (-1, 1):
        for y0, y1, z in ((.15, yl, L), (yl + .01, 3.215, Z)): P = [(X0 - .055, z), (X0 - .055, z + .010), (X0, z + .010)]; col(m, C, P if g > 0 else [(-a, b) for a, b in P[::-1]], y0, y1, 20)          # butt strap
        studs(m, C, [(g * (X0 - .027), y, L + .010) for y in lin(.27, 1.23, 4)] + [(g * (X0 - .027), y, Z + .010) for y in lin(1.53, 3.1, 6)], .0145, .011)
    studs(m, C, [(x, yl - .035, L) for x in lin(-X0 + .1, X0 - .1, 9)], .0145, .011)
    pipe(m, 'Brass', [(-X0, 1.0, .088), (X0, 1.0, .088)], .019, 5, (-110, 130), cap=True)                                                                                      # storm rail
    for x in (-.45, .45): crate(m, 'Brass', x - .013, .955, x + .013, 1.0, L, .086, .003)
    ends(m, C, [(0, .06), (.15, .06), (.15, .043), (yl, .043), (yl, .03), (3.222, .034), (3.27, .042), (3.336, .10), (3.4, .10)])
    y, n = 2.45, 9
    disc(m, 'Brass', [(.118, 0), (.114, .018), (.090, .024)], 0, y, Z, n); disc(m, 'Lamp', [(.092, .020), (.080, .055), (.048, .074), (0, .080)], 0, y, Z, n)
    a = lin(0, pi, 6); Rr, D = .098, .068
    for s in (0, 1):                                                                                                                                  # cage
        p = [(-Rr * np.cos(b), Z + .021 + D * np.sin(b) ** .8) for b in a]; m.grid('Brass', [[(u, y + h, z) if s == 0 else (-h, y + u, z) for u, z in p] for h in (-.008, .008)], ang=60)

S = dict(wall_mahogany=wall_mahogany, wall_crew=wall_crew, wall_tile=wall_tile, wall_deck=wall_deck)
if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8')); its = I['categories']['interiors/walls']['items']
    for n in sys.argv[1:] or list(S):
        f = os.path.join(ROOT, 'interiors/walls', n + '.glb'); m = Wall(n); S[n](m); tri, size = m.save(f, '../../tex/', floor=False); its[n].update(tris=tri, size=size); print(n, tri, size, os.path.getsize(f))
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
