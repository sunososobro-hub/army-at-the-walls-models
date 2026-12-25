"""Things carried in the truck.  python3 tools/offroad/gear.py <out folder> [name] [--look]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
OUT = sys.argv[1]; ONLY = next((a for a in sys.argv[2:] if not a.startswith('-')), None); LOOK = '--look' in sys.argv

def crate_tool():
    """hard plastic box, lid opens at the back"""
    m = surface('orange', (.66, .085, .018), .48, 0., mud=.55, mudz=(-.05, .30), vary=.2, fn=lambda g, c, r, me, b: (g.mix(g.m('MULTIPLY', g.step(g.noise(30, 8, .75, stretch=(1, .15, 1)), .60, .68), .35), c, (.80, .42, .30)), r, me, b)); k = surface('blackp', (.02, .02, .021), .6, 0., mud=.4, mudz=(-.05, .3))
    n = 'crate_tool'; box((0, 0, .135), (.56, .36, .25), m, n, .022, r=rot('X', 180), taper=(.94, .92), seg=3); box((0, 0, .248), (.585, .385, .026), m, n, .008)
    for x in (-.2, -.1, 0, .1, .2): mirror(lambda s: box((x, s * .176, .125), (.026, .016, .19), m, n, .005, r=rot('X', s * 3)))
    mirror(lambda s: [box((s * .272, y, .125), (.016, .024, .19), m, n, .005, r=rot('Y', -s * 3)) for y in (-.10, .10)]); mirror(lambda s: [tube([(s * .292, -.07, .20), (s * .325, -.06, .19), (s * .325, .06, .19), (s * .292, .07, .20)], .010, k, n, .02)])
    l = 'lid'; box((0, 0, .285), (.590, .390, .045), m, l, .014, seg=3); box((0, 0, .309), (.48, .28, .012), m, l, .005); [box((x, 0, .317), (.05, .24, .008), m, l, .003) for x in (-.16, 0, .16)]
    mirror(lambda s: [box((s * .17, -.200, .262), (.07, .018, .075), k, l, .005), box((s * .17, -.210, .245), (.05, .012, .022), k, l, .004)]); mirror(lambda s: cyl((s * .2, .198, .262), .010, .09, 'x', k, l, 10))
    return {'lid': (0, .198, .262)}, 512
def duffel_bag():
    f = lambda g, c, r, me, b: (g.mix(g.step(g.noise(2.2, 3), .45, .6), c, tuple(.82 * v for v in (.05, .052, .045))), r, me, g.m('ADD', b, g.m('MULTIPLY', g.noise(11, 5, .6, stretch=(1, 2.2, 1.4)), .035)))
    m = surface('canvas', (.060, .064, .050), .88, 0., weave=.0004, mud=.5, mudz=(-.1, .25), fn=f); red = surface('redweb', (.42, .025, .018), .8, 0., weave=.0003, mud=.35, mudz=(-.1, .3)); k = surface('buckle', (.02, .02, .02), .5); n = 'duffel_bag'
    from mathutils import noise as N
    S = []
    for i in range(23):
        t = -1 + i / 11; e = (1 - abs(t) ** 5) ** .5 if abs(t) < 1 else .02; row = []
        for j in range(28):
            a = 2 * math.pi * j / 28; ca, sa = math.cos(a), math.sin(a); y = .165 * e * math.copysign(abs(ca) ** .85, ca); z = .15 + .15 * max(e, .1) * math.copysign(abs(sa) ** .8, sa) * (.86 if sa > 0 else 1) ; z += .022 * math.sin(t * 5 + 1) * (sa > 0) * sa; p = Vector((t * .36, y, max(0, z))); q = N.noise(p * 7) * .016 + N.noise(p * 17) * .006; row.append((p.x, p.y * (1 + q * 5), max(0, p.z + q * (p.z > .02))))
        S.append(row)
    loft(S, m, n, cap=True, closed=True, angle=75)
    def ringat(t): i = (t + 1) * 11; r = S[round(i)]; return [Vector((p[0] + .0, p[1] * 1.03, .15 + (p[2] - .15) * 1.035)) for p in r]
    for t in (-.45, .45): P = ringat(t); loft([[p + Vector((-.022, 0, 0)) for p in P], [p + Vector((.022, 0, 0)) for p in P]], red, n, closed=True)
    for s in (-1, 1): tube([(-.165, s * .07, .275), (-.13, s * .06, .335), (0, s * .045, .355), (.13, s * .06, .335), (.165, s * .07, .275)], .011, red, n, .06, 8)
    top = [Vector((S[i][7][0], 0, S[i][7][2] - .001)) for i in range(2, 21)]; tube(top, .006, k, n, 0, 6); box((0, 0, .352), (.09, .10, .030), red, n, .012); mirror(lambda s: tube([(s * .345, -.03, .19), (s * .385, -.03, .20), (s * .385, .03, .20), (s * .345, .03, .19)], .008, red, n, .02)); return {}, 1024
def radio_mobile():
    """two-way radio on a bracket; the fist mic is its own node, the cord is the game's"""
    m = surface('casebk', (.018, .018, .019), .55, .1, vary=.3); k = surface('knobg', (.07, .07, .072), .45); scr = plain('RadioScreen', (.75, .34, .06), .3, emit=.6); n = 'radio_mobile'
    box((0, 0, .032), (.150, .130, .042), m, n, .005, seg=3); box((0, -.069, .032), (.146, .012, .038), k, n, .004); box((-.018, -.0755, .036), (.062, .003, .022), scr, n, .001); cyl((.050, -.080, .034), .012, .014, 'y', m, n, 20, .002); box((.050, -.088, .042), (.002, .002, .006), scr, n, 0)
    for i in range(4): box((-.042 + .016 * i, -.0765, .018), (.012, .005, .006), m, n, .001)
    for i in range(3): box((-.062, -.0765, .044 - .010 * i), (.012, .005, .006), m, n, .001)
    for i in range(9): box((-.056 + .014 * i, .010, .0545), (.005, .085, .006), m, n, .001)
    mirror(lambda s: prism([(-.03, 0), (.03, 0), (.015, .045), (-.015, .045)], 'x', s * .078, s * .082, k, n, .001)); box((0, 0, .003), (.164, .06, .004), k, n, .001); mirror(lambda s: cyl((s * .086, 0, .034), .009, .010, 'x', m, n, 12))
    c = 'mic'; S = [[Vector((.175, .0, 0)) + Vector((v.x, v.y, z)) for v in fillet([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], .012, 3, True)] for z, w, h in ((.004, .017, .035), (.008, .022, .040), (.022, .024, .043), (.028, .020, .039))]; loft(S, m, c, cap=True, closed=True); [box((.175, .018 - .006 * i, .0285), (.026, .0025, .002), k, c, 0) for i in range(6)]; box((.1505, .005, .016), (.004, .030, .012), k, c, .0015)
    return {'mic': (.175, 0, 0)}, 512
