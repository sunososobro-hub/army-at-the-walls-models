"""Pictures for the freight and the luggage (#283), drawn by code (CC0): weathered pine boards, stitched case panels, and one sheet of stencils and paper labels.
python3 tools/cruise/freight_tex.py styles/modern/realistic/tex      (needs the fonts Anton, Archivo Black and Gillius ADF, only to paint letters)"""
import sys, os, tempfile, subprocess
OUT = sys.argv[1]; sys.argv[1] = tempfile.mkdtemp()                                              # textures.py draws all its own pictures on import: let it do that elsewhere
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, cv2, textures as t
from PIL import Image, ImageDraw, ImageFont
from freight_uv import MARKS, SKIN, M
H, fbm, ramp, mix, ss = t.H, t.fbm, t.ramp, t.mix, t.ss; pi = np.pi
def save(name, im, q=82): cv2.imwrite(f'{OUT}/{name}.jpg', np.clip(im, 0, 255).astype(np.uint8)[..., ::-1], [1, q])
def normal(name, h, k, size, q=80):
    dx = (np.roll(h, 1, 1) - np.roll(h, -1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.dstack([dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); save(name, cv2.resize((n * 127.5 + 127.5).astype(np.float32), (size, size), interpolation=cv2.INTER_AREA), q)

# ---------- eight sawn pine boards side by side, grain along V, 1 m long; knots push the grain aside
def pine():
    N, W = 1024, 128; C, B = [], []; tones = [('7d5f3d', 'a98456', 'c7a273'), ('77654c', '998465', 'b7a282'), ('84633c', 'b38a56', 'd0aa74'), ('6a5a47', '8b7961', 'a89679'), ('80593a', 'a77a4e', 'c49a69'), ('8a7049', 'b89a69', 'd5ba8a'), ('665848', '85765f', 'a09076'), ('795a3b', 'a07a50', 'bd976a')]
    for i, tn in enumerate(tones):
        r = np.random.default_rng(40 + i); y, x = np.mgrid[0:N, 0:W].astype(np.float32); u = x + 9 * (fbm(200 + i, 1, 3, 3, W, N) - .5) * 4; knots = np.zeros((N, W), np.float32); halo = knots.copy(); shift = knots.copy()
        for _ in range((2, 1, 3, 1, 2, 0, 2, 1)[i]):
            kx, ky, a = r.uniform(18, W - 18), r.uniform(60, N - 60), r.uniform(6, 13); d = np.hypot((x - kx) / a, (y - ky) / (a * 1.35)); knots = np.maximum(knots, ss(1.08, .86, d)); halo = np.maximum(halo, np.exp(-(d / 1.7) ** 2)); shift += (x - kx) * np.exp(-((y - ky) / (a * 3.4)) ** 2 - ((x - kx) / (a * 2.6)) ** 2) * -.62; knots -= .35 * ss(.55, .25, d) * (d < 1)
        v = u + shift; c0 = r.uniform(-60, W + 60); q = np.abs(v - c0) + (y - N / 2) ** 2 / N * r.uniform(-.05, .05); ring = .5 + .5 * np.sin(q * r.uniform(.34, .5) + 3 * fbm(230 + i, 2, 2, 2, W, N)); ring = ring ** 2.2                                   # flat-sawn: rings wide in the middle
        fine = fbm(260 + i, 48, 5, 2, W, N); mot = fbm(290 + i, 2, 6, 4, W, N); saw = .5 + .5 * np.sin((y + .22 * x) * 2 * pi / 11 + 5 * fbm(320 + i, 1, 4, 2, W, N)); saw = saw * ss(.45, .7, fbm(350 + i, 2, 5, 3, W, N))
        val = .62 - .30 * ring - .22 * (fine - .5) + .42 * (mot - .5); c = ramp(val, *tn); c = mix(c, H('4b3019'), .45 * halo * (1 - knots.clip(0, 1))); c = mix(c, H('2e1c10'), .82 * knots.clip(0, 1)); c *= (1 - .045 * saw)[..., None]
        grime = ss(.58, .82, fbm(380 + i, 3, 8, 5, W, N)); c = mix(c, H('4a3f33'), .34 * grime); e = np.minimum(x, W - 1 - x); c = mix(c, H('3a2c1e'), .38 * np.exp(-e / 4.5))
        h = -.55 * ring - .35 * fine - .10 * saw + .6 * knots.clip(0, 1) - .3 * halo
        for _ in range(4):                                                              # drying cracks along the grain
            cx, cy, L = r.uniform(12, W - 12), r.uniform(0, N), r.uniform(40, 170); k = np.exp(-((v - cx) / 1.1) ** 2) * ss(L, L * .6, np.abs(y - cy)); c = mix(c, H('20150c'), .7 * k); h -= 1.4 * k
        for _ in range(5):                                                              # scuffs across the board
            cx, cy, an = r.uniform(0, W), r.uniform(0, N), r.uniform(-.5, .5); d = np.abs((y - cy) - np.tan(an) * (x - cx)); k = np.exp(-(d / 1.1) ** 2) * ss(r.uniform(15, 45), 8, np.abs(x - cx)); c = mix(c, H('dcc49a'), .35 * k); h -= .5 * k
        C.append(c); B.append(h)
    save('crate_pine_c', np.concatenate(C, 1), 80); normal('crate_pine_n', np.concatenate(B, 1), 2.0, 512)

# ---------- case panels: light neutral hide, tinted by vertex colour; a stitched hem, rubbed edges, scuffs
def skins():
    N = 1024; g = fbm(400, 90, 90, 2, N, N); big = fbm(401, 4, 4, 5, N, N); C = ramp(.55 + .5 * (big - .5) + .16 * (g - .5), 'b4aca2', 'cfc8be', 'e2dcd3'); h = .55 * g; r = np.random.default_rng(6)
    scr = np.zeros((N, N), np.uint8)
    for _ in range(90): p = r.uniform(0, N, 2); a = r.normal(.2, .5); L = r.uniform(10, 70); cv2.line(scr, tuple(int(q) for q in p), (int(p[0] + L * np.cos(a)), int(p[1] + L * np.sin(a))), int(r.uniform(60, 200)), 1, cv2.LINE_AA)
    scr = scr / 255.; C = mix(C, H('fbf5ea'), .55 * scr); h -= .8 * scr
    for k, (x0, y0, x1, y1) in SKIN.items():
        if k == 'plain': continue
        w, hh = x1 - x0, y1 - y0; y, x = np.mgrid[0:hh, 0:w].astype(np.float32); s = np.s_[y0:y1, x0:x1]; e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, hh - 1 - y)); n1 = fbm(410 + w % 7, 24, 24, 3, N, N)[s]; c = C[s]; q = h[s]
        if k == 'strap':
            c = c * .93; st = ((x % 13) < 8) & (np.abs(e - 9) < 1.7); c = mix(c, H('fff6e4'), .8 * st); c = mix(c, H('4a4038'), .55 * np.exp(-e / 3.)); hole = np.zeros_like(x)
            for cx in range(70, w, 90): hole = np.maximum(hole, ss(6.5, 5, np.hypot(x - cx, y - hh / 2)))
            c = mix(c, H('1c1714'), .9 * hole); q = q - 1.2 * np.exp(-((e - 9) / 2) ** 2) - 2 * hole
        else:
            along = np.where(np.minimum(x, w - 1 - x) < np.minimum(y, hh - 1 - y), y, x); hem = 20.
            groove = np.exp(-((e - hem) / 1.8) ** 2); st = ((along % 12) < 7.5) & (np.abs(e - hem) < 1.6); c = mix(c, H('5a4e44'), .55 * np.exp(-((e - hem) / 3.4) ** 2)); c = mix(c, H('fff4dc'), .92 * st); q = q - 1.3 * groove + 1.1 * st + .8 * ss(hem, hem - 4, e)
            c = mix(c, H('83796e'), .42 * ss(60, 0, e) * ss(.35, .75, n1)); rub = ss(8, 0, e + 7 * (n1 - .5) * 2); c = mix(c, H('fffaf0'), .60 * rub)                    # dirt gathers inside the hem, the very edge is rubbed light
            cr = np.minimum(np.hypot(np.minimum(x, w - 1 - x), np.minimum(y, hh - 1 - y)) / 150, 1); c = c * (.80 + .20 * ss(0, 1, cr))[..., None]
            sc = ss(.70, .80, fbm(420 + w % 11, 7, 7, 5, N, N)[s]); c = mix(c, H('f4ead9'), .30 * sc)
        C[s] = c; h[s] = q
    save('case_skin_c', C, 82); normal('case_skin_n', h, .9, 512)

# ---------- the sheet of marks: stencils in thin black paint, paper labels, hotel stickers (every name is invented)
FONT = lambda n: subprocess.run(['fc-match', '-f', '%{file}', n], capture_output=True, text=True).stdout
ANTON, ARCH, GIL = FONT('Anton'), FONT('Archivo Black'), FONT('Gillius ADF:bold')
def fit(d, box, txt, font, fill, anchor='mm', maxh=None):
    x0, y0, x1, y1 = box; s = int(maxh or (y1 - y0) * 1.5)
    while s > 6:
        f = ImageFont.truetype(font, s); b = d.textbbox((0, 0), txt, font=f)
        if b[2] - b[0] <= x1 - x0 and b[3] - b[1] <= y1 - y0: break
        s -= 1
    d.text(((x0 + x1) / 2 - (b[0] + b[2]) / 2, (y0 + y1) / 2 - (b[1] + b[3]) / 2), txt, font=f, fill=fill); return b[2] - b[0]
def marks():
    S = 2; rgb = Image.new('RGB', (M * S, M * S), (30, 24, 20)); al = Image.new('L', (M * S, M * S), 0); D, A = ImageDraw.Draw(rgb), ImageDraw.Draw(al); B = {k: [q * S for q in v] for k, v in MARKS.items()}; r = np.random.default_rng(9)
    def stencil(k, txt):
        x0, y0, x1, y1 = B[k]; im = Image.new('L', (x1 - x0, y1 - y0), 0); d = ImageDraw.Draw(im); fit(d, (6, 6, x1 - x0 - 6, y1 - y0 - 6), txt, ANTON, 255); a = np.array(im)
        cs, hi = cv2.findContours((a > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        for i, c in enumerate(cs):                                                              # only a letter with an eye needs the bridges that hold a stencil together
            if hi[0][i][3] < 0 and hi[0][i][2] >= 0: X, Y, W, Hh = cv2.boundingRect(c); hx, hy, hw, hh = cv2.boundingRect(cs[hi[0][i][2]]); q = hx + hw // 2; e = max(2, int(Hh * .03)); a[Y:Y + Hh, q - e:q + e] = 0
        al.paste(Image.fromarray(a), (x0, y0))
    stencil('h7', 'H7 204'); stencil('c18', 'C 18'); stencil('dry', 'KEEP DRY'); stencil('kg', 'GROSS 412 KG'); stencil('hold', 'HOLD 3'); stencil('bev', 'WINES & SPIRITS')
    def box(k): x0, y0, x1, y1 = B[k]; return lambda *p: [(x0 + a * (x1 - x0), y0 + b * (y1 - y0)) for a, b in p]
    q = box('up'); [A.polygon(q((c - .07, .86), (c + .07, .86), (c + .07, .42), (c + .2, .42), (c, .04), (c - .2, .42), (c - .07, .42)), fill=255) for c in (.25, .75)]; A.rectangle(q((.04, .91), (.96, .98)), fill=255)
    q = box('glass'); A.polygon(q((.16, .03), (.84, .03), (.80, .32), (.66, .5), (.54, .56), (.54, .87), (.80, .91), (.80, .97), (.20, .97), (.20, .91), (.46, .87), (.46, .56), (.34, .5), (.20, .32)), fill=255); A.line(q((.55, .03), (.48, .16), (.58, .24), (.50, .36)), fill=0, width=5 * S)
    q = box('wet'); A.pieslice(q((.05, .22), (.95, 1.0)), 180, 360, fill=255); [A.ellipse(q((c - .15, .54), (c + .15, .70)), fill=0) for c in (.2, .5, .8)]; A.rectangle(q((.475, .55), (.525, .9)), fill=255); A.arc(q((.475, .82), (.68, .98)), 0, 180, fill=255, width=4 * S); [A.line(q((c, .02), (c - .04, .14)), fill=255, width=4 * S) for c in (.2, .4, .6, .8)]
    def paper(k, col, shape='box', edge=None, w=5):
        x0, y0, x1, y1 = B[k]
        if shape == 'oval': [d.ellipse((x0 + 2, y0 + 2, x1 - 2, y1 - 2), fill=c) for d, c in ((D, col), (A, 255))]; edge and D.ellipse((x0 + 12, y0 + 12, x1 - 12, y1 - 12), outline=edge, width=w * S // 2)
        elif shape == 'gem': p = [((x0 + x1) / 2, y0 + 2), (x1 - 2, (y0 + y1) / 2), ((x0 + x1) / 2, y1 - 2), (x0 + 2, (y0 + y1) / 2)]; D.polygon(p, fill=col); A.polygon(p, fill=255)
        else: [d.rounded_rectangle((x0 + 2, y0 + 2, x1 - 2, y1 - 2), 6 * S, fill=c) for d, c in ((D, col), (A, 255))]; edge and D.rounded_rectangle((x0 + 12, y0 + 12, x1 - 12, y1 - 12), 3 * S, outline=edge, width=w * S // 2)
        return lambda *p: [(x0 + a * (x1 - x0), y0 + b * (y1 - y0)) for a, b in p], lambda a, b, c, d: (x0 + a * (x1 - x0), y0 + b * (y1 - y0), x0 + c * (x1 - x0), y0 + d * (y1 - y0))
    CR, RD, NV, GR, GO = (240, 228, 200), (168, 34, 28), (28, 44, 84), (22, 78, 58), (214, 158, 58)
    q, b = paper('fragile', RD, edge=CR); fit(D, b(.08, .14, .92, .60), 'FRAGILE', ARCH, CR); fit(D, b(.10, .66, .90, .84), 'HANDLE WITH CARE', GIL, CR)
    q, b = paper('bill', (232, 222, 196)); fit(D, b(.06, .05, .60, .15), 'SEA WAYBILL', ARCH, NV); fit(D, b(.68, .05, .94, .15), 'No 20418', GIL, RD); [D.line(q((.06, y), (.94, y)), fill=(110, 100, 90), width=S) for y in np.linspace(.20, .92, 8)]; [D.line(q((x, .20), (x, .92)), fill=(110, 100, 90), width=S) for x in (.06, .42, .72, .94)]
    for y in np.linspace(.20, .92, 8)[:-1]:
        for x0, x1 in ((.09, .39), (.45, .69), (.75, .91)): e = x0 + (x1 - x0) * r.uniform(.4, 1); D.line(q(*[(x, y + .055 + r.uniform(-.014, .014)) for x in np.arange(x0, e, .018)]), fill=(44, 52, 96), width=S)
    D.ellipse(b(.56, .56, .90, .86), outline=(170, 50, 60), width=3 * S); fit(D, b(.61, .66, .85, .76), 'LOADED', GIL, (170, 50, 60))
    q, b = paper('voyage', CR, edge=RD); fit(D, b(.10, .12, .90, .34), 'NOT WANTED', ARCH, RD); fit(D, b(.10, .40, .90, .54), 'ON VOYAGE', ARCH, RD); D.line(q((.10, .62), (.90, .62)), fill=RD, width=2 * S); fit(D, b(.10, .68, .90, .84), 'CABIN  B 117', GIL, NV)
    q, b = paper('orvelle', CR, 'oval', NV); D.pieslice(b(.24, .16, .76, .84), 180, 360, fill=GO); D.polygon(q((.17, .5), (.36, .27), (.47, .41), (.60, .22), (.83, .5)), fill=NV); fit(D, b(.12, .53, .88, .68), 'HOTEL ORVELLE', ARCH, RD); fit(D, b(.30, .72, .70, .82), 'LAKESIDE', GIL, NV)
    q, b = paper('palmera', (226, 134, 52), edge=CR); D.ellipse(b(.52, .16, .86, .60), fill=(250, 214, 120)); D.rectangle(b(.045, .56, .955, .70), fill=(30, 104, 116)); D.line(q((.30, .68), (.33, .44), (.31, .30)), fill=(50, 34, 26), width=5 * S)
    for a in np.radians([-20, 20, 70, 110, 160, 200]): D.line(q((.31, .30), (.31 + .10 * np.cos(a), .30 - .10 * np.sin(a)), (.31 + .19 * np.cos(a), .30 - .10 * np.sin(a) + .10)), fill=(20, 70, 48), width=5 * S)
    D.rectangle(b(.045, .70, .955, .94), fill=NV); fit(D, b(.10, .74, .90, .90), 'PALMERA', ARCH, CR)
    q, b = paper('lumere', RD, 'gem'); D.polygon(q((.5, .07), (.93, .5), (.5, .93), (.07, .5)), outline=GO, width=3 * S); D.polygon(q((.5, .20), (.545, .33), (.68, .33), (.57, .41), (.61, .54), (.5, .46), (.39, .54), (.43, .41), (.32, .33), (.455, .33)), fill=GO); fit(D, b(.20, .53, .80, .64), 'GRAND LUMERE', ARCH, CR); fit(D, b(.36, .69, .64, .77), 'ROOFTOP', GIL, GO)
    q, b = paper('line', (206, 222, 222), edge=GR); D.polygon(q((.12, .52), (.88, .46), (.82, .66), (.19, .66)), fill=NV); D.polygon(q((.26, .50), (.74, .46), (.74, .38), (.26, .38)), fill=(250, 246, 236)); [D.polygon(q((x, .38), (x + .08, .38), (x + .08, .20), (x, .22)), fill=RD) for x in (.32, .46, .60)]; D.rectangle(b(.05, .66, .95, .72), fill=(60, 130, 140)); fit(D, b(.10, .76, .90, .90), 'FIRST CLASS', ARCH, GR)
    q, b = paper('chalet', GR, edge=GO); D.polygon(q((.10, .62), (.34, .18), (.50, .44), (.66, .24), (.90, .62)), fill=(236, 240, 236)); D.polygon(q((.40, .62), (.40, .48), (.52, .38), (.64, .48), (.64, .62)), fill=RD); fit(D, b(.10, .68, .90, .86), 'CHALET NORD', ARCH, CR)
    a = np.array(al.resize((M, M), Image.LANCZOS)).astype(np.float32) / 255; c = np.array(rgb.resize((M, M), Image.LANCZOS)).astype(np.float32); w1, w2 = fbm(430, 40, 40, 4, M, M), fbm(431, 6, 6, 5, M, M); py = max(v[3] for k, v in MARKS.items() if k in ('h7', 'c18', 'dry', 'kg', 'hold', 'bev', 'up', 'glass', 'wet'))
    ink = np.zeros((M, M), bool); ink[:py] = True; a = np.where(ink, a * (1 - .85 * ss(.74, .82, .55 * w1 + .5 * w2)), a); c = np.where(ink[..., None], np.array([34, 27, 22]), mix(c * (.86 + .22 * w2)[..., None], H('6b5636'), .30 * ss(.55, .85, w2)))
    c = np.where((~ink)[..., None], mix(c, H('e8dcc0'), .5 * ss(.76, .82, w1)), c); im = Image.fromarray(np.dstack([np.clip(c, 0, 255), a * 255]).astype(np.uint8), 'RGBA')
    im.quantize(200, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(f'{OUT}/freight_marks_c.png', optimize=True)
if __name__ == '__main__': pine(); skins(); marks()
