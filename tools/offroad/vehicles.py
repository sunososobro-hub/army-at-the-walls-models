"""An off-road truck of our own design (no real make, no plate, no badge) and the inside of it seen by the driver.
  python3 tools/offroad/vehicles.py <out folder> [body|wheel|rack|cockpit] [--look]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
OUT = sys.argv[1]; ONLY = next((a for a in sys.argv[2:] if not a.startswith('-')), None); LOOK = '--look' in sys.argv

def mats():
    global paint, steel, black, rubber, dark, seat, gun, orange, glass, lamp, tail, amber, chrome, rack, floor
    paint = surface('paint', (.80, .80, .78), .42, 0., 'Paint', chips=.60, mud=.85, mudz=(.45, 1.25)); steel = surface('steel_black', (.022, .023, .025), .5, .35, chips=.16, mud=.6, mudz=(.3, 1.0)); black = surface('plastic', (.020, .021, .022), .62, 0., mud=.55, mudz=(.3, 1.1))
    rubber = surface('rubber', (.018, .018, .018), .85, 0., mud=.4, mudz=(.3, 1.)); dark = surface('under', (.03, .027, .024), .8, .2, chips=.5, mud=1., mudz=(.5, 1.3)); seat = surface('seat', (.035, .036, .04), .9, 0., weave=.0003, vary=.3); gun = surface('steel_bare', (.32, .31, .30), .42, .9, chips=.2, mud=.5, mudz=(.3, 1.)); orange = surface('hook', (.62, .10, .02), .5, 0., chips=.35, mud=.35, mudz=(.3, 1.)); floor = surface('floor', (.028, .028, .03), .9, 0., mud=.8, mudz=(.68, .95))
    glass = plain('Glass', (.55, .64, .64), .05, 0., .22); lamp = plain('Headlight', (.85, .87, .85), .12); tail = plain('Taillight', (.33, .012, .010), .22); amber = plain('Indicator', (.75, .22, .02), .25)

ARCH_F, ARCH_R = [(-1.76, .76), (-1.62, .985), (-.80, .985), (-.60, .70)], [(.55, .68), (.73, 1.005), (1.57, 1.005), (1.73, .74)]
def bolts(P, r=.009, d=.008, axis='x', m=None, node='body'):
    for p in P: cyl(p, r, d, axis, m or gun, node, 6, .001)

def body():
    # --- chassis
    mirror(lambda s: box((s * .40, 0, .56), (.09, 3.5, .12), dark))
    for y in (-1.72, -.45, .5, 1.72): box((0, y, .56), (.8, .08, .09), dark)
    for y in (-1.2, 1.15):
        cyl((0, y, .44), .042, 1.30, 'x', dark, seg=12); lathe([(-.15, .05), (-.10, .12), (-.04, .155), (.04, .155), (.10, .12), (.15, .05)], (.14 if y < 0 else 0, y, .44), 'x', dark, seg=16); cyl((.14 if y < 0 else 0, y + (-.15 if y < 0 else .15), .44), .105, .05, 'y', dark, seg=14)
        for s in (-1, 1):
            tube([(s * .47, y + .13, .48), (s * .44, y + .19, .92)], .030, steel, seg=10); tube([(s * .47, y + .13, .48), (s * .455, y + .16, .72)], .040, orange, seg=12)
            tube([(s * (.42 + .055 * math.cos(t)), y - .02 + .055 * math.sin(t), .50 + .30 * t / (2 * math.pi * 6)) for t in [i * math.pi / 5 for i in range(61)]], .009, dark, fil=0, seg=5); tube([(s * .45, y, .42), (s * .36, y + (.75 if y < 0 else -.75), .55)], .024, dark, seg=8)
    tube([(.1, -1.0, .47), (0, -.1, .58), (0, .2, .58), (0, 1.0, .47)], .030, dark, fil=0, seg=10); box((0, .05, .58), (.34, .62, .16), dark, bev=.04); cyl((-.22, 1.0, .60), .085, .55, 'y', dark, seg=14, bev=.02); tube([(-.22, -.4, .58), (-.22, 1.5, .58), (-.50, 1.70, .60), (-.50, 1.86, .60)], .026, gun, fil=.1)
    # --- tub
    mirror(lambda s: prism([(.50, .66), (.55, .66), (.73, 1.0), (1.57, 1.0), (1.71, .72), (1.75, .72), (1.75, 1.16), (.50, 1.16)], 'x', s * .72, s * .765, paint, bev=.010))
    mirror(lambda s: prism([(-.66, .66), (.52, .66), (.52, .725), (-.505, .725), (-.505, 1.16), (-.66, 1.16)], 'x', s * .70, s * .765, paint, bev=.010))
    mirror(lambda s: tube([(s * .80, -.62, .57), (s * .86, -.50, .56), (s * .86, .42, .56), (s * .80, .54, .57)], .030, steel, fil=.08)); mirror(lambda s: [box((s * .62, y, .57), (.42, .05, .04), steel) for y in (-.4, .3)])
    mirror(lambda s: box((s * .744, 1.12, 1.172), (.075, 1.27, .026), steel, bev=.010)); mirror(lambda s: box((s * .771, 1.13, 1.085), (.014, 1.16, .030), paint, bev=.006))
    mirror(lambda s: prism([(.57, .70), (.75, .995), (1.55, .995), (1.72, .72), (1.72, .68), (.57, .68)], 'x', s * .585, s * .600, dark, bev=0)); mirror(lambda s: box((s * .66, 1.15, 1.003), (.15, .84, .012), dark, bev=0)); mirror(lambda s: box((s * .66, .64, .85), (.15, .012, .36), dark, bev=0, r=rot('X', -29)))
    box((0, .62, .69), (1.45, 2.26, .03), floor); box((0, -.63, .93), (1.40, .05, .52), dark); box((0, .56, .82), (1.44, .04, .28), floor)
    box((0, 1.14, .84), (1.16, 1.18, .02), floor)
    for i in range(7): box((-.45 + i * .15, 1.14, .855), (.035, 1.14, .012), floor, bev=.004)
    # rear corners, lamps, gate surround
    mirror(lambda s: box((s * .645, 1.735, .94), (.235, .05, .44), paint, bev=.012)); box((0, 1.735, .70), (1.10, .05, .05), paint)
    def rl(s):
        box((s * .645, 1.763, 1.0), (.115, .020, .215), rubber, bev=.012); box((s * .645, 1.774, 1.035), (.092, .022, .118), tail, bev=.012, seg=3); box((s * .645, 1.774, .938), (.092, .022, .058), amber, bev=.010); box((s * .645, 1.780, .972), (.092, .012, .006), black, bev=0)
        bolts([(s * .575 + s * .14 * k, 1.762, .78 + .30 * j) for k in (0, 1) for j in (0,)], axis='y')
    mirror(rl); cyl((-.772, 1.38, 1.075), .055, .016, 'x', steel, seg=18); cyl((-.784, 1.38, 1.075), .030, .016, 'x', black, seg=12)
    # --- fenders
    mirror(lambda s: prism(strip(ARCH_F, .020), 'x', s * .53, s * .955, black, bev=.007)); mirror(lambda s: prism(strip(ARCH_R, .020), 'x', s * .755, s * .955, black, bev=.007)); mirror(lambda s: prism([(-1.72, .62), (-.60, .62), (-.60, 1.05), (-1.72, .99)], 'x', s * .53, s * .545, dark, bev=0))
    mirror(lambda s: bolts([(s * .775, y, z) for y, z in ((.62, .84), (.80, 1.045), (1.0, 1.045), (1.2, 1.045), (1.4, 1.045), (1.62, .94))])); mirror(lambda s: box((s * .80, -1.55, 1.015), (.16, .06, .028), amber, bev=.010))
    # --- bonnet
    S = []
    for k in range(9):
        t = k / 8; y = -1.735 + t * 1.10; w = .515 + .125 * t; h = 1.045 + .105 * t ** .8 - .035 * (1 - t) ** 6; row = []
        for i in range(17): u = -1 + i / 8; b = .030 * (1 - u * u) + (.028 if abs(u) < .46 else .014 if abs(u) < .54 else 0) * min(1, t * 9); row.append((w * u, y, h + b - .03))
        S.append([(-w - .012, y, .84)] + [(-w - .010, y, h - .055)] + row + [(w + .010, y, h - .055)] + [(w + .012, y, .84)])
    loft(S, paint, 'hood', angle=28); loft([[(x * .97, y, z - .02) for x, y, z in s] for s in S], dark, 'hood')
    for i in range(18): box((-.34 + i * .04, -.745, 1.158), (.020, .085, .010), rubber, 'hood', .003, r=rot('X', 4)); box((-.34 + i * .04 + .013, -.745, 1.160), (.007, .092, .016), paint, 'hood', .002, r=rot('X', 4))
    mirror(lambda s: [box((s * (.505 + .125 * t), -1.735 + 1.1 * t, .985 + .09 * t), (.030, .05, .10), black, 'hood', .006) for t in (.22, .82)]); tube([(-.20, -1.50, 1.05), (-.17, -1.56, 1.115), (.17, -1.56, 1.115), (.20, -1.50, 1.05)], .013, black, 'hood', .05)
    box((0, -.64, 1.135), (1.30, .10, .045), paint, bev=.010); mirror(lambda s: box((s * .60, -.69, 1.140), (.05, .07, .02), steel))
    # --- face: a wide letterbox with lamps inside it
    prism([(-.56, .72), (.56, .72), (.555, 1.03), (.50, 1.055), (-.50, 1.055), (-.555, 1.03)], 'y', -1.70, -1.735, dark, bev=0)
    box((0, -1.752, 1.035), (1.12, .045, .050), paint, bev=.012); box((0, -1.752, .745), (1.12, .045, .060), paint, bev=.012); mirror(lambda s: box((s * .545, -1.752, .89), (.040, .045, .30), paint, bev=.012))
    for z in (.82, .875, .93, .985): box((0, -1.748, z), (.56, .018, .016), black, bev=.004)
    mirror(lambda s: box((s * .285, -1.750, .892), (.020, .030, .23), black, bev=.005))
    def fl(s):
        box((s * .41, -1.745, .892), (.225, .030, .225), black, bev=.012); lathe([(0, .088), (-.018, .090), (-.026, .080), (-.022, .072)], (s * .41, -1.757, .905), 'y', gun, seg=28); lathe([(-.010, .078), (-.020, .060), (-.025, .030), (-.026, 0)], (s * .41, -1.757, .905), 'y', lamp, seg=28); box((s * .41, -1.768, .797), (.19, .014, .020), amber, bev=.004)
    mirror(fl)
    # --- bumpers, winch, recovery points
    prism([(-.80, .60), (-.70, .53), (.70, .53), (.80, .60), (.78, .69), (-.78, .69)], 'y', -1.99, -1.82, steel, bev=.012); mirror(lambda s: box((s * .40, -1.80, .60), (.10, .14, .11), steel)); tube([(-.34, -1.93, .68), (-.30, -1.94, .90), (.30, -1.94, .90), (.34, -1.93, .68)], .024, steel, fil=.09)
    cyl((0, -1.87, .755), .045, .34, 'x', gun, seg=14); mirror(lambda s: box((s * .22, -1.87, .755), (.10, .13, .13), black, bev=.02)); box((0, -2.0, .745), (.26, .018, .075), gun)
    for k in range(9): lathe([(-.013, .046), (0, .060), (.013, .046)], (-.13 + .032 * k, -1.87, .755), 'x', rubber, seg=12)
    prism([(-.74, .60), (-.66, .54), (.66, .54), (.74, .60), (.74, .68), (-.74, .68)], 'y', 1.80, 1.93, steel, bev=.012); mirror(lambda s: box((s * .40, 1.78, .60), (.10, .12, .10), steel)); box((0, 1.92, .60), (.09, .10, .09), gun, bev=.006)
    def shackle(x, y, d):
        box((x, y + d * .02, .61), (.022, .07, .085), orange); tube([(x - .032, y + d * .05, .625), (x - .040, y + d * .075, .585), (x - .030, y + d * .085, .535), (x + .030, y + d * .085, .535), (x + .040, y + d * .075, .585), (x + .032, y + d * .05, .625)], .012, orange, fil=.03, seg=8); cyl((x, y + d * .05, .625), .011, .11, 'x', gun, seg=8)
    for s in (-1, 1): shackle(s * .52, 1.93, 1); shackle(s * .52, -1.99, -1)
    # --- tailgate (hinge at its foot)
    box((0, 1.748, .935), (1.045, .042, .425), paint, 'tailgate', .010)
    for z in (.765, 1.105): box((0, 1.775, z), (.96, .018, .032), paint, 'tailgate', .008)
    mirror(lambda s: box((s * .464, 1.775, .935), (.032, .018, .36), paint, 'tailgate', .008)); box((0, 1.777, 1.05), (.17, .016, .045), rubber, 'tailgate', .008); box((0, 1.788, 1.058), (.13, .014, .018), black, 'tailgate', .005); box((0, 1.772, .90), (.32, .010, .165), rubber, 'tailgate', .006); mirror(lambda s: box((s * .40, 1.775, .735), (.07, .03, .05), steel, 'tailgate')); tube([(-.50, 1.755, 1.155), (.50, 1.755, 1.155)], .013, steel, 'tailgate')
    # --- windscreen frame, cage, roof
    def ws(u, v, d=0): return (u * (.695 - .045 * v), -.585 + .265 * v - d * .92, 1.165 + .625 * v + d * .39)
    tube([ws(-1, 0), ws(-1, 1), ws(1, 1), ws(1, 0)], .030, paint, 'windshield', .07, closed=True); add(mesh([ws(-.97, .03), ws(.97, .03), ws(.97, .97), ws(-.97, .97)], [(0, 1, 2, 3)]), glass, 'windshield')
    mirror(lambda s: tube([(s * .665, -.30, .70), (s * .66, -.24, 1.765), (s * .66, 1.60, 1.775), (s * .70, 1.70, 1.16)], .022, steel, fil=.09)); mirror(lambda s: tube([(s * .665, .56, .70), (s * .66, .56, 1.77)], .022, steel))
    for y, z in ((-.22, 1.765), (.56, 1.77), (1.58, 1.775)): tube([(-.66, y, z), (.66, y, z)], .022, steel)
    tube([(-.60, .58, .86), (.60, .58, 1.74)], .020, steel); tube([(-.64, 1.60, 1.70), (.52, 1.62, 1.20)], .020, steel)
    S = []
    for y, z in ((-.36, 1.800), (-.28, 1.822), (.4, 1.835), (1.1, 1.835), (1.66, 1.822), (1.74, 1.800)): S.append([(x, y, z + dz) for x, dz in ((-.705, -.045), (-.70, -.012), (-.67, 0), (-.35, .010), (0, .013), (.35, .010), (.67, 0), (.70, -.012), (.705, -.045))])
    loft(S, paint, 'roof'); loft([[(x * .985, y, z - .022) for x, y, z in s] for s in S], seat, 'roof')
    for k in range(5): box((-.4 + .2 * k, .7, 1.846), (.035, 1.6, .012), paint, 'roof', .005)
    mirror(lambda s: loft([[(s * .722, y, z), (s * .745, y, z)] for y, z in ((1.70, 1.17), (1.68, 1.79))], paint)); mirror(lambda s: prism([(1.60, 1.17), (1.735, 1.17), (1.735, 1.79), (1.55, 1.79)], 'x', s * .690, s * .725, paint, bev=.008)); mirror(lambda s: prism([(.515, 1.17), (.60, 1.17), (.60, 1.79), (.515, 1.79)], 'x', s * .690, s * .725, paint, bev=.008)); mirror(lambda s: add(mesh([(s * .708, .59, 1.17), (s * .708, 1.62, 1.17), (s * .702, 1.57, 1.79), (s * .702, .59, 1.79)], [(0, 1, 2, 3)]), glass, 'glass'))
    # --- doors (hinge at the front edge)
    def door(s):
        n = 'door_l' if s > 0 else 'door_r'; box((s * .750, 0, .945), (.045, .985, .43), paint, n, .012); box((s * .776, 0, 1.095), (.012, .90, .030), paint, n, .005); box((s * .776, .01, .83), (.010, .80, .10), paint, n, .005); box((s * .722, 0, .945), (.016, .90, .36), black, n, .006)
        tube([(s * .735, -.485, 1.165), (s * .700, -.285, 1.755), (s * .700, .475, 1.765), (s * .735, .485, 1.165)], .017, black, n, .05, closed=True); add(mesh([(s * .735, -.47, 1.17), (s * .735, .47, 1.17), (s * .702, .465, 1.75), (s * .702, -.275, 1.75)], [(0, 1, 2, 3)]), glass, n)
        box((s * .782, .37, 1.045), (.020, .15, .050), rubber, n, .008); box((s * .796, .37, 1.052), (.014, .12, .020), black, n, .005); [box((s * .785, -.49, z), (.028, .055, .045), steel, n) for z in (.84, 1.06)]
        tube([(s * .77, -.44, 1.13), (s * .88, -.46, 1.20), (s * .90, -.46, 1.27)], .012, black, n, .03); box((s * .905, -.45, 1.31), (.15, .06, .19), black, n, .025, seg=3); box((s * .905, -.417, 1.31), (.125, .006, .165), plain('Mirror', (.75, .78, .80), .06, 1.), n, .002); box((s * .708, .20, 1.03), (.02, .22, .03), rubber, n)
    mirror(door)
    # --- snorkel and aerial, right side
    tube([(-.60, -1.02, 1.03), (-.70, -.98, 1.08), (-.755, -.70, 1.12), (-.765, -.60, 1.20), (-.725, -.36, 1.78), (-.725, -.35, 1.90)], .036, black, fil=.10, seg=12); box((-.725, -.375, 1.945), (.095, .11, .12), black, bev=.03, seg=3); box((-.725, -.433, 1.945), (.070, .008, .085), rubber); tube([(.60, -.70, 1.12), (.62, -.66, 1.95)], lambda t: .005 - .003 * t, black, seg=6)
    # --- cabin: hide this node when the cockpit file is in
    def seatf(s):
        x = s * .345; c = 'cabin'; box((x, .12, .88), (.46, .50, .14), seat, c, .045, seg=3); box((x, .40, 1.17), (.44, .13, .60), seat, c, .05, r=rot('X', -12), seg=3); box((x, .475, 1.56), (.24, .09, .17), seat, c, .04, r=rot('X', -10), seg=3); mirror(lambda q: tube([(x + q * .06, .455, 1.44), (x + q * .06, .47, 1.53)], .007, gun, c)); mirror(lambda q: box((x + q * .19, .37, 1.15), (.07, .15, .50), seat, c, .03, r=rot('X', -12))); box((x, .12, .77), (.36, .42, .10), black, c)
    mirror(seatf); box((0, -.47, 1.05), (1.36, .24, .20), black, 'cabin', .04, seg=3); box((.36, -.36, 1.13), (.34, .10, .10), black, 'cabin', .03); box((0, .05, .80), (.17, .70, .20), black, 'cabin', .03); tube([(0, -.10, .88), (0, -.05, 1.08)], .010, gun, 'cabin'); lathe([(-.03, 0), (-.025, .020), (0, .027), (.025, .018), (.03, 0)], (0, -.05, 1.10), 'z', black, 'cabin', 12)
    M = Matrix.Translation((.36, -.17, 1.16)) @ rot('X', 62); tube([M @ Vector((.185 * math.cos(t), .185 * math.sin(t), 0)) for t in [i * math.pi / 14 for i in range(28)]], .014, black, 'cabin', 0, 8, True); [tube([M @ Vector((0, 0, -.02)), M @ Vector((.18 * math.cos(t), .18 * math.sin(t), 0))], .012, black, 'cabin', seg=8) for t in (0, math.pi, -math.pi / 2)]; tube([M @ Vector((0, 0, .01)), M @ Vector((0, 0, -.30))], .025, black, 'cabin'); box((0, -.33, 1.70), (.22, .03, .065), black, 'cabin', .015)

def wheel():
    """turns about x; the outside faces +x (turn it half round for the right side)"""
    R, H = .44, .155
    tyre = surface('tyre', (.017, .017, .018), .88, 0., mud=.85, mudz=(-9, -8), vary=.3, fn=lambda g, c, r, me, b: (g.mix(g.m('MULTIPLY', g.step(g.noise(7, 8, .7), .47, .72), .55), c, (.20, .17, .13)), r, me, b)); rim = surface('rim', (.05, .05, .053), .5, .5, chips=.28, fn=lambda g, c, r, me, b: (g.mix(g.m('MULTIPLY', g.step(g.noise(6, 8, .7), .52, .75), .6), c, (.20, .17, .13)), r, me, b)); nut = surface('nut', (.42, .41, .40), .4, .9, chips=.15)
    lathe([(-.115, .222), (-.140, .235), (-.158, .275), (-.165, .330), (-.158, .385), (-.140, .412), (-.100, .420), (.100, .420), (.140, .412), (.158, .385), (.165, .330), (.158, .275), (.140, .235), (.115, .222)], (0, 0, 0), 'x', tyre, 'wheel', 56, angle=50)
    N = 20
    for i in range(N):
        a = 360 / N * i; M = lambda da: rot('X', a + da)
        for s in (-1, 1):
            q = M(4.5 * (s > 0)); box(q @ Vector((s * .118, 0, .427)), (.075, .080 if i % 2 else .096, .034), tyre, 'wheel', .004, r=q @ rot('Z', s * 10), taper=(.93, .90), seg=1); box(q @ Vector((s * .157, 0, .396)), (.020, .070 if i % 2 else .086, .062), tyre, 'wheel', .004, r=q @ rot('Y', s * 14), seg=1)
            q = M(9 + 4.5 * (s > 0)); box(q @ Vector((s * .040, 0, .428)), (.066, .074, .032), tyre, 'wheel', .004, r=q @ rot('Z', -s * 24), taper=(.92, .90), seg=1)
    for s in (-1, 1):
        for i in range(40): q = rot('X', 9 * i); box(q @ Vector((s * .163, 0, .352)), (.006, .010, .030), tyre, 'wheel', 0, r=q)
    lathe([(.128, .224), (.140, .220), (.140, .196), (.126, .190), (.060, .182), (-.10, .182), (-.125, .205), (-.128, .222)], (0, 0, 0), 'x', rim, 'wheel', 40, angle=30); lathe([(.030, .184), (.040, .165), (.055, .150), (.058, .085), (.075, .070), (.075, 0)], (0, 0, 0), 'x', rim, 'wheel', 40, angle=30)
    for i in range(8): q = rot('X', 45 * i); box(q @ Vector((.0535, 0, .118)), (.012, .046, .050), surface('hole', (.004, .004, .004), .95), 'wheel', .010, r=q); q = rot('X', 45 * i + 22.5); box(q @ Vector((.054, 0, .122)), (.020, .020, .075), rim, 'wheel', .006, r=q)
    for i in range(5): q = rot('X', 72 * i); cyl(q @ Vector((.078, 0, .050)), .011, .022, 'x', nut, 'wheel', 6, .002)
    lathe([(.07, .032), (.105, .030), (.112, .022), (.112, 0)], (0, 0, 0), 'x', nut, 'wheel', 16)
    for i in range(20): q = rot('X', 18 * i); cyl(q @ Vector((.142, 0, .208)), .007, .010, 'x', nut, 'wheel', 6, .001)
    lathe([(-.06, 0), (-.06, .15), (-.075, .15), (-.075, 0)], (0, 0, 0), 'x', nut, 'wheel', 24)

def rack():
    """origin = the middle of the roof line; sits on the roof at (0, 1.846, -0.68) of the truck"""
    n = 'roof_rack'; m = surface('rack', (.020, .021, .023), .55, .4, chips=.24)
    P = lambda z, a=.64, b=.88: [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)]
    tube(P(.045), .014, m, n, .07, closed=True); tube(P(.135), .014, m, n, .07, closed=True)
    for y in (-.62, -.31, 0, .31, .62): box((0, y, .045), (1.27, .040, .014), m, n, .004)
    for x in (-.3, .3): box((x, 0, .040), (.022, 1.74, .012), m, n, .003)
    for y in (-.75, -.25, .25, .75): mirror(lambda s: tube([(s * .64, y, .045), (s * .64, y, .135)], .009, m, n, seg=8))
    mirror(lambda s: [tube([(s * x, y, .045), (s * x, y, .135)], .009, m, n, seg=8) for x in (.22,) for y in (-.88, .88)]); mirror(lambda s: [box((s * .665, y, .015), (.05, .09, .06), m, n) for y in (-.62, 0, .62)])
    box((0, -.915, .095), (.94, .045, .062), m, n, .010); 
    for i in range(6): box((-.375 + .15 * i, -.940, .095), (.125, .008, .042), plain('Headlight', (.85, .87, .85), .12), n, .004)

def cockpit():
    """what the driver sees; same origin as offroad_body. Eye about (0.36, 1.50, -0.12) in glTF axes"""
    trim = surface('dash', (.024, .025, .027), .72, 0., vary=.35, fn=lambda g, c, r, me, b: (g.mix(g.m('MULTIPLY', g.step(g.noise(4, 8, .7), .45, .8), .28), c, (.16, .145, .12)), r, me, b)); soft = surface('rub', (.010, .010, .010), .8, 0., vary=.3); cloth = surface('liner', (.035, .036, .036), .95, 0., weave=.0002, vary=.3); met = surface('steel_arm', (.016, .016, .017), .45, .3, chips=.14, vary=.3); knob = surface('knob', (.05, .05, .05), .5)
    def ws(u, v, d=0): return Vector((u * (.695 - .045 * v), -.585 + .265 * v + d * .92, 1.165 + .625 * v - d * .39))      # d: into the cabin
    ring = lambda a, z0, z1, r, d: [ws(p.x, p.y, d) for p in fillet([(-a, z0, 0), (a, z0, 0), (a, z1, 0), (-a, z1, 0)], r, 6, True)]
    # frame round the glass: rubber seal, then a deep surround
    A, B, C, D = ring(.955, .035, .955, .10, -.012), ring(.93, .055, .935, .10, 0), ring(.93, .055, .935, .10, .022), ring(1.0, -.02, 1.01, .06, .045); E_ = ring(1.045, -.06, 1.06, .04, .02)
    loft([A, B, C], soft, 'frame', closed=True, angle=30); loft([C, D, E_], trim, 'frame', closed=True, angle=30)
    add(mesh([tuple(p) for p in B], [tuple(range(len(B)))]), glass, 'glass')
    mirror(lambda s: tube([ws(s * 1.03, -.05, .05), ws(s * 1.03, 1.03, .05), (s * .66, .55, 1.775)], .036, cloth, 'frame', .10, seg=12)); box((0, .10, 1.795), (1.34, .86, .03), cloth, 'frame', .012); tube([(-.62, -.25, 1.755), (.62, -.25, 1.755)], .024, cloth, 'frame')
    mirror(lambda s: box((s * .36, -.17, 1.768), (.42, .15, .020), cloth, 'visor_l' if s > 0 else 'visor_r', .010, r=rot('X', 2), seg=3))
    # dash
    S = []
    for x in [i * .07 - .70 for i in range(21)]:
        e = max(0, abs(x) - .60) * .6; k = .050 * math.exp(-((x - .36) / .20) ** 4); S.append([(x, y, z) for y, z in ((-.60, 1.150), (-.50, 1.158), (-.40, 1.156 + k * .7 - e), (-.335, 1.150 + k - e), (-.300, 1.128 + k - e), (-.290, 1.095 + k * .6), (-.315, 1.060), (-.300, .960), (-.33, .86), (-.42, .80))])
    loft(S, trim, 'dash', angle=40)
    for i in range(34): box((-.56 + .034 * i, -.485, 1.1605), (.022, .040, .006), soft, 'dash', .002)
    for x in (-.58, -.10, .10, .62):
        lathe([(0, .046), (.014, .046), (.016, .038), (.006, .036)], (x, -.300, 1.02), 'y', knob, 'dash', 20); [box((x, -.298, 1.02 + .013 * k), (.066 - abs(k) * .008, .010, .004), soft, 'dash', 0) for k in (-2, -1, 0, 1, 2)]
    box((0, -.300, .925), (.21, .020, .075), knob, 'dash', .006); [cyl((-.065 + .065 * i, -.285, .925), .014, .022, 'y', soft, 'dash', 14) for i in range(3)]; box((-.36, -.302, .99), (.38, .020, .15), trim, 'dash', .012); tube([(-.50, -.31, 1.085), (-.49, -.265, 1.09), (-.23, -.265, 1.09), (-.22, -.31, 1.085)], .013, soft, 'dash', .03)
    face = plain('Gauge', (.012, .012, .014), .3); lit = plain('GaugeLight', (.80, .78, .62), .5, emit=.5)
    for x, r in ((.285, .052), (.435, .052), (.36, .028)):
        q = rot('X', -18); z = 1.128 if r > .04 else 1.150; lathe([(0, r), (.010, r), (.012, r * .92), (.004, r * .90), (.004, 0)], (x, -.297, z), 'y', knob, 'dash', 24); cyl((x, -.291, z), r * .89, .002, 'y', face, 'dash', 24, 0)
        for i in range(11): t = math.radians(220 - 26 * i); box((x + r * .74 * math.cos(t), -.2895, z + r * .74 * math.sin(t)), (r * .16, .001, r * .045), lit, 'dash', 0, r=rot('Y', -math.degrees(t)))
        t = math.radians(150); box((x + r * .3 * math.cos(t), -.289, z + r * .3 * math.sin(t)), (r * .7, .001, r * .05), plain('Needle', (.75, .10, .03), .5, emit=.6), 'dash', 0, r=rot('Y', -math.degrees(t)))
    # steering wheel, turns about its own axis
    M = WHEEL_M; tube([M @ Vector((.19 * math.cos(t), .19 * math.sin(t), 0)) for t in [i * math.pi / 20 for i in range(40)]], .0155, soft, 'steering_wheel', 0, 12, True); [loft([[M @ Vector((d * math.cos(t) + w * k * math.sin(t), d * math.sin(t) - w * k * math.cos(t), z)) for k in (-1, 1)] for d, w, z in ((.03, .030, -.028), (.10, .020, -.020), (.185, .016, -.004))], met, 'steering_wheel') for t in (0, math.pi, -math.pi / 2)]
    lathe([(-.045, .050), (-.020, .054), (-.004, .046), (.002, 0)], (0, 0, 0), 'z', soft, 'steering_wheel', 28); h = PARTS[-1]; h.data.transform(M); tube([M @ Vector((0, 0, -.04)), M @ Vector((0, 0, -.26))], .030, trim, 'dash', seg=14); mirror(lambda s: tube([M @ Vector((0, 0, -.07)), M @ Vector((s * .15, .02, -.05))], .007, knob, 'dash', seg=8))
    # mirror
    p = ws(0, .93, .02); q = Vector((0, -.255, 1.665)); tube([p, q + Vector((0, -.02, .03)), q + Vector((0, -.012, 0))], .008, soft, 'mirror_stalk', .02); box(p, (.05, .02, .04), soft, 'mirror_stalk', .008); r = rot('Z', -14) @ rot('X', -8)
    sh = [[q + r @ Vector((v.x, d, v.y)) for v in fillet([(-.125 * k, -.036 * k, 0), (.125 * k, -.036 * k, 0), (.120 * k, .036 * k, 0), (-.120 * k, .036 * k, 0)], .026, 4, True)] for d, k in ((-.022, .55), (-.014, .92), (.004, 1.), (.012, 1.), (.012, .95))]; loft(sh, soft, 'mirror', closed=True, angle=30); me = mesh([v + r @ Vector((0, -.001, 0)) for v in sh[-1]], [tuple(range(len(sh[-1])))]); add(me, plain('Mirror', (.75, .78, .80), .06, 1.), 'mirror')
    # wipers lie on the glass outside; they turn about the glass normal at their pivots
    for nm, u in (('wiper_l', .62), ('wiper_r', -.28)):
        a = ws(u, .01, -.045); lathe([(-.02, .020), (.004, .020), (.012, .012), (.012, 0)], (0, 0, 0), 'z', met, nm, 14); N_ = Vector((0, -.92, .39)).normalized(); PARTS[-1].data.transform(Matrix.Translation(a) @ N_.to_track_quat('Z', 'Y').to_matrix().to_4x4()); PIV[nm] = tuple(a)
        L = lambda s, d, o=0: ws(u, .05, 0) + (ws(u - s, .02, 0) - ws(u, 0, 0)) + (ws(u, .1, 0) - ws(u, 0, 0)).normalized() * o + N_ * d
        tube([a + N_ * .008, L(.22, .042), L(.40, .036, .012)], lambda t: .010 - .004 * t, met, nm, .05, 8); tube([L(.12, .024, .014), L(.62, .020, .030)], .0045, met, nm, seg=6); tube([L(.12, .010, .014), L(.62, .006, .030)], .0060, soft, nm, seg=6); [tube([L(s, .040, .012), L(s - .12, .024, .014 + .016 * (s - .24) / .5), ], .0035, met, nm, seg=5) for s in (.40, )]; tube([L(.40, .036, .012), L(.52, .022, .027)], .0035, met, nm, seg=5)
WHEEL_M = Matrix.Translation((.36, -.075, 1.115)) @ rot('X', 62); PIV = {}

YELLOW = [.80, .42, .025]
if __name__ == '__main__':
    V = OUT + '/vehicles/'; info = {}
    for nm in ('wheel', 'body', 'rack', 'cockpit'):
        if ONLY and nm != ONLY: continue
        reset(); mats(); globals()[nm]()
        if LOOK:
            for o in PARTS: pass
            if nm == 'body':
                for x in ('paint',): b = MATS[x]; g = b['g']; bs = b['full'].node; src = bs.inputs['Base Color'].links[0].from_socket; g.put(bs.inputs['Base Color'], g.mix(1., src, tuple(YELLOW), 'MULTIPLY'))
            for i, (e, a, f) in enumerate({'body': [((-2.6, 5.2, 2.3), (0, .2, .95), 36), ((3.4, -4.6, 2.1), (0, -.1, .95), 36), ((.2, 6.4, 1.6), (0, 1, 1.05), 24)], 'wheel': [((1.4, -.9, .5), (0, 0, 0), 38), ((-.6, -1.6, .3), (0, 0, 0), 38)], 'rack': [((2, -2.4, 1.6), (0, 0, 0), 40)], 'cockpit': [((.05, .42, 1.52), (.05, -1, 1.40), 74), ((.36, .12, 1.50), (.30, -1, 1.25), 80)]}[nm]): look(f'{W}/look_{nm}{i}.jpg', e, a, fov=f)
            print(nm, sum(tri(o.data) for o in PARTS)); continue
        P = {'body': {'door_l': (.75, -.50, .72), 'door_r': (-.75, -.50, .72), 'tailgate': (0, 1.748, .72), 'hood': (0, -.64, 1.13)}, 'cockpit': {**PIV, 'steering_wheel': tuple(WHEEL_M.translation), 'mirror': (0, -.255, 1.665)}}.get(nm, {}); f = {'wheel': 'offroad_wheel', 'body': 'offroad_body', 'rack': 'offroad_roof_rack', 'cockpit': 'offroad_cockpit'}[nm]
        J = bake(list(PARTS), f, dict(body=2048, cockpit=2048, wheel=1024, rack=512)[nm]); a = dict(pivots=P, tints={'Paint': YELLOW} if nm == 'body' else {}, double=('Trim', 'Paint') if nm != 'wheel' else ()); info[f] = write(V + f + '.glb', J, f, **a); info[f].update(pivots={k: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)] for k, v in P.items()}, nodes=json.loads(J['names']))
        if nm != 'cockpit': info[f]['tris_mid'] = write(V + f + '_mid.glb', J, f, decimate=.22, **a)['tris']; info[f]['tris_far'] = write(V + f + '_far.glb', J, f, decimate=.05, **a)['tris']
        json.dump(info, open(f'{W}/info_{nm}.json', 'w'))
