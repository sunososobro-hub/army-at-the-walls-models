"""Ring-pommel sword (huan shou dao) and lacquered long shield, both in the place, size and materials the game expects.
usage: python3 tools/siege/sword_shield.py <out folder>   (writes sword.glb, shield.glb)
Dao: straight, one edge, no guard, cord-wrapped grip: as excavated Han / Three Kingdoms pieces. Shield outline (double-shouldered top, flat foot)
follows Han lacquer shields and stone reliefs; the iron plate in the middle, the nails and the way the handle is fixed are guesses."""
import json, math, struct, sys
import numpy as np
A = lambda *v: np.array(v, float)
hs = lambda *k: (math.sin(sum(v * c for v, c in zip(k, (127.1, 311.7, 74.7))) + 1.3) * 43758.5453) % 1
def noise(p, f):                                             # smooth value noise, 0..1
    q = np.asarray(p, float) * f; i = np.floor(q); t = q - i; t = t * t * (3 - 2 * t); s = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): s += hs(i[0] + a, i[1] + b, i[2] + c) * (t[0] if a else 1 - t[0]) * (t[1] if b else 1 - t[1]) * (t[2] if c else 1 - t[2])
    return s

class Kit:
    """polygons by material; every polygon belongs to a piece, and normals are only smoothed inside one piece"""
    def __init__(self): self.t = []; self.n = 0
    def piece(self): self.n += 1
    def poly(self, P, mat, col, crease=35):                  # counter-clockwise from outside; col: a colour, or f(point) -> colour
        P = [np.asarray(p, float) for p in P]
        for i in range(1, len(P) - 1):
            T = (P[0], P[i], P[i + 1])
            if np.linalg.norm(np.cross(T[1] - T[0], T[2] - T[0])) > 1e-9: self.t.append((T, mat, col, crease, self.n))
    def grid(self, G, mat, col, crease=35, flip=False):
        for i in range(len(G) - 1):
            for j in range(len(G[0]) - 1):
                q = [G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j]]; self.poly(q[::-1] if flip else q, mat, col, crease)
    def save(self, path, name, mats, rays=48, reach=.16):
        T = np.array([t[0] for t in self.t]); FN = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); U = FN / np.linalg.norm(FN, axis=1)[:, None]; near = {}
        key = lambda p: tuple(np.round(p * 2e5).astype(int))
        for i, t in enumerate(self.t):
            for p in t[0]: near.setdefault((t[4], key(p)), set()).add(i)
        rows = {m: ([], [], {}) for m in mats}
        for i, (P, m, col, crease, pc) in enumerate(self.t):
            V, I, seen = rows[m]; c = math.cos(math.radians(crease)) - 1e-6
            for p in P:
                n = sum(FN[j] for j in near[pc, key(p)] if U[i] @ U[j] >= c); n = n / np.linalg.norm(n); rgb = np.asarray(col(p) if callable(col) else col, float)
                k = (pc, key(p), tuple(np.round(n, 2)), tuple(np.round(rgb, 3)))
                if k not in seen: seen[k] = len(V); V.append([*p, *n, *rgb])
                I.append(seen[k])
        # soft contact shade baked into the colours: how much of the space above each vertex is blocked nearby
        g = math.pi * (3 - math.sqrt(5)); D = np.array([[math.cos(g * k) * math.sqrt(1 - (1 - (k + .5) / rays) ** 2), math.sin(g * k) * math.sqrt(1 - (1 - (k + .5) / rays) ** 2), 1 - (k + .5) / rays] for k in range(rays)])
        E1, E2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
        for V, _, _ in rows.values():
            for v in V:
                p, n = A(*v[:3]), A(*v[3:6]); a = np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); R = D @ np.array([a, np.cross(n, a), n]); o = p + n * .0012
                pv = np.cross(R[:, None], E2[None]); det = (pv * E1).sum(2); det = np.where(abs(det) < 1e-14, 1e-14, det); s = o - T[:, 0]; u = (pv * s).sum(2) / det; q = np.cross(s, E1); w = (R @ q.T) / det; d = (E2 * q).sum(1) / det
                hit = ((u >= 0) & (w >= 0) & (u + w <= 1) & (d > 1e-5) & (d < reach)).any(1); k = 1 - .6 * (hit * D[:, 2]).sum() / D[:, 2].sum(); v[6:] = [x * k for x in v[6:]]
        blob = b''; views, acc, prims = [], [], []
        def put(a, kind, target, **k):
            nonlocal blob; b = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(b), 'target': target}); blob += b + b'\0' * (-len(b) % 4)
            acc.append({'bufferView': len(views) - 1, 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': len(a), 'type': kind, **k}); return len(acc) - 1
        lo, hi = T.min((0, 1)), T.max((0, 1))
        for mi, m in enumerate(mats):
            V, I = np.array(rows[m][0], np.float32), np.array(rows[m][1], np.uint16)
            prims.append({'attributes': {'POSITION': put(V[:, :3], 'VEC3', 34962, min=V[:, :3].min(0).tolist(), max=V[:, :3].max(0).tolist()), 'NORMAL': put(V[:, 3:6], 'VEC3', 34962), 'COLOR_0': put(V[:, 6:], 'VEC3', 34962)}, 'indices': put(I, 'SCALAR', 34963), 'material': mi})
        j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/siege/sword_shield.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}], 'meshes': [{'name': name, 'primitives': prims}],
             'materials': [{'name': m, 'doubleSided': True, 'pbrMetallicRoughness': {'metallicFactor': MATS[m][0], 'roughnessFactor': MATS[m][1]}} for m in mats], 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
        js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
        print(f'{name}: {len(T)} triangles, {sum(len(r[0]) for r in rows.values())} vertices, box {lo.round(3)} {hi.round(3)}')
