"""Two worn guns for a hand in front of the eyes: styles/modern/realistic/weapons/worn_carbine.glb and worn_pistol.glb
  python3 tools/firearms_worn.py && python3 tools/bake.py styles/modern/realistic/weapons/worn_*.glb
Same frame as tools/firearms.py (metres, +Z forward, Y up, origin in the fist). Cord, tape and cloth wraps. No marks, no maker's name."""
import math, random
import bpy
from mathutils import Vector
from firearms import Gun, PAINT, side, front, box, ring, pin, arc, octagon, loop, bmesh

PAINT.update({'tape': ((.14, .14, .125), (.23, .23, .21)), 'cord': ((.060, .066, .030), (.12, .12, .065)), 'olive': ((.085, .082, .048), (.15, .145, .09)),
              'wrap': ((.032, .034, .030), (.050, .052, .046)), 'lens': ((.45, .46, .34), (.60, .60, .45)), 'glass': ((.05, .09, .10), (.10, .16, .17))})


def tube(points, r, n=6):
    """a cord along a path"""
    bm = bmesh.new(); P = [Vector(p) for p in points]; rings = []; u = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = d.orthogonal().normalized() if u is None else (u - d * u.dot(d)).normalized(); v = d.cross(u)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * r) for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); return bm


def around(y, hx, hy, z, lean=0, cut=.006):
    """a closed path round the barrel: an eight-sided section at z, sliding `lean` along as it goes round"""
    o = octagon(hx, hy, cut); o = o + o[:1]; return [(x, y + v, z + lean * (v / hy)) for x, v in o]


def lanyard(g, x, y, z, s=1):
    g.add(tube([(x, y, z), (x + s * .004, y - .008, z - .003), (x + s * .005, y - .022, z + .001), (x + s * .004, y - .034, z - .002)], .0016), 'cord', 0)
    g.add(tube([(x + s * .001, y - .012, z), (x + s * .008, y - .014, z), (x + s * .008, y - .020, z), (x + s * .001, y - .018, z), (x + s * .001, y - .012, z)], .0018), 'cord', 0)


