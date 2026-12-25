"""Shield and ring-pommel sword, built in Blender. Local frames: grip at the origin; shield faces +Z, up +Y; sword points +Y, edge +Z. Writes shape.npz (V N U F per object)."""
import bpy, math, numpy as np
from art import SIDE, R, S, W, FW, FH, X0, Y1, half
CZ = .052
surf = lambda x, y: CZ + .020 * (1 - abs(x) / .222) - .058 * (abs(x) / .222) ** 1.8 - .010 * ((y - .06) / .36) ** 2
def uvr(n, u, v): x, y, w, h = R[n]; e = 3; return ((x + e + (w - 2 * e) * u) / S, 1 - (y + e + (h - 2 * e) * v) / S)     # Blender: v up
class B:
    def __init__(s): s.V, s.F, s.U, s.sm = [], [], [], []
    def grid(s, P, UV, flip=False, smooth=True, uvq=None):
        n = len(s.V); m = len(P[0]); s.V += [tuple(p) for r in P for p in r]
        for i in range(len(P) - 1):
            for j in range(m - 1):
                q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; t = [uvq(i, j, a, b) for a, b in q] if uvq else [UV[a][b] for a, b in q]
                if flip: q, t = q[::-1], t[::-1]
                s.F.append([n + a * m + b for a, b in q]); s.U.append(t); s.sm.append(smooth)
    def poly(s, P, UV, smooth=False): n = len(s.V); s.V += [tuple(p) for p in P]; s.F.append(list(range(n, n + len(P)))); s.U.append(UV); s.sm.append(smooth)
    def done(s, name, bevel=0, angle=38, merge=1e-5):
        me = bpy.data.meshes.new(name); me.from_pydata(s.V, [], s.F); l = me.uv_layers.new(name='uv'); i = 0
        for t in s.U:
            for q in t: l.data[i].uv = q; i += 1
        ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        w = ob.modifiers.new('w', 'WELD'); w.merge_threshold = merge
        if bevel: b = ob.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 1; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(50)
        for k in ('w',) + (('b',) if bevel else ()): bpy.ops.object.modifier_apply(modifier=k)
        for p, f in zip(ob.data.polygons, [True] * len(ob.data.polygons)): p.use_smooth = True
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle)); 
        for m in list(ob.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
        ob.select_set(False); return ob
def box(b, c, s, uvn, bend=None, n=1):          # beam along x, n pieces, following bend(x) in z
    xs = np.linspace(-s[0] / 2, s[0] / 2, n + 1); y, z = s[1] / 2, s[2] / 2; sec = [(-y, z), (y, z), (y, -z), (-y, -z), (-y, z)]; f = bend or (lambda x: 0)
    P = [[(c[0] + x, c[1] + a, c[2] + d + f(x)) for a, d in sec] for x in xs]; b.grid(P, [[uvr(uvn, .05 + .9 * i / n, .1 + .8 * j / 4) for j in range(5)] for i in range(n + 1)], True)
    for k in (0, -1): q = P[k][:4]; q = q if k == 0 else q[::-1]; b.poly(q, [uvr(uvn, *t) for t in ((.0, .1), (.05, .1), (.05, .9), (0, .9))])
def tube(b, path, r, uvn, n=8, closed=False, rep=1, ell=1.):
    P = np.array(path, float); T = np.gradient(P, axis=0); T = np.stack([(P[(i + 1) % (len(P) - 1)] - P[i - 1 if i else -2]) if closed else T[i] for i in range(len(P))]); T /= np.linalg.norm(T, axis=1)[:, None]; ref = np.array([1., 0, 0]) if abs(T[:, 0]).max() < .9 else np.array([0, 0, 1.])
    G = []
    for i, (p, t) in enumerate(zip(P, T)): u = np.cross(t, ref); u /= np.linalg.norm(u); v = np.cross(t, u); rr = r[i] if np.ndim(r) else r; G.append([tuple(p + rr * (math.cos(a) * u + ell * math.sin(a) * v)) for a in np.linspace(0, 2 * math.pi, n + 1)])
    b.grid(G, [[uvr(uvn, i / (len(P) - 1), j / n) for j in range(n + 1)] for i in range(len(P))])
    if not closed:
        for k in (0, -1): q = G[k][:n]; q = q[::-1] if k == 0 else q; b.poly(q, [uvr(uvn, .5 + .4 * math.cos(6.28 * j / n), .5 + .4 * math.sin(6.28 * j / n)) for j in range(n)])

def shield():
    obs = []; ys = np.unique(np.concatenate([[SIDE[:, 1].min() + .0005, -.297, -.29, -.27], np.linspace(-.22, .17, 7), np.linspace(.195, .30, 8), np.linspace(.32, .40, 5), [.412, .419, SIDE[:, 1].max() - .0004]])); us = np.linspace(-1, 1, 15); us = np.sign(us) * abs(us) ** .9
    pan = lambda n: (lambda x, y: uvr(n, (x - X0) / W, (Y1 - y) / (Y1 * 2 - .12)))
    for n, dz, k, inset in (('front', 0, 1, .004), ('back', -.013, 2, .004)):
        f = pan(n); u2, y2 = (us, ys) if k == 1 else (us[::2], ys[::2] if len(ys) % 2 else np.r_[ys[::2], ys[-1]]); P = [[(u * max(half(y) - inset, .0), y, surf(u * half(y), y) + dz) for u in u2] for y in y2]
        b = B(); b.grid(P, [[f(p[0], p[1]) for p in r] for r in P], flip=n == 'back'); obs.append(b.done(n))
    # leather edge rolled over the board
    full = np.concatenate([SIDE[:-1], np.stack([-SIDE[::-1, 0], SIDE[::-1, 1]], 1)[:-1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([full, full[:1]]), axis=0), axis=1))]; per = s[-1]
    crv = np.r_[0, np.cumsum(np.abs(np.diff(np.unwrap(np.arctan2(*np.gradient(full, axis=0).T[::-1])))))]; crv = np.r_[crv, crv[-1]]; w = s / per * 26 + crv / crv[-1] * 38; m = 64; t = np.interp(np.arange(m + 1) * w[-1] / m, w, s); cl = np.vstack([full, full[:1]]); Q = np.stack([np.interp(t, s, cl[:, i]) for i in (0, 1)], 1); D = np.roll(Q[:-1], -1, 0) - np.roll(Q[:-1], 1, 0); D = np.vstack([D, D[:1]]); D /= np.linalg.norm(D, axis=1)[:, None]; N = np.stack([D[:, 1], -D[:, 0]], 1)
    prof = [(-.0155, .0012), (-.012, .0052), (-.002, .0070), (.0045, .0005), (.0045, -.012), (-.002, -.0185), (-.0125, -.0160)]; P = []
    for q, n in zip(Q, N): P.append([(q[0] + n[0] * o, q[1] + n[1] * o, surf(q[0] + n[0] * min(o, 0), q[1]) + z) for o, z in prof])
    rep = 8; b = B(); b.grid(P, None, uvq=lambda i, j, a, c: uvr('leather', ((t[i] / per * rep) % 1) * .8 + .8 * (t[a] - t[i]) / per * rep * .9, .02 + .96 * c / (len(prof) - 1))); obs.append(b.done('rim'))
    # iron boss
    z0 = CZ + .0165; pr = [(.0785, -.006), (.0785, .003), (.0745, .0052), (.0565, .0068), (.0525, .0105), (.0500, .024), (.0430, .037), (.0300, .0465), (.0150, .0515), (0, .0525)]; n = 28; b = B(); P = [[(r * math.cos(a), .06 + r * math.sin(a), z + (surf(r * math.cos(a), .06 + r * math.sin(a)) + .0015 if r > .05 else z0)) for a in np.linspace(0, 2 * math.pi, n + 1)] for r, z in pr]
    b.grid(P, [[uvr('boss', .5 + .49 * (p[0] / .0785), .5 - .49 * ((p[1] - .06) / .0785)) for p in r] for r in P]); obs.append(b.done('boss', angle=50))
    # back: two battens, iron straps, wrapped grip
    bk = lambda y: (lambda x: surf(x, y) - surf(0, y)); b = B()
    for y, L in ((.112, .30), (-.112, .30), (.285, .20)): box(b, (0, y, surf(0, y) - .013 - .009), (L, .030, .019), 'wood', bk(y), 6)
    obs.append(b.done('batten', bevel=.0025, angle=30)); b = B()
    for sg in (1, -1): box(b, (0, sg * .112, surf(0, .112) - .013 - .0205), (.052, .036, .0035), 'iron'); tube(b, [(0, sg * .112, surf(0, .112) - .031), (0, sg * .112, .010), (0, sg * .104, .001), (0, sg * .090, 0)], .0065, 'iron', 6)
    obs.append(b.done('strap')); b = B(); hy = np.linspace(-.094, .094, 7); tube(b, [(0, y, 0) for y in hy], [.0135, .0150, .0160, .0166, .0160, .0150, .0135], 'grip', 10); obs.append(b.done('hand')); return obs