MATS = {'Leather': (.03, .69), 'Metal': (.42, .4), 'Cloth': (.03, .92)}   # same names and values as before; the game tints by name
IRON, STEEL, EDGE, RUST, CORD, WOOD = A(.105, .108, .105), A(.31, .335, .345), A(.70, .75, .77), A(.13, .065, .033), A(.125, .082, .045), A(.135, .072, .036)

def sword():
    k = Kit(); C = A(-.0022, .1553, .2133)                   # middle of the grip, and the three directions of the old sword: along, towards the edge, thickness
    ax = A(.10498, .87644, .46993); ax /= np.linalg.norm(ax); e = A(.99447, -.09263, -.04939); e -= ax * (e @ ax); e /= np.linalg.norm(e); th = np.cross(ax, e)
    at = lambda s, w, t: C + ax * s + e * w + th * t
    loc = lambda p: ((p - C) @ ax, (p - C) @ e, (p - C) @ th)
    # blade: thick back, slight flat, then ground down to the edge; the edge curves up to the back at the point
    S0, S1 = .112, .884; k.piece(); G = []
    for s in [S0, .125, .18, .26, .34, .42, .50, .58, .66, .73, .80, .834, .854, .869, .879, S1]:
        f = (s - S0) / (S1 - S0); b = -.0145 + .0065 * f; w = .035 - .0030 * f; t = .0040 - .0014 * f
        if s > .80: u = min(1, (s - .80) / (S1 - .80)); w *= max(.03, math.sqrt(max(0, 1 - u ** 2.1))); t *= 1 - .7 * u ** 3
        nick = -.0011 * (hs(s, 3) > .72) * (s < .8); r = b + w
        G.append([at(s, *q) for q in ((b, t * .8), (b + w * .10, t), (b + w * .52, t * .92), (b + w * .84, t * .40), (r + nick, .0001), (b + w * .84, -t * .40), (b + w * .52, -t * .92), (b + w * .10, -t), (b, -t * .8), (b, t * .8))])
    def steel(p):
        s, w, t = loc(p); f = (s - S0) / (S1 - S0); b = -.0145 + .0065 * f; W = .035 - .0030 * f; n = noise(p, 38); c = STEEL * (.72 + .5 * n)
        if w > b + W * .78 or (s > .8 and abs(t) < .0006 and w > b + W * .05): return EDGE * (.80 + .3 * n)
        if w < b + W * .15: c = c * .72
        r = max(0, noise(p + 5, 24) - .60) * 2.0 + max(0, 1 - (s - S0) / .05) * .35
        return c * (1 - min(r, .7)) + RUST * 1.3 * min(r, .7)
    k.grid(G, 'Metal', steel, 7, True)
    # iron collar where the blade leaves the grip, and one at the ring end
    oval = lambda s, a, b, n, turn=0, c0=0: [at(s + turn * j / n, c0 + a * math.cos(2 * math.pi * j / n), b * math.sin(2 * math.pi * j / n)) for j in range(n + 1)]
    iron = lambda p: IRON * (.75 + .7 * noise(p, 60)) + RUST * .5 * max(0, noise(p + 2, 45) - .5)
    N = 8
    for s0, s1, a, b in ((.093, .118, .0192, .0140), (-.109, -.093, .0192, .0140)):
        k.piece(); R = [oval(s0, a * .9, b * .86, N), oval(s0 + .003, a, b, N), oval(s1 - .003, a, b, N), oval(s1, a * .9, b * .86, N)]; k.grid(R, 'Metal', iron, 50)
        k.poly(R[-1][:N], 'Metal', iron); k.poly(R[0][:N][::-1], 'Metal', iron)
    # grip: wood core under a cord wound in one long spiral; each turn is a rounded ridge with a dark gap
    k.piece(); L0, L1, turns = -.106, .110, 17; p_ = (L1 - L0) / (turns + 1); R = []
    for i in range(turns):
        for d, r in ((.0, .0), (.5, .0019)):
            s = L0 + (i + d) * p_; f = (s - L0) / (L1 - L0); sw = 1 + .06 * math.cos((f - .45) * 5)
            R.append((oval(s, .0152 * sw + r, .0108 * sw + r, N, p_), r > 0))
    R.append((oval(L0 + turns * p_, .0155, .0110, N, p_), False)); low = {tuple(np.round(q, 6)) for g, up in R if not up for q in g}
    def cord(p):
        if tuple(np.round(p, 6)) in low: return CORD * .30
        s, w, t = loc(p); hand = math.exp(-((s + .01) / .055) ** 2); return CORD * (.75 + .35 * noise(p, 90) + .4 * hs(int((s - L0) / p_ - math.atan2(t, w) / 6.283 + 9), 5)) * (1 - .38 * hand)     # darkened by the hand
    k.grid([g for g, _ in R], 'Leather', cord, 75)
    # the ring: forged from the tang, slightly flat and wider than tall, with a short neck
    k.piece(); M = 18; cr = -.1385; ring = []
    for j in range(M + 1):
        a = 2 * math.pi * j / M; o = A(math.sin(a) * .0325, math.cos(a) * .0262); d = A(math.sin(a), math.cos(a)); ring.append([at(cr + o[1] + d[1] * .0052 * math.cos(b), o[0] + d[0] * .0052 * math.cos(b), .0046 * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 6)])
    k.grid(ring, 'Metal', iron, 70, True)
    return k