def carbine():
    g = Gun(); Y = .078; rnd = random.Random(430)
    g.add(side([(-.018, .040), (-.024, .020), (-.028, -.005), (-.042, -.054), (-.008, -.060), (.004, -.024), (.012, -.014), (.008, -.004), (.012, .022), (.020, .040)], .0128), 'polymer', .0045, 3)
    for s in (-1, 1):
        for i in range(9): y = .012 - i * .0068; z = -.008 + .27 * y; g.add(side([(z - .012, y - .0011), (z + .009, y - .0011), (z + .009, y + .0011), (z - .012, y + .0011)], .0006, x=s * .0130), 'rubber', 0)
    # lower and upper
    g.add(side([(-.058, .036), (.040, .036), (.046, .020), (.048, .002), (.120, -.002), (.124, .036), (.134, .040), (.134, .062), (-.058, .062)], .0118), 'frame', .0016)
    g.add(front(octagon(.0148, .0185, .006), -.058, .140, y=.0795), 'frame', .0010, 2, [box(-.03, -.0100, .070, .087, .046, .100)])
    g.add(box(-.0112, .0, .0715, .0855, .047, .099), 'steel', .0006, 1); g.add(side([(.043, .064), (.103, .064), (.103, .0690), (.043, .0690)], .0022, x=-.0158), 'steel', .0006, 1)
    g.add(side([(-.030, .078), (-.006, .074), (.002, .088), (-.022, .090)], .0030, x=-.0165), 'frame', .0010, 1)
    for i in range(29): z = -.054 + i * .0100; g.add(box(-.0105, .0105, .1006, .1042, z, z + .0052), 'frame', .0005, 1)
    g.add(box(-.0082, .0082, .0965, .1012, -.056, .372), 'frame', .0006, 1)
    # railed handguard with round holes, teeth above and below
    holes = [pin(-.05, .05, Y - .002, .160 + i * .0215, .0062, 10) for i in range(10)]
    g.add(front(octagon(.0215, .0230, .0085), .140, .368, y=Y - .002), 'frame', .0012, 1, holes); g.add(front(ring(.0165, 14), .146, .3685, y=Y), 'hole', 0)
    for i in range(22):
        z = .150 + i * .0098; g.add(box(-.0095, .0095, Y - .0295, Y - .0240, z, z + .0052), 'frame', .0005, 1)
        if z > .365: continue
        g.add(box(-.0085, .0085, .1006, .1040, z, z + .0052), 'frame', .0005, 1)
    # two bands of tape, and cord wound crosswise between them
    for z0, z1 in ((.150, .178), (.318, .345)): g.add(front(octagon(.0232, .0262, .0090), z0, z1, y=Y), 'tape', .0015, 1)
    for i in range(9):
        z = .196 + i * .0128; g.add(tube(around(Y, .0232, .0265, z + rnd.uniform(-.002, .002), .011 * (-1) ** i, .008), .0021, 5), 'cord', 0)
    for z in (.190, .312): g.add(tube(around(Y, .0232, .0265, z, 0, .008), .0024, 5), 'cord', 0)
    # upright grip under the handguard, taped
    g.add(box(-.0115, .0115, .040, .050, .236, .286), 'frame', .0012)
    g.add(side([(.245, .042), (.277, .042), (.275, -.040), (.247, -.040)], .0145), 'polymer', .0085, 3)
    for i, (y, t) in enumerate(((.012, .0036), (-.004, -.0030), (-.019, .0020))):
        g.add(side([(.244, y - .006 - t), (.278, y - .006 + t), (.278, y + .006 + t), (.244, y + .006 - t)], .0153), 'olive', .0050, 2)
    g.add(box(-.0150, .0150, -.047, -.040, .244, .278), 'polymer', .0030)
    # barrel, gas block with a tall front sight, muzzle
    g.add(front(ring(.0088, 16), .360, .520, y=Y), 'steel', .0006, 1)
    for z0, z1, r in ((.370, .384, .0125), (.398, .430, .0120), (.505, .517, .0105)): g.add(front(ring(r, 16), z0, z1, y=Y), 'steel', .0010, 1)
    g.add(side([(.392, Y + .004), (.436, Y + .004), (.418, .134), (.404, .134)], .0046), 'steel', .0010, 1, [side([(.402, .097), (.424, .097), (.414, .121), (.408, .121)], .02)])
    for s in (-1, 1): g.add(side([(.402, .128), (.420, .128), (.418, .143), (.406, .143)], .0012, x=s * .0062), 'steel', .0004, 1)
    g.add(box(-.0010, .0010, .133, .1405, .4100, .4125), 'steel', 0); g.add(pin(-.008, .008, Y - .014, .414, .0032), 'steel', .0004, 1)
    slots = [box(-.02, .02, Y - .0014, Y + .0014, .534, .556), box(-.0014, .0014, Y - .02, Y + .02, .534, .556)]
    g.add(front(ring(.0110, 16), .516, .566, y=Y), 'steel', .0008, 1, slots + [front(ring(.0058, 12), .53, .60, y=Y)]); g.add(front(ring(.0056, 12), .529, .531, y=Y), 'hole', 0)
    # magazine, curved, taped at its foot
    g.add(side(arc(.330, .010, .282, 180, 210, 9) + arc(.330, .010, .222, 210, 180, 9), .0105), 'magazine', .0016)
    for s in (-1, 1):
        for r in (.266, .238): g.add(side(arc(.330, .010, r + .0022, 183, 201, 7) + arc(.330, .010, r - .0022, 201, 183, 7), .0008, x=s * .0106), 'magazine', .0005, 1)
    g.add(side(arc(.330, .010, .2835, 202, 207.5, 2) + arc(.330, .010, .2205, 207.5, 202, 2), .0116), 'olive', .0010, 1)
    g.add(side(arc(.330, .010, .2850, 209.5, 211.5, 1) + arc(.330, .010, .2190, 211.5, 209.5, 1), .0122), 'polymer', .0010, 1)
    # red dot on the back of the rail, folded rear sight behind it
    g.add(box(-.0125, .0125, .104, .112, -.006, .052), 'frame', .0012); g.add(pin(.010, .017, .108, .010, .0042), 'steel', .0005, 1)
    g.add(box(-.0165, .0165, .111, .143, .022, .040), 'frame', .0030, 2, [box(-.0128, .0128, .1165, .1390, -.1, .1)])
    g.add(box(-.0127, .0127, .1166, .1170, .030, .0305), 'glass', 0); g.add(front(ring(.0009, 8), .0292, .0298, y=.1285), 'hole', 0)
    g.add(box(-.0140, .0140, .111, .1165, -.004, .024), 'frame', .0015)
    g.add(box(-.0110, .0110, .104, .112, -.050, -.020), 'steel', .0012)
    # charging handle, buffer tube, sliding stock with cloth round it
    g.add(box(-.0175, .0175, .0880, .0945, -.0665, -.0560), 'steel', .0012); g.add(front(ring(.0140, 16), -.215, -.056, y=Y), 'frame', .0008, 1); g.add(front(ring(.0185, 16), -.070, -.059, y=Y), 'steel', .0010, 1)
    g.add(front(ring(.0172, 16), -.232, -.110, y=Y), 'polymer', .0012, 1)
    g.add(side([(-.160, .096), (-.300, .096), (-.312, .090), (-.308, -.026), (-.296, -.034), (-.236, .030), (-.182, .050), (-.160, .060)], .0150), 'polymer', .0040, 3, [side([(-.246, .052), (-.288, .052), (-.288, .016), (-.278, .014)], .05)])
    g.add(side([(-.306, .092), (-.320, .090), (-.314, -.032), (-.301, -.031)], .0178), 'rubber', .0025, 2)
    for s in (-1, 1): g.add(side([(-.262, .066), (-.214, .066), (-.214, .072), (-.262, .072)], .0020, x=s * .0160), 'frame', .0006, 1)
    for a, b in ((-.214, -.198), (-.200, -.184)): g.add(front(ring(.0192, 16), a, b, y=Y), 'olive', .0012, 1)
    g.add(tube([(.0194 * math.cos(t / 20 * 2 * math.pi), Y + .0194 * math.sin(t / 20 * 2 * math.pi), -.212 + .024 * t / 20) for t in range(21)], .0022, 5), 'olive', 0)
    # guard, trigger, pins, catch, lanyard
    n = 7; outer = [(.012, .014)] + arc(.034, .012, .0140, -110, -25, n) + [(.0495, .022)]; inner = [(.013, .020)] + arc(.034, .0135, .0115, -110, -25, n) + [(.0460, .022)]
    g.add(loop(outer, inner, .0050), 'frame', .0008, 1); g.add(side([(.021, .040), (.028, .040), (.0285, .030), (.0325, .0165), (.029, .0150), (.0245, .026), (.021, .033)], .0032), 'steel', .0010)
    for z, y in ((.012, .049), (.030, .045), (-.046, .052), (.128, .050)): g.add(pin(-.0128, .0128, y, z, .0034), 'steel', .0004, 1)
    g.add(pin(.0110, .0150, .052, -.012, .0052), 'steel', .0006, 1); g.add(side([(-.013, .0500), (.008, .0505), (.008, .0535), (-.013, .0540)], .0012, x=.0155), 'steel', .0005, 1); g.add(side([(.058, .044), (.070, .040), (.072, .058), (.060, .060)], .0014, x=.0128), 'steel', .0006, 1)
    lanyard(g, .0150, .050, -.050)
    g.save('worn_carbine')


