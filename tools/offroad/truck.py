"""The off-road truck refined (issue 100): body, wheel and roof rack. Replaces body(), wheel() and rack() of vehicles.py; the cockpit stays there.
Every distance has its own build (LOD 0 full, 1 mid, 2 far) instead of a decimated copy, so the light files have no holes.
  python3 tools/offroad/truck.py <out folder> [wheel|body|rack] [0|1|2]      then tools/offroad/truck.py <out folder> --index <shelf>
No pack.py for these: normals and pictures are finished here."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import *
from mathutils import noise as NZ
YELLOW = [.80, .42, .025]; LOD = 0
_box, _prism, _tube, _lathe, _cyl = kit.box, kit.prism, kit.tube, kit.lathe, kit.cyl
def box(c, s, mat, node='body', bev=.006, r=None, taper=(1, 1), seg=2):
    if LOD == 2 and max(s) < .13: return
    if LOD: bev, seg = (bev if LOD == 1 and min(s) >= .055 else 0), 1
    elif min(s) < .024: seg = 1
    return _box(c, s, mat, node, bev, r, taper, seg)
def prism(poly, axis, a, b, mat, node='body', bev=.006, seg=2): return _prism(poly, axis, a, b, mat, node, 0 if LOD else bev, seg)
def tube(P, r, mat, node='body', fil=.05, seg=10, closed=False, n=4, cap=True): return _tube(P, r, mat, node, fil if LOD < 2 else 0, (seg, min(seg, 5), 3)[LOD], closed, (n, 2, 1)[LOD], cap)
def lathe(prof, c, axis, mat, node='body', seg=24, bev=0., closed=False, angle=35): return _lathe(prof, c, axis, mat, node, (seg, max(6, round(seg * .55)), max(5, seg // 4))[LOD], bev, closed, angle)
def cyl(c, r, d, axis, mat, node='body', seg=16, bev=.003):
    if LOD == 2 and max(r * 2, d) < .13: return
    seg = (seg, max(6, round(seg * .5)), 5)[LOD]; b = 0 if LOD else min(bev, r * .4, d * .4)
    return _lathe([(-d / 2, 0), (-d / 2, r - b), (-d / 2 + b, r), (d / 2 - b, r), (d / 2, r - b), (d / 2, 0)] if b else [(-d / 2, 0), (-d / 2, r), (d / 2, r), (d / 2, 0)], c, axis, mat, node, seg)
fine = lambda f: f() if LOD == 0 else None
near = lambda f: f() if LOD < 2 else None

# ---------- surfaces ----------
SILT = ((.13, .112, .088), (.27, .24, .195))
def mats():
    global paint, steel, black, rubber, dark, seat, insert, web, gun, orange, glass, lamp, tail, amber, clear, floor, mudm, well
    def skin(g, c, r, me, b):
        """paint: rust only where edges and corners lost their paint, rain streaks, stone chips low down. The mud is a layer of its own (material Mud), so it keeps its colour when Paint changes"""
        bv = g.n('ShaderNodeBevel', samples=6); bv.inputs[0].default_value = .009; d = g.n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); g.L.new(bv.outputs[0], d.inputs[0]); g.L.new(g.nrm, d.inputs[1]); edge = g.step(d.outputs['Value'], .99, .86)
        sx = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, sx.inputs[0]); low = g.m('SUBTRACT', 1., g.step(sx.outputs[2], .62, 1.05)); n = g.noise(11, 8, .7)
        c = g.mix(g.m('MULTIPLY', g.step(g.noise(16, 4, .6, stretch=(1, 1, .05)), .50, .74), .34), c, (.44, .42, .42)); c = g.mix(g.m('MULTIPLY', g.step(g.noise(2.2, 5), .42, .7), .22), c, (.60, .60, .66))
        k = g.m('ADD', g.m('ADD', g.m('MULTIPLY', n, .8), g.m('MULTIPLY', edge, .30)), g.m('MULTIPLY', low, .055)); halo, core = g.step(k, .705, .765), g.step(k, .755, .775); rc = g.mix(g.noise(40, 6, .7), (.10, .055, .06), (.30, .16, .14))
        c = g.mix(g.m('MULTIPLY', halo, .55), c, (.42, .27, .22)); c = g.mix(core, c, rc); chip = g.m('MULTIPLY', g.step(g.noise(75, 2, .5), .70, .73), g.m('ADD', .15, low, clamp=True)); c = g.mix(chip, c, (.20, .15, .16))
        return c, g.m('ADD', r, g.m('MULTIPLY', core, .4), clamp=True), me, g.m('ADD', g.m('MULTIPLY', core, -.0007), g.m('MULTIPLY', g.noise(5, 3), .0035))
    paint = surface('paint', (.84, .84, .82), .36, 0., 'Paint', vary=.10, fn=skin); steel = surface('steel_black', (.030, .031, .033), .46, .35, chips=.10, mud=.8, mudz=(.42, .92)); black = surface('plastic', (.024, .025, .026), .62, 0., mud=.6, mudz=(.45, 1.1))
    rubber = surface('rubber', (.018, .018, .018), .85, 0., mud=.4, mudz=(.3, 1.)); dark = surface('under', (.03, .027, .024), .8, .2, chips=.5, mud=1., mudz=(.5, 1.3)); well = surface('gap', (.006, .006, .006), .95)
    cloth = lambda k: (lambda g, c, r, me, b: (g.mix(g.m('MULTIPLY', g.step(g.noise(4, 6, .65), .45, .75), k), c, (.17, .155, .13)), r, me, b)); seat = surface('seat', (.036, .037, .040), .72, 0., vary=.3, fn=cloth(.35)); insert = surface('seat_cloth', (.115, .112, .105), .95, 0., weave=.00025, vary=.3, fn=cloth(.4)); web = surface('webbing', (.15, .145, .13), .9, 0., vary=.3)
    gun = surface('steel_bare', (.30, .29, .28), .42, .9, chips=.2, mud=.5, mudz=(.3, 1.)); orange = surface('hook', (.56, .085, .02), .5, 0., chips=.34, mud=.7, mudz=(.45, .75)); floor = surface('floor', (.040, .040, .041), .9, 0., mud=.8, mudz=(.68, .95)); clear = surface('lens_clear', (.60, .62, .61), .2, 0., vary=.2)
    mudm = surface('silt', SILT[1], .95, 0., vary=.5, fn=lambda g, c, r, me, b: (g.mix(g.m('MULTIPLY', g.noise(26, 7, .7), .75), *SILT), r, me, g.m('MULTIPLY', g.noise(55, 6, .7), .006)))
    glass = plain('Glass', (.55, .64, .64), .05, 0., .22); lamp = plain('Headlight', (.85, .87, .85), .12); tail = plain('Taillight', (.33, .012, .010), .22); amber = plain('Indicator', (.75, .22, .02), .25)

# ---------- pressed sheet and other helpers ----------
def pressed(axis, c, w, h, face, rings, mat, node='body', r=.02, sign=1, seg=4, angle=28):
    """a sheet panel stamped from nested round-cornered rectangles. rings: (inset, depth outwards). axis: the way it faces; c: centre in the other two axes"""
    n = (seg, max(1, seg // 2), 1)[LOD]; S = []; rings = rings if LOD == 0 else [rings[0], rings[-1]] if LOD == 2 else rings if len(rings) < 5 else [q for i, q in enumerate(rings) if i not in (1, 2)]
    for i, d in rings:
        a, b = w / 2 - i, h / 2 - i; q = fillet([(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)], max(.001, min(r - i * .3, a * .9, b * .9)), n, True); e = face + sign * d
        S.append([(p.x + c[0], e, p.y + c[1]) if axis == 'y' else (e, p.x + c[0], p.y + c[1]) for p in q])
    return loft(S, mat, node, cap=True, closed=True, angle=angle)
def bead(axis, c, w, h, face, mat, node='body', up=.007, sign=1):
    if LOD == 2: return _box((c[0], face, c[1]) if axis == 'y' else (face, *c), (w, up * 1.6, h * .8) if axis == 'y' else (up * 1.6, w, h * .8), mat, node, 0)
    return pressed(axis, c, w, h, face, [(0, -.002), (h * .16, up * .7), (h * .34, up)], mat, node, h * .48, sign, 3, 60)
sgn = lambda p, axis: 1 if axis == 'z' else (1 if p['xyz'.index(axis)] >= 0 else -1)
def bolts(P, r=.009, d=.008, axis='x', m=None, node='body'):
    if LOD == 0: [_lathe([(-d / 2, r), (d / 2 - .001, r), (d / 2, r - .001), (d / 2, 0)] if sgn(p, axis) > 0 else [(d / 2, r), (-d / 2 + .001, r), (-d / 2, r - .001), (-d / 2, 0)], p, axis, m or gun, node, 6) for p in P]
def cake(P, w, t, seed=0, node='body', step=.03):
    """dried mud lying along a line, uneven and broken off in places"""
    if LOD: return
    P = [Vector(p) for p in P]; S = []
    for a, b in zip(P, P[1:]):
        m = max(1, round((b - a).length / step)); d = (b - a).normalized(); o = d.cross(Vector((0, 0, 1))).normalized()
        for i in range(m + (b is P[-1])):
            p = a.lerp(b, i / m); q = Vector((p.x * 9 + seed, p.y * 9, p.z * 9)); k = max(0, .62 + NZ.noise(q) * 1.5); j = NZ.noise(q * 2.7 + Vector((5, 1, 2))); S.append([p + o * (w * u * (.6 + .5 * k) + w * .25 * j) + Vector((0, 0, t * k * v - .003)) for u, v in ((-.5, 0), (-.34, .75 + .3 * j), (0, 1), (.36, .7 - .3 * j), (.5, 0))])
    if len(S) > 1: loft(S, mudm, node, angle=70)

ARCH_F, ARCH_R = [(-1.76, .76), (-1.62, .985), (-.80, .985), (-.60, .70)], [(.55, .68), (.73, 1.005), (1.57, 1.005), (1.73, .74)]
def flare(path, xi, xo, s):
    """wheel arch flare: a moulded top, a rolled outer lip and a return under it"""
    P = fillet([(0, *p) for p in path], .15, (5, 2, 1)[LOD]); S = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); n = Vector((0, -d.z, d.y)); S.append([Vector((s * x, 0, 0)) + p + n * h for x, h in (((xi, .022), (xo - .045, .024), (xo - .012, .014), (xo, -.004), (xo, -.050), (xo - .012, -.052), (xo - .016, -.008), (xi, 0)) if LOD < 2 else ((xi, .02), (xo - .01, .02), (xo, -.05), (xi, 0)))])
    loft(S, black, cap=True, closed=True, angle=40); m = [P[k] for k in range(1, len(P) - 1, 2)]; bolts([(s * (xo + .001), p.y, p.z - .024) for p in m], .008, .007)

def lens(cx, cz, w, h, mat, y, flutes, axis=0):
    """a lamp glass with moulded flutes, a little domed"""
    if LOD == 2: return _box((cx, y, cz), (w, .012, h), mat, 'body', 0)
    nu, nv = ((flutes * 2, 6) if LOD == 0 else (6, 2)); V = []; F = []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu * 2 - 1, j / nv * 2 - 1; e = max(0, (1 - abs(u) ** 6) * (1 - abs(v) ** 6)) ** .5; V.append((cx + u * w / 2, y + .011 * e + (.0030 if i % 2 and LOD == 0 else 0) * e, cz + v * h / 2))
    F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]; o = mesh(V, F)
    if o.polygons[len(o.polygons) // 2].normal.y < 0: o.flip_normals()
    return add(o, mat, 'body', angle=12)

def bucket(s):
    """front seat: side bolsters, stitched cloth middle, a hard shell with a pocket behind"""
    x = s * .345; c = 'cabin'; nu, nv = ((10, 9), (6, 4), (2, 1))[LOD]
    def pad(M, w, h, t, wide, bol, mid, prof):
        S = []; I = []
        for j in range(nv + 1):
            v = j / nv; v = v + .05 * math.sin(2 * math.pi * v) * -1; ww = w / 2 * wide(v); e = min(1, (1 - abs(2 * v - 1) ** 9) + .25); row = []
            for i in range(nu + 1):
                u = -1 + 2 * i / nu; edge = max(0, 1 - abs(u) ** 7) ** .5; f = t * (.55 + prof(v)) * edge * e + bol * math.exp(-((abs(u) - .80) / .17) ** 2) * e; row.append(M @ Vector((u * ww, -f, (v - .5) * h)))
            row += [M @ Vector((q * ww, t * .45, (v - .5) * h * .99)) for q in (.96, .5, -.5, -.96)]; S.append(row)
            I.append([M @ Vector((u * ww * .62, -t * (.55 + prof(v)) * e - .010 - .006 * (1 - u * u), (v - .5) * h * .90)) for u in ((-1, -.98, -.5, 0, .5, .98, 1) if LOD == 0 else (-1, 0, 1))])
        loft(S, seat, c, cap=True, closed=True, angle=55)
        if LOD == 2: return
        for k in range(mid):
            # pleats of the cloth middle, each a soft roll
            a, b = k / mid, (k + 1) / mid; g = lambda v: (lambda q, f: [I[q][z].lerp(I[min(q + 1, nv)][z], f) for z in range(len(I[0]))])(min(nv, int(v * nv)), v * nv - int(v * nv)); n = (M.to_3x3() @ Vector((0, -1, 0))); A, B = g(a + .008), g(b - .008)
            loft([[p - n * .012 for p in A]] + [[p.lerp(q, f) + n * .010 * h_ for p, q in zip(A, B)] for f, h_ in ((.12, .5), (.5, 1), (.88, .5))] + [[q - n * .012 for q in B]], insert, c, angle=60)
    pad(Matrix.Translation((x, .40, 1.16)) @ rot('X', -12), .47, .64, .11, lambda v: (1 - .18 * max(0, (v - .55) / .45) ** 2) * (1 - .34 * max(0, (v - .74) / .26) ** 3), .045, 6, lambda v: .10 * math.exp(-((v - .28) / .2) ** 2))
    pad(Matrix.Translation((x, .12, .875)) @ rot('X', -84), .47, .50, .12, lambda v: 1 - .05 * v, .032, 4, lambda v: .1)
    if LOD == 2: _box((x, .478, 1.575), (.24, .09, .17), seat, c, 0); return box((x, .12, .775), (.36, .42, .08), black, c)
    H = Matrix.Translation((x, .478, 1.575)) @ rot('X', -10); k = (6, 4, 2)[LOD]; m = (14, 8, 4)[LOD]
    loft([[H @ Vector((math.copysign(abs(math.cos(a)) ** .5, math.cos(a)) * .125 * q, math.copysign(abs(math.sin(a)) ** .7, math.sin(a)) * .048 * q, z)) for a in [2 * math.pi * (i + .5) / m for i in range(m)]] for z, q in [(.09 * math.sin(math.pi * (j / k - .5)), max(.35, math.cos(math.pi * (j / k - .5)) ** .35 if 0 < j < k else .35)) for j in range(k + 1)]], seat, c, cap=True, closed=True, angle=60)
    near(lambda: mirror(lambda q: tube([(x + q * .06, .455, 1.42), (x + q * .06, .47, 1.53)], .007, gun, c, seg=8))); R = rot('X', -12); B = lambda dx, dy, dz: Vector((x + dx, .40, 1.16)) + R @ Vector((dx * 0, dy, dz))
    def shell():
        box(B(0, .056, -.03), (.36, .016, .50), black, c, .006, r=R); box(B(0, .068, -.12), (.30, .014, .24), seat, c, .006, r=R); box(B(0, .070, .005), (.30, .020, .016), web, c, .004, r=R)
        mirror(lambda q: box(B(q * .13, .058, -.31), (.05, .05, .09), steel, c, .006, r=R))
        def strap(q):
            P = [B(q * .075, -.075, .25), B(q * .075, -.02, .318), B(q * .078, .062, .315), Vector((x + q * .10, .80, 1.20)), Vector((x + q * .13, 1.10, .87))]; loft([[p + Vector((-.022, 0, 0)), p + Vector((.022, 0, 0)), p + Vector((.022, .0, -.004)), p + Vector((-.022, 0, -.004))] for p in P], web, c, closed=True, cap=True)
        mirror(strap); mirror(lambda q: box((x + q * .13, 1.10, .872), (.06, .05, .012), gun, c, .003))
    near(shell); box((x, .12, .775), (.36, .42, .08), black, c); near(lambda: mirror(lambda q: box((x + q * .17, .12, .735), (.03, .50, .03), steel, c, .004)))

def face_out(o):
    """an open sheet: make it face +x"""
    if sum(p.normal.x * p.area for p in o.data.polygons) < 0: o.data.flip_normals()
def shackle(x, y, d):
    if LOD == 2: return box((x, y + d * .05, .59), (.08, .03, .14), orange)
    prism([(y, .570), (y, .655), (y + d * .045, .648), (y + d * .058, .628), (y + d * .058, .600), (y + d * .045, .580)], 'x', x - .011, x + .011, orange, bev=.004); near(lambda: box((x, y - d * .002, .612), (.105, .012, .110), steel, bev=.004)); bolts([(x + a * .038, y + d * .007, .612 + b * .040) for a in (-1, 1) for b in (-1, 1)], .007, .008, 'y')
    tube([(x - .030, y + d * .045, .625), (x - .042, y + d * .070, .585), (x - .034, y + d * .083, .535), (x, y + d * .088, .517), (x + .034, y + d * .083, .535), (x + .042, y + d * .070, .585), (x + .030, y + d * .045, .625)], .012, orange, fil=.03 if LOD == 0 else 0, seg=8, n=2); cyl((x, y + d * .045, .625), .011, .105, 'x', gun, seg=8); near(lambda: cyl((x + .058, y + d * .045, .625), .017, .012, 'x', gun, seg=8))

def body():
    # --- chassis
    mirror(lambda s: box((s * .40, 0, .56), (.09, 3.5, .12), dark))
    near(lambda: [box((0, y, .56), (.8, .08, .09), dark) for y in (-1.72, -.45, .5, 1.72)])
    for y in (-1.2, 1.15):
        cyl((0, y, .44), .042, 1.30, 'x', dark, seg=12); lathe([(-.15, .05), (-.10, .12), (-.04, .155), (.04, .155), (.10, .12), (.15, .05)], (.14 if y < 0 else 0, y, .44), 'x', dark, seg=16); cyl((.14 if y < 0 else 0, y + (-.15 if y < 0 else .15), .44), .105, .05, 'y', dark, seg=14)
        if y > 0: bolts([(.088 * math.cos(a), y + .177, .44 + .088 * math.sin(a)) for a in [i * math.pi / 4 for i in range(8)]], .009, .008, 'y')
        for s in (-1, 1) if LOD < 2 else ():
            tube([(s * .47, y + .13, .48), (s * .44, y + .19, .92)], .030, steel, seg=10); tube([(s * .47, y + .13, .48), (s * .455, y + .16, .72)], .040, orange, seg=12)
            near(lambda: tube([(s * (.42 + .055 * math.cos(t)), y - .02 + .055 * math.sin(t), .50 + .30 * t / (2 * math.pi * 6)) for t in [i * math.pi / 4 for i in range(49)]], .009, dark, fil=0, seg=4) if LOD == 0 else None); tube([(s * .45, y, .42), (s * .36, y + (.75 if y < 0 else -.75), .55)], .024, dark, seg=8)
    tube([(.1, -1.0, .47), (0, -.1, .58), (0, .2, .58), (0, 1.0, .47)], .030, dark, fil=0, seg=10); box((0, .05, .58), (.34, .62, .16), dark, bev=.04); cyl((-.22, 1.0, .60), .085, .55, 'y', dark, seg=14, bev=.02); near(lambda: tube([(-.22, -.4, .58), (-.22, 1.5, .58), (-.50, 1.70, .60), (-.50, 1.80, .60)], .026, gun, fil=.1)); box((.18, 1.45, .60), (.42, .30, .14), dark, bev=.03)
    # --- tub
    mirror(lambda s: prism([(.50, .66), (.55, .66), (.73, 1.0), (1.57, 1.0), (1.71, .72), (1.75, .72), (1.75, 1.16), (.50, 1.16)], 'x', s * .72, s * .765, paint, bev=.010))
    mirror(lambda s: prism([(-.66, .66), (.52, .66), (.52, .725), (-.505, .725), (-.505, 1.16), (-.66, 1.16)], 'x', s * .70, s * .765, paint, bev=.010))
    mirror(lambda s: tube([(s * .80, -.62, .57), (s * .86, -.50, .56), (s * .86, .42, .56), (s * .80, .54, .57)], .030, steel, fil=.08)); near(lambda: mirror(lambda s: [box((s * .62, y, .57), (.42, .05, .04), steel) for y in (-.4, .3)])); mirror(lambda s: cake([(s * .86, -.44, .588), (s * .86, .38, .588)], .040, .012, s * 3))
    mirror(lambda s: box((s * .744, 1.12, 1.172), (.075, 1.27, .026), steel, bev=.010)); mirror(lambda s: bead('x', (1.13, 1.085), 1.16, .034, s * .765, paint, up=.010, sign=s)); mirror(lambda s: bolts([(s * .784, .56 + .19 * i, 1.172) for i in range(7)], .007, .006))
    mirror(lambda s: prism([(.57, .70), (.75, .995), (1.55, .995), (1.72, .72), (1.72, .68), (.57, .68)], 'x', s * .585, s * .600, dark, bev=0)); mirror(lambda s: box((s * .66, 1.15, 1.003), (.15, .84, .012), dark, bev=0)); mirror(lambda s: box((s * .66, .64, .85), (.15, .012, .36), dark, bev=0, r=rot('X', -29)))
    box((0, .62, .69), (1.45, 2.26, .03), floor); box((0, -.63, .93), (1.40, .05, .52), dark); box((0, .56, .82), (1.44, .04, .28), floor); box((0, 1.14, .84), (1.16, 1.18, .02), floor)
    for i in range((9, 4, 0)[LOD]): box((-.48 + i * .96 / (8, 3)[LOD], 1.14, .855), (.035, 1.14, .012), floor, bev=0)
    # --- rear corners, gate surround, seams
    mirror(lambda s: pressed('y', (s * .645, .94), .230, .44, 1.760, [(0, -.05), (0, -.006), (.006, 0), (.016, 0), (.021, -.004)], paint, r=.014)); box((0, 1.735, .700), (1.52, .05, .046), paint, bev=.008); mirror(lambda s: box((s * .530, 1.724, .94), (.036, .014, .44), well, bev=0))  # dark behind the gate's gaps
    mirror(lambda s: box((s * .763, 1.742, .94), (.012, .030, .44), paint, bev=.005)); mirror(lambda s: bolts([(s * .770, 1.742, .76 + .09 * k) for k in range(5)], .006, .005, 'x'))
    def rl(s):
        x = s * .648; y = 1.760
        # housing: a deep black tray with a lip, three glasses sunk in it
        pressed('y', (x, 1.000), .134, .246, y, [(0, -.004), (0, .022), (.004, .027), (.009, .027), (.012, .023), (.013, .004)], rubber, r=.016)
        box((x, y + .010, 1.0585), (.104, .008, .104), clear if LOD == 0 else tail, bev=0); lens(x, 1.0585, .104, .108, tail, y + .009, 9); near(lambda: _lathe([(.014, .040), (.0215, .038), (.0195, .031), (.0245, .029), (.0215, .021), (.0270, .019), (.0250, .010), (.0275, 0)], (x, y, 1.0585), 'y', tail, 'body', (20, 8)[min(LOD, 1)], angle=12))
        lens(x, .9745, .104, .046, amber, y + .009, 12); lens(x, .9170, .104, .046, clear, y + .009, 12)
        near(lambda: [box((x, y + .013, z), (.110, .022, .006), black, bev=0) for z in (.9995, .9458)]); bolts([(x + a * .058, y + .028, z) for a in (-1, 1) for z in (.889, 1.111)], .0045, .004, 'y')
        # reflector and the corner's own fixings
        near(lambda: (_lathe([(0, .030), (.010, .030), (.012, .027), (.008, .025)], (x, y, .812), 'y', steel, 'body', (20, 10)[LOD]), _lathe([(.008, .025), (.011, .016), (.009, .012), (.012, 0)], (x, y, .812), 'y', tail, 'body', (20, 10)[LOD], angle=12))); bolts([(s * .560, y + .001, z) for z in (.755, .845, 1.13)] + [(s * .738, y + .001, z) for z in (.755, .845, 1.13)], .007, .006, 'y')
    mirror(rl); cyl((-.772, 1.38, 1.075), .055, .016, 'x', steel, seg=18); cyl((-.784, 1.38, 1.075), .030, .016, 'x', black, seg=12)
    # --- fenders
    mirror(lambda s: flare(ARCH_F, .53, .957, s)); mirror(lambda s: flare(ARCH_R, .755, .957, s)); mirror(lambda s: prism([(-1.72, .62), (-.60, .62), (-.60, 1.05), (-1.72, .99)], 'x', s * .53, s * .545, dark, bev=0))
    mirror(lambda s: box((s * .80, -1.52, 1.016), (.16, .06, .028), amber, bev=.010)); mirror(lambda s: cake([(s * .785, .86, 1.024), (s * .785, 1.46, 1.024)], .04, .010, s * 7))
    # --- bonnet
    S = []; nk, ni = ((7, 16), (3, 8), (1, 2))[LOD]
    for k in range(nk + 1):
        t = k / nk; y = -1.735 + t * 1.10; w = .515 + .125 * t; h = 1.045 + .105 * t ** .8 - .035 * (1 - t) ** 6; row = []
        for i in range(ni + 1): u = -1 + 2 * i / ni; b = .030 * (1 - u * u) + (.028 if abs(u) < .46 else .014 if abs(u) < .54 else 0) * min(1, t * 9); row.append((w * u, y, h + b - .03))
        S.append([(-w - .012, y, .84)] + [(-w - .010, y, h - .055)] + row + [(w + .010, y, h - .055)] + [(w + .012, y, .84)])
    loft(S, paint, 'hood', angle=28); near(lambda: loft([[(x * .97, y, z - .02) for x, y, z in s] for s in S], dark, 'hood'))
    for i in range((18, 9, 0)[LOD]):
        x = -.34 + i * .68 / (17, 8)[LOD]; box((x, -.745, 1.158), (.020, .085, .010), rubber, 'hood', 0, r=rot('X', 4)); fine(lambda: box((x + .013, -.745, 1.160), (.007, .092, .016), paint, 'hood', .002, r=rot('X', 4)))
    near(lambda: mirror(lambda s: [box((s * (.505 + .125 * t), -1.735 + 1.1 * t, .985 + .09 * t), (.030, .05, .10), black, 'hood', .006) for t in (.22, .82)])); tube([(-.20, -1.50, 1.05), (-.17, -1.56, 1.115), (.17, -1.56, 1.115), (.20, -1.50, 1.05)], .013, black, 'hood', .05)
    box((0, -.64, 1.135), (1.30, .10, .045), paint, bev=.010); mirror(lambda s: box((s * .60, -.69, 1.140), (.05, .07, .02), steel))
    # --- face
    prism([(-.56, .72), (.56, .72), (.555, 1.03), (.50, 1.055), (-.50, 1.055), (-.555, 1.03)], 'y', -1.70, -1.735, dark, bev=0)
    box((0, -1.752, 1.035), (1.12, .045, .050), paint, bev=.012); box((0, -1.752, .745), (1.12, .045, .060), paint, bev=.012); mirror(lambda s: box((s * .545, -1.752, .89), (.040, .045, .30), paint, bev=.012))
    for z in (.82, .875, .93, .985): box((0, -1.748, z), (.56, .018, .016), black, bev=.004)
    mirror(lambda s: box((s * .285, -1.750, .892), (.020, .030, .23), black, bev=.005))
    def fl(s):
        box((s * .41, -1.745, .892), (.225, .030, .225), black, bev=.012); lathe([(0, .088), (-.018, .090), (-.026, .080), (-.022, .072)] if LOD < 2 else [(0, .088), (-.022, .084), (-.022, .076)], (s * .41, -1.757, .905), 'y', gun, seg=28); lathe([(-.010, .078), (-.020, .060), (-.025, .030), (-.026, 0)] if LOD < 2 else [(-.012, .08), (-.024, 0)], (s * .41, -1.757, .905), 'y', lamp, seg=28); near(lambda: box((s * .41, -1.768, .797), (.19, .014, .020), amber, bev=.004))
    mirror(fl)
    # --- bumpers. A folded channel with a groove along it, drawn up at the ends
    def channel(y0, d, xs, up, depth):
        S = []; prof = [(0, .685), (depth - .014, .685), (depth, .673), (depth, .640), (depth - .010, .632), (depth - .010, .590), (depth, .582), (depth, .552), (depth - .014, .537), (0, .537)] if LOD < 2 else [(0, .685), (depth, .685), (depth, .537), (0, .537)]
        for x, k in xs: S.append([(x, y0 + d * (a - (.020 * k if a > .02 else 0)), z + max(0, 1 - (z - .537) / .148) * up * k) for a, z in prof])
        loft(S, steel, bev=0 if LOD else .003, cap=True, closed=True, angle=30)
    ends = [(-.80, 1), (-.70, 0), (.70, 0), (.80, 1)]; channel(1.80, 1, [(a * .93, k) for a, k in ends], .070, .13); prism([(-.80, .60), (-.70, .53), (.70, .53), (.80, .60), (.78, .69), (-.78, .69)], 'y', -1.99, -1.82, steel, bev=.012)
    mirror(lambda s: box((s * .40, 1.78, .60), (.10, .12, .10), steel)); mirror(lambda s: box((s * .40, -1.80, .60), (.10, .14, .11), steel)); tube([(-.34, -1.93, .68), (-.30, -1.94, .90), (.30, -1.94, .90), (.34, -1.93, .68)], .024, steel, fil=.09)
    def step_(s):
        box((s * .385, 1.868, .689), (.50, .086, .010), rubber, bev=.004); [box((s * .385, 1.836 + .016 * k, .696), (.47, .006, .006), rubber, bev=0) for k in range((5, 0, 0)[LOD])]; bolts([(s * (.385 + a * .235), 1.868, .696) for a in (-1, 1)], .007, .006, 'z')
        fine(lambda: pressed('y', (s * .27, .611), .15, .030, 1.9205, [(0, -.002), (0, .0015), (.004, .0015), (.006, -.006)], well, r=.014)); cake([(s * .10, 1.812, .686), (s * .66, 1.812, .686)], .026, .016, s * 11)
    mirror(step_)
    near(lambda: (pressed('y', (0, .605), .098, .098, 1.965, [(0, -.12), (0, -.003), (.003, 0), (.013, 0), (.016, -.004), (.017, -.075)], gun, r=.010), box((0, 1.927, .605), (.15, .012, .125), steel, bev=.004), cyl((0, 1.950, .605), .008, .15, 'x', gun, seg=8), bolts([(a * .062, 1.935, .605 + b * .050) for a in (-1, 1) for b in (-1, 1)], .008, .008, 'y')))
    if LOD == 2: box((0, 1.92, .60), (.09, .10, .09), gun, bev=0)
    near(lambda: _lathe([(-.09, .027), (.03, .029), (.03, .023), (-.05, .021), (-.05, 0)], (-.50, 1.83, .487), 'y', gun, 'body', (16, 8)[LOD]) and None)
    near(lambda: tube([(-.50, 1.62, .585), (-.50, 1.72, .487), (-.50, 1.76, .487)], .024, gun, fil=.05))
    cyl((0, -1.87, .755), .045, .34, 'x', gun, seg=14); mirror(lambda s: box((s * .22, -1.87, .755), (.10, .13, .13), black, bev=.02)); box((0, -2.0, .745), (.26, .018, .075), gun)
    for k in range((9, 4, 0)[LOD]): lathe([(-.013, .046), (0, .060), (.013, .046)], (-.13 + .26 * k / (8, 3)[LOD], -1.87, .755), 'x', rubber, seg=12)
    for s in (-1, 1): shackle(s * .52, 1.93, 1); shackle(s * .52, -1.99, -1)
    # --- tailgate (hinge at its foot)
    t = 'tailgate'; Y = 1.769
    pressed('y', (0, .938), 1.032, .420, Y, [(0, -.040), (0, -.006), (.006, 0), (.034, 0), (.042, -.003), (.050, -.013), (.066, -.013), (.074, -.003), (.082, 0)], paint, t, r=.020); box((0, 1.734, .938), (.99, .012, .38), dark, t, 0)
    near(lambda: mirror(lambda s: [bead('y', (s * .306, z), .24, .032, Y, paint, t, .010) for z in (.838, .893, .948)])); near(lambda: bead('y', (0, 1.1325), .94, .018, Y, paint, t, .005))
    # handle: a sunk cup, a paddle over it, a lock
    pressed('y', (0, 1.047), .200, .062, Y, [(0, -.002), (0, .006), (.004, .009), (.009, .009), (.014, .005), (.017, -.012)], rubber, t, r=.014); near(lambda: (box((0, Y + .010, 1.058), (.150, .014, .026), black, t, .005, r=rot('X', -14)), cyl((.128, Y + .004, 1.047), .013, .014, 'y', gun, t, 14), box((.128, Y + .012, 1.047), (.003, .002, .013), well, t, 0)))
    # number plate carrier, left empty, with its lamp
    pressed('y', (0, .888), .330, .170, Y, [(0, -.002), (0, .010), (.003, .013), (.009, .013), (.012, .009), (.020, .009)], rubber, t, r=.012); near(lambda: (box((0, Y + .018, .984), (.110, .034, .020), black, t, .005), box((0, Y + .024, .9735), (.080, .018, .004), clear, t, 0))); bolts([(a * .115, Y + .010, .888 + b * .055) for a in (-1, 1) for b in (-1, 1)], .008, .006, 'y', None, t)
    # hinges with their barrels, side latches, top rail
    def hinge(s):
        x = s * .385; near(lambda: pressed('y', (x, .790), .050, .100, Y, [(0, -.002), (0, .006), (.003, .009)], steel, t, r=.018)); cyl((x, Y + .008, .727), .013, .110, 'x', steel, t, 12); fine(lambda: [cyl((x + a * .0275, Y + .008, .727), .0145, .022, 'x', gun, t, 12) for a in (-1, 1)]); bolts([(x, Y + .011, z) for z in (.768, .815)], .009, .008, 'y', None, t); near(lambda: box((x, Y + .002, .700), (.115, .014, .030), steel, 'body', .004)); bolts([(x + a * .038, Y + .011, .699) for a in (-1, 1)], .007, .006, 'y')
    mirror(hinge); mirror(lambda s: near(lambda: (box((s * .478, Y + .008, 1.100), (.056, .018, .034), steel, t, .005), cyl((s * .500, Y + .020, 1.100), .010, .016, 'y', gun, t, 10), box((s * .545, Y - .002, 1.100), (.030, .020, .050), steel, 'body', .005), box((s * .516, Y + .015, 1.100), (.052, .008, .012), gun, t, .003))))
    tube([(-.505, 1.752, 1.157), (.505, 1.752, 1.157)], .014, steel, t); fine(lambda: [cyl((x, 1.752, 1.157), .017, .020, 'x', gun, t, 10) for x in (-.40, 0, .40)])
    # --- windscreen frame, cage, roof
    def ws(u, v, d=0): return (u * (.695 - .045 * v), -.585 + .265 * v - d * .92, 1.165 + .625 * v + d * .39)
    tube([ws(-1, 0), ws(-1, 1), ws(1, 1), ws(1, 0)], .030, paint, 'windshield', .07, closed=True); add(mesh([ws(-.97, .03), ws(.97, .03), ws(.97, .97), ws(-.97, .97)], [(0, 1, 2, 3)]), glass, 'windshield')
    mirror(lambda s: tube([(s * .665, -.30, .70), (s * .66, -.24, 1.765), (s * .66, 1.60, 1.775), (s * .70, 1.70, 1.16)], .022, steel, fil=.09)); mirror(lambda s: tube([(s * .665, .56, .70), (s * .66, .56, 1.77)], .022, steel))
    for y, z in ((-.22, 1.765), (.56, 1.77), (1.58, 1.775)): tube([(-.66, y, z), (.66, y, z)], .022, steel)
    tube([(-.655, .56, .86), (.655, .56, 1.75)], .020, steel); tube([(-.665, 1.615, 1.70), (.690, 1.680, 1.215)], .020, steel); near(lambda: mirror(lambda s: (box((s * .70, 1.69, 1.190), (.085, .095, .014), steel, bev=.004), bolts([(s * .70 + a * .028, 1.69 + b * .032, 1.198) for a in (-1, 1) for b in (-1, 1)], .007, .007, 'z'))))
    S = []
    for y, z in ((-.36, 1.800), (-.28, 1.822), (.4, 1.835), (1.1, 1.835), (1.66, 1.822), (1.74, 1.800)): S.append([(x, y, z + dz) for x, dz in ((-.705, -.045), (-.70, -.012), (-.67, 0), (-.35, .010), (0, .013), (.35, .010), (.67, 0), (.70, -.012), (.705, -.045))][:: (1, 1, 2)[LOD]])
    loft(S, paint, 'roof'); loft([[(x * .985, y, z - .022) for x, y, z in s] for s in S[:: 1 if LOD < 2 else 5]], seat, 'roof'); near(lambda: box((0, 1.742, 1.782), (1.40, .016, .034), paint, 'roof', .005)); near(lambda: tube([(-.66, 1.752, 1.766), (.66, 1.752, 1.766)], .007, rubber, 'roof', seg=6))
    for k in range((5, 5, 0)[LOD]): box((-.4 + .2 * k, .7, 1.846), (.035, 1.6, .012), paint, 'roof', .005)
    mirror(lambda s: loft([[(s * .722, y, z), (s * .745, y, z)] for y, z in ((1.70, 1.17), (1.68, 1.79))], paint)); mirror(lambda s: prism([(1.60, 1.17), (1.735, 1.17), (1.735, 1.79), (1.55, 1.79)], 'x', s * .690, s * .725, paint, bev=.008)); mirror(lambda s: prism([(.515, 1.17), (.60, 1.17), (.60, 1.79), (.515, 1.79)], 'x', s * .690, s * .725, paint, bev=.008)); mirror(lambda s: add(mesh([(s * .708, .59, 1.17), (s * .708, 1.62, 1.17), (s * .702, 1.57, 1.79), (s * .702, .59, 1.79)], [(0, 1, 2, 3)]), glass, 'glass'))
    fine(lambda: mirror(lambda s: tube([(s * .727, .60, 1.185), (s * .727, 1.605, 1.185), (s * .727, 1.56, 1.775), (s * .727, .60, 1.775)], .007, rubber, 'body', .05, 6, True))); bolts([(s * .7275, y, z) for s in (-1, 1) for y, z in ((1.68, 1.24), (1.675, 1.45), (1.665, 1.72), (.557, 1.24), (.557, 1.72))], .008, .006)
    # --- doors (hinge at the front edge)
    def door(s):
        n = 'door_l' if s > 0 else 'door_r'; pressed('x', (0, .945), .985, .43, s * .7725, [(0, -.045), (0, -.006), (.006, 0), (.020, 0)], paint, n, .020, s); bead('x', (0, 1.095), .90, .034, s * .7725, paint, n, .010, s); near(lambda: pressed('x', (.01, .845), .80, .17, s * .7725, [(0, -.002), (.004, .005), (.012, .008), (.026, .008), (.036, .002)], paint, n, .022, s)); near(lambda: box((s * .722, 0, .945), (.016, .90, .36), black, n, .006))
        tube([(s * .735, -.485, 1.165), (s * .700, -.285, 1.755), (s * .700, .475, 1.765), (s * .735, .485, 1.165)], .017, black, n, .05, closed=True); add(mesh([(s * .735, -.47, 1.17), (s * .735, .47, 1.17), (s * .702, .465, 1.75), (s * .702, -.275, 1.75)], [(0, 1, 2, 3)]), glass, n)
        pressed('x', (.37, 1.030), .165, .056, s * .7725, [(0, -.002), (0, .005), (.004, .008), (.009, .008), (.014, -.008)], rubber, n, .013, s); near(lambda: (box((s * .786, .365, 1.038), (.012, .120, .022), black, n, .005), cyl((s * .778, .435, .975), .011, .012, 'x', gun, n, 12))); [box((s * .785, -.49, z), (.028, .055, .045), steel, n) for z in (.84, 1.06)]; fine(lambda: [cyl((s * .794, -.500, z), .010, .064, 'z', steel, n, 10) for z in (.84, 1.06)])
        tube([(s * .77, -.44, 1.13), (s * .88, -.46, 1.20), (s * .90, -.46, 1.27)], .012, black, n, .03); box((s * .905, -.45, 1.31), (.15, .06, .19), black, n, .025, seg=3); box((s * .905, -.417, 1.31), (.125, .006, .165), plain('Mirror', (.75, .78, .80), .06, 1.), n, .002); near(lambda: box((s * .708, .20, 1.03), (.02, .22, .03), rubber, n))
    mirror(door)
    # --- snorkel and aerial, right side
    tube([(-.60, -1.02, 1.03), (-.70, -.98, 1.08), (-.755, -.70, 1.12), (-.765, -.60, 1.20), (-.725, -.36, 1.78), (-.725, -.35, 1.90)], .036, black, fil=.10, seg=12); box((-.725, -.375, 1.945), (.095, .11, .12), black, bev=.03, seg=3); box((-.725, -.433, 1.945), (.070, .008, .085), rubber); tube([(.60, -.70, 1.12), (.62, -.66, 1.95)], lambda t: .005 - .003 * t, black, seg=6)
    # --- cabin: hide this node when the cockpit file is in
    mirror(bucket); box((0, -.47, 1.05), (1.36, .24, .20), black, 'cabin', .04, seg=3); box((.36, -.36, 1.13), (.34, .10, .10), black, 'cabin', .03); box((0, .05, .80), (.17, .70, .20), black, 'cabin', .03); near(lambda: (tube([(0, -.10, .88), (0, -.05, 1.08)], .010, gun, 'cabin'), lathe([(-.03, 0), (-.025, .020), (0, .027), (.025, .018), (.03, 0)], (0, -.05, 1.10), 'z', black, 'cabin', 12)))
    if LOD == 2: return
    M = Matrix.Translation((.36, -.17, 1.16)) @ rot('X', 62); q = (24, 12, 8)[LOD]; tube([M @ Vector((.185 * math.cos(t), .185 * math.sin(t), 0)) for t in [i * 2 * math.pi / q for i in range(q)]], .014, black, 'cabin', 0, 8, True); [tube([M @ Vector((0, 0, -.02)), M @ Vector((.18 * math.cos(t), .18 * math.sin(t), 0))], .012, black, 'cabin', seg=8) for t in (0, math.pi, -math.pi / 2)]; tube([M @ Vector((0, 0, .01)), M @ Vector((0, 0, -.30))], .025, black, 'cabin'); box((0, -.33, 1.70), (.22, .03, .065), black, 'cabin', .015)

# ---------- the mud on the paint ----------
def mud_picture(path, W_=1024, H=512):
    """RGBA, 2.0 m wide (repeats), height z 0.60 to 1.30: caked below, a water line, a thin film, then spatter. Rain has washed runs through it"""
    import cv2
    R = np.random.default_rng(100)
    def nz(fx, fy, octs=6, k=.55):
        o = np.zeros((H, W_)); a = 1
        for i in range(octs):
            x, y = max(1, round(fx * 2 ** i)), max(1, round(fy * 2 ** i))
            if x > W_ or y > H: break
            g = R.random((y + 3, x)); g = np.hstack([g[:, -2:], g, g[:, :2]]); big = cv2.resize(g, (round((x + 4) * W_ / x), round((y + 3) * H / y)), interpolation=cv2.INTER_CUBIC); c = round(2 * W_ / x); o += a * (big[:H, c:c + W_] - .5); a *= k
        return o / o.std()
    z = np.linspace(1.30, .60, H)[:, None] * np.ones((1, W_)); st = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); n, m, f = nz(6, 3), nz(20, 10), nz(90, 45, 4, .7); line = .925 + .012 * nz(4, 1, 4)
    thick = st(.80 - z + .040 * n + .028 * m + .012 * f, -.02, .035); film = st(line - z, -.004, .010) * (.40 + .10 * m + .06 * f); ring = np.exp(-((z - line + .004) / .0055) ** 2) * (.38 + .16 * m); wash = st(nz(46, 1, 3, .6) + .4 * m, .7, 1.7); film *= 1 - .62 * wash; thick *= 1 - .45 * wash * st(z, .70, .82)
    dots = np.zeros((H, W_), np.float32)
    for _ in range(1700 * W_ // 1024):
        h = .62 + abs(R.normal(0, .20)); x, r = R.integers(W_), R.exponential(.75) + .4
        if h > 1.28: continue
        yy = round((1.30 - h) / .70 * H)
        for q in (x, x - W_, x + W_): cv2.ellipse(dots, (int(q * 8), int(yy * 8)), (int(r * 8), int(r * 8 * R.uniform(1, 2.4))), 0, 0, 360, float(R.uniform(.25, .8)), -1, cv2.LINE_AA, 3)
    a = np.clip(1 - (1 - thick * .97) * (1 - np.clip(film, 0, .8)) * (1 - np.clip(ring, 0, .7)) * (1 - np.clip(dots, 0, 1)), 0, 1); a *= st(z, 1.295, 1.24); t = np.clip(.52 + .13 * m + .13 * f - .20 * thick + .18 * (dots > .3), 0, 1)[..., None]
    c = np.array(SILT[0]) * (1 - t) + np.array(SILT[1]) * 1.12 * t; c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055); im = np.dstack([c[..., ::-1], a]); cv2.imwrite(path, np.clip(im * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 80])
def mud_layer(J):
    """copy the outer painted sheet below 1.28 m, lift it 1.5 mm, lay the mud picture on it from the side or from behind"""
    me = J.data; names = json.loads(J['names']); keep = [names.index(k) for k in ('body', 'door_l', 'door_r', 'tailgate')]; pm = next(i for i, m in enumerate(me.materials) if m.name == 'paint'); nid = np.empty(len(me.polygons), int); me.attributes['nid'].data.foreach_get('value', nid); V, F, U, N, K = [], [], [], [], []
    cn = me.corner_normals
    for p in me.polygons:
        if p.material_index != pm or nid[p.index] not in keep: continue
        c, n = p.center, p.normal; zs = [me.vertices[v].co.z for v in p.vertices]
        if min(zs) > 1.12 or max(zs) > 1.24 or c.y < -.70 or n.z < -.5: continue
        if not ((abs(c.x) > .70 and n.x * c.x > .0) or (c.y > 1.70 and n.y > .0) or (n.z > .3 and (abs(c.x) > .74 or c.y > 1.75))): continue
        side = abs(n.x) > abs(n.y) if max(abs(n.x), abs(n.y)) > .15 else abs(c.x) > .74 and c.y < 1.74; i0 = len(V)
        for li in p.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; q = cn[li].vector; V.append(co + q * .0015); N.append(tuple(q)); U.append(((co.y * math.copysign(1, c.x) + (.37 if c.x > 0 else 1.1)) / 2 if side else (co.x + .6) / 2, (co.z - .60) / .70))
        F.append(tuple(range(i0, len(V)))); K.append(int(nid[p.index]))
    m = bpy.data.meshes.new('mud'); m.from_pydata([tuple(v) for v in V], [], F); MUD = plain('Mud', (.3, .26, .2), .92, 0., .99); m.materials.append(MUD['m']); l = m.uv_layers.new(name=me.uv_layers[0].name); lv = np.array([q for q in U], np.float32).ravel(); l.data.foreach_set('uv', lv); a = m.attributes.new('nid', 'INT', 'FACE'); a.data.foreach_set('value', K); m.shade_smooth(); m.normals_split_custom_set(N)
    o = bpy.data.objects.new('mud', m); bpy.context.scene.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); J.select_set(True); bpy.context.view_layer.objects.active = J; nm = J['names']; bpy.ops.object.join(); J['names'] = nm; print('mud faces', len(F)); return J
def patch(path, pic=None, q=None, orm=None):
    """put the mud picture in (EXT_texture_webp, as the trees do) and press the baked pictures again"""
    import cv2
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; im = {i['bufferView']: k for k, i in enumerate(j['images'])}; out = b''
    for v, d in enumerate(j['bufferViews']):
        x = B[d['byteOffset']:d['byteOffset'] + d['byteLength']]
        if v in im and q:
            a = cv2.imdecode(np.frombuffer(x, np.uint8), 1)
            if im[v] == 2 and orm and a.shape[0] > orm: a = cv2.resize(a, (orm, orm), interpolation=cv2.INTER_AREA)
            x = cv2.imencode('.jpg', a, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()
        d['byteOffset'], d['byteLength'] = len(out), len(x); out += x + b'\0' * (-len(x) % 4)
    m = next((m for m in j['materials'] if m['name'] == 'Mud'), None)
    if m:
        x = open(pic, 'rb').read(); j['bufferViews'].append(dict(buffer=0, byteOffset=len(out), byteLength=len(x))); out += x + b'\0' * (-len(x) % 4); j['images'].append(dict(bufferView=len(j['bufferViews']) - 1, mimeType='image/webp')); j['textures'].append(dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=len(j['images']) - 1)))); m.pop('doubleSided', 0); m['pbrMetallicRoughness'] = dict(baseColorTexture=dict(index=len(j['textures']) - 1), roughnessFactor=.92, metallicFactor=0); m['alphaMode'] = 'BLEND'; j['extensionsUsed'] = j['extensionsRequired'] = ['EXT_texture_webp']
    j['asset']['extras'] = dict(packed=1); j['buffers'][0]['byteLength'] = len(out); t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(out)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(out), 0x004E4942) + out); print(os.path.basename(path), f'{os.path.getsize(path) / 1e3:.0f} KB', flush=True)

# ---------- wheel ----------
def wheel():
    """turns about x; the outside faces +x (turn it half round for the right side). A regular mud-terrain tread: hooked middle blocks in two rows, long and short shoulder blocks that run down the wall"""
    def polar(g):
        s = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, s.inputs[0]); x, y, z = s.outputs; return x, g.m('SQRT', g.m('ADD', g.m('MULTIPLY', y, y), g.m('MULTIPLY', z, z))), g.m('ARCTAN2', z, y)
    band = lambda g, r, a, b, e=.0012: g.m('MULTIPLY', g.step(r, a - e, a + e), g.m('SUBTRACT', 1., g.step(r, b - e, b + e)))
    def tf(g, c, r, me, b):
        x, rad, th = polar(g); n = g.noise(9, 8, .68); f = g.noise(45, 5, .7)
        # moulded wall: two rings, a serrated belt, rows of plain bars (no lettering)
        h = g.m('ADD', g.m('MULTIPLY', band(g, rad, .322, .327), .0022), g.m('MULTIPLY', band(g, rad, .246, .250), .0022)); h = g.m('ADD', h, g.m('MULTIPLY', g.m('MULTIPLY', band(g, rad, .300, .319), g.step(g.m('SINE', g.m('MULTIPLY', th, 110.)), -.3, .3)), .0016)); bars = g.m('MULTIPLY', g.step(g.m('SINE', g.m('MULTIPLY', th, 44.)), -.1, .15), g.step(g.m('SINE', g.m('MULTIPLY', th, 3.)), .05, .1)); h = g.m('ADD', h, g.m('MULTIPLY', g.m('MULTIPLY', band(g, rad, .262, .286), bars), .0018))
        # mud: packed between the blocks, dusty on the wall, rubbed off the block tops
        groove = g.m('SUBTRACT', 1., g.step(rad, .421, .434)); tread = g.step(rad, .345, .400); wall = g.m('SUBTRACT', 1., tread); m = g.m('ADD', g.m('MULTIPLY', g.m('MULTIPLY', groove, tread), g.step(n, .34, .56)), g.m('MULTIPLY', wall, g.m('MULTIPLY', g.step(n, .36, .74), .62)), clamp=True); m = g.m('MAXIMUM', m, g.m('MULTIPLY', g.step(n, .50, .78), .34))
        c = g.mix(g.m('MULTIPLY', g.step(rad, .428, .438), .55), c, (.048, .047, .046)); c = g.mix(m, c, g.mix(f, *SILT)); return c, g.m('ADD', r, g.m('MULTIPLY', m, .08), clamp=True), me, g.m('ADD', h, g.m('MULTIPLY', g.m('MULTIPLY', m, f), .004))
    def rf(g, c, r, me, b):
        x, rad, th = polar(g); n = g.noise(10, 8, .7); m = g.m('MULTIPLY', g.step(g.m('ADD', n, g.m('MULTIPLY', g.step(rad, .10, .19), .10)), .50, .64), .88); return g.mix(m, c, g.mix(g.noise(50, 5, .7), *SILT)), g.m('ADD', g.m('MULTIPLY', r, g.m('SUBTRACT', 1., m)), g.m('MULTIPLY', m, .92)), g.m('MULTIPLY', me, g.m('SUBTRACT', 1., m)), g.m('MULTIPLY', m, .001)
    tyre = surface('tyre', (.020, .020, .021), .86, 0., vary=.2, fn=tf); rim = surface('rim', (.075, .077, .082), .45, .5, chips=.16, fn=rf); ring = surface('ring', (.20, .20, .205), .42, .7, chips=.18, fn=rf); nut = surface('nut', (.40, .39, .38), .4, .9, chips=.15, fn=rf); drum = surface('drum', (.020, .018, .016), .85, .2, fn=rf); w = 'wheel'
    prof = [(-.118, .220), (-.142, .234), (-.160, .275), (-.166, .325), (-.160, .375), (-.142, .405), (-.100, .416), (0, .419), (.100, .416), (.142, .405), (.160, .375), (.166, .325), (.160, .275), (.142, .234), (.118, .220)]
    _lathe(prof if LOD < 2 else [prof[i] for i in (0, 3, 5, 7, 9, 11, 14)], (0, 0, 0), 'x', tyre, w, (60, 36, 18)[LOD], angle=60)
    N = (18, 18, 14)[LOD]; P = 2 * math.pi / N; at = lambda x, r, a: Vector((x, -r * math.sin(a), r * math.cos(a)))
    def shoulder(s, a0, long):
        W0 = .053 if long else .046; xi = .066 if long else .084; path = [(xi, .4395, .417), (.128, .4385, .409), (.160, .418, .385), (.171, .385, .365), (.171, .345 if long else .368, .345 if long else .366)] if LOD < 2 else [(xi, .4395, .417), (.150, .432, .395), (.170, .360, .360)]; V = []; F = []; n = len(path); sk = .016 * s
        for i, (x, r, rb) in enumerate(path):
            wd = W0 * (1 - .12 * i / (n - 1)); q = sk * (1 - (x - xi) / (.171 - xi)); xb = x if i == 0 else min(x, .160)
            V += [at(s * x, r, a0 + (q - wd * .92) / .44), at(s * x, r, a0 + (q + wd * .92) / .44), at(s * (xb - (.006 if i == 0 else 0)), rb - .004, a0 + (q - wd * 1.08) / .44), at(s * (xb - (.006 if i == 0 else 0)), rb - .004, a0 + (q + wd * 1.08) / .44)]
        for i in range(n - 1): k = 4 * i; F += [(k, k + 1, k + 5, k + 4), (k, k + 4, k + 6, k + 2), (k + 1, k + 3, k + 7, k + 5)]
        F += [(0, 2, 3, 1), (4 * n - 4, 4 * n - 3, 4 * n - 1, 4 * n - 2)]; add(mesh(V, F), tyre, w, .0035 if LOD == 0 else 0, 1, angle=32)
    def middle(s, a0):
        poly = [(.006, -.060), (.060, -.040), (.068, .034), (.038, .054), (.033, .018), (.006, .010)]; poly = poly if LOD == 0 else [(.006, -.060), (.064, -.036), (.064, .048), (.006, .012)]; n = len(poly); cx, cs = sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n; V = [at(s * (cx + (x - cx) * .93), .441, a0 + s * (cs + (y - cs) * .95) / .44) for x, y in poly] + [at(s * (cx + (x - cx) * 1.05), .413, a0 + s * (cs + (y - cs) * 1.04) / .44) for x, y in poly]
        add(mesh(V, [tuple(range(n))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]), tyre, w, .003 if LOD == 0 else 0, 1, angle=32)
    for i in range(N):
        shoulder(1, i * P, i % 2 == 0); shoulder(-1, (i + .5) * P, i % 2 == 0)
        if LOD < 2: middle(1, (i + .45) * P); middle(-1, (i + .05) * P)
    # rim: a bolted outer ring, a deep barrel, eight spokes with real gaps and the brake drum behind them
    lathe([(.126, .226), (.143, .223), (.146, .214), (.146, .200), (.140, .193), (.128, .190)], (0, 0, 0), 'x', ring, w, 48, angle=30); lathe([(.130, .192), (.100, .184), (-.03, .180)], (0, 0, 0), 'x', rim, w, 48, angle=40).data.flip_normals(); face_out(lathe([(-.028, .182), (-.028, .130), (.002, .128), (.012, .118), (.012, 0)] if LOD < 2 else [(.0, .182), (.001, 0)], (0, 0, 0), 'x', drum, w, 32))
    near(lambda: lathe([(-.03, .125), (-.105, .150), (-.105, .186), (-.128, .200), (-.130, .224)], (0, 0, 0), 'x', rim, w, 40, angle=30))
    lathe([(.040, .098), (.056, .090), (.062, .078), (.062, .040), (.074, .036)] if LOD < 2 else [(.05, .10), (.07, .03)], (0, 0, 0), 'x', rim, w, 32, angle=30)
    for i in range(8):
        q = rot('X', 45 * i)
        def spoke():
            sec = [(.082, .034, .050), (.120, .024, .054), (.155, .026, .046), (.186, .040, .030)]; loft([[q @ Vector((x - .020, -h * .9, r)), q @ Vector((x, -h, r)), q @ Vector((x + .007, -h * .45, r)), q @ Vector((x + .007, h * .45, r)), q @ Vector((x, h, r)), q @ Vector((x - .020, h * .9, r))] for r, h, x in sec] if LOD == 0 else [[q @ Vector((x - .012, -h, r)), q @ Vector((x + .006, -h * .5, r)), q @ Vector((x + .006, h * .5, r)), q @ Vector((x - .012, h, r))] for r, h, x in (sec[0], sec[1], sec[3])], rim, w, angle=35)
        near(spoke)
    if LOD == 2: face_out(lathe([(.046, .10), (.030, .185)], (0, 0, 0), 'x', rim, w, 32))
    for i in range((5, 5, 0)[LOD]): q = rot('X', 72 * i + 18); _lathe([(0, .012), (.018, .011), (.020, .007), (.020, 0)] if LOD == 0 else [(0, .012), (.018, .010), (.018, 0)], tuple(q @ Vector((.062, 0, .058))), 'x', nut, w, 6)
    lathe([(.058, .034), (.102, .031), (.111, .023), (.112, 0)] if LOD < 2 else [(.06, .034), (.112, 0)], (0, 0, 0), 'x', nut, w, 20)
    for i in range((24, 12, 0)[LOD]): q = rot('X', 360 / (24, 12)[LOD] * i); _lathe([(0, .008), (.007, .007), (.007, 0)], tuple(q @ Vector((.146, 0, .2075))), 'x', nut, w, 6 if LOD == 0 else 5)

def rack():
    """origin = the middle of the roof line; sits on the roof at (0, 1.846, -0.68) of the truck"""
    n = 'roof_rack'; global steel
    f = lambda g, c, r, me, b: (g.mix(g.m('MULTIPLY', g.step(g.noise(7, 7, .7), .50, .70), .55), c, (.20, .175, .14)), r, me, b)
    m = surface('rack', (.034, .035, .037), .5, .4, chips=.18, fn=f); al = surface('slat', (.20, .20, .195), .5, .7, chips=.10, fn=f); k = surface('pad', (.018, .018, .018), .85); g_ = surface('bolt', (.34, .33, .32), .4, .9)
    P = lambda z, a=.64, b=.88: [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)]; sg = (10, 6, 3)[LOD]; T = lambda p, r, fil=.05, s=None, closed=False: _tube(p, r, m, n, fil if LOD < 2 else 0, s or sg, closed, (4, 3, 1)[LOD])
    T(P(.040), .014, .07, closed=True); T(P(.135), .014, .07, closed=True)
    # floor: folded slats lying across two rails
    for y in [-.77 + 1.54 * i / (9, 6, 4)[LOD] for i in range((10, 7, 5)[LOD])]:
        if LOD == 0: loft([[(x, y + a, z) for a, z in ((-.030, .036), (-.030, .050), (-.024, .054), (.024, .054), (.030, .050), (.030, .036), (.026, .036), (.026, .048), (-.026, .048), (-.026, .036))] for x in (-.632, .632)], al, n, cap=True, closed=True); [_cyl((s * .44, y, .055), .008, .006, 'z', g_, n, 6, .001) for s in (-1, 1)]
        else: _box((0, y, .046), (1.264, .058, .014), al, n, 0)
    if LOD < 2: mirror(lambda s: _box((s * .44, 0, .026), (.028, 1.74, .020), m, n, 0))
    ys = (-.60, -.20, .20, .60) if LOD == 0 else (-.45, 0, .45)
    if LOD < 2:
        mirror(lambda s: [T([(s * .64, y, .040), (s * .64, y, .135)], .009, s=(8, 4)[LOD]) for y in ys]); [T([(s * x, y, .040), (s * x, y, .135)], .009, s=(8, 4)[LOD]) for s in (-1, 1) for x in (.22,) for y in (-.88, .88)]
    mirror(lambda s: [(_box((s * .665, y, .014), (.050, .090, .056), m, n, .006 if LOD == 0 else 0, seg=1), LOD == 0 and (_box((s * .665, y, -.011), (.058, .100, .010), k, n, .003, seg=1), _cyl((s * .692, y, .018), .010, .010, 'x', g_, n, 6, .002))) for y in (-.62, 0, .62)])
    # the light bar: a finned housing, six cells behind glass, end brackets
    _box((0, -.905, .095), (.94, .040, .062), m, n, .008 if LOD == 0 else 0); 
    if LOD == 0: [_box((0, -.884, .072 + .011 * i), (.90, .012, .004), m, n, 0) for i in range(5)]; mirror(lambda s: _box((s * .480, -.895, .090), (.010, .050, .080), g_, n, .003, seg=1))
    L = plain('Headlight', (.85, .87, .85), .12)
    for i in range(6 if LOD < 2 else 1):
        x = -.375 + .15 * i
        if LOD == 0: pressed('y', (x, .095), .140, .052, -.925, [(0, -.004), (0, .010), (.004, .012), (.008, .004)], k, n, .008, -1, 2); [_lathe([(-.008, .019), (-.0125, .013), (-.014, 0)], (x + a * .032, -.925, .095), 'y', L, n, 12) for a in (-1, 1)]
        else: _box((x if LOD == 1 else 0, -.929, .095), (.125 if LOD == 1 else .88, .012, .042), L, n, 0)

# ---------- unwrap, bake, write ----------
SCALE = dict(under=.45, floor=.55, gap=.12, silt=.7, seat=.75, seat_cloth=.9, webbing=.7, hook=.9, plastic=.8, drum=.6)
def unwrap(size):
    """join here so picture room can be shared out by what the player looks at: the tail most, the chassis least"""
    names = sorted({o.name.split('.')[0] for o in PARTS})
    for o in PARTS:
        me = o.data; n = len(me.polygons); me.attributes.new('nid', 'INT', 'FACE').data.foreach_set('value', [names.index(o.name.split('.')[0])] * n); mat = me.materials[0].name; b = [Vector(c) for c in o.bound_box]; y0 = min(v.y for v in b); k = SCALE.get(mat, 1.) if MATS[mat]['slot'] else .02
        if 'tailgate' in names: k *= 1.55 if y0 > 1.65 and mat not in ('under', 'gap') else .6 if o.name.startswith('roof') and mat == 'seat' else 1.
        me.attributes.new('uvk', 'FLOAT', 'FACE').data.foreach_set('value', [k] * n)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in PARTS]; bpy.context.view_layer.objects.active = PARTS[0]; bpy.ops.object.join(); J = bpy.context.object
    while J.data.uv_layers: J.data.uv_layers.remove(J.data.uv_layers[0])
    J.data.uv_layers.new(name='UVMap'); ed = lambda m: bpy.ops.object.mode_set(mode=m); ed('EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=.3, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); ed('OBJECT')
    me = J.data; k = np.empty(len(me.polygons), np.float32); me.attributes['uvk'].data.foreach_get('value', k); ls = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', ls); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * np.repeat(k, ls)[:, None]; me.uv_layers[0].data.foreach_set('uv', uv.ravel()); ed('EDIT'); bpy.ops.uv.pack_islands(margin=2.5 / size, rotate=True, shape_method='AABB'); ed('OBJECT'); return J, names
def bake_joined(stem, size, ao):
    J, names = unwrap(size); nid = np.empty(len(J.data.polygons), int); J.data.attributes['nid'].data.foreach_get('value', nid); J.data.attributes.remove(J.data.attributes['nid']); J.data.attributes.remove(J.data.attributes['uvk']); J = bake([J], stem, size, ao_dist=ao, uv=False, margin=4); J.data.attributes['nid'].data.foreach_set('value', nid); J['names'] = json.dumps(names); return J
PIV = {'door_l': (.75, -.50, .72), 'door_r': (-.75, -.50, .72), 'tailgate': (0, 1.748, .72), 'hood': (0, -.64, 1.13)}
FILE = dict(wheel='offroad_wheel', body='offroad_body', rack='offroad_roof_rack'); SIZE = dict(wheel=(1024, 512, 256), body=(2048, 1024, 512), rack=(512, 256, 128)); TAG = ('', '_mid', '_far')
if __name__ == '__main__':
    OUT = sys.argv[1]; A = sys.argv[2:]
    if '--index' in A:
        shelf = A[-1]; f = shelf + '/index.json'; j = json.load(open(f, encoding='utf8'))
        for nm, i in json.load(open(W + '/info_truck.json')).items(): j['categories']['vehicles']['items'][nm].update(i)
        open(f, 'w', encoding='utf8').write(json.dumps(j, ensure_ascii=False, indent=1)); sys.exit()
    count = '--count' in A; ks = [a for a in A if a in FILE] or list(FILE); ls = [int(a) for a in A if a.isdigit()] or [0, 1, 2]; f = W + '/info_truck.json'
    for nm in ks:
        for LOD in ls:
            reset(); mats(); globals()[nm](); print(nm, LOD, 'tris', sum(tri(o.data) for o in PARTS), flush=True)
            if count:
                c = {}
                for o in PARTS: q = (o.name.split('.')[0], o.data.materials[0].name); c[q] = c.get(q, 0) + tri(o.data)
                print(sorted(c.items(), key=lambda x: -x[1])[:14]); continue
            s = SIZE[nm][LOD]; stem = FILE[nm] + TAG[LOD]; J = bake_joined(stem, s, .35 if nm == 'body' else .15)
            if nm == 'body': mud_picture(f'{W}/mud{LOD}.webp', *((1024, 512), (512, 256), (256, 128))[LOD]); J = mud_layer(J)
            path = f'{OUT}/vehicles/{stem}.glb'; r = write(path, J, stem, pivots=PIV if nm == 'body' else {}, tints={'Paint': YELLOW} if nm == 'body' else {}, double=('Trim', 'Paint') if nm != 'wheel' else ()); patch(path, f'{W}/mud{LOD}.webp', 82 if nm != 'rack' else 78, 1024)
            info = json.load(open(f)) if os.path.exists(f) else {}; info.setdefault(FILE[nm], {}).update({'tris' + TAG[LOD]: r['tris'], **({'size': r['size']} if LOD == 0 else {})}); json.dump(info, open(f, 'w'))
