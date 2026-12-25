"""A double-cab pickup of our own design (no real make, no plate, no badge), made to be flooded: four doors that open and a full cabin.
  python3 tools/offroad/pickup.py <out folder> [--look]      wheels: offroad_wheel at x +-0.85, y 0.44, z 1.62 / -1.68"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
OUT = sys.argv[1]; LOOK = '--look' in sys.argv; YF, YR = -1.62, 1.68; GREY = [.105, .112, .120]

def X(y, z):
    """half width of the skin: barrel sides, a shoulder under the windows, glass leaning in, nose and tail drawn in a little"""
    if z <= 1.22: x = .925 - .055 * ((z - .98) / .36) ** 2 + .012 * math.exp(-((z - 1.10) / .035) ** 2)
    else: t = (z - 1.22) / .62; x = .885 - .115 * t - .045 * t * t
    return x - .075 * max(0, (-y - 1.95) / .55) ** 2 - .02 * max(0, (y - 2.2) / .45) ** 2
def ft(y):
    P = [(-2.50, .985), (-2.36, 1.045), (-2.0, 1.105), (-1.3, 1.170), (-.90, 1.205)]
    for (a, p), (b, q) in zip(P, P[1:]):
        if y <= b: t = max(0, (y - a) / (b - a)); return p + (q - p) * t
    return 1.205
def panel(poly, s, mat, node='body', t=.022, off=0., bev=.006, step=.07):
    """(y, z) outline bent onto the skin, s = side"""
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((0, y, z)) for y, z in poly]); f.normal_update(); bmesh.ops.triangulate(bm, faces=[f]); zs = [p[1] for p in poly]; ys = [p[0] for p in poly]
    for a, lo, hi, st in ((2, min(zs), max(zs), step), (1, min(ys), max(ys), .24)):
        for i in range(1, int((hi - lo) / st) + 1):
            n = [0, 0, 0]; n[a] = 1; c = [0, 0, 0]; c[a] = lo + i * st; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=c, plane_no=n)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:]); bmesh.ops.join_triangles(bm, faces=bm.faces[:], angle_face_threshold=.1, angle_shape_threshold=3.1)
    top = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])['geom']; inner = {v for v in top if isinstance(v, bmesh.types.BMVert)}
    for v in bm.verts: v.co.x = s * (X(v.co.y, v.co.z) + off - (t if v in inner else 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('p'); bm.to_mesh(me); bm.free(); return add(me, mat, node, bev)
arc = lambda cy, cz, r, a0, a1, n=14: [(cy + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
skin = lambda s, y, z, o=0.: Vector((s * (X(y, z) + o), y, z))

def pickup():
    paint = surface('paint', (.80, .80, .80), .34, 0., 'Paint', chips=.16, mud=.95, mudz=(.45, 1.20)); steel = surface('steel_black', (.022, .023, .025), .5, .35, chips=.14, mud=.6, mudz=(.3, 1.)); black = surface('plastic', (.019, .020, .021), .60, 0., mud=.6, mudz=(.35, 1.1)); rubber = surface('rubber', (.014, .014, .014), .85, 0., mud=.4, mudz=(.3, 1.))
    dark = surface('under', (.028, .026, .024), .8, .2, chips=.45, mud=1., mudz=(.5, 1.2)); seat = surface('seat', (.040, .040, .043), .85, 0., vary=.3); gun = surface('steel_bare', (.32, .31, .30), .42, .9, chips=.2, mud=.5, mudz=(.3, 1.)); orange = surface('hook', (.62, .10, .02), .5, 0., chips=.3, mud=.35, mudz=(.3, 1.)); liner = surface('liner', (.10, .10, .098), .9, 0.); red = surface('board', (.50, .030, .022), .55, 0., mud=.5, mudz=(1.2, 1.75))
    glass = plain('Glass', (.10, .13, .13), .05, 0., .42); lamp = plain('Headlight', (.85, .87, .85), .12); tail = plain('Taillight', (.33, .012, .010), .22); amber = plain('Indicator', (.75, .22, .02), .25); mir = plain('Mirror', (.75, .78, .80), .06, 1.)
    # --- chassis
    mirror(lambda s: box((s * .42, .05, .57), (.09, 4.7, .13), dark))
    for y in (-2.2, -.9, .3, 1.2, 2.4): box((0, y, .57), (.84, .08, .10), dark)
    for y, d in ((YF, -1), (YR, 1)):
        cyl((0, y, .44), .045, 1.34, 'x', dark, seg=12); lathe([(-.15, .05), (-.10, .12), (-.04, .155), (.04, .155), (.10, .12), (.15, .05)], (0, y, .44), 'x', dark, seg=16)
        mirror(lambda s: [tube([(s * .50, y + .14, .46), (s * .47, y + .20, .95)], .030, steel, seg=10), tube([(s * .50, y + .14, .46), (s * .485, y + .165, .70)], .041, orange, seg=12)])
        # wheel housings: a dark barrel over each wheel
        for s in (-1, 1): loft([[(s * x, y + .56 * math.cos(a), .46 + .56 * math.sin(a)) for x in (.60, .915)] for a in [math.radians(12 + 156 * i / 12) for i in range(13)]], dark, angle=60); prism([(y + .56 * math.cos(a), .46 + .56 * math.sin(a)) for a in [math.radians(12 + 156 * i / 12) for i in range(13)]], 'x', s * .585, s * .60, dark, bev=0)
    for s in (-1, 1): tube([(s * .52, .95, .56), (s * .50, YR, .50), (s * .52, 2.30, .60)], .022, dark, fil=.3, seg=6)
    tube([(0, -1.4, .50), (0, -.4, .60), (0, .3, .60), (0, YR, .48)], .035, dark, fil=0, seg=10); box((0, -.75, .60), (.38, .75, .18), dark, bev=.04); cyl((-.24, .75, .60), .09, .60, 'y', dark, seg=14, bev=.02); tube([(-.24, .4, .60), (-.24, 1.15, .60), (-.55, 1.45, .74), (-.55, 2.2, .66), (-.72, 2.45, .60)], .028, gun, fil=.15); box((.55, .55, .60), (.30, .80, .16), dark, bev=.03); box((0, -.02, .665), (1.66, 2.02, .03), dark); box((0, -2.38, .56), (1.0, .42, .02), steel, r=rot('X', -18))
    # --- skin, both sides
    def side(s):
        A = arc(YF, .46, .575, 30, 158)       # over the front wheel, from its rear side to its front side
        a0, a1 = A[0], A[-1]; tops = [(y, ft(y) - .004) for y in (-2.36, -2.2, -2.0, -1.75, -1.5, -1.3, -1.1, -.968)]
        panel([(-.968, .640), (a0[0] + .03, .640), *A, (-2.30, .70), (-2.44, .76), (-2.44, .98)] + tops, s, paint)
        B = arc(YR, .46, .575, 22, 158); panel([(1.045, .655), *reversed(B), (2.30, .70), (2.655, .76), (2.655, 1.250), (1.045, 1.250)], s, paint)
        panel([(-1.02, .560), (1.02, .560), (1.02, .632), (-1.02, .632)], s, black, off=-.012)
        # flares
        for y in (YF, YR): R = arc(y, .46, .640, 14, 166, 18); r = arc(y, .46, .565, 14, 166, 18); o = [[skin(s, *p, .004), skin(s, *p, .040) * 1.0, skin(s, *q, .046), skin(s, *q, -.03)] for p, q in zip(R, r)]; loft(o, black, bev=0, angle=50); [cyl(skin(s, *arc(y, .46, .605, a, a, 1)[0], .043), .010, .008, 'x', gun, seg=6, bev=.001) for a in range(25, 160, 22)]
        # doors
        for nm, P, W_ in (('door_f', [(-.960, .640), (.060, .640), (.060, 1.216), (-.960, 1.216)], [(-.865, 1.238), (.030, 1.238), (.030, 1.768), (-.300, 1.752), (-.400, 1.705)]), ('door_r', [(.072, .640), (1.030, .640), (1.030, 1.216), (.072, 1.216)], [(.102, 1.238), (.870, 1.238), (.800, 1.700), (.740, 1.756), (.102, 1.768)])):
            n = nm + ('l' if s > 0 else 'r'); m = sum(p[0] for p in P) / 4; panel(P, s, paint, n); panel([(P[0][0] + .04, .665), (P[1][0] - .04, .665), (P[1][0] - .04, .745), (P[0][0] + .04, .745)], s, black, n, .012, .010, .004); panel(W_, s, glass, n, .004, -.014, 0)
            tube([skin(s, y, z, -.010) for y, z in W_], .017, rubber, n, .04, 8, True); loft([[skin(s, y, z, o) for z, o in ((1.212, .004), (1.236, .006), (1.240, -.02))] for y in (P[0][0], m, P[1][0])], black, n)
            panel([(P[0][0] + .03, .68), (P[1][0] - .03, .68), (P[1][0] - .03, 1.21), (P[0][0] + .03, 1.21)], s, seat, n, .02, -.045, .006, .2); h = P[1][0] - .14
            box(skin(s, h, 1.075, -.004), (.020, .20, .066), rubber, n, .008); tube([skin(s, h - .085, 1.08, .004), skin(s, h - .07, 1.08, .032), skin(s, h + .07, 1.08, .032), skin(s, h + .085, 1.08, .004)], .011, black, n, .015); box(skin(s, m, 1.02, -.085), (.05, .30, .035), black, n)
        # frame of the greenhouse: A pillar, roof rail, C pillar in one, and a black B pillar
        out = [(-1.085, 1.212), (-.440, 1.752), (-.34, 1.805), (.10, 1.828), (.76, 1.815), (.86, 1.765), (1.030, 1.224)]; inn = [(.905, 1.224), (.825, 1.722), (.752, 1.782), (.05, 1.795), (-.312, 1.779), (-.425, 1.722), (-.985, 1.212)]
        panel(out + inn, s, paint, off=-.004); panel([(.040, 1.225), (.092, 1.225), (.092, 1.790), (.040, 1.790)], s, black, off=-.012, bev=.003)
        tube([skin(s, -.20, 1.822, -.055), skin(s, -.16, 1.862, -.065), skin(s, .62, 1.866, -.065), skin(s, .66, 1.822, -.055)], .014, black, fil=.04)
        # step
        tube([(s * .80, -.95, .56), (s * .97, -.84, .50), (s * .97, .84, .50), (s * .80, .95, .56)], .034, steel, fil=.10, seg=12); [box((s * .97, y, .533), (.075, .42, .010), rubber, bev=.003) for y in (-.45, .45)]; [box((s * .70, y, .53), (.50, .05, .04), steel) for y in (-.6, 0, .6)]
        # mirror, on the front door
        n = 'door_fl' if s > 0 else 'door_fr'; p = skin(s, -.80, 1.27); tube([p, p + Vector((s * .10, -.01, .02))], .022, black, n); box(p + Vector((s * .205, -.005, .07)), (.21, .10, .20), black, n, .035, seg=3); box(p + Vector((s * .205, .048, .07)), (.17, .006, .155), mir, n, .002); box(p + Vector((s * .22, -.056, .02)), (.12, .010, .014), amber, n, .003)
        # tail lamp and bed corner
        box((s * .862, 2.655, 1.02), (.105, .050, .400), rubber, bev=.014); box((s * .866, 2.676, 1.10), (.082, .030, .190), tail, bev=.012, seg=3); box((s * .866, 2.676, .955), (.082, .030, .070), amber, bev=.010); box((s * .866, 2.676, .872), (.082, .030, .060), lamp, bev=.010); box((s * .862, 2.640, .755), (.105, .040, .11), paint, bev=.010)
        # bed
        box((s * .745, 1.85, 1.02), (.030, 1.60, .46), liner, bev=.006); loft([[(s * .735, y, 1.252), (s * .765, y, 1.272), (s * (X(y, 1.24) + .004), y, 1.268), (s * (X(y, 1.24) + .006), y, 1.235)] for y in (1.04, 1.5, 2.0, 2.4, 2.66)], black); box((s * .64, YR, .93), (.20, .95, .27), liner, bev=.04)
        # head lamp: two stacked squares beside a slim upright light
        box((s * .690, -2.478, .905), (.30, .10, .235), black, bev=.018, r=rot('Z', s * 9)); [box((s * .665, -2.528, z), (.115, .020, .088), lamp, bev=.014, r=rot('Z', s * 9), seg=3) for z in (.955, .855)]; box((s * .775, -2.505, .905), (.036, .024, .185), lamp, bev=.010, r=rot('Z', s * 16)); box((s * .828, -2.462, .905), (.030, .060, .185), amber, bev=.010, r=rot('Z', s * 28))
    mirror(side)
    # --- bonnet
    S = []
    for k in range(13):
        t = k / 12; y = -2.47 + 1.42 * t; row = []; e = ft(y)
        for i in range(25): u = -1 + i / 12; a = abs(u); b = .052 * (1 - a ** 5) * min(1, .35 + t * 3) + (.024 if a < .42 else .012 if a < .52 else 0) * min(1, t * 6); row.append((u * (X(y, e - .02) - .002), y + .10 * a ** 4 * (1 - t) ** 3 - .05 * (1 - a * a) * (1 - t) ** 4 + .055 * a * a * t ** 6 * -1, e + b))
        S.append([(-X(y, e) + .012, row[0][1], e - .035)] + row + [(X(y, e) - .012, row[-1][1], e - .035)])
    loft(S, paint, 'hood', angle=30); loft([[(x * .985, y, z - .022) for x, y, z in s_] for s_ in S], dark, 'hood'); mirror(lambda s: box((s * .56, -1.42, ft(-1.42) + .052), (.13, .30, .014), black, 'hood', .006, r=rot('X', 4)))
    box((0, -1.06, 1.205), (1.60, .20, .020), black, bev=.006, r=rot('X', 6)); [box((-.70 + .05 * i, -1.075, 1.219), (.030, .11, .006), rubber, bev=.002, r=rot('X', 6)) for i in range(29)]; box((0, -1.02, 1.00), (1.62, .05, .60), dark)
    # --- face
    prism([(-.80, .72), (.80, .72), (.83, 1.01), (-.83, 1.01)], 'y', -2.42, -2.47, dark, bev=.01); box((0, -2.515, 1.010), (1.50, .06, .038), black, bev=.014, seg=3); box((0, -2.505, .775), (1.08, .06, .040), black, bev=.012); box((0, -2.535, .905), (1.05, .040, .050), paint, bev=.014, seg=3)
    for i in range(13): x = -.48 + .08 * i; [box((x + .02 * (z > .9), -2.490, z), (.016, .05, .085), black, bev=.004, r=rot('Y', 24 if z > .9 else -24)) for z in (.965, .845)]
    prism([(-.94, .60), (-.80, .50), (.80, .50), (.94, .60), (.93, .745), (-.93, .745)], 'y', -2.68, -2.46, steel, bev=.018); mirror(lambda s: [box((s * .90, -2.42, .665), (.10, .34, .13), steel, bev=.018), box((s * .62, -2.686, .625), (.15, .016, .070), black, bev=.006), box((s * .62, -2.694, .625), (.115, .012, .042), lamp, bev=.004)]); tube([(-.46, -2.60, .74), (-.40, -2.64, .98), (.40, -2.64, .98), (.46, -2.60, .74)], .027, steel, fil=.10, seg=12); box((0, -2.688, .625), (.50, .014, .09), rubber, bev=.006); [cyl((0, -2.69, z), .013, .46, 'x', gun, seg=10) for z in (.60, .65)]
    prism([(-.90, .60), (-.78, .53), (.78, .53), (.90, .60), (.90, .695), (-.90, .695)], 'y', 2.68, 2.84, steel, bev=.014); box((0, 2.76, .700), (1.30, .13, .010), rubber, bev=.003); box((0, 2.84, .60), (.09, .08, .09), gun)
    def shackle(x, y, d): box((x, y + d * .02, .59), (.022, .07, .085), orange); tube([(x - .032, y + d * .05, .605), (x - .040, y + d * .075, .565), (x - .030, y + d * .085, .515), (x + .030, y + d * .085, .515), (x + .040, y + d * .075, .565), (x + .032, y + d * .05, .605)], .012, orange, fil=.03, seg=8); cyl((x, y + d * .05, .605), .011, .11, 'x', gun, seg=8)
    for s in (-1, 1): shackle(s * .40, 2.84, 1); shackle(s * .36, -2.68, -1)
    # --- roof, glass, cab back
    S = [[(x * (X(0, 1.82) - .012), y, z + d) for x, d in ((-1.0, -.030), (-.985, 0), (-.93, .012), (-.6, .026), (-.3, .032), (0, .034), (.3, .032), (.6, .026), (.93, .012), (.985, 0), (1.0, -.030))] for y, z in ((-.455, 1.770), (-.36, 1.808), (0, 1.826), (.4, 1.826), (.74, 1.812), (.865, 1.765))]; loft(S, paint, 'roof'); loft([[(x * .985, y, z - .025) for x, y, z in s_] for s_ in S], liner, 'roof'); [box((x, .20, 1.858), (.05, .90, .010), paint, 'roof', .004) for x in (-.38, 0, .38)]
    ws = lambda u, v, o=0.: Vector((u * (.848 - .100 * v), -1.055 + .605 * v - .055 * (1 - u * u) * (1 - .4 * v) - o, 1.222 + .548 * v + o))
    loft([[ws(-1 + i / 6, v / 4) for i in range(13)] for v in range(5)], glass, 'windshield'); tube([ws(u, v, .004) for u, v in [(-1 + i / 5, 0) for i in range(11)] + [(1 - i / 5, 1) for i in range(11)]], .014, rubber, 'windshield', 0, 6, True)
    for u, d in ((.62, -1), (-.10, -1)): a = ws(u, -.02, .02); b = ws(u + d * .62, .06, .016); cyl(a, .018, .02, 'z', black, seg=10); tube([a, (a + b) / 2 + Vector((0, -.012, .012)), b], .007, black, fil=0, seg=6)
    box((0, .985, .955), (1.66, .045, .54), paint, bev=.012); rw = [(-.66, .955, 1.26), (.66, .955, 1.26), (.60, .865, 1.72), (-.60, .865, 1.72)]; add(mesh(rw, [(0, 1, 2, 3)]), glass, 'glass'); tube(rw, .016, rubber, 'glass', .06, 8, True)
    prism([(-.80, 1.225), (.80, 1.225), (.72, 1.79), (-.72, 1.79)], 'y', 0, .001, paint, bev=0); o = PARTS.pop(); bpy.data.objects.remove(o)
    loft([[(q[0] * k + c[0], q[1], q[2])for q, k, c in ((rw[i], 1, (0, 0)), (((-.80, .985, 1.225), (.80, .985, 1.225), (.715, .862, 1.780), (-.715, .862, 1.780))[i], 1, (0, 0)))] for i in (0, 1, 2, 3, 0)], paint, angle=20)
    # --- bed and tailgate
    box((0, 1.85, .795), (1.50, 1.62, .025), liner); [box((-.45 + .15 * i, 1.85, .812), (.05, 1.56, .012), liner, bev=.004) for i in range(7)]; box((0, 1.055, 1.02), (1.50, .030, .46), liner)
    t = 'tailgate'; box((0, 2.640, 1.005), (1.610, .050, .490), paint, t, .014, seg=3); box((0, 2.668, 1.215), (1.56, .020, .050), black, t, .008); box((0, 2.668, .985), (1.10, .014, .20), paint, t, .010); box((0, 2.672, 1.130), (.24, .018, .070), rubber, t, .010); box((0, 2.684, 1.140), (.18, .014, .024), black, t, .006); box((0, 2.612, 1.00), (1.46, .012, .42), liner, t); box((0, 2.672, .83), (.34, .012, .13), rubber, t, .006)
    # --- rack over the bed with two recovery boards and two water cans
    r = 'bed_rack'; mirror(lambda s: [tube([(s * .80, 1.14, 1.27), (s * .78, 1.16, 1.60), (s * .78, 2.48, 1.60), (s * .80, 2.50, 1.27)], .021, steel, r, .07), tube([(s * .785, 1.16, 1.43), (s * .785, 2.48, 1.43)], .013, steel, r), [tube([(s * .80, y, 1.27), (s * .78, y, 1.60)], .015, steel, r) for y in (1.6, 2.04)], box((s * .800, 1.38, 1.44), (.010, .40, .28), steel, r, .003)])
    for y in (1.18, 1.62, 2.04, 2.46): tube([(-.78, y, 1.60), (.78, y, 1.60)], .017, steel, r)
    for z in (1.640, 1.676): box((.40, 1.82, z), (.33, 1.18, .026), red, r, .010); [box((.40, 1.32 + .067 * i, z + .016), (.27, .026, .016), red, r, .005) for i in range(16)]
    def can(s, y):
        box((s * .868, y, 1.435), (.125, .32, .30), black, r, .030, seg=3); [box((s * .934, y, z), (.012, .24, .035), black, r, .005) for z in (1.36, 1.435, 1.51)]; tube([(s * .868, y - .09, 1.58), (s * .868, y - .06, 1.625), (s * .868, y + .06, 1.625), (s * .868, y + .09, 1.58)], .013, black, r, .02); cyl((s * .868, y + .125, 1.60), .024, .04, 'z', rubber, r, 14)
    can(1, 2.26); can(1, 1.82)
    # --- snorkel on the right
    tube([skin(-1, -1.42, 1.10, .0), skin(-1, -1.30, 1.13, .055), skin(-1, -1.06, 1.21, .055), skin(-1, -.44, 1.755, .050), skin(-1, -.40, 1.90, .035)], .040, black, fil=.10, seg=12); p = skin(-1, -.42, 1.955, .035); box(p, (.105, .12, .13), black, bev=.03, seg=3); box(p + Vector((0, -.062, 0)), (.078, .008, .095), rubber); box(skin(-1, -1.42, 1.09, .005), (.03, .20, .10), black, bev=.012)
    tube([(.62, -1.18, 1.21), (.66, -1.08, 1.98)], lambda t: .005 - .003 * t, black, seg=6)
    # --- cabin: seats, bench, dash
    c = 'cabin'
    def fs(s):
        x = s * .40; box((x, -.30, .94), (.50, .52, .15), seat, c, .05, seg=3); box((x, .02, 1.25), (.48, .14, .62), seat, c, .055, r=rot('X', -13), seg=3); box((x, .115, 1.63), (.26, .09, .17), seat, c, .04, r=rot('X', -9), seg=3); mirror(lambda q: [box((x + q * .21, -.01, 1.22), (.07, .17, .50), seat, c, .03, r=rot('X', -13)), box((x + q * .22, -.31, .98), (.07, .46, .13), seat, c, .03), tube([(x + q * .06, .09, 1.52), (x + q * .06, .11, 1.60)], .007, gun, c)]); box((x, -.28, .80), (.40, .44, .18), black, c); box((x, .62, .93), (.60, .46, .16), seat, c, .05, seg=3); box((x, .86, 1.24), (.60, .13, .56), seat, c, .05, r=rot('X', -10), seg=3); box((x, .90, 1.58), (.24, .08, .14), seat, c, .035, seg=3)
    mirror(fs); box((0, .1, .70), (1.62, 1.75, .03), liner, c); box((0, -.28, .88), (.20, .90, .26), black, c, .04, seg=3); tube([(0, -.48, 1.0), (0, -.44, 1.13)], .012, gun, c); cyl((0, -.44, 1.14), .026, .05, 'z', black, c, 12)
    loft([[(x, y, z + .035 * math.exp(-((x - .40) / .22) ** 4) * k) for y, z, k in ((-1.00, 1.215, 0), (-.80, 1.215, 1), (-.72, 1.185, 1), (-.70, 1.08, 0), (-.76, .92, 0), (-.92, .84, 0))] for x in [-.80 + .1 * i for i in range(17)]], black, c, angle=40); box((0, -.715, 1.17), (.27, .020, .16), rubber, c, .008); box((0, -.703, 1.17), (.235, .004, .125), plain('Screen', (.015, .018, .022), .15), c, 0); [box((x, -.708, 1.13), (.14, .016, .05), rubber, c, .008) for x in (-.62, -.24, .22, .66)]
    M = Matrix.Translation((.40, -.56, 1.17)) @ rot('X', 64); tube([M @ Vector((.185 * math.cos(t), .185 * math.sin(t), 0)) for t in [i * math.pi / 14 for i in range(28)]], .015, black, c, 0, 8, True); [tube([M @ Vector((0, 0, -.02)), M @ Vector((.18 * math.cos(t), .18 * math.sin(t), 0))], .013, black, c, seg=8) for t in (0, math.pi, -math.pi / 2)]; box(M @ Vector((0, 0, -.015)), (.13, .10, .045), black, c, .02, r=rot('X', 64)); tube([M @ Vector((0, 0, 0)), M @ Vector((0, 0, -.30))], .028, black, c); box((0, -.46, 1.70), (.23, .03, .07), black, c, .015)

PIV = dict(door_fl=(.90, -.955, .64), door_fr=(-.90, -.955, .64), door_rl=(.90, .077, .64), door_rr=(-.90, .077, .64), tailgate=(0, 2.640, .765), hood=(0, -1.06, 1.20))
if __name__ == '__main__':
    reset(); pickup(); print('tris', sum(tri(o.data) for o in PARTS))
    if LOOK:
        g = MATS['paint']['g']; bs = MATS['paint']['full'].node; g.put(bs.inputs['Base Color'], g.mix(1., bs.inputs['Base Color'].links[0].from_socket, tuple(GREY), 'MULTIPLY'))
        for i, (e, a, f) in enumerate([((4.2, -5.6, 2.3), (0, 0, .95), 36), ((-4.4, 6.0, 2.6), (0, .1, .95), 36), ((6.6, 0, 1.3), (0, 0, 1.05), 44), ((0, -7, 1.3), (0, 0, 1.0), 24)]): look(f'{W}/look_pickup{i}.jpg', e, a, fov=f)
    else:
        n = 'pickup_body'; J = bake(list(PARTS), n, 2048); a = dict(pivots=PIV, tints={'Paint': GREY}, double=('Trim', 'Paint')); P = f'{OUT}/vehicles/{n}'; info = {n: write(P + '.glb', J, n, **a)}; info[n]['tris_mid'] = write(P + '_mid.glb', J, n, decimate=.22, **a)['tris']; info[n]['tris_far'] = write(P + '_far.glb', J, n, decimate=.05, **a)['tris']; info[n].update(pivots={k: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)] for k, v in PIV.items()}); json.dump(info, open(f'{W}/info_pickup.json', 'w'))