def sword():
    obs = []; L0, L1 = .078, .872; hs = [L0, .30, .55, .76, .800, .828, .850, .864, L1]; b = B(); P = []; UV = []
    for h in hs:
        t = (h - L0) / (L1 - L0); sp = -.0170 + .0022 * t; ed = .0185 - .0035 * t; k = max(0, (h - .792) / (L1 - .792)); ed = ed + (sp + .0012 - ed) * k ** 2.1; th = .0040 * (1 - .32 * t) * (1 - .55 * k); mid = sp + (ed - sp) * .70; u = .01 + .98 * t
        P.append([(0, h, ed), (th * .62, h, mid), (th, h, sp), (0, h, sp - .0009), (-th, h, sp), (-th * .62, h, mid), (0, h, ed)]); UV.append([uvr('blade', u, v) for v in (1 - .3 * k, .72, .05, .0, .05, .72, 1 - .3 * k)])
    b.grid(P, UV, True); obs.append(b.done('blade', angle=24))
    b = B()
    def coll(h0, h1, rx, rz, uvn, n=12):
        prof = [(h0, .86), (h0 + .002, 1.), (h1 - .002, 1.), (h1, .86)]; G = [[(rx * k * math.cos(a), h, rz * k * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n + 1)] for h, k in prof]; b.grid(G, [[uvr(uvn, .1 + .8 * j / n, i / 3) for j in range(n + 1)] for i in range(4)], True)
        for g, f in ((G[0], 0), (G[-1], 1)): q = g[:n]; b.poly(q if not f else q[::-1], [uvr(uvn, .5 + .3 * p[0] / rx, .5 + .3 * p[2] / rz) for p in (q if not f else q[::-1])])
    coll(.066, .082, .0098, .0200, 'ring'); coll(-.112, -.100, .0125, .0165, 'ring')
    c = np.array([0, -.142, 0]); a = np.linspace(0, 2 * math.pi, 25); tube(b, [c + [0, .030 * math.cos(q), .0265 * math.sin(q)] for q in a], .0050, 'ring', 7, closed=True)
    for d, l in ((0, .024), (125, .019), (-125, .019)): e = math.radians(d); v = np.array([0, -math.cos(e), math.sin(e)]); o = c + [0, .004, 0]; tube(b, [o + v * l * q for q in (0, .25, .55, .8, 1.)] if d else [c + np.array([0, .028, 0]) + np.array([0, -1, 0]) * .046 * q for q in (0, .3, .6, .85, 1.)], [.0030, .0034, .0046, .0036, .0008], 'ring', 6)
    obs.append(b.done('fit', angle=50)); b = B(); hy = np.linspace(-.102, .068, 8); r = [.0128, .0134, .0128, .0124, .0126, .0132, .0134, .0126]; G = [[(q * .86 * math.cos(t), h, q * 1.22 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)] for h, q in zip(hy, r)]; b.grid(G, [[uvr('grip', i / 7, j / 12) for j in range(13)] for i in range(8)], True); obs.append(b.done('grip')); return obs