def shield():
    k = Kit(); X, Y0, Y1, HW = -.062, -.2775, .4815, .2245; H = Y1 - Y0; cy = .102
    half = [(0, .14), (0, .34), (0, .54), (0, .74), (.006, .90), (.022, .975), (.06, .995), (.14, .988), (.22, .981), (.30, .974), (.38, .971), (.46, .973), (.54, .978), (.62, .987), (.735, 1.0), (.775, .985), (.803, .93), (.826, .84), (.85, .74), (.878, .655), (.91, .60), (.945, .555), (.972, .50), (.99, .41), (1.0, .25), (1.0, .09)]   # half width up the side: square foot, faint waist, double shoulder
    out = [(X + w * HW, Y0 + v * H) for v, w in half]; out += [(2 * X - x, y) for x, y in out[::-1]]; n = len(out); out = np.array(out)   # counter-clockwise seen from the front
    d = np.roll(out, -1, 0) - np.roll(out, 1, 0); nrm = np.stack([d[:, 1], -d[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    zf = lambda x, y: .3270 - .043 * abs((x - X) / HW) ** 1.7 - .006 * ((y - cy) / (H / 2)) ** 2      # the face bows forward: water runs off, arrows glance
    ring = lambda q, dz: [A(x, y, zf(x, y) + dz) for x, y in list(q) + [q[0]]]
    inset = lambda m: out - nrm * m
    wear = lambda p: max(0, noise(p + 3, 21) - .60) * 1.7
    cen = A(X, cy)
    def lac(c, chip=1.):                                     # lacquer: uneven, dusty towards the foot, worn to the hide in places
        def f(p):
            w = min(.6, wear(p) * chip); mud = max(0, 1 - (p[1] - Y0) / .22) * (.35 + .65 * noise(p, 14)) * .45; q = c * (.78 + .45 * noise(p + 9, 9)); q = q * (1 - w) + A(.10, .058, .032) * w; return q * (1 - mud) + A(.125, .088, .05) * mud
        return f
    RED, BLACK, FIELD, OCHRE = A(.13, .023, .012), A(.012, .010, .009), A(.018, .050, .082), A(.23, .135, .042)
    # face: red border, thin pale line, then the field (material Cloth = the colour of the army)
    k.piece(); r1, r2, r3 = inset(.016), inset(.044), inset(.051)
    k.grid([ring(r1, 0), ring(r2, .0014)], 'Leather', lac(RED), 60); k.grid([ring(r2, .0014), ring(r3, .0014)], 'Leather', lac(OCHRE, .8), 60)
    r4 = inset(.0505); M = 10; G = []                         # rows from side to side, so the bowed face stays smooth
    for i in range(3, n // 2):
        (xr, y), xl = r4[i], r4[n - 1 - i][0]; G.append([A(x, y, zf(x, y) + .0003) for x in np.linspace(xl, xr, M + 1)])
    k.piece(); k.grid(G, 'Cloth', lac(FIELD, .55), 60)
    # raw-hide binding folded over the rim
    k.piece(); hide = lambda p: A(.115, .060, .030) * (.7 + .65 * noise(p, 34))
    k.grid([ring(inset(.018), .0004), ring(inset(.013), .0062), ring(inset(.001), .0030), ring(inset(0), -.0085), ring(inset(.004), -.0165), ring(inset(.017), -.0165), ring(inset(.018), -.0120)][::-1], 'Leather', hide, 60)
    # back: five boards, bare wood; seams are real grooves
    k.piece(); zb = lambda x, y: zf(x, y) - .0125; B = [-1, -.62, -.22, .20, .60, 1]; ys = inset(.015); ycol = np.interp
    sd = ys[:n // 2]; hw = lambda y: np.interp(y, sd[:, 1], sd[:, 0] - X) if y < sd[-1, 1] else sd[-1, 0] - X
    rows = [*ys[[3, 5, 7, 9, 11, 13, 15, 17, 18, 19, 20, 21, 22, 23], 1]]; W = HW - .015
    for b in range(5):
        k.piece(); xs = [B[b] * W + .0013, (B[b] + B[b + 1]) / 2 * W, B[b + 1] * W - .0013]; tone = .8 + .4 * hs(b, 4); step = -.0016 * hs(b, 9)
        P = [[A(X + max(-hw(y), min(hw(y), x)), y, 0) for x in xs] for y in rows]
        for r in P:
            for q in r: q[2] = zb(q[0], q[1]) + step
        k.grid(P, 'Leather', lambda p, t=tone, o=b * 7: WOOD * t * (.6 + .8 * noise(p * [3, .35, 1] + o, 30)), 40, True)
        if b:                                                # dark gap between boards
            x = B[b] * W; ylim = [y for y in rows if hw(y) > abs(x) + .003]; k.piece()
            k.grid([[A(X + x - .0016, y, zb(X + x, y) + .002), A(X + x + .0016, y, zb(X + x, y) + .002)] for y in (ylim[0], ylim[-1])], 'Leather', A(.012, .007, .004), 40, True)
    # two battens across the back, following the curve; the upright handle is let into them and lashed
    HX, HZ = -.139, .2505; wood2 = lambda p: WOOD * .72 * (.7 + .6 * noise(p * [.4, 3, 1], 30))
    for y0 in (-.030, .238):
        k.piece(); xs = [-.185, -.135, HX - X, -.02, .06, .125, .185]; hh = .0165
        P = [[A(X + x, y0 + a * hh, zb(X + x, y0) - t) for a, t in ((-1, -.002), (-.86, .013), (.86, .013), (1, -.002))] for x in xs]; k.grid(P, 'Leather', wood2, 40, False)
        for P_, f in ((P[0], 0), (P[-1], 1)): k.poly(P_ if f else P_[::-1], 'Leather', wood2)
    k.piece(); prof = [(-.050, .0095, .2790), (-.034, .0120, .2740), (-.014, .0132, .2585), (.012, .0140, HZ), (.055, .0148, HZ), (.104, .0150, HZ), (.153, .0148, HZ), (.196, .0140, HZ), (.222, .0132, .2585), (.242, .0120, .2740), (.258, .0095, .2790)]
    P = [[A(HX + r * 1.15 * math.cos(a), y, z + r * .97 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)] for y, r, z in prof]
    grip = lambda p: (CORD * (.55 + .5 * hs(round(p[1] * 400), 2)) if .0 < p[1] < .208 else WOOD * .8) * (.8 + .4 * noise(p, 60)); k.grid(P, 'Leather', grip, 70, True); k.poly(P[0][:8], 'Leather', grip); k.poly(P[-1][:8][::-1], 'Leather', grip)
    for y0 in (-.030, .238):                                 # lashing: two turns of cord over handle and batten
        for dx in (-.0052, .0052):
            k.piece(); xs = (-.024, -.0165, 0, .0165, .024); zz = lambda x: (.2645 if abs(x) < .02 else .292)
            P = [[A(HX + x, y0 + dx * 1.3 + x * .28 + a * .0042, zz(x) + b) for a, b in ((-1, .002), (0, -.0022), (1, .002))] for x in xs]; k.grid(P, 'Leather', CORD * 1.15, 60, False)
    # iron: a plain low boss on a round plate, nailed; nails along the border
    iron = lambda p: IRON * (.65 + .75 * noise(p, 45)) + RUST * .7 * max(0, noise(p + 4, 32) - .45); k.piece(); M = 18
    prof = [(.082, -.004), (.081, .0035), (.054, .0062), (.051, .0125), (.043, .030), (.029, .0440), (.012, .0515)]
    P = [[A(X + r * math.cos(a), cy + r * math.sin(a), (zf(X + r * math.cos(a), cy + r * math.sin(a)) if i < 2 else zf(X, cy)) + z) for a in np.linspace(0, 2 * math.pi, M + 1)] for i, (r, z) in enumerate(prof)]
    k.grid(P, 'Metal', iron, 38); top = A(X, cy, zf(X, cy) + .0533)
    for j in range(M): k.poly([P[-1][j], P[-1][j + 1], top], 'Metal', iron, 60)
    def nail(x, y, z, r, h):
        k.piece(); R = [A(x + r * math.cos(a), y + r * math.sin(a), z - .0005) for a in np.linspace(0, 2 * math.pi, 7)]
        for j in range(6): k.poly([R[j], R[j + 1], A(x, y, z + h)], 'Metal', lambda p: IRON * (1.0 + .8 * noise(p, 70)), 80)
    for j in range(6): a = math.pi / 6 + j * math.pi / 3; x, y = X + .068 * math.cos(a), cy + .068 * math.sin(a); nail(x, y, zf(X, cy) + .0040, .0058, .0042)
    q = inset(.030); q = q[:n // 2]; seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    for t in np.linspace(.055, seg[-1] - .02, 11):
        x, y = np.interp(t, seg, q[:, 0]), np.interp(t, seg, q[:, 1])
        for xx in (x, 2 * X - x): nail(xx, y, zf(xx, y), .0055, .0042)
    return k

if __name__ == '__main__':
    out = sys.argv[1]; which = sys.argv[2:] or ['sword', 'shield']
    if 'sword' in which: sword().save(f'{out}/sword.glb', 'sword', ['Leather', 'Metal'], reach=.05)
    if 'shield' in which: shield().save(f'{out}/shield.glb', 'shield', ['Leather', 'Metal', 'Cloth'])
