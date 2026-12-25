"""Glass display case of the jewel shop and the costume rack (+ light copy) behind the stage (#280).
python3 tools/cruise/showcase.py [name ...]
Same origin, outer size, node names, pivots and material names as the first set in leisure.py; `Name|r,g,b` paints with vertex colour, see service.py.
The game draws costume_rack_mid all the time and squeezes the node `costumes` of the near one sideways when somebody searches it, so the clothes stay one node."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from closet import *; import leisure; from leisure import mitre, fielded, face
S.clear(); DIR = 'furniture/leisure'; B, P = 'Brass', 'Porcelain'; pc = lambda *c: P + '|' + ','.join(f'{v:.2f}' for v in c); box6 = leisure.bx

class Show(Closet):
    def tris(s, mat, P_, UV, ang=40): super().tris(mat, P_, UV if 'c' in MATS[mat] else np.zeros_like(A(UV)), ang)
    def bake(s, **kw):
        out = super().bake(**kw); q = 0
        for mats in out.values():
            for b, (U, _, _) in mats.items():
                k = s.rgb[q]
                if b == B: w = .2; U[:, 6:8] = A([.24, .12]) + w - np.abs((U[:, 6:8] - [.24, .12]) % (2 * w) - w)         # the even part of the brass picture
                if b == M and s.name == 'display_case': s.rgb[q] = .18 + .82 * k
                if b in ('Velvet', P, 'Linen') and s.name == 'display_case': s.rgb[q] = k * (1 + .9 * (1 - k.max(1, keepdims=True)) * (k.max(1, keepdims=True) > .25))      # glass lets the light in
                if b.startswith('Costume'): s.rgb[q] = np.clip(.22 + .82 * k, 0, 1) * (k / np.maximum(k.max(1, keepdims=True), 1e-6))                                     # clothes hang close; the gaps are dark, never black
                q += 1
        return out

# ---------- jewels
RED, BLUE, GREEN, ICE, PEARL = (.42, .01, .03), (.02, .06, .42), (.01, .26, .10), (.95, .98, 1), (1, .96, .90)
IVORY = 'Linen|.90,.82,.70'
def gem(m, x, y, z, w, h, d, col, n=6):
    """cut stone facing +z: a flat table, sloping facets round it"""
    a = np.arange(n) / n * 2 * pi + pi / n; o = [(x + w * cs(t), y + h * sn(t), z) for t in a]; i = [(x + .55 * w * cs(t), y + .55 * h * sn(t), z + d) for t in a]; lt = pc(*[min(1, v * 1.7 + .10) for v in col])
    m.quads(pc(*col), [[o[k], o[(k + 1) % n], i[(k + 1) % n], i[k]] for k in range(n)], np.zeros((n, 4, 2)), 5); m.tris(lt, [(i[0], i[k], i[k + 1]) for k in range(1, n - 1)], np.zeros((n - 2, 3, 2)), 5)
def pearl(m, p, r, col=PEARL, n=5): m.lathe(pc(*col), [(0, -r), (r * 1.05, 0), (0, r)], n, *p, ang=179)
def bust(m, x, y, z, k):
    """neck stand covered in ivory linen; returns the skin: angle and height -> point, `o` off the cloth"""
    Q = [(.060, .008), (.064, .05), (.076, .092), (.068, .116), (.040, .134), (.0275, .156), (.031, .188), (0, .193)]; sz = .62
    m.lathe(IVORY, [(r * k, h * k) for r, h in Q], 12, x, y, z, ang=70, sz=sz); m.lathe(B, [(.066 * k, 0), (.064 * k, .010)], 12, x, y, z, ang=40, sz=sz)
    def on(t, h, o): r = (np.interp(h, [q[1] for q in Q], [q[0] for q in Q])) * k + o; return A([x + r * sn(t), y + h * k, z + r * cs(t) * sz + o * .4])
    return on
def strand(on, n, h0, h1, o, w=2.05):
    """points of a necklace that hangs from the nape (height h0) to the breast (h1)"""
    t = lin(-w, w, n); return [on(q, h1 + (h0 - h1) * (abs(q) / w) ** 1.9, o) for q in t]
def ring(m, x, y, z, col, i):
    t = lin(-.25, pi + .25, 6); m.grid(GILT, [[(x + dx, y + .0125 * sn(a), z + .0125 * cs(a)) for a in t] for dx in (-.0022, .0022)][::-1], ang=60)
    with m.at(x, y + .0125, z, rot('x', -58)): gem(m, 0, 0, 0, .0085, .0085, .005, col, 4)
def card(m, x, y, z, a=0):
    with turn(m, x, y, z, a): m.quads('Linen|1,.98,.92', [[(-.017, 0, .008), (.017, 0, .008), (.017, .022, -.002), (-.017, .022, -.002)]], [[(0, 0), (.05, 0), (.05, .03), (0, .03)]]); m.quads('Linen|.25,.18,.14', [[(-.011, .012, .0032), (.011, .012, .0032), (.011, .015, .0018), (-.011, .015, .0018)]], [[(0, 0), (.02, 0), (.02, .01), (0, .01)]])

@shape()
def display_case(m, lite=0):
    a, b = .65, .33; mitre(m, B, b, a, [(-.022, 0), (-.022, .075), (-.03, .075)], 'y'); mitre(m, M, b, a, [(-.03, .07), (0, .07), (0, .115), (-.012, .135), (-.022, .14), (-.022, .655), (-.012, .665), (-.012, .68), (0, .7), (0, .728), (-.004, .733), (-.03, .733)], 'y')
    f = b - .022; [fielded(m, x, .398, f, w, .42) for x, w in ((-.415, .3), (0, .4), (.415, .3))]; [fielded(m, x, .398, -f, .56, .42, ry=180) for x in (-.305, .305)]; [fielded(m, s * (a - .022), .398, 0, .43, .42, ry=90 * s) for s in (-1, 1)]
    for x in (-.232, .232, -.594, .594): box6(m, M, x - .02, .14, f, x + .02, .655, f + .01, leisure.Y, 'zyY'); box6(m, B, x - .024, .625, f, x + .024, .64, f + .015, leisure.X, 'z'); box6(m, B, x - .024, .15, f, x + .024, .165, f + .015, leisure.X, 'z')
    box6(m, B, -.05, .37, -f - .02, -.04, .43, -f, leisure.Y, 'Z'); box6(m, B, .04, .37, -f - .02, .05, .43, -f, leisure.Y, 'Z')        # finger pulls of the clerk's doors
    # gilt on the front: a laurel round a cut diamond in the middle, a spray on each side panel
    zp = f + .0135; wreath(m, 0, .398, zp, .078, 6)
    for s in (-1, 0, 1): [leaf(m, s * .415, .398, zp, i * pi / 4 + pi / 2, .050 if i % 2 == 0 else .030, .009) for i in range(8)]
    # glass box: brass sill, posts and rim, ball at each corner, a light tube behind the front rim
    c, d = .62, .3; mitre(m, B, d, c, [(.008, .73), (.008, .75), (-.012, .75), (-.012, .735)], 'y'); mitre(m, B, d, c, [(.007, 1.050), (.010, 1.053), (.010, 1.065), (.006, 1.070), (-.010, 1.070), (-.010, 1.05), (.007, 1.05)], 'y'); [box6(m, B, x * c - .008, .75, z * d - .008, x * c + .008, 1.05, z * d + .008, leisure.Y, 'yY') for x in (-1, 1) for z in (-1, 1)]
    put(m, 'Lamp', [[(-c + .012, 1.047, d - .012), (c - .012, 1.047, d - .012), (c - .012, 1.060, d - .022), (-c + .012, 1.060, d - .022)][::-1], [(-c + .012, 1.047, d - .012), (c - .012, 1.047, d - .012), (c - .012, 1.049, d - .004), (-c + .012, 1.049, d - .004)]])
    with m.at(0, .715, f + .0225): dome(m, B, 0, 0, 0, .013, .005, 6, rows=((1, 0), (0, 1))); bx(m, 'Black', 0, -.001, .0052, .003, .009, .001, 'z')                     # lock
    for Q in ([(-c, .75, d), (c, .75, d), (c, 1.05, d), (-c, 1.05, d)], [(c, .75, d), (c, .75, -d), (c, 1.05, -d), (c, 1.05, d)], [(c, .75, -d), (-c, .75, -d), (-c, 1.05, -d), (c, 1.05, -d)], [(-c, .75, -d), (-c, .75, d), (-c, 1.05, d), (-c, 1.05, -d)], [(-c, 1.063, d), (c, 1.063, d), (c, 1.063, -d), (-c, 1.063, -d)]): face(m, 'Glass', Q)
    # velvet over a low step, a gold cord along its foot
    c, d = .608, .288; [face(m, 'Velvet', [(s * c, y, z) for y, z in q][::-s]) for s in (-1, 1) for q in (((.735, d), (.752, d - .012), (.752, .05), (.735, .05)), ((.735, .05), (.752, .05), (.79, .035), (.8, .02), (.8, -d), (.735, -d)))]; face(m, 'Velvet', [(c, .735, -d), (-c, .735, -d), (-c, .8, -d), (c, .8, -d)])
    m.grid('Velvet', [[(x, y, z) for x in lin(-c, c, 7)] for y, z in ((.74, d), (.752, d - .012), (.752, .16), (.752, .05), (.79, .035), (.8, .02), (.8, -.13), (.8, -d))], ang=50); rod(m, GILT, [(-c, .7555, .056), (c, .7555, .056)], .0045, 5, (0, 0), up=(0, 1, 0))
    # three neck stands: rubies on gold, two rows of pearls with a sapphire, emerald drops
    on = bust(m, -.40, .8, -.12, 1); L = strand(on, 11, .160, .085, .003); rod(m, GILT, L, .0032, 4, (0, 0), up=(0, 0, 1))
    for i in range(2, 9): q = L[i]; k = 1 - abs(i - 5) * .16; gem(m, q[0], q[1] - .008 * k, q[2] + .002, .0105 * k, .0125 * k, .006, RED, 4)
    q = L[5]; gem(m, q[0], q[1] - .030, q[2] + .004, .0125, .018, .008, RED, 6)
    on = bust(m, 0, .8, -.12, 1.12)
    for h1, n in ((.098, 19), (.066, 21)): [pearl(m, q, .0066, n=4) for q in strand(on, n, .165, h1, .004)]
    q = on(0, .040, .006); gem(m, q[0], q[1], q[2], .021, .023, .008, (.62, .36, .08), 6); gem(m, q[0], q[1], q[2] + .003, .0155, .0175, .010, BLUE, 6)
    on = bust(m, .40, .8, -.12, 1); L = strand(on, 11, .160, .095, .003); rod(m, GILT, L, .0032, 4, (0, 0), up=(0, 0, 1))
    for i in range(1, 10): q = L[i]; k = 1 - abs(i - 5) * .14; gem(m, q[0], q[1] - .015 * k, q[2] + .003, .0085 * k, .016 * k, .006, GREEN, 4)
    # ring rolls, ivory like the stands
    for s in (-1, 1):
        x = s * .40; roll = lambda u, k=1: [(x + u, .752 + .024 * k * sn(t), .175 + .030 * k * cs(t)) for t in lin(0, pi, 7)]; m.grid(IVORY, [[p[j] for p in (roll(-.13), roll(.13))] for j in range(7)], ang=80); [face(m, IVORY, roll(e * .13)[::e]) for e in (-1, 1)]
        for i, q in enumerate((-.095, -.032, .032, .095)): ring(m, x + q, .770, .176, ((ICE, RED, BLUE, ICE), (GREEN, ICE, RED, BLUE))[s > 0][i], i)
        card(m, x, .752, .245)
    # tiara on a round cushion
    m.lathe(IVORY, [(.080, 0), (.087, .010), (.078, .022), (0, .028)], 12, 0, .752, .165, ang=80); t = lin(-1.95, 1.95, 15); R = .062; at = lambda q, y, o=0: (( R + o + (y - .776) * .16) * sn(q), y, .165 + (R + o + (y - .776) * .16) * cs(q))
    m.grid(GILT, [[at(q, y) for q in t] for y in (.776, .787)], ang=80); m.grid(GILT, [[at(q, y, -.0015) for q in t] for y in (.787, .776)], ang=80)
    for i in range(1, 14, 2):
        k = 1 - abs(i - 7) * .105; h = .066 * k; q = t[i]; w = (t[1] - t[0]) * .95; p0, p1, tp = at(q - w, .783), at(q + w, .783), at(q, .783 + h); m0, m1 = at(q - w * .35, .783 + h * .42), at(q + w * .35, .783 + h * .42)
        m.tris(GILT, [(p0, m0, tp), (p1, tp, m1), (p0, at(q - w * .5, .783), m0), (p1, m1, at(q + w * .5, .783))], np.full((4, 3, 2), .3) + A([(0, 0), (.02, 0), (.01, .02)]), 20)
        with m.at(*at(q, .783 + h * .24, .001), rot('y', np.degrees(q))): gem(m, 0, 0, 0, .0085 * k + .001, .010 * k + .001, .005, BLUE if i == 7 else ICE, 4)
        pearl(m, at(q, .785 + h), .0055 * k + .001, n=4)
    card(m, .130, .752, .235, -8)
    for s in (-1, 1): m.lathe(GILT, [(.028, 0), (.028, .007)], 10, -.175 + s * .012, .7525 + (s + 1) * .0045, .185 + s * .006, ang=60)     # bangles, one on the other

# ---------- costume rack. Clothes: the wearer faces +z, y = 0 at the shoulders' hanger, as in closet.py
GOLD = 'Gold|1,.92,.62'; LACE = 'Linen|1,.97,.90'
def hook(m, lite):
    n = 6 if lite else 9; rod(m, 'Steel', [(0, -.045, 0), (0, .016, 0)] + [(.021 * cs(t), .043 + .024 * sn(t), 0) for t in lin(-1.45, 3.3, n)], .0032, 3, (0, 0), up=(0, 0, 1))
    if not lite: rod(m, 'Wood', [(-.150, -.092, 0), (-.08, -.064, 0), (0, -.046, 0), (.08, -.064, 0), (.150, -.092, 0)], .010, 4, (0, 0), up=(0, 0, 1))
def ringof(rows, y, k=1, dz=0):
    """the outline of a body at height y (away from the shoulders), a little larger"""
    ys = A([r[:, 1].mean() for r in rows]); i = int(np.clip(np.searchsorted(-ys, -y) - 1, 0, len(rows) - 2)); t = (ys[i] - y) / (ys[i] - ys[i + 1]); q = rows[i] * (1 - t) + rows[i + 1] * t; c = q.mean(0); q = c + (q - c) * [k, 1, 1 + (k - 1) * 3.2]; q[:, 1] += y - q[:, 1].mean(); return q[::-1]
def puff(m, mat, s, lite, seed):
    n = 8 if lite else 12; a = np.arange(n) / n * 2 * pi; Q = [(.165, -.056, .012), (.186, -.066, .042), (.212, -.105, .060), (.226, -.165, .060), (.224, -.212, .036)] if lite else [(.158, -.054, .006), (.172, -.060, .030), (.194, -.078, .052), (.214, -.115, .063), (.227, -.165, .063), (.226, -.200, .048), (.224, -.214, .036)]
    R = [np.stack([s * (x + r * cs(a) * .60), y - r * cs(a) * .30 * (i < 3), r * sn(a) * (1 + (.0 if lite else .08) * sn(a * 6 + i + seed))], 1) for i, (x, y, r) in enumerate(Q)]; G = R[::-1]; m.grid(mat, G, True, ang=85, flip=s > 0)
    e = R[-1]; c = e.mean(0); k = 1 + .10 * (-1.) ** np.arange(n)[:, None]; m.grid(GOLD, [c + (e - c) * 1.10 + [0, -.006, 0], c + (e - c) * 1.12 + [0, .010, 0]], True, ang=85, flip=s > 0); m.grid(LACE, [c + (e - c) * 1.75 * k + [0, -.055, 0], c + (e - c) * 1.02 + [0, -.004, 0]], True, ang=85, flip=s > 0)
def dress(m, c, L, seed, lite, sash=GOLD, over=None):
    """ball gown: boned bodice, gold laces, gathered skirt with a deep ruffle and lace; `over`: an overskirt open at the front in another colour"""
    n = 26 if lite else 45; f = 7 if lite else 9; M_ = f'Costume{c}'; w = -.38; hook(m, lite); ru = -L + .17
    top = [(-.048, .160, .008, .036, 0), (-.062, .178, .032, .040, 0), (-.16, .176, .054, .020, 0), (-.27, .146, .046, .004, .02), (w, .118, .037, 0, .04)] if lite else [(-.046, .158, .008, .036, 0), (-.054, .172, .022, .040, 0), (-.075, .179, .036, .038, 0), (-.13, .178, .050, .028, 0), (-.20, .174, .055, .012, .01), (-.29, .144, .046, 0, .02), (w, .118, .037, 0, .04)]
    V_ = A([.12, .5, 1]) if lite else A([.05, .2, .45, .72, 1]); ys = w + (ru - w) * V_; R = body(m, M_, top + [(y, .124 + .125 * v ** .7, .040 + .018 * v, 0, .10 + .20 * v) for y, v in zip(ys, V_)], n, f, seed)
    # ruffle: twice as many folds as the skirt, a gold ribbon where it is sewn on, lace below
    a = np.arange(n) / n * 2 * pi; e = R[-1]; c0 = e.mean(0); u = e - c0; j = (1 + .035 * sn(a * f * 2 + seed))[:, None]; g = lambda k, y, s=1: (c0 + u * [k, 0, 1 + (k - 1) * 3] * (1 + (j - 1) * s) + [0, y - c0[1], 0])[::-1]
    m.grid(M_, [g(1.10, -L + .035, 1.6), g(1.07, ru - .06, 1), g(1.03, ru + .012, .3)] if not lite else [g(1.10, -L + .035, 1.4), g(1.03, ru + .012, .3)], True, ang=85); m.grid(LACE, [g(1.125, -L, 2), g(1.09, -L + .040, 1.6)], True, ang=85); m.grid(sash, [g(1.055, ru - .004, .3), g(1.05, ru + .018, .3)], True, ang=85)
    m.grid(sash, [ringof(R, w - .014, 1.05), ringof(R, w + .018, 1.05)] if lite else [ringof(R, w - .018, 1.02), ringof(R, w - .012, 1.06), ringof(R, w + .016, 1.06), ringof(R, w + .022, 1.02)], True, ang=60)
    if over is not None: f0 = lambda y, k: [p for p, b in zip(ringof(R, y, k), a[::-1]) if not 1.05 < b < 2.09]; O = f'Costume{over}'; i0 = next(i for i, b in enumerate(a[::-1]) if 1.05 < b < 2.09); g2 = lambda y, k: (lambda q: q[i0:] + q[:i0])(f0(y, k)); m.grid(O, [g2(y, k) for y, k in ((ru + .09, 1.07), ((ru + w) / 2, 1.07), (w - .06, 1.09), (w - .015, 1.03))], ang=80); m.grid(GOLD, [g2(ru + .075, 1.09), g2(ru + .098, 1.085)], ang=80)
    # neck: lace frill, front laced with gold
    nk = [[(x, yy - dd * (1 - (x / .078) ** 2)) for x in (-.078, 0, .078)] for yy, dd in ((-.150, .040), (-.080, .030), (-.056, .012))] if lite else [[(x, yy - dd * (1 - (x / .078) ** 2)) for x in (-.078, -.045, 0, .045, .078)] for yy, dd in ((-.155, .045), (-.115, .035), (-.078, .030), (-.056, .012))]; patch(m, LACE, R, nk, .011, 80)
    for y in ((-.24, -.31) if lite else (-.215, -.25, -.285, -.32)): h = .012; patch(m, sash, R, [[(-.030 + abs(y + .22) * .12, y - h / 2), (0, y - h * 1.4), (.030 - abs(y + .22) * .12, y - h / 2)], [(-.030 + abs(y + .22) * .12, y + h / 2), (0, y - h * .4), (.030 - abs(y + .22) * .12, y + h / 2)]], .010)
    if not lite:
        for x in (-1, 1): patch(m, sash, R, [[(x * (.088 + (-yy - .06) * .04) - .005, yy), (x * (.088 + (-yy - .06) * .04) + .005, yy)] for yy in (-.36, -.29, -.20, -.13, -.066)], .008)
    zf = surf(R, 0, w, .014)
    for s in (-1, 1): m.grid(sash, [[(s * .010 + s * .05 * v - .014, w - .24 * v, surf(R, s * .03, w - .24 * v, .013)), (s * .010 + s * .05 * v + .014, w - .24 * v, surf(R, s * .03, w - .24 * v, .016))] for v in ((1, 0) if lite else (1, .5, 0))], ang=70); puff(m, M_, s, lite, seed)
    if not lite:
        for s in (-1, 1): loft(m, sash, [[(s * a_, w + b * k, zf + d * k2) for b, d in ((-1, 0), (0, .5), (1, 0), (0, -.3))] for a_, k, k2 in ((.004, .010, .012), (.034, .026, .022), (.060, .020, .012))], (0, 1), ang=70)
def tunic(m, c, L, seed, lite, trim=GOLD, style=0):
    """stage uniform: braided front, high collar, epaulettes with fringe, turned-back cuffs; style 1 = a tail coat with wide lapels over a shirt"""
    n = 22 if lite else 32; M_ = f'Costume{c}'; hook(m, lite); D_ = f'{M_}|.68,.68,.68'
    rows = [(-.048, .185, .010, .046, 0), (-.064, .202, .034, .048, 0), (-.18, .200, .052, .024, 0), (-.40, .162, .044, 0, .03), (-.50, .172, .046, 0, .06), (-L, .204, .052, 0, .13)] if lite else [(-.046, .180, .008, .044, 0), (-.054, .196, .024, .048, 0), (-.080, .204, .040, .046, 0), (-.15, .202, .052, .030, 0), (-.28, .186, .051, .008, .02), (-.40, .162, .044, 0, .03), (-.48, .168, .046, 0, .05), (-.62, .188, .050, 0, .09), (-L, .206, .053, 0, .14)]
    R = body(m, M_, rows, n, 5, seed); k = [ringof(R, -L + .012, 1.03), ringof(R, -L + .034, 1.03)]; m.grid(trim, k, True, ang=80)
    for s in (-1, 1): sleeve(m, M_, s, -.105, .56, .050, .037, 7 if lite else 10, 5 if lite else 8, seed + s, (trim, LACE), btn=None if lite else B)
    o = lambda s, r: r if s > 0 else [(-x, y) for x, y in r][::-1]; bt = B if trim == GOLD else GOLD
    if style:
        patch(m, LACE, R, [[(-.006, -.40), (.006, -.40)], [(-.034, -.26), (.034, -.26)], [(-.056, -.12), (.056, -.12)], [(-.050, -.052), (.050, -.052)]], .009)
        for s in (-1, 1): patch(m, trim, R, [o(s, r) for r in ([(.004, -.41), (.018, -.39)], [(.030, -.27), (.105, -.23)], [(.052, -.14), (.092, -.150)], [(.054, -.075), (.098, -.10)], [(.044, -.045), (.078, -.056)])], .016)
        if not lite: [patch(m, 'Linen', R, [[(-w_, y - .010), (w_, y - .010)], [(-w_ * .8, y + .010), (w_ * .8, y + .010)]], .016) for y, w_ in ((-.30, .016), (-.25, .024), (-.20, .030), (-.15, .034))]; [dome(m, bt, .035, y, surf(R, .035, y, .003), .010, .006, 7, rows=((1, 0), (.75, .8), (0, 1))) for y in (-.44, -.50, -.56)]
    else:
        for i, y in enumerate(lin(-.13, -.40, 4 if lite else 7)):                                      # frogging: bars across the chest that get shorter, a button at each end
            w_ = .112 - .045 * i / (3 if lite else 6); patch(m, trim, R, [[(-w_, y - .004), (0, y - .012), (w_, y - .004)], [(-w_, y + .008), (0, y), (w_, y + .008)]], .009)
            if not lite: [dome(m, bt, x, y - (.004 if x == 0 else 0), surf(R, x, y, .008), .009, .006, 6, rows=((1, 0), (.75, .8), (0, 1))) for x in (-w_, 0, w_)]
        patch(m, trim, R, [[(-.005, -L + .02), (.005, -L + .02)], [(-.005, -.42), (.005, -.42)]], .006)
    b = lin(.30, 2 * pi - .30, 7 if lite else 11); m.grid(trim if not style else D_, [[(.064 * sn(q), -.076 + .012 * cs(q) * -1, -.002 + .040 * cs(q)) for q in b], [(.056 * sn(q), -.026, -.004 + .034 * cs(q)) for q in b]], ang=80)
    for s in (-1, 1):                                                                             # epaulette: a board on the shoulder, fringe round its end
        m.grid(trim, [[(s * (.105 + .105 * v), -.052 - .042 * v ** 1.4 + .012, z * (.8 + .5 * v)) for v in (0, .5, 1)] for z in (.036, -.036)], ang=60, flip=s < 0); q = lin(-1.5, 1.5, 5 if lite else 11); m.grid(trim, [[(s * (.205 + .040 * cs(t)), -.128 - .006 * (i % 2), .050 * sn(t)) for i, t in enumerate(q)], [(s * (.200 + .024 * cs(t)), -.078, .047 * sn(t)) for t in q]], ang=70, flip=s > 0)
        if not lite: patch(m, trim, R, [[(s * .115 - .045, -.555), (s * .115 + .045, -.555)], [(s * .115 - .045, -.52), (s * .115 + .045, -.52)]], .008)
@shape(mid=True)
def costume_rack(m, lite=0):
    W, H = 1.45, 1.85; q = 7 if lite else 12; I = 'Iron'
    for s in (-1, 1):
        x = s * W / 2; rod(m, I, [(x, .13, 0), (x, H - .02, 0)], .017, q, (0, 0)); m.lathe(B, [(.017, -.030), (.024, -.026), (.024, .026), (.017, .030)], q, x, 1.2, 0, ang=40); m.lathe(I, [(.017, -.02), (.026, -.008), (.026, .010), (.014, .024), (0, .026)] if not lite else [(.024, -.02), (.026, .008), (0, .026)], q, x, H + .01, 0, ang=60)
        rod(m, I, [(x, .12, -.28), (x, .12, .28)], .017, q, (1, 1), up=(1, 0, 0))
        for z in (-1, 1):
            rod(m, I, [(x, .34, 0), (x, .13, z * .24)], .012, 5 if lite else 8, (0, 0)); rod(m, I, [(x, .115, z * .26), (x, .072, z * .26)], .012, 5 if lite else 8, (0, 0)); m.lathe('Black', [(0, -.013), (.037, -.013), (.045, -.007), (.045, .007), (.037, .013), (0, .013)] if not lite else [(0, -.013), (.045, -.010), (.045, .010), (0, .013)], 9 if lite else 16, x, .045, z * .26, rot('z', -90), ang=40)
            for e in (-1, 1): bx(m, I, x + e * .018, .062, z * .26, .004, .062, .030, 'y'); 
            if not lite: m.lathe(B, [(.008, .020), (.008, .023), (0, .025)], 6, x, .045, z * .26, rot('z', -90), ang=40)
    rod(m, I, [(-W / 2, H - .02, 0), (W / 2, H - .02, 0)], .017, q, (0, 0), up=(0, 1, 0)); rod(m, I, [(-W / 2, .16, 0), (W / 2, .16, 0)], .014, q, (0, 0), up=(0, 1, 0))
    with m.part('costumes', (0, H - .02, 0)):
        for i, (k, c, x) in enumerate((('d', 0, 4), ('t', 3, 0), ('t', 6, 1), ('d', 2, None), ('t', 5, 0), ('d', 1, 0), ('t', 4, 0), ('d', 0, None), ('d', 3, 4), ('t', 6, 0), ('d', 2, 1), ('t', 5, 1))):
            with m.at(-.6 + i * .11, H - .066, 0, rot('y', 90 + (180 if i < 6 else 0) + [-3, 4, 0, -5, 3][i % 5]) @ np.diag([.93, 1, 1])):
                if k == 'd': dress(m, c, (1.31, 1.37, 1.22)[i % 3], i + 3, lite, GOLD if c != 3 else 'Costume4', x)
                else: tunic(m, c, (.90, .98, .84)[i % 3], i + 3, lite, GOLD if c != 3 else 'Costume4', x)
    for s, mt, bd in ((-1, 'Costume5', 'Dark'), (1, 'Dark', B)):                                # hats on the post tops: rolled brim, band, pinched crown, a feather in the band
        with m.at(s * (W / 2 + .05), H - .06, .03, rot('z', -s * 58)):
            n = 14 if lite else 20; t = np.arange(n) / n * 2 * pi; Q = [(.088, -.004, 0), (.15, .012, .012), (.156, .02, .012), (.15, .021, .012), (.09, .008, 0), (.086, .06, 0), (.08, .1, .0), (.062, .118, -.014), (0, .098, -.004)]; m.grid(mt, [[(r * sn(x) * .94, y + k * cs(2 * x), r * cs(x) * 1.03) for x in t] for r, y, k in Q], True, ang=60); m.grid(bd, [[(r * sn(x) * .94, y, r * cs(x) * 1.03) for x in t] for r, y in ((.0925, .009), (.0905, .034))], True)

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, mid, kw = S[n]
        for lite in (0, 1) if mid else (0,):
            m = Show(n); f(m, lite); p = os.path.join(ROOT, DIR, n + '_mid' * lite + '.glb'); tri, size = m.save(p, **kw); print(f'{n + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p):8d} B {size}', flush=True)
            if not lite: I['categories'][DIR]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