def tow_rope():
    """yellow recovery rope, coiled, soft eyes at both ends"""
    m = surface('rope', (.62, .40, .03), .85, 0., mud=.55, mudz=(-.1, .16), vary=.35, fn=lambda g, c, r, me, b: (c, r, me, g.m('ADD', b, g.m('MULTIPLY', g.noise(160, 2), .0016)))); b = surface('sleeve', (.03, .03, .03), .8, 0., weave=.0003); n = 'tow_rope'; import random; R = random.Random(4)
    P = []
    for i in range(7 * 26): t = i / 26; a = 2 * math.pi * t; k = 1 + .05 * math.sin(3 * a + t) + R.uniform(-.004, .004); lay = int(t) % 3; r = (.20 - .034 * lay) * k + .010 * math.sin(t * 5); P.append(Vector((1.25 * r * math.cos(a), r * math.sin(a), .017 + .024 * (t / 3 // 1) + .010 * (t % 1) * (t > 3) + .003 * math.sin(a * 2 + t))))
    def twist(P, r):
        # three visible strands
        D = []; acc = 0
        for i, p in enumerate(P): acc += (p - P[i - 1]).length if i else 0; D.append(acc)
        Q = [P[0]]; 
        for w in range(3):
            pts = []; steps = int(D[-1] / .0165); j = 0
            for s_ in range(steps):
                d = s_ * .0165
                while j < len(D) - 2 and D[j + 1] < d: j += 1
                p = P[j].lerp(P[j + 1], (d - D[j]) / max(1e-6, D[j + 1] - D[j])); t = (P[j + 1] - P[j]).normalized(); u = t.cross(Vector((0, 0, 1))).normalized(); v = t.cross(u); a = d / .075 * 2 * math.pi + w * 2 * math.pi / 3; pts.append(p + (u * math.cos(a) + v * math.sin(a)) * r * .50)
            tube(pts, r * .62, m, n, 0, 4)
    end = P[-1]; d = (P[-1] - P[-2]).normalized(); tail = [end + d * .03 * i + Vector((.0, 0, -.004 * i)) for i in range(1, 7)]; twist(P + tail, .0145)
    def eye(c, dr):
        s = dr.cross(Vector((0, 0, 1))).normalized(); L = [c, c + dr * .05 + s * .035, c + dr * .13 + s * .045, c + dr * .19, c + dr * .13 - s * .045, c + dr * .05 - s * .035, c]; tube(L, .013, b, n, .04, 9)
        tube([c - dr * .10, c + dr * .01], .021, b, n, seg=10)
    eye(tail[-1], d); d0 = (P[0] - P[1]).normalized(); eye(P[0] + Vector((0, 0, .0)), d0)
    for a in (.6, 2.7): c, s = math.cos(a), math.sin(a); ring = [Vector((c * (r0 * 1.25), s * r0, z)) for r0, z in ((.112, .004), (.112, .078), (.232, .078), (.232, .004))]; tube(ring, .009, b, n, .03, 6, True)
    return {}, 512
ALL = dict(crate_tool=((1.1, -1.2, .8), .18), duffel_bag=((.9, -1.1, .8), .15), radio_mobile=((.18, -.42, .28), .02), tow_rope=((.4, -.8, .75), .03))
if __name__ == '__main__':
    info = {}
    for nm, (e, z) in ALL.items():
        if ONLY and nm != ONLY: continue
        reset(); piv, size = globals()[nm]()
        if LOOK: look(f'{W}/look_{nm}.jpg', e, (.04 if nm == 'radio_mobile' else 0, 0, z), fov=32, size=(700, 520)); print(nm, sum(tri(o.data) for o in PARTS)); continue
        J = bake(list(PARTS), nm, size, ao_dist=.15); P = f'{OUT}/props/{nm}'; a = dict(pivots=piv, double=('Trim',) if nm in ('duffel_bag',) else ()); info[nm] = write(P + '.glb', J, nm, **a); info[nm]['tris_mid'] = write(P + '_mid.glb', J, nm, decimate=.25, **a)['tris']; info[nm].update(pivots={k: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)] for k, v in piv.items()}, nodes=json.loads(J['names'])); json.dump(info, open(f'{W}/info_gear.json', 'w'))
