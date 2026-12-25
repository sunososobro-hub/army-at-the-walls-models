"""Watertight door, fire hose cabinet and emergency telephone (+ its light copy) of the crew deck (#182).
python3 tools/cruise/alarms.py [name ...]
Same origin, outer size, node names, pivots and materials as the first set in shapes.py / ship.py (only the cabinet has one more: its pane, `Glass`).
The door leaf opens towards +z, so its stop lip is on the -z side."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from doors import *
CLEAN['RedEnamel'] = (.12, .68, .38, .82); CLEAN['Steel'] = (.1, .9, .1, .9)
S = {}
def shape(mid=False, **kw):
    def d(f): S[f.__name__] = (f, mid, kw); return f
    return d
FLOOR = {'WTDoor': .74, 'RedEnamel': .5, 'CrewWhite': .7}                                                             # least light on the big flat faces: their few corners would otherwise smear one shadow across them
PAINT, CALM = (.13, .2, .27), A([.74, .37, .18])                                                               # blue paint; the stain-free corner of the steel picture it lies on
class Lit(Fit):
    def bake(s, **kw):
        out = super().bake(**kw)
        for n in out.values():
            for k in set(n) & set(FLOOR): U, i, ao = n[k]; n[k] = (U, i, np.maximum(ao, FLOOR[k]))
        if s.name == 'watertight_door':
            # One mesh for the whole leaf, hung under `body`: the game turns only the last mesh it finds, so with two the plate stayed shut while its fittings swung away.
            n = out['leaf']; (U, i, a), (V2, j, b) = n.pop('WTDoor'), n['Steel']; s.painted = len(U); uv = U[:, 6:8]; uv -= uv.min(0); U[:, 6:8] = CALM[:2] + uv / uv.max() * CALM[2]
            n['Steel'] = (np.concatenate([U, V2]), np.concatenate([i, j + len(U)]), np.concatenate([a, b]))
        return out
    def save(s, path, **kw):
        out = super().save(path, **kw)
        if getattr(s, 'painted', 0):                                                      # the plate is painted: its vertex colours carry the blue over the steel
            b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = bytearray(b[28 + n:]); a = J['accessors'][next(m for m in J['meshes'] if m['name'] == 'leaf')['primitives'][0]['attributes']['COLOR_0']]; o = J['bufferViews'][a['bufferView']]['byteOffset']
            c = np.frombuffer(bytes(B), np.uint8, s.painted * 4, o).reshape(-1, 4).copy(); c[:, :3] = np.round(c[:, :3] * PAINT); B[o:o + c.size] = c.tobytes()
            N = [x['name'] for x in J['nodes']]; J['nodes'][N.index('body')]['children'] = [N.index('leaf')]; J['scenes'][0]['nodes'] = [N.index('body')]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
            open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(B)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(B), b'BIN\0') + bytes(B))
        return out
def skin(m, mat, prof, path):
    """open run of a moulding section [(outwards, z)] round an opening; walk the section with the solid on the left"""
    L = A([[(x, y, z) for x, y in path(o)] for o, z in prof]); put(m, mat, np.stack([L[:-1, :-1], L[:-1, 1:], L[1:, 1:], L[1:, :-1]], 2).reshape(-1, 4, 3), 'long', None, 30)
def oval(x, y, w, h, r, n): return [(x + a, y + b) for a, b in rloop(w, h, r, n)]                                      # clockwise from the top right corner; half sizes
def ladder(m, mat, L, z, ys=()):
    """flat face inside a loop made by `oval`: strips from side to side, so no corner in the middle picks up a shadow"""
    k = len(L) // 2; R = L[:k]; Q = L[k:][::-1]; R = R[:k // 2] + [(R[k // 2][0], y) for y in ys] + R[k // 2:]; Q = Q[:k // 2] + [(Q[k // 2][0], y) for y in ys] + Q[k // 2:]
    put(m, mat, [[(*Q[i], z), (*Q[i + 1], z), (*R[i + 1], z), (*R[i], z)] for i in range(len(R) - 1)])
def rframe(m, mat, x, y, z, w, h, r, steps, n=3, cap=None, ang=30, ys=()):
    """raised plate with round corners facing +z: steps (inset, dz) from the outside in"""
    L = [oval(x, y, w / 2 - i, h / 2 - i, max(r - i, .002), n) for i, _ in steps]
    if len(L) > 1: loft(m, mat, [[(*p, z + d) for p in l] for l, (_, d) in zip(L, steps)], (0, 0), out=(0, 0, 1), ang=ang)
    if cap: ladder(m, cap, L[-1], z + steps[-1][1], ys)
def ring(m, mat, x, y, z, R, r, seg, k):
    """hand wheel rim facing +z"""
    a = np.arange(seg + 1) / seg * 2 * pi; b = np.arange(k) / k * 2 * pi + pi / k; loft(m, mat, [[(x + (R + r * cs(q)) * cs(t), y + (R + r * cs(q)) * sn(t), z + r * sn(q)) for q in b] for t in a], (0, 0), ang=80)
def turned(m, mat, x, y, z, prof, seg, ang=35):
    """turned piece whose axis is +z: prof (radius, dz) from the wall outwards; a last radius of 0 closes it"""
    a = np.arange(seg) / seg * 2 * pi + pi / seg; tip = prof[-1][0] == 0; P = prof[:-1] if tip else prof
    loft(m, mat, [[(x + q * cs(t), y + q * sn(t), z + d) for t in a] for q, d in P], (0, (x, y, z + prof[-1][1]) if tip else 0), out=(0, 0, 1), ang=ang)
def word(m, mat, text, x, y, z, h, t):
    """plain block letters, flat; x is the middle"""
    w = h * .58; G = dict(F=[(0, 0, t, h), (t, h - t, w, h), (t, h * .45, w * .85, h * .45 + t)], I=[(0, 0, t, h)], E=[(0, 0, t, h), (t, h - t, w, h), (t, h / 2 - t / 2, w * .85, h / 2 + t / 2), (t, 0, w, t)],
        R=[(0, 0, t, h), (t, h - t, w, h), (w - t, h * .45, w, h - t), (t, h * .45, w - t, h * .45 + t)], S=[(0, h - t, w, h), (0, h / 2, t, h - t), (0, h / 2 - t / 2, w, h / 2 + t / 2), (w - t, t, w, h / 2), (0, 0, w, t)], O=[(0, 0, t, h), (w - t, 0, w, h), (t, 0, w - t, t), (t, h - t, w - t, h)])
    W = [t if c == 'I' else w for c in text]; g = t * 1.1; x -= (sum(W) + g * (len(W) - 1)) / 2
    for c, cw in zip(text, W):
        for a, b, c1, d in G[c]: flat(m, mat, x + a, x + c1, y + b, y + d, z)
        if c == 'R': put(m, mat, [[(x + w * .35, y + h * .45, z), (x + w - t * 1.05, y, z), (x + w, y, z), (x + w * .35 + t * 1.05, y + h * .45, z)]])
        x += cw + g

# ---------- watertight door
@shape(floor=False)
def watertight_door(m, lite):
    ow, y0, y1, r, n = .578, .102, 2.238, .255, 5; yc, oh = (y0 + y1) / 2, (y1 - y0) / 2
    def path(o): L = oval(0, yc, ow + o, oh + o, r + o, n); return L + L[:1]
    # coaming welded through the bulkhead, with the stop lip behind the leaf
    skin(m, 'Navy', [(0, -.054), (0, .094), (.008, .101), (.046, .101), (.062, .07)], path); skin(m, 'Navy', [(.062, -.07), (.046, -.101), (0, -.101)], path); skin(m, 'WTDoor', [(0, -.101), (-.024, -.101), (-.032, -.093), (-.032, -.054), (0, -.054)], path)
    # bulkhead: a plate with a round-cornered hole, both faces
    H = oval(0, yc, ow + .05, oh + .05, r + .05, n); hx, hb, ht = ow + .05, yc - oh - .05, yc + oh + .05
    for s in (-1, 1):
        f = lambda q: [[(x, y, s * .07) for x, y in (p if s > 0 else p[::-1])] for p in q]
        q = [[(-.8, 0), (-hx, 0), (-hx, 3.4), (-.8, 3.4)], [(hx, 0), (.8, 0), (.8, 3.4), (hx, 3.4)], [(-hx, ht), (hx, ht), (hx, 3.4), (-hx, 3.4)]]
        for c, cx, cy in ((0, hx, ht), (1, hx, hb), (2, -hx, hb), (3, -hx, ht)): L = H[c * n:c * n + n]; q += [[(cx, cy), L[i], L[i + 1], L[i + 1]] for i in range(n - 1)]
        put(m, 'CrewWhite', f(q))
        with m.at(r=None if s > 0 else rot('y', 180)):                                                     # pressed ribs over the door, like the walls beside it
            for x in (-.42, 0, .42): plate_rib(m, 'CrewWhite', x, 2.86, .07, .1, .74, .018)
    for s in (-1, 1): put(m, 'CrewWhite', [[(s * .8, 0, s * .07), (s * .8, 0, -s * .07), (s * .8, 3.4, -s * .07), (s * .8, 3.4, s * .07)]])
    stack(m, 'Plate', [(.625, .125, 0), (.625, .125, .02), (.625, .08, .112), (.62, .074, .118)], caps=(0, 1), grain='x')     # sill with sloping faces
    with m.part('leaf', (-.56, 0, 0)):
        L = lambda i: oval(0, 1.17, .56 - i, 1.05 - i, .24 - i * .7, n)
        loft(m, 'WTDoor', [[(*p, z) for p in L(0)] for z in (-.044, .044)], (0, 0), ang=30)
        for front in both(m):
            loft(m, 'WTDoor', [[(*p, z) for p in L(i)] for i, z in ((0, .044), (.007, .05), (.078, .05), (.098, .03))], (0, 0), out=(0, 0, 1), ang=30); ladder(m, 'WTDoor', L(.098), .03, (1.5, .84))
            for y in (.56, .84, 1.46, 1.78): plate_rib(m, 'WTDoor', 0, y, .03, .8, .075, .016)
            hub = (0, 1.15)
            for x, y in [(s * .505, y) for s in (-1, 1) for y in (.42, 1.15, 1.88)] + [(0, .175), (0, 2.165)]:                # eight bolts driven by rods from the wheel
                d = A([x, y]) - hub; e = A([np.sign(x), 0]) if x else A([0, np.sign(y - 1)]); w = (.075, .05) if x else (.05, .075); q = A([x, y]) - e * .09; u = (q - hub) / np.linalg.norm(q - hub)
                plate(m, 'Steel', x, y, .046, *w, .026, .005); a = A([x, y]) + e * .043; bx(m, 'Steel', a[0], a[1], .059, *((.03, .026) if x else (.026, .03)), .014, 'z' + ('x' if x > 0 else 'X' if x else 'y' if y > 1 else 'Y'))
                rod(m, 'Steel', [(*(A(hub) + u * .06), .062), (*q, .062), (*(A([x, y]) - e * .03), .062)], .0085, 4, (0, 0), up=(0, 0, 1), turn=pi / 4)
            turned(m, 'Steel', *hub, .03, [(.085, 0), (.085, .014), (.078, .02), (.034, .024), (.026, .034), (.022, .078), (.036, .082), (.036, .1), (.024, .108), (0, .110)], 8)
            ring(m, 'Steel', *hub, .124, .19, .016, 16, 5)
            for k in range(4): t = k * pi / 2 + pi / 8; c, q = cs(t), sn(t); rod(m, 'Steel', [(.03 * c, 1.15 + .03 * q, .122), (.178 * c, 1.15 + .178 * q, .124)], .0095, 4, (0, 0), up=(0, 0, 1))
            if front:
                for y in (.62, 1.68):                                                                   # strap hinges; the pin stands on the axis of the leaf
                    loft(m, 'Steel', [[(x, y + b * h, z) for b, z in ((-1, .05), (-1, .062), (1, .062), (1, .05))] for x, h in ((-.53, .03), (-.42, .03), (-.33, .018))], (0, 1), ang=20)
                    m.lathe('Steel', [(0, -.068), (.012, -.062), (.019, -.056), (.019, -.02), (.015, -.018), (.015, .018), (.019, .02), (.019, .056), (.012, .062), (0, .068)], 6, -.552, y, .072)
def plate_rib(m, mat, x, y, z, w, h, d):
    """long pressed rib with sloping sides"""
    k = d * 1.1; loft(m, mat, [[(x + a * (w / 2 - i), y + c * (h / 2 - i), z + q) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i, q in ((0, 0), (k, d))], (0, 0), out=(0, 0, 1), ang=20)
    i = k; put(m, mat, [[(x - w / 2 + i, y - h / 2 + i, z + d), (x + w / 2 - i, y - h / 2 + i, z + d), (x + w / 2 - i, y + h / 2 - i, z + d), (x - w / 2 + i, y + h / 2 - i, z + d)]])

# ---------- fire hose cabinet
@shape(floor=False)
def fire_box(m, lite):
    y = 1.35; Z = .21
    frame(m, 'RedEnamel', 0, y, Z, .5, .66, [(0, -.2), (0, -.008), (.008, 0), (.02, 0), (.022, -.007), (.026, -.007), (.029, .011), (.074, .011), (.08, .006), (.082, -.004), (.082, -.15)], 'RedEnamel')
    frame(m, 'Glass', 0, y, Z + .001, .338, .498, [(0, 0)], 'Glass')
    # flat hose rolled up on its reel, the end hanging down to the nozzle
    hx, hy, hz = -.02, y + .045, .085; P = [(.028, .064)]
    for k in range(6): P += [(.041 + k * .0195, .078), (.0525 + k * .0195, .066)]
    turned(m, 'Canvas', hx, hy, hz, [(.15, 0)] + P[::-1], 13, 75)
    turned(m, 'Steel', hx, hy, hz + .05, [(.031, 0), (.031, .03), (.012, .034), (0, .043)], 8)
    x = hx + .142; loft(m, 'Canvas', [[(x + a, yy, z + b) for a, b in ((-.007, -.026), (.007, -.026), (.007, .026), (-.007, .026))] for yy, z in ((hy, .125), (hy - .09, .128), (hy - .155, .13))], (0, 1), ang=30)
    with m.at(-.145, y - .19, .135, rot('z', -90)): m.lathe('Steel', [(0, 0), (.010, .001), (.0135, .1), (.021, .105), (.021, .13), (.016, .134), (.016, .17), (.023, .174), (.023, .2), (0, .202)], 6, ang=62)
    word(m, 'Canvas', 'FIRE', 0, y + .33 - .0695, Z + .0125, .035, .0085)
    # door furniture: two hinges, a pull with its keeper
    for q in (-.2, .2): m.lathe('Steel', [(0, -.034), (.008, -.031), (.008, -.0015), (.0065, 0), (.008, .0015), (.008, .031), (0, .034)], 6, -.228, y + q, Z + .006, ang=62)
    plate(m, 'Steel', .1975, y, Z + .011, .03, .105, .004, .0015); rod(m, 'Steel', [(.1975, y - .034, Z + .012), (.1975, y - .032, Z + .0235), (.1975, y + .032, Z + .0235), (.1975, y + .034, Z + .012)], .0055, 5, (0, 0), up=(1, 0, 0), ang=75)
    # warning lamp: base, ribbed glass, wire guard
    m.lathe('Steel', [(.066, 1.68), (.066, 1.692), (.044, 1.702)], 10, 0, 0, .1); m.lathe('Alarm', [(.044, 1.7), (.046, 1.75), (.04, 1.785), (.024, 1.808), (0, 1.815)], 8, 0, 0, .1, ang=80)
    for t in (pi / 4, -pi / 4): rod(m, 'Steel', [(.058 * a * cs(t), 1.7 + b, .1 + .058 * a * sn(t)) for a, b in ((-1, 0), (-1, .075), (-.6, .118), (.6, .118), (1, .075), (1, 0))], .0036, 4, (0, 0), up=(-sn(t), 0, cs(t)), ang=100)
    rod(m, 'Steel', [(.058 * cs(t), 1.752, .1 + .058 * sn(t)) for t in lin(0, 2 * pi, 9)], .0038, 3, (0, 0), up=(0, 1, 0), ang=130)
    # riser with joints, wall clamps and the hydrant valve that feeds the cabinet
    x, z = .3, .06; m.lathe('RedEnamel', [(.03, 0), (.03, .985)], 8, x, 0, z, ang=60); m.lathe('RedEnamel', [(.03, 1.215), (.03, 3.4)], 8, x, 0, z, ang=60)
    m.lathe('RedEnamel', [(.03, .985), (.046, .988), (.046, 1.014), (.033, 1.021), (.050, 1.07), (.050, 1.13), (.033, 1.179), (.046, 1.186), (.046, 1.212), (.03, 1.215)], 8, x, 0, z, ang=46)
    for q in (.42, 2.1): m.lathe('Steel', [(.031, q - .018), (.0365, q - .018), (.0365, q + .018), (.031, q + .018)], 8, x, 0, z, ang=62); bx(m, 'Steel', x, q, .016, .1, .036, .012, 'z')
    rod(m, 'RedEnamel', [(.248, 1.1, z), (.27, 1.1, z)], .026, 8, (0, 0), up=(0, 1, 0))
    turned(m, 'RedEnamel', x, 1.1, z + .02, [(.036, 0), (.036, .04), (.028, .046), (.015, .07)], 8, 62); turned(m, 'Steel', x, 1.1, z + .088, [(.0085, 0), (.0085, .04), (.015, .042), (.015, .052), (0, .054)], 6, 65)
    ring(m, 'RedEnamel', x, 1.1, .183, .0695, .0095, 12, 4)
    for k in range(4): t = k * pi / 2 + pi / 4; c, q = cs(t), sn(t); rod(m, 'RedEnamel', [(x + .01 * c, 1.1 + .01 * q, .187), (x + .064 * c, 1.1 + .064 * q, .183)], .0062, 4, (0, 0), up=(0, 0, 1), ang=100)

# ---------- emergency telephone: a magneto set as ships carried them
@shape(True, floor=False)
def emergency_phone(m, lite):
    n = 2 if lite else 4; c = 10 if lite else 17
    rframe(m, 'Cream', 0, 0, 0, .56, .6, .03, [(0, 0), (0, .011), (.005, .016)] if lite else [(0, 0), (0, .010), (.0015, .0135), (.005, .016), (.016, .016), (.018, .0135), (.021, .0135), (.023, .016)], n, 'Cream')
    for s in (-1, 1):
        for q in (-1, 1): turned(m, 'Brass', s * .25, q * .27, .016, [(.011, 0), (.009, .004), (0, .0055)], 6 if lite else 10, 60)
    # case: base flange, body, door with a raised field
    x, y = .04, -.045; w, h = .27, .37
    rframe(m, 'RedEnamel', x, y, .016, w + .02, h + .02, .03, [(0, 0), (0, .008), (.010, .012)] if lite else [(0, 0), (0, .007), (.003, .010), (.009, .012)], n)
    rframe(m, 'RedEnamel', x, y, .02, w, h, .026, [(0, 0), (0, .078), (.004, .081), (.004, .087), (-.004, .09), (-.004, .108), (.006, .116), (.024, .116), (.030, .1225)] if lite else [(0, 0), (0, .076), (.002, .079), (.006, .081), (.006, .086), (-.002, .088), (-.0055, .092), (-.0055, .106), (-.002, .112), (.006, .116), (.022, .116), (.026, .118), (.030, .1225), (.034, .1235)], n, 'RedEnamel')
    f = .1435 if not lite else .1425
    # two bells and the hammer between them
    for s in (-1, 1):
        bx0 = x + s * .062; q = .205
        turned(m, 'Brass', bx0, q, .016, [(.012, 0), (.012, .03)], 6)
        turned(m, 'Brass', bx0, q, .040, [(.052, 0), (.0525, .006), (.049, .014), (.040, .030), (.024, .041), (.010, .044), (.010, .049), (0, .052)] if not lite else [(.052, 0), (.051, .010), (.040, .030), (.020, .042), (0, .047)], c, 60)
    rod(m, 'Steel', [(x, .14, .06), (x, .20, .06), (x, .222, .06)], .003, 4 if lite else 6, (0, 0)); m.ball('Brass', x, .226, .06, .0095, 6 if lite else 10)
    # white enamel plate in a brass frame
    py = .06; frame(m, 'Brass', x, py, f, .172, .082, [(0, 0), (0, .006), (.002, .0075), (.007, .0075), (.009, .004)] if not lite else [(0, 0), (0, .007), (.007, .0075), (.009, .004)], 'Cream'); word(m, 'RedEnamel', 'SOS', x, py - .0215, f + .0052, .043, .0105)
    # push button in a stepped collar, and the maker's plate
    turned(m, 'Brass', x, -.045, f, [(.034, 0), (.034, .005), (.030, .009), (.022, .009), (.020, .006)] if lite else [(.036, 0), (.036, .004), (.033, .0075), (.030, .0085), (.024, .0085), (.021, .005)], c); turned(m, 'Black', x, -.045, f + .002, [(.0205, 0), (.0195, .010), (.012, .0135), (0, .0145)], c, 60)
    for k in range(0 if lite else 4): t = k * pi / 2 + pi / 4; turned(m, 'Steel', x + .0285 * cs(t), -.045 + .0285 * sn(t), f + .008, [(.0028, 0), (0, .002)], 5)
    plate(m, 'Brass', x, -.147, f, .12, .038, .003, .001)
    for q in (-.007, .006): flat(m, 'Black', x - .038, x + .038, -.147 + q - .0018, -.147 + q + .0018, f + .0036)
    for s in (-1, 1): dome(m, 'Steel', x + s * .051, -.147, f + .003, .0035, .002, 5 if lite else 8)
    # hinges on the right, catch on the left
    for q in (.075, -.165): m.lathe('Brass', [(0, -.028), (.0085, -.025), (.0085, .025), (0, .028)] if lite else [(0, -.032), (.005, -.03), (.0085, -.025), (.0085, -.009), (.007, -.008), (.007, .008), (.0085, .009), (.0085, .025), (.005, .03), (0, .032)], 6 if lite else 12, x + .146, q, .118)
    plate(m, 'Brass', x - .118, -.045, f - .006, .03, .046, .006, .002)
    turned(m, 'Brass', x - .118, -.045, f, [(.010, 0), (.007, .004), (.007, .010), (.012, .014), (.012, .020), (.008, .023), (0, .024)] if not lite else [(.007, 0), (.012, .013), (.010, .022), (0, .024)], 6 if lite else 14, 50)
    # crank
    rod(m, 'Brass', [(x + .134, -.0, .062), (x + .146, 0, .062), (x + .147, 0, .062), (x + .162, 0, .062), (x + .163, 0, .062), (x + .178, 0, .062)], [.026, .026, .019, .018, .012, .012], 8 if lite else 16, (0, 1), up=(0, 1, 0))
    k = 6 if lite else 10; rod(m, 'Steel', [(.214, 0, .062), (.226, 0, .062), (.236, -.008, .064), (.242, -.03, .07), (.246, -.07, .082), (.248, -.09, .088)], [.0075, .0075, .0085, .0075, .007, .0085], k, (1, 1), up=(0, 0, 1))
    rod(m, 'Steel', [(.24, -.09, .088), (.256, -.09, .088)], .0045, k, (0, 0), up=(0, 1, 0)); g = [(.250, .008), (.253, .0125), (.262, .0145), (.275, .0135), (.289, .0105), (.294, .006)]; g = g[::2] + g[-1:] if lite else g
    rod(m, 'Black', [(a, -.09, .088) for a, _ in g], [b for _, b in g], 8 if lite else 14, up=(0, 1, 0))
    # fork that carries the receiver
    hx, hz = -.18, .1
    for q, dy in ((.082, .0), (-.062, 0)):
        plate(m, 'Brass', -.118, q, .016, .034, .05, .005, .002)
        rod(m, 'Brass', [(-.118, q, .018), (-.118, q, .068), (-.126, q, .08), (-.15, q, .082), (-.195, q, .080), (-.207, q, .084), (-.211, q, .096), (-.211, q, .115)], [.008, .0075, .0075, .007, .007, .007, .007, .008], 5 if lite else 10, (0, 1), up=(0, 1, 0))
    # receiver: grip, ear cup and flared mouthpiece turned towards the case; coiled cord
    with m.part('handset', (-.18, .02, .1)):
        k = 7 if lite else 14; G = [(-.171, .160, .017), (-.188, .148, .0185), (-.1955, .118, .0155), (-.198, .07, .0145), (-.199, .01, .0155), (-.198, -.05, .0145), (-.1955, -.088, .0155), (-.188, -.114, .0185), (-.171, -.126, .017)]
        G = [G[i] for i in (0, 1, 3, 5, 7, 8)] if lite else G; rod(m, 'Black', [(a, b, hz + .004) for a, b, _ in G], [q for *_, q in G], k, up=(0, 0, 1), sq=(1.0, .9), ang=80)
        ear = [(0, -.002), (.019, 0), (.030, .008), (.034, .016), (.034, .021), (.0355, .022), (.0355, .034), (.032, .038), (.020, .038), (.008, .034), (0, .034)]; mouth = [(0, -.002), (.018, 0), (.024, .008), (.022, .016), (.023, .022), (.030, .034), (.036, .040), (.036, .043), (.031, .043), (.018, .034), (0, .032)]
        if lite: ear, mouth = [ear[i] for i in (0, 1, 3, 6, 7, 10)], [mouth[i] for i in (0, 1, 3, 6, 8, 10)]
        for q, pf, t in ((.150, ear, -6), (-.116, mouth, 6)): m.lathe('Black', pf, 10 if lite else 22, -.186, q, hz + .004, rot('z', -90 + t))
        T, N, sd = (9, 7, 3) if lite else (14, 10, 4); t = lin(0, 1, T * N); a = t * 2 * pi * T; e = np.clip(np.minimum(t, 1 - t) / .06, 0, 1); X = -.176 + .13 * t; Y = -.146 - .15 * sn(pi * t) ** .8 - .058 * t * (1 - t) - .066 * t ** 3
        m.tube('Black', np.stack([X + .0105 * e * cs(a), Y, .085 - .03 * t + .0105 * e * sn(a)], 1), .0033 if not lite else .0042, sd)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for name in sys.argv[1:] or list(S):
        f, mid, kw = S[name]
        for lite in ((0, 1) if mid else (0,)):
            m = Lit(name); f(m, lite); p = os.path.join(ROOT, FIT, name + '_mid' * lite + '.glb'); tri, size = m.save(p, **kw); print(f'{name + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p) // 1024:4d} KB {size}', flush=True)
            if not lite: I['categories'][FIT]['items'][name].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
