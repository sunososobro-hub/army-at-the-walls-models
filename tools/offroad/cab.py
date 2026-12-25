"""The driver's place, second version (#99): cockpit in leather-grain plastic, rubber and painted steel, and the two-way radio.
  python3 tools/offroad/cab.py <shelf folder, styles/modern/realistic> [cockpit|radio]
Nodes, pivots, material names and the glass are those of vehicles.py / gear.py; the first version stays there for the record."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import *
import cv2
OUT = sys.argv[1]; ONLY = sys.argv[2] if len(sys.argv) > 2 else None
WHEEL_M = Matrix.Translation((.36, -.075, 1.115)) @ rot('X', 62); EYE = Vector((.36, .21, 1.50)); V3 = Vector

# ---------- surfaces ----------
def xyz(g, v): s = g.n('ShaderNodeSeparateXYZ'); g.L.new(v, s.inputs[0]); return s.outputs
def dusty(k, leather=0., scratch=0., stitch=None, col=(.21, .185, .145)):
    """dust that settles on what faces up and in the corners, pebbled grain, scratches, a sewn seam along x at y = stitch"""
    def fn(g, c, r, me, b):
        p, n = xyz(g, g.pos), xyz(g, g.nrm)
        if leather:
            v = g.n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); v.inputs['Scale'].default_value = 230; q = g.step(v.outputs[0], .02, .28); b = g.m('ADD', b, g.m('MULTIPLY', q, leather)); c = g.mix(g.m('MULTIPLY', g.m('SUBTRACT', 1., q), .45), c, (.006, .006, .006))
        if scratch:
            for st in ((1.5, 60, 60), (60, 2.5, 60)):
                s = g.m('MULTIPLY', g.step(g.noise(3.3, 3, .7, stretch=st), .69, .74), g.step(g.noise(5, 3), .48, .62)); c = g.mix(g.m('MULTIPLY', s, scratch), c, (.20, .20, .195)); b = g.m('SUBTRACT', b, g.m('MULTIPLY', s, .0002))
        if stitch is not None:
            line = lambda y, w: g.step(g.m('ABSOLUTE', g.m('SUBTRACT', p[1], y)), w, w * .6); th = g.m('MULTIPLY', line(stitch, .0017), g.m('GREATER_THAN', g.m('FRACT', g.m('MULTIPLY', p[0], 95.)), .32)); up = g.step(n[2], .3, .5); th = g.m('MULTIPLY', th, up); gr = g.m('MULTIPLY', line(stitch - .007, .0020), up)
            c = g.mix(gr, c, (.004, .004, .004)); c = g.mix(th, c, (.17, .155, .13)); b = g.m('ADD', b, g.m('SUBTRACT', g.m('MULTIPLY', th, .0010), g.m('MULTIPLY', gr, .0016)))
        f = g.m('MULTIPLY', g.step(n[2], .35, .95), g.step(g.m('ADD', g.m('MULTIPLY', g.noise(6, 8, .72), 1.), g.m('MULTIPLY', g.step(p[1], -.40, -.60), .16)), .42, .74)); f = g.m('MULTIPLY', f, k)
        return g.mix(f, c, col), g.m('ADD', r, g.m('MULTIPLY', f, .3), clamp=True), me, b
    return fn
def mats():
    M = {}; s = surface
    M['pad'] = s('pad', (.034, .034, .035), .56, vary=.10, fn=dusty(.24, .0009, .10, -.312)); M['paint'] = s('fascia', (.085, .122, .122), .40, chips=.40, vary=.25, fn=dusty(.5, 0, .35)); M['black'] = s('blackp', (.020, .020, .021), .50, vary=.3, grain=.0002, grain_scale=700, fn=dusty(.45))
    M['rub'] = s('rub', (.012, .012, .012), .86, vary=.3, fn=dusty(.35)); M['foam'] = s('foam', (.030, .030, .031), .95, vary=.3, grain=.0006, grain_scale=330, fn=dusty(.5)); M['cloth'] = s('liner', (.085, .084, .078), .95, weave=.0002, vary=.35)
    M['arm'] = s('steel_arm', (.022, .022, .024), .42, .3, chips=.22, vary=.3); M['bare'] = s('steel_bare', (.24, .235, .23), .46, .85, vary=.3); M['hole'] = s('hole', (.004, .004, .004), .95, vary=.1); M['grip'] = s('grip', (.026, .024, .023), .50, vary=.3, fn=dusty(.25, .0005))
    M['red'] = s('lens_r', (.35, .02, .012), .25); M['green'] = s('lens_g', (.02, .20, .05), .25); M['orange'] = s('knob_o', (.55, .10, .02), .45); return M

# ---------- shapes ----------
def turn(o, at=EYE):
    """open sheets: face the driver"""
    me = o.data
    if sum(p.area * p.normal.dot(at - p.center) for p in me.polygons) < 0: me.flip_normals()
    return o
def cut(o, tools):
    for t in tools: PARTS.remove(t)
    for t in tools:
        m = o.modifiers.new('x', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = t; m.solver = 'EXACT'; m.material_mode = 'TRANSFER'; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='x'); bpy.data.objects.remove(t)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35)); return o
def rr(w, h, r, n=3): return [V3((p.x, p.y)) for p in fillet([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], r, n, True)]
def plate(c, w, h, r, y0, y1, mat, node, lip=0., n=3):
    """rounded plate in the xz plane, front at y1 (towards the driver), front edge chamfered"""
    S = [[V3((c[0] + p.x * k, y, c[1] + p.y * j)) for p in rr(w, h, r, n)] for y, k, j in ((y0, 1, 1), (y1 - lip, 1, 1), (y1, 1 - lip / w, 1 - lip / h))]; o = loft(S, mat, node, closed=True, angle=30); add(mesh(S[-1], [tuple(range(len(S[-1])))]), mat, node); turn(PARTS[-1]); return o
def quad(c, right, up, w, h, mat, node):
    c, a, b = V3(c), V3(right).normalized() * w / 2, V3(up).normalized() * h / 2; return turn(add(mesh([c - a - b, c + a - b, c + a + b, c - a + b], [(0, 1, 2, 3)]), mat, node, smooth=False), c + V3(right).cross(V3(up)))
def screw(c, n, r=.0055, mat=None, node='dash', k=6):
    """pan head, only what shows"""
    n = V3(n).normalized(); a = n.orthogonal().normalized(); b = n.cross(a); P = [[V3(c) + n * d + (a * math.cos(t) + b * math.sin(t)) * r * q for t in [2 * math.pi * i / k for i in range(k)]] for d, q in ((0, 1), (.0022, .92), (.0036, .55))]
    F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(2) for j in range(k)] + [tuple(range(2 * k, 3 * k))]; return turn(add(mesh([p for q in P for p in q], F), mat, node, angle=70), V3(c) + n)
def bar(P, W, T, wide, mat, node):
    """flat bar along P; W, T: half width / half thickness per point; wide: direction of the width"""
    S = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); w = (V3(wide) - d * d.dot(V3(wide))).normalized(); t = d.cross(w); S.append([p + w * W[i] * a + t * T[i] * b for a, b in ((-1, -1), (1, -1), (1, .4), (.6, 1), (-.6, 1), (-1, .4))])
    return loft(S, mat, node, closed=True, cap=True, angle=40)
def text(s, c, h, mat, node, R=(-1, 0, 0), U=(0, 0, 1)):
    k = bpy.data.curves.new('t', 'FONT'); k.body = s; k.size = h * 1.4; k.align_x = 'CENTER'; k.align_y = 'CENTER'; k.resolution_u = 2 if h > .006 else 1; o = bpy.data.objects.new('t', k); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o)
    R, U = V3(R), V3(U); N = R.cross(U); me.transform(Matrix.Translation(V3(c)) @ Matrix((R, U, N)).transposed().to_4x4()); return add(me, mat, node, smooth=False)
SEG7 = {c: s for c, s in zip('0123456789', ('abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg'))}
def seg7(s, c, h, mat, node, R=(1, 0, 0), U=(0, 0, 1)):
    R, U = V3(R), V3(U); w = h * .5; t = h * .13; c = V3(c) - R * (w * 1.45 * (len(s) - 1) / 2)
    for i, ch in enumerate(s):
        o = c + R * w * 1.45 * i
        for q in SEG7[ch]: x, y, hor = dict(a=(0, 1, 1), g=(0, 0, 1), d=(0, -1, 1), f=(-1, .5, 0), b=(1, .5, 0), e=(-1, -.5, 0), c=(1, -.5, 0))[q]; quad(o + R * x * w / 2 + U * y * h / 2, R, U, *((w * .8, t) if hor else (t, h * .42)), mat, node)
def ws(u, v, d=0): return V3((u * (.695 - .045 * v), -.585 + .265 * v + d * .92, 1.165 + .625 * v - d * .39))      # on the windscreen; d: into the cabin

# ---------- cockpit ----------
def cockpit():
    M = mats(); PIV = {}; ring = lambda a, z0, z1, r, d: [ws(p.x, p.y, d) for p in fillet([(-a, z0, 0), (a, z0, 0), (a, z1, 0), (-a, z1, 0)], r, 6, True)]
    glass = plain('Glass', (.55, .64, .64), .05, 0., .22)
    # screen surround: rubber seal with a round lip, painted steel frame screwed on
    A, B = ring(.955, .035, .955, .10, -.012), ring(.93, .055, .935, .10, 0); L = [ring(.955 - k, .035 + k * .8, .955 - k * .8, .10, d) for k, d in ((.026, .006), (.018, .016), (.004, .021), (-.012, .017), (-.016, .010))]
    turn(loft([A, B, *L], M['rub'], 'frame', closed=True, angle=60)); C = L[-1]; turn(loft([C, ring(.975, .012, .975, .09, .012), ring(.985, .0, .99, .08, .030), ring(1.0, -.02, 1.01, .06, .045), ring(1.045, -.06, 1.06, .04, .02)], M['paint'], 'frame', closed=True, angle=30))
    add(mesh([tuple(p) for p in B], [tuple(range(len(B)))]), glass, 'glass'); Ng = V3((0, .92, -.39)).normalized()
    # roll cage: painted tube, foam sleeve held by straps
    for s in (-1, 1):
        P = [ws(s * 1.03, -.05, .05), ws(s * 1.03, 1.03, .05), V3((s * .66, .55, 1.775))]; tube(P, .027, M['arm'], 'frame', .10, seg=10, n=3); a, b = P[0].lerp(P[1], .13), P[0].lerp(P[1], .84); d = (b - a).normalized(); u = d.orthogonal().normalized(); v = d.cross(u); l = (b - a).length
        S = [[a + d * l * t + (u * math.cos(q) + v * math.sin(q)) * r for q in [2 * math.pi * i / 12 for i in range(12)]] for t, r in ((0, .028), (0, .034), (.012, .037), (.29, .0375), (.30, .0345), (.335, .0345), (.345, .0375), (.66, .0375), (.67, .0345), (.705, .0345), (.715, .0375), (.988, .037), (1, .034), (1, .028))]; loft(S, M['foam'], 'frame', closed=True, angle=50)
        for t in (.3175, .6875): S = [[a + d * (l * t + z) + (u * math.cos(q) + v * math.sin(q)) * .0362 for q in [2 * math.pi * i / 12 for i in range(12)]] for z in (-.0085, .0085)]; turn(loft(S, M['black'], 'frame', closed=True), a + d * l * t + V3((-s, 1, 0)))
    # headliner with seams, front bar, visors on rods
    for i, (a, b) in enumerate(((-.30, -.035), (-.025, .235), (.245, .505))): prism([(a, 1.81), (a, 1.785), (a + .012, 1.780), (b - .012, 1.780), (b, 1.785), (b, 1.81)], 'x', -.67, .67, M['cloth'], 'frame', 0)
    tube([(-.62, -.25, 1.755), (.62, -.25, 1.755)], .022, M['arm'], 'frame', seg=12); [screw((x, -.17, 1.780), (0, 0, -1), .010, M['black'], 'frame', 8) for x in (-.62, 0, .62)]
    for s, nm in ((1, 'visor_l'), (-1, 'visor_r')):
        o = [[V3((s * .36 + p.x * k, -.17 + p.y * j, z)) for p in rr(.21, .075, .028)] for z, k, j in ((1.776, .97, .92), (1.768, 1, 1), (1.763, 1, 1), (1.757, .965, .90))]; loft(o, M['grip'], nm, closed=True, cap=True, angle=50); tube([(s * .55, -.236, 1.766), (s * .575, -.236, 1.766), (s * .575, -.236, 1.780)], .005, M['bare'], nm, .008, 6, n=2); box((s * .20, -.236, 1.764), (.040, .018, .020), M['black'], nm, .003, seg=1)
    # dash pad: one moulding with a rolled lip and a hood over the gauges
    S = []
    for x in [i * .035 - .70 for i in range(41)]:
        e = max(0, abs(x) - .60) * .18; k = .050 * math.exp(-((x - .36) / .20) ** 4); S.append([(x, y, z) for y, z in ((-.60, 1.150), (-.50, 1.158), (-.42, 1.157 + k * .45 - e * .5), (-.355, 1.152 + k * .95 - e), (-.312, 1.144 + k * 1.05 - e), (-.290, 1.133 + k * 1.05 - e), (-.281, 1.121 + k * 1.2 - e), (-.283, 1.107 + k * 1.4 - e * .8), (-.296, 1.099 + k * 1.6 - e * .7), (-.33, 1.099 + k * 1.6 - e * .7), (-.60, 1.10))])
    pad = loft(S, M['pad'], 'dash', closed=True, cap=True, angle=50); slots = [(-.625, -.345), (-.325, -.045), (.045, .325), (.345, .625)]
    cut(pad, [box(((a + b) / 2, -.505, 1.150), (b - a, .034, .050), M['hole'], 'dash', 0) for a, b in slots])
    for a, b in slots:
        n = round((b - a) / .0185); [box((a + (b - a) * (i + .5) / n, -.505, 1.1505), (.0045, .034, .013), M['black'], 'dash', 0, r=rot('Y', 18)) for i in range(n)]
        S = [[V3(((a + b) / 2 + p.x, -.505 + p.y, z)) for p in rr((b - a) / 2 + w, .017 + w, .004 + max(w, 0), 1)] for w, z in ((-.0005, 1.150), (-.0005, 1.1605), (.004, 1.1605), (.006, 1.1565))]; turn(loft(S, M['black'], 'dash', closed=True, angle=30))
    # painted steel fascia with real openings
    fas = prism([(-.314, 1.112), (-.300, 1.06), (-.298, .905), (-.302, .880), (-.316, .862), (-.42, .80), (-.42, 1.112)], 'x', -.70, .70, M['paint'], 'dash', 0); vents = (-.58, -.10, .10, .62)
    cut(fas, [cyl((x, -.30, 1.02), .0395, .070, 'y', M['hole'], 'dash', 24, 0) for x in vents] + [box((-.34, -.300, .985), (.372, .030, .152), M['hole'], 'dash', 0)])
    for x in vents:
        lathe([(-.028, .0385), (-.002, .0385), (.004, .0400), (.0085, .0435), (.0065, .0475), (.0, .0490)], (x, -.300, 1.02), 'y', M['black'], 'dash', 20); turn(PARTS[-1], V3((x, .3, 1.02)))
        for k in range(-2, 3): w = 2 * math.sqrt(.0375 ** 2 - (.0135 * k) ** 2); box((x, -.307, 1.02 + .0135 * k), (w, .015, .0022), M['black'], 'dash', 0, r=rot('X', 26))
        box((x, -.2975, 1.02), (.0040, .0035, .072), M['black'], 'dash', 0); box((x, -.2965, 1.02), (.013, .010, .013), M['rub'], 'dash', .003, seg=1)
    # glove box door, latch, grab bar
    plate((-.34, .985), .1825, .0725, .010, -.310, -.2955, M['paint'], 'dash', .003); plate((-.34, .985), .150, .046, .008, -.2955, -.2935, M['paint'], 'dash', .002, 2); plate((-.34, 1.043), .022, .009, .004, -.2955, -.289, M['bare'], 'dash', .002, 2); cyl((-.34, -.2885, 1.043), .0050, .003, 'y', M['arm'], 'dash', 10, .0008)
    tube([(-.535, -.305, 1.088), (-.530, -.258, 1.088), (-.150, -.258, 1.088), (-.145, -.305, 1.088)], .0085, M['bare'], 'dash', .030, 8, n=3); tube([(-.475, -.258, 1.088), (-.205, -.258, 1.088)], .0140, M['rub'], 'dash', 0, 12); [lathe([(0, .0165), (.004, .0165), (.006, .010)], (x, -.258, 1.088), 'x', M['rub'], 'dash', 12) for x in (-.475, -.211)]; [box((x, -.303, 1.086), (.030, .006, .026), M['arm'], 'dash', .002, seg=1) for x in (-.535, -.145)]
    # gauge panel under the hood
    gauge = plain('Gauge', (.012, .012, .014), .3); lit = plain('GaugeLight', (.80, .78, .62), .5, emit=.5); ned = plain('Needle', (.75, .10, .03), .5, emit=.6); lens = plain('GaugeGlass', (.60, .68, .70), .04, 0., .10); plate((.36, 1.117), .145, .061, .018, -.330, -.296, M['black'], 'dash', .003)
    R_, U_ = V3((-1, 0, 0)), V3((0, 0, 1))
    def dial(x, z, r, labels, minor, at, unit='', y=-.296):
        sg = 32 if r > .04 else 20; lathe([(.0, r * 1.10), (.007, r * 1.10), (.0105, r * 1.05), (.0105, r * .985), (.007, r * .95), (.0012, r * .93)], (x, y, z), 'y', M['bare'], 'dash', sg); turn(PARTS[-1], V3((x, .3, z)))
        c = V3((x, y, z)); O = V3((0, 1, 0)); D = lambda t: R_ * math.cos(t) + U_ * math.sin(t); an = lambda f: math.radians(222 - 264 * f); add(mesh([c + O * .0014 + D(2 * math.pi * i / sg) * r * .94 for i in range(sg)], [tuple(range(sg))]), gauge, 'dash'); turn(PARTS[-1])
        for i in range(minor + 1): t = an(i / minor); big = i % (minor // (len(labels) - 1)) == 0; quad(c + O * .0019 + D(t) * r * (.80 if big else .84), D(t), D(t + math.pi / 2), r * (.17 if big else .09), r * (.040 if big else .018), lit, 'dash')
        for i, s in enumerate(labels):
            if s: text(s, c + O * .0019 + D(an(i / (len(labels) - 1))) * r * (.50 if len(s) > 2 else .57), r * (.155 if r > .04 else .24), lit, 'dash')
        if unit: text(unit, c + O * .0019 - U_ * r * .50, r * .105, lit, 'dash')
        t = an(at); d, w = D(t), D(t + math.pi / 2); add(mesh([c + O * .0036 + d * r * .78 + w * r * .008, c + O * .0036 + d * r * .78 - w * r * .008, c + O * .0040 - d * r * .08 - w * r * .032, c + O * .0040 - d * r * .08 + w * r * .032], [(0, 1, 2, 3)]), ned, 'dash', smooth=False); turn(PARTS[-1]); lathe([(.0015, r * .13), (.0050, r * .12), (.0062, r * .07), (.0062, 0)], (x, y, z), 'y', M['black'], 'dash', 12)
        S = [[c + O * h + D(2 * math.pi * i / 16) * r * k for i in range(16)] for h, k in ((.0072, .955), (.0090, .60))]; loft(S, lens, 'dash', closed=True); turn(PARTS[-1]); add(mesh(S[-1], [tuple(range(16))]), lens, 'dash'); turn(PARTS[-1])
    dial(.436, 1.121, .049, ('0', '20', '40', '60', '80', '100', '120', '140'), 28, .085, 'km/h'); dial(.284, 1.121, .049, ('0', '1', '2', '3', '4', '5', '6'), 24, .29, 'x1000'); dial(.36, 1.1475, .0225, ('E', '', 'F'), 8, .62); dial(.36, 1.0875, .0225, ('C', '', 'H'), 8, .48)
    for x, m in ((.3275, 'green'), (.3925, 'red')): lathe([(0, .0042), (.002, .0040), (.003, 0)], (x, -.296, 1.070), 'y', M[m], 'dash', 8)
    [screw((x, -.296, z), (0, 1, 0), .0042, M['bare']) for x in (.228, .492) for z in (1.072,)]
    # switch panel: toggles, rockers, a power socket
    plate((0, .925), .115, .034, .006, -.300, -.293, M['black'], 'dash', .002, 2); [screw((x, -.293, z), (0, 1, 0), .0038, M['bare']) for x in (-.107, .107) for z in (.899, .951)]
    for i, x in enumerate((-.082, -.052, -.022)): cyl((x, -.290, .925), .0085, .006, 'y', M['bare'], 'dash', 6, .001); s = (-1, 1, -1)[i]; tube([(x, -.290, .925), (x, -.262, .925 + s * .011)], lambda t: .0026 + .0018 * t, M['bare'], 'dash', 0, 8); quad((x, -.2925, .946), (-1, 0, 0), (0, 0, 1), .014, .0022, lit, 'dash')
    for x, m in ((.014, 'black'), (.040, 'orange')): box((x, -.2925, .925), (.021, .006, .034), M['hole'], 'dash', 0); prism([(-.293, .9095), (-.2835, .9095), (-.2885, .925), (-.2805, .9405), (-.293, .9405)], 'x', x - .009, x + .009, M[m], 'dash', .001, 1); quad((x, -.2925, .946), (-1, 0, 0), (0, 0, 1), .014, .0022, lit, 'dash')
    lathe([(-.012, 0), (-.012, .0105), (.002, .0105), (.004, .0125), (.002, .0155), (-.002, .0155)], (.080, -.291, .925), 'y', M['bare'], 'dash', 16); turn(PARTS[-1], V3((.08, .3, .925)))
    [screw((x, y, z), (0, 1, .05), .0060, M['bare']) for x, y, z in [(x, -.2990, .895) for x in (-.66, -.50, -.18, .16, .32, .48, .66)] + [(x, -.302, 1.070) for x in (-.66, -.04, .18, .54, .675)]]; lathe([(0, .013), (.007, .012), (.009, .009), (.009, .002), (.006, .002)], (.185, -.300, 1.0), 'y', M['bare'], 'dash', 16); box((.185, -.281, 1.0), (.0025, .026, .013), M['bare'], 'dash', 0); box((.185, -.266, .998), (.006, .018, .022), M['black'], 'dash', .002, seg=1)
    # bracket for a radio (the game puts it at x -.02, z .36, height 1.185): folded steel, rubber mat
    X = Matrix.Translation((-.02, -.36, 1.185)) @ rot('Z', 180 + math.degrees(.25)); n0 = len(PARTS); box((.055, -.004, -.0045), (.305, .142, .003), M['arm'], 'dash', .001, seg=1); box((.055, .0655, .003), (.305, .003, .015), M['arm'], 'dash', 0); box((.055, -.004, -.0020), (.292, .128, .003), M['rub'], 'dash', .001, seg=1)
    for x in (-.075, .185): prism([(-.062, -.0055), (-.050, -.0055), (-.042, -.029), (.042, -.029), (.050, -.0055), (.060, -.0055), (.046, -.035), (-.050, -.035)], 'x', x - .012, x + .012, M['arm'], 'dash', 0); [screw((x, y, -.0290), (0, 0, 1), .0055, M['bare']) for y in (-.030, .030)]
    for x in (-.092, .200): [screw((x, y, -.003), (0, 0, 1), .0045, M['bare']) for y in (-.068,)]
    for o in PARTS[n0:]: o.data.transform(X)
    # steering column: shroud in two halves, stalks
    def at(p): return WHEEL_M @ V3(p)
    for sgn, k in ((1, 1.), (-1, .985)):
        S = []
        for z, w, h in ((-.050, .034, .030), (-.062, .044, .038), (-.150, .046, .042), (-.200, .040, .038)): S.append([at((w * k * math.copysign(abs(math.cos(t)) ** .6, math.cos(t)), sgn * h * k * abs(math.sin(t)) ** .6 + sgn * .0006, z)) for t in [math.pi * i / 8 for i in range(9)]])
        o = loft(S, M['black'], 'dash', angle=40); turn(o, at((0, sgn * 9, 0))); add(mesh(S[0], [tuple(range(9))]), M['black'], 'dash'); turn(PARTS[-1], at((0, 0, 9)))
    tube([at((0, 0, -.19)), at((0, 0, -.26))], .030, M['black'], 'dash', seg=14)
    for s, m in ((1, 'black'), (-1, 'black')): P = [at((s * .040, .004, -.085)), at((s * .100, .012, -.078)), at((s * .150, .020, -.050))]; tube(P, lambda t: .0045 + .0012 * t, M['arm'], 'dash', .02, 8, n=2); d = (P[2] - P[1]).normalized(); tube([P[2] - d * .026, P[2] - d * .022, P[2] - d * .002, P[2]], lambda t: .0062 if t in (0, 1) else .0082, M[m], 'dash', 0, 10)
    # steering wheel, turns about its own axis: leather rim, drilled steel spokes, rubber horn pad
    w = 'steering_wheel'; tube([at((.19 * math.cos(t), .19 * math.sin(t), 0)) for t in [i * math.pi / 20 for i in range(40)]], .0155, M['grip'], w, 0, 12, True)
    for t in (0, math.pi, -math.pi / 2):
        Z = WHEEL_M @ Matrix.Rotation(t, 4, 'Z'); F = lambda d, v, z: V3((d, v, z)); S = [[F(d, a * q, z + b * .0016) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for d, q, z in ((.030, .034, -.028), (.075, .024, -.024), (.115, .019, -.018), (.150, .018, -.010), (.180, .024, -.003))]; o = loft(S, M['bare'], w, closed=True, cap=True, angle=25); cut(o, [cyl((d, 0, z), r_, .05, 'z', M['bare'], w, 14, 0) for d, r_, z in ((.088, .0105, -.02), (.117, .0090, -.017), (.142, .0075, -.012))]); o.data.transform(Z)
    lathe([(-.045, .050), (-.020, .056), (-.012, .056), (-.008, .050), (-.006, .044), (-.001, .040), (.0035, .026), (.0045, 0)], (0, 0, 0), 'z', M['rub'], w, 28, angle=45); PARTS[-1].data.transform(WHEEL_M); [screw(at((.0505 * math.cos(t), .0505 * math.sin(t), -.0095)), WHEEL_M.to_3x3() @ V3((0, 0, 1)), .0042, M['bare'], w) for t in [math.radians(30 + 60 * i) for i in range(6)]]
    # mirror: moulded shell, glass set back behind a rounded lip, night lever, ball joint
    q = V3((0, -.255, 1.665)); p = ws(0, .93, .02); r = rot('Z', -14) @ rot('X', -8); m = 'mirror_stalk'; box(p + V3((0, .002, .0)), (.05, .012, .05), M['black'], m, .004, r=rot('X', -23), seg=1); [screw(p + V3((s * .015, .0085, -.004)), Ng, .0040, M['bare'], m) for s in (-1, 1)]; tube([p, q + V3((0, -.030, .034)), q + V3((0, -.016, .004))], .0070, M['arm'], m, .02, 10); lathe([(-.011, .004), (-.007, .010), (0, .0125), (.007, .010), (.011, .004)], q + V3((0, -.024, .010)), 'z', M['arm'], m, 12)
    O2 = rr(.124, .036, .026, 5); sh = [[q + r @ V3((v.x * k, d, v.y * j)) for v in O2] for d, k, j in ((-.026, .42, .38), (-.023, .70, .66), (-.014, .93, .90), (-.002, 1., 1.), (.006, 1., 1.), (.0105, .985, .955), (.0115, .965, .885), (.0095, .945, .82))]; loft(sh, M['black'], 'mirror', closed=True, angle=50); add(mesh(sh[0], [tuple(range(len(sh[0])))]), M['black'], 'mirror'); turn(PARTS[-1], V3((0, -9, 1.7)))
    turn(add(mesh(sh[-1], [tuple(range(len(sh[-1])))]), plain('Mirror', (.75, .78, .80), .06, 1.), 'mirror')); PARTS[-1]['mirror'] = 1; box(q + r @ V3((0, .000, -.0370)), (.022, .010, .008), M['rub'], 'mirror', .002, r=r, seg=1)
    # wipers on the outside of the glass: pressed arm, spring, yokes holding a thin blade
    N_ = -Ng; G_ = (ws(0, 1) - ws(0, 0)).normalized()
    for nm, u in (('wiper_l', .62), ('wiper_r', -.28)):
        a = ws(u, .01, -.045); PIV[nm] = tuple(a); L = lambda s, d, o=0: ws(u, .05, 0) + (ws(u - s, .02, 0) - ws(u, 0, 0)) + G_ * o + N_ * d
        lathe([(-.02, .017), (.000, .017), (.004, .0185), (.010, .0150), (.013, .0080), (.013, 0)], (0, 0, 0), 'z', M['arm'], nm, 14); PARTS[-1].data.transform(Matrix.Translation(a) @ N_.to_track_quat('Z', 'Y').to_matrix().to_4x4())
        P = [a + N_ * .006, L(.09, .030, -.010), L(.12, .036, -.004), L(.24, .042), L(.36, .040, .008), L(.42, .034, .014)]; bar(P, (.0135, .0110, .0095, .0072, .0052, .0045), (.0035, .0050, .0050, .0040, .0028, .0022), G_, M['arm'], nm)
        tube([L(.095, .022, -.008), L(.20, .031, -.002)], .0042, M['bare'], nm, 0, 6)       # spring under the arm
        Q = lambda s: .014 + .016 * (s - .12) / .5; bl = lambda s, d: L(s, d, Q(s)); bar([bl(.22, .020), bl(.30, .029), bl(.39, .033), bl(.48, .029), bl(.56, .020)], (.0035, .0045, .0055, .0045, .0035), (.0018,) * 5, G_, M['arm'], nm)
        for s in (.22, .56): bar([bl(s - .085, .0135), bl(s - .03, .0205), bl(s + .025, .0205), bl(s + .06, .0135)], (.0030, .0040, .0040, .0030), (.0015,) * 4, G_, M['arm'], nm)
        cyl((0, 0, 0), .0048, .016, 'z', M['bare'], nm, 8, .001); PARTS[-1].data.transform(Matrix.Translation(bl(.39, .035)) @ G_.to_track_quat('Z', 'Y').to_matrix().to_4x4())
        bar([bl(.125, .0115), bl(.37, .0125), bl(.62, .0115)], (.0042,) * 3, (.0016,) * 3, G_, M['rub'], nm); bar([bl(.12, .0060), bl(.37, .0070), bl(.62, .0060)], (.0014,) * 3, (.0050,) * 3, G_, M['rub'], nm)
    return PIV

# ---------- radio ----------
def radio(mid):
    """front = -y. The cord is part of the set; the fist mic is its own node"""
    s = surface; m = s('casebk', (.030, .030, .032), .50, .25, vary=.12, grain=.00008, grain_scale=500, fn=dusty(.28, 0, .2)); k = s('knobg', (.075, .076, .078), .50, vary=.1, fn=dusty(.15)); hole = s('hole', (.005, .005, .005), .9); ink = s('ink', (.45, .45, .43), .6); st = s('steel_bare', (.30, .30, .29), .42, .8, vary=.3); dk = s('lcd', (.10, .035, .005), .5); rb = s('rub', (.016, .016, .016), .75, vary=.3); scr = plain('RadioScreen', (.75, .34, .06), .3, emit=.6); n = 'radio_mobile'; sg = 1 if mid else 2
    # die-cast case, the cooling fins are one extrusion
    f = 7 if mid else 9; w = .150 / f; T = [(-.075, .012), (-.075, .050)]
    for i in range(f): x = -.075 + w * i; T += [(x + w * .22, .0578), (x + w * .62, .0578), (x + w * .70, .0495), (x + w * .98, .0495)] if i < f - 1 else [(x + w * .22, .0578), (x + w * .75, .0578), (.075, .050)]
    prism(T + [(.075, .012), (.070, .0095), (-.070, .0095)], 'y', -.060, .062, m, n, 0)
    # moulded front with a window for the screen
    F = lambda a, b, r, y, c=(0, .032): [V3((c[0] + p.x, y, c[1] + p.y)) for p in rr(a, b, r, 1 if mid else 3)]; loft([F(.0755, .0225, .005, -.058), F(.0755, .0225, .005, -.068), F(.0725, .0195, .005, -.0745)], k, n, closed=True, angle=40); turn(add(mesh(F(.0725, .0195, .005, -.0745), [tuple(range(8 if mid else 16))]), k, n), V3((0, -9, .03)))
    c = (-.016, .0365); W = [[V3((c[0] + p.x, y, c[1] + p.y)) for p in rr(a, b, .003, 1)] for a, b, y in ((.0345, .0140, -.0745), (.0335, .0130, -.0762), (.0318, .0113, -.0762), (.0312, .0107, -.0748))]; turn(loft(W, m, n, closed=True, angle=30), V3((c[0], -9, c[1]))); quad((c[0], -.0748, c[1]), (1, 0, 0), (0, 0, 1), .063, .022, scr, n)
    seg7('08', (c[0] + .017, -.0751, c[1] - .001), .0125, dk, n); [quad((c[0] - .026 + .0045 * i, -.0751, c[1] - .0060 + .0011 * i), (1, 0, 0), (0, 0, 1), .0028, .0026 + .0022 * i, dk, n) for i in range(4)]; quad((c[0] - .012, -.0751, c[1] + .0068), (1, 0, 0), (0, 0, 1), .030, .0013, dk, n)
    # knurled volume knob, small channel knob, keys
    kn = 14 if mid else 28; P = [[V3((.0525 + r * q * math.cos(t), y, .0365 + r * q * math.sin(t))) for i, t in enumerate([2 * math.pi * j / kn for j in range(kn)]) for q in (1 if mid or i % 2 else .93,)] for y, r in ((-.0745, .0118), (-.0850, .0112), (-.0868, .0095))]; loft(P, m, n, closed=True, cap=True, angle=40); turn(add(mesh([V3((.0525 + x, -.0870, .0365 + z)) for x, z in ((-.0009, .003), (.0009, .003), (.0009, .009), (-.0009, .009))], [(0, 1, 2, 3)]), ink, n, smooth=False), V3((0, -9, 0)))
    if not mid: lathe([(-.0762, .0138), (-.0762, .0126), (-.0745, .0126)], (.0525, 0, .0365), 'y', hole, n, 20)
    key = lambda x, z, a, b: box((x, -.0755, z), (a, .0042, b), m, n, 0 if mid else .0012, seg=1)
    for i in range(4): key(-.0415 + .0170 * i, .0172, .0130, .0062); quad((-.0415 + .0170 * i, -.07765, .0172), (1, 0, 0), (0, 0, 1), .0055, .0011, ink, n)
    for i in range(3): key(-.0625, .0455 - .0095 * i, .0095, .0062)
    # bracket and thumb screws
    for q in (-1, 1): prism([(-.032, 0), (.032, 0), (.018, .034), (.011, .043), (-.011, .043), (-.018, .034)], 'x', q * .0785, q * .0810, st, n, 0); kk = 8 if mid else 16; S = [[V3((q * x, r * (1 if mid or i % 2 else .9) * math.cos(2 * math.pi * i / kk), .032 + r * (1 if mid or i % 2 else .9) * math.sin(2 * math.pi * i / kk))) for i in range(kk)] for x, r in ((.081, .0090), (.089, .0090), (.0908, .0070))]; loft(S, m, n, closed=True, cap=True, angle=40)
    box((0, 0, .0012), (.162, .064, .0024), st, n, 0); [screw((x, 0, .0024), (0, 0, 1), .005, m, n) for x in (-.045, .045) if not mid]
    # coiled cord from the socket to the mic
    cyl((.0665, -.0775, .0165), .0052, .009, 'y', rb, n, 6 if mid else 12, .0008); C = fillet([(.0665, -.080, .0165), (.074, -.0835, .0105), (.105, -.0800, .0085), (.150, -.0760, .0085), (.170, -.0640, .0095), (.1745, -.0430, .0150)], .012, 3); D = [0]
    for a, b in zip(C, C[1:]): D.append(D[-1] + (b - a).length)
    N = 13 if mid else 20; e = 5 if mid else 9; path = []; lo, hi = .010, D[-1] - .012
    for i in range(N * e + 1):
        d = lo + (hi - lo) * i / (N * e); j = next((j for j in range(len(D) - 1) if D[j + 1] >= d), len(D) - 2); p = C[j].lerp(C[j + 1], (d - D[j]) / (D[j + 1] - D[j])); g = (C[min(j + 2, len(C) - 1)] - C[max(j - 1, 0)]).normalized(); u = g.cross(V3((0, 0, 1))).normalized(); v = u.cross(g); t = 2 * math.pi * i / e; a = .0052 * min(1, min(i, N * e - i) / e); path.append(p + (u * math.cos(t) + v * math.sin(t)) * a)
    tube([C[0]] + path + [C[-1]], .0018, rb, n, 0, 3 if mid else 5, cap=False)
    # fist mic: waisted shell, sound slots, talk key at the side, cord boot
    c = 'mic'; o = V3((.175, 0, 0)); prof = [(-.043, .60), (-.039, .82), (-.015, .84), (.004, .96), (.030, 1.), (.040, .90), (.043, .72)] if not mid else [(-.043, .72), (-.015, .84), (.008, .98), (.035, 1.), (.043, .78)]; sec = [(-1, .30), (-1, -.35), (-.78, -1), (.78, -1), (1, -.35), (1, .30), (.80, .88), (.45, 1), (-.45, 1), (-.80, .88)] if not mid else [(-1, .2), (-.8, -1), (.8, -1), (1, .2), (.72, 1), (-.72, 1)]
    loft([[o + V3((.0240 * a * w_, y, .0165 + .0123 * b * (.72 + .28 * w_))) for a, b in sec] for y, w_ in prof], m, c, closed=True, cap=True, angle=45)
    for i in range(4 if mid else 6): h = .0068 * i if mid else .0048 * i; (quad if mid else box)(*(((.175, .010 + h * .9, .0291), (1, 0, 0), (0, 1, 0), .024 - abs(i - 1.5) * .002, .0026, hole, c) if mid else ((.175, .008 + h, .0288), (.026 - abs(i - 2.5) * .002, .0022, .0012), hole, c, 0)))
    box((.1512, .002, .0170), (.0045, .032, .010), k, c, 0 if mid else .0014, seg=1); cyl((.175, -.0405, .0150), .0045, .005, 'y', rb, c, 6 if mid else 10, .0005); quad((.175, -.018, .0288 if mid else .0287), (1, 0, 0), (0, 1, 0), .014, .0045, ink, c)
    return {'mic': (.175, 0, 0)}

# ---------- atlas and file ----------
DENS = dict(liner=.42, foam=.75, rub=.70, hole=.30, steel_arm=.85, fascia=1.0, pad=1.35, blackp=1.05, grip=.95, steel_bare=1.1)
def build(stem, size, path, piv, quality, ao=.35, orm_half=False, double=()):
    names = sorted({o.name.split('.')[0] for o in PARTS}); s = bpy.context.scene
    for o in PARTS:
        me = o.data; [me.attributes.remove(me.attributes[a]) for a in ('nid', 'dens') if a in me.attributes]; a = me.attributes.new('nid', 'INT', 'FACE'); a.data.foreach_set('value', [names.index(o.name.split('.')[0])] * len(me.polygons))
        while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
        me.uv_layers.new(name='UVMap')
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in PARTS]; bpy.context.view_layer.objects.active = PARTS[0]; bpy.ops.object.join(); J = bpy.context.object; E = bpy.ops.object.mode_set
    E(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=.3, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); E(mode='OBJECT'); me = J.data; uv = me.uv_layers[0].data; flat = {i for i, q in enumerate(me.materials) if not MATS[q.name]['slot']}
    for p in me.polygons:
        k = .02 if p.material_index in flat else DENS.get(me.materials[p.material_index].name, 1.)
        for l in p.loop_indices: uv[l].uv = uv[l].uv * k
    E(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin=2.5 / size, rotate=True, shape_method='AABB'); E(mode='OBJECT')
    J.name = 'joined'; J = bake([J], stem, size, ao_dist=ao, margin=4, uv=False, samples=24, quality=quality); J['names'] = json.dumps(names); me = J.data; uv = me.uv_layers[0].data; mi = next((i for i, q in enumerate(me.materials) if q.name == 'Mirror'), None)
    if mi is not None:                                              # the mirror carries its own picture, laid flat: u to the driver's right
        L = [l for p in me.polygons if p.material_index == mi for l in p.loop_indices]; C = [me.vertices[me.loops[l].vertex_index].co for l in L]; x0, x1, z0, z1 = min(c.x for c in C), max(c.x for c in C), min(c.z for c in C), max(c.z for c in C)
        for l, c in zip(L, C): uv[l].uv = ((x1 - c.x) / (x1 - x0), (c.z - z0) / (z1 - z0))
    if orm_half: f = f'{W}/{stem}_orm.jpg'; cv2.imwrite(f, cv2.resize(cv2.imread(f), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 84])
    return write(path, J, stem, pivots=piv, double=double), names
def rear_view():
    """what the mirror shows: dark cab, rear window, wet valley behind. It tints the reflection, so any sky still works"""
    h, w = 160, 512; y, x = np.mgrid[0:h, 0:w].astype(np.float32); R = np.random.default_rng(5); n = cv2.GaussianBlur(R.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 7); n /= n.std(); f = cv2.GaussianBlur(R.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.6); f /= f.std()
    sky = np.dstack([np.full((h, w), v, np.float32) for v in (.90, .95, .95)]); hill = 62 + 22 * np.abs((x - 250) / 256) * -1 + 7 * np.sin(x / 37) + 4 * np.sin(x / 13 + 1); t = np.clip((y - hill) / 5, 0, 1)[..., None]; G = np.dstack([.42 + .05 * n + .04 * f, .49 + .055 * n + .04 * f, .44 + .05 * n + .04 * f]); fog = np.clip((y - hill) / 60, 0, 1)[..., None]; G = G * (.55 + .45 * fog) + np.array([.62, .68, .67]) * (.45 * (1 - fog)); I = sky * (1 - t) + G * t
    b = np.clip((y - 100 - 2 * np.sin(x / 60)) / 5, 0, 1)[..., None]; I = I * (1 - b) + np.dstack([.52 + .04 * f, .52 + .04 * f, .49 + .04 * f]) * b
    def rrect(x0, y0, x1, y1, r, s=2.5): dx = np.maximum(np.maximum(x0 + r - x, x - x1 + r), 0); dy = np.maximum(np.maximum(y0 + r - y, y - y1 + r), 0); return np.clip((r - np.hypot(dx, dy)) / s + .5, 0, 1)[..., None]
    win = rrect(98, 26, 420, 128, 16); side = np.maximum(rrect(-60, 30, 48, 122, 12), rrect(470, 30, 600, 122, 12)); cab = np.dstack([.060 + .012 * n] * 3) * (1.25 - y / h * .7)[..., None]; I = cab * (1 - np.maximum(win, side)) + I * np.maximum(win, side)
    for cx in (176, 344): s = np.maximum(rrect(cx - 27, 84, cx + 27, 118, 11), rrect(cx - 46, 112, cx + 46, 220, 18)); I = I * (1 - s) + .045 * s          # head rests and seat backs
    for x0, x1 in ((98, 420), (420, 98)): d = np.abs((x - x0) * (128 - 26) / (x1 - x0) + 26 - y); s = (np.clip((3.2 - d) / 1.5, 0, 1)[..., None]) * win; I = I * (1 - s) + .05 * s           # roll cage cross
    I = I * (1 - .10 * np.clip(f, 0, 2)[..., None] * .5); I = np.clip(I, 0, 1); return cv2.imencode('.jpg', (np.clip(I, 0, 1) ** (1 / 1.35) * 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 86])[1].tobytes()
def add_mirror(path, glow=.0):
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; d = rear_view(); j['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=len(d))); B += d + b'\0' * (-len(d) % 4); j['images'].append(dict(bufferView=len(j['bufferViews']) - 1, mimeType='image/jpeg')); j['textures'].append(dict(source=len(j['images']) - 1, sampler=0)); m = next(m for m in j['materials'] if m['name'] == 'Mirror'); t = dict(index=len(j['textures']) - 1); m['pbrMetallicRoughness'].update(baseColorTexture=t, baseColorFactor=[1, 1, 1, 1])
    if glow: m.update(emissiveTexture=t, emissiveFactor=[glow] * 3)
    j['buffers'][0]['byteLength'] = len(B); t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(B)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(B), 0x004E4942) + B)
def note(cat, nm, **k):
    f = OUT + '/index.json'; J = json.load(open(f, encoding='utf8')); J['categories'][cat]['items'][nm].update(k); open(f, 'w', encoding='utf8').write(json.dumps(J, ensure_ascii=False, indent=1) + '\n')
if __name__ == '__main__':
    if ONLY in (None, 'cockpit'):
        reset(); P = {**cockpit(), 'steering_wheel': tuple(WHEEL_M.translation), 'mirror': (0, -.255, 1.665)}; f = OUT + '/vehicles/offroad_cockpit.glb'; i, _ = build('offroad_cockpit', int(os.environ.get('SIZE', 2048)), f, P, 80, orm_half=True, double=('Trim',)); add_mirror(f, float(os.environ.get('GLOW', .30))); note('vehicles', 'offroad_cockpit', **i); print(os.path.getsize(f))
    if ONLY in (None, 'radio'):
        for mid in (0, 1): reset(); P = radio(mid); f = f'{OUT}/props/radio_mobile{"_mid" if mid else ""}.glb'; i, _ = build('radio' + '_mid' * mid, 400 if mid else 768, f, P, 76, ao=.15, orm_half=True); note('props', 'radio_mobile', **({'tris_mid': i['tris']} if mid else i)); print(os.path.getsize(f))