def pistol():
    g = Gun(); rake = lambda y: .27 * y
    grip = [(rake(.034) - .019, .034), (rake(.022) - .024, .022), (rake(.0) - .021, .0), (rake(-.03) - .022, -.03), (rake(-.056) - .025, -.056), (rake(-.056) + .022, -.056), (rake(-.025) + .019, -.025), (rake(.0) + .020, .0), (rake(.02) + .021, .02), (rake(.034) + .024, .034)]
    g.add(side(grip, .0128), 'polymer', .0042, 3)
    for s in (-1, 1):
        g.add(side([(rake(y) + d, y) for y, d in ((.016, -.013), (-.006, -.014), (-.006, .012), (.016, .011))], .0011, x=s * .0130), 'rubber', .0006, 1)
        g.add(pin(min(s * .013, s * .0152), max(s * .013, s * .0152), .020, rake(.02) - .006, .0034), 'steel', .0004, 1)
    # cloth wound round the lower grip, each turn a little askew
    for i, t in enumerate((.0011, -.0009, .0013, -.0011, .0006)):
        y = -.010 - i * .0090
        g.add(side([(rake(y) - .0232, y - .0052 - t), (rake(y) + .0222, y - .0052 + t), (rake(y) + .0222, y + .0052 + t), (rake(y) - .0232, y + .0052 - t)], .0144 + .0003 * (i % 2)), 'wrap', .0022, 2)
    g.add(side([(rake(-.0555) - .027, -.0555), (rake(-.0555) + .024, -.0555), (rake(-.064) + .025, -.0645), (rake(-.064) - .027, -.0645)], .0130), 'magazine', .0012)
    g.add(tube([(0, -.052, rake(-.052) - .023), (0, -.057, rake(-.052) - .031), (0, -.064, rake(-.052) - .030), (0, -.064, rake(-.052) - .022)], .0016), 'steel', 0)
    # frame, rail, tang
    g.add(side([(-.030, .034), (.134, .034), (.134, .041), (.128, .0475), (-.044, .0475), (-.050, .040), (-.036, .032)], .0120), 'frame', .0011)
    top = [(-.0132, 0), (.0132, 0), (.0132, .019), (.0095, .0262), (-.0095, .0262), (-.0132, .019)]
    cuts = [side([(z + i * .0046, .050), (z + i * .0046 + .0024, .050), (z + i * .0046 + .0079, .0705), (z + i * .0046 + .0055, .0705)], .0035, x=s * .0158) for s in (-1, 1) for z, k in ((-.0400, 7), (.092, 6)) for i in range(k)] + [box(-.02, -.002, .0605, .08, .030, .060), front(ring(.0062, 14), .12, .15, y=.0605)]
    g.add(front(top, -.047, .137, y=.048), 'steel', .0010, 2, cuts)
    g.add(box(-.0085, .0062, .0585, .0722, .031, .059), 'steel', .0006, 1)
    # threaded muzzle with a knurled cap
    g.add(front(ring(.0058, 14), .030, .1500, y=.0605), 'steel', .0004, 1, [front(ring(.0044, 14), .11, .17, y=.0605)]); g.add(front(ring(.0045, 14), .110, .114, y=.0605), 'hole', 0)
    for i in range(3): g.add(front(ring(.0064, 14), .1385 + i * .0022, .1396 + i * .0022, y=.0605), 'steel', 0)
    g.add(front(ring(.0079, 20), .1448, .1570, y=.0605), 'frame', .0005, 1, [front(ring(.0048, 14), .13, .17, y=.0605)])
    for k in range(20):
        a = 2 * math.pi * k / 20; g.add(front(ring(.0006, 4), .1455, .1563, x=.0080 * math.cos(a), y=.0605 + .0080 * math.sin(a)), 'steel', 0)
    # light under the barrel, taped on
    g.add(box(-.0110, .0110, .0150, .0345, .056, .132), 'frame', .0030, 2)
    g.add(front(ring(.0132, 18), .112, .146, y=.0185), 'frame', .0014, 2, [front(ring(.0100, 18), .139, .2, y=.0185)]); g.add(front(ring(.0100, 18), .1385, .1392, y=.0185), 'lens', 0); g.add(front(ring(.0034, 10), .1392, .1398, y=.0185), 'white', 0)
    for s in (-1, 1): g.add(pin(min(s * .010, s * .0128), max(s * .010, s * .0128), .0255, .100, .0045), 'steel', .0004, 1)
    g.add(side([(.074, .0135), (.086, .0135), (.090, .0485), (.078, .0485)], .0140), 'wrap', .0012, 1)
    # sights
    g.add(box(-.0088, .0088, .0738, .0806, -.041, -.030), 'steel', .0006, 1, [box(-.0020, .0020, .0762, .09, -.05, -.02)]); g.add(side([(.122, .0738), (.133, .0738), (.131, .0800), (.125, .0800)], .0018), 'steel', .0004, 1)
    for x in (-.0052, .0052): g.add(front(ring(.0011, 8), -.0416, -.0409, x=x, y=.0782), 'white', 0)
    g.add(front(ring(.0010, 8), .1222, .1236, y=.0778), 'white', 0)
    # guard, trigger, levers, hammer
    n = 7; outer = [(.018, .004)] + arc(.052, .017, .0155, -100, -20, n) + [(.070, .036)]; inner = [(.021, .0095)] + arc(.052, .0190, .0112, -100, -20, n) + [(.0655, .036)]
    g.add(loop(outer, inner, .0048), 'frame', .0009, 1); g.add(side([(.0335, .036), (.040, .036), (.0405, .027), (.044, .016), (.0405, .0145), (.0365, .023), (.0335, .030)], .0030), 'steel', .0010)
    for s in (-1, 1):
        g.add(side([(-.022, .0375), (.014, .038), (.012, .0435), (-.022, .0425)], .0012, x=s * .0130), 'steel', .0005, 1)
        g.add(pin(min(s * .012, s * .0150), max(s * .012, s * .0150), .0400, .048, .0033), 'steel', .0004, 1); g.add(pin(min(s * .012, s * .0145), max(s * .012, s * .0145), .026, .019, .0032), 'polymer', .0005, 1)
    g.add(side([(-.048, .050), (-.053, .058), (-.061, .070), (-.056, .0735), (-.050, .068), (-.046, .060)], .0036), 'steel', .0012, 1)
    g.save('worn_pistol')


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); carbine(); pistol()