def arrays(obs):
    V, N, U, F = [], [], [], []; seen = {}
    for o in obs:
        me = o.data; me.calc_loop_triangles(); uv = me.uv_layers[0].data; nr = me.corner_normals
        for t in me.loop_triangles:
            f = []
            for li, vi in zip(t.loops, t.vertices):
                v = tuple(me.vertices[vi].co); k = (o.name, vi, tuple(np.round(nr[li].vector, 2)), tuple(np.round(uv[li].uv, 5)))
                if k not in seen: seen[k] = len(V); V.append(v); N.append(tuple(nr[li].vector)); U.append((uv[li].uv[0], 1 - uv[li].uv[1]))
                f.append(seen[k])
            F.append(f)
    return map(np.array, (V, N, U, F))
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); out = {}
    for n, fn in (('shield', shield), ('sword', sword)):
        o = fn(); V, N, U, F = arrays(o); fl = (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * N[F].sum(1)).sum(1) < 0; print(n, len(F), 'tris', len(V), 'verts', 'flipped', fl.sum(), V.min(0).round(3), V.max(0).round(3), [(q.name, len(q.data.loop_triangles)) for q in o]); out.update({n + k: a for k, a in zip('VNUF', (V, N, U, F))})
    np.savez('shape.npz', **out)
