"""Textures for the liner and its four decks: crops of the reference sheets plus code-drawn tiles (CC0). python3 tools/cruise/ship_textures.py <tex dir>"""
import sys, os, cv2, numpy as np
OUT = sys.argv[1]; sys.argv = [sys.argv[0], '/tmp/_cruise_tex']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import textures as T; T.OUT = OUT; from textures import fbm, ramp, mix, ss, H, save, normal, orm, X, Y, N
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../docs/refs/cruise/'); rd = lambda n: cv2.imread(REF + n + '.jpg')[..., ::-1].astype(np.float32)
rs = lambda a, w, h: cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA if a.shape[1] > w else cv2.INTER_CUBIC)
w = rd('shop_windows')
for i, (a, b) in enumerate([(16, 324), (362, 648), (690, 1000), (1022, 1330)]): save(f'shop_window_{i}_c', rs(w[22:738, a:b], 256, 512))
f = rs(rd('balcony_wall')[24:756], 1024, 512); save('balcony_wall_c', f)
lit = ss(40, 120, f[..., 0] - f[..., 2]); save('balcony_wall_e', f * cv2.GaussianBlur(lit, (0, 0), 1.2)[..., None])
s = rd('skylight_floor'); save('skylight_c', rs(s[7:570, 8:571], 512, 512)); save('marble_floor_c', rs(s[7:570, 634:1197], 512, 512))
# teak deck: 8 planks across U, black caulking
k = (X * 8).astype(int); r = np.random.default_rng(5).random(8)[k % 8]; g = fbm(51, 64, 2, 4); e = np.abs((X * 8) % 1 - .5); butt = ss(.004, .002, np.abs((Y + np.random.default_rng(6).random(8)[k % 8]) % 1 - .5)); c = ramp(.45 * r + .55 * g, '6b4526', '8f6238', 'a87a4a'); save('teak_c', mix(c, H('1a1410'), np.maximum(ss(.465, .48, e), butt)))
# checker plate, one image = 1.2 m
u, v = (X * 16) % 1 - .5, (Y * 16) % 1 - .5; o = ((X * 16).astype(int) + (Y * 16).astype(int)) % 2; d = np.where(o, np.hypot((u + v) * .55, (u - v) * 2.4), np.hypot((u - v) * .55, (u + v) * 2.4)); b = ss(.42, .3, d); save('deckplate_c', mix(ramp(fbm(52, 4, 4, 6), '35393b', '4b5052', '5c6163'), H('7a8083'), b * .55)); normal('deckplate_n', b, 1.2)
# white steel wall with rust at the seams
a = fbm(53, 3, 3, 6); ru = ss(.72, .95, fbm(54, 24, 3, 5)) * ss(.5, 1, Y); save('crew_white_c', mix(ramp(a, 'b9bcb6', 'd3d5cf', 'dddfd9'), H('7d5536'), ru * .25))
save('green_marble_c', mix(ramp(fbm(55, 3, 3, 6), '10261f', '1b3a30', '28503f'), H('8fae9f'), ss(.02, 0, np.abs(fbm(56, 4, 4, 6) - .5)) * .5))
save('white_marble_c', mix(ramp(fbm(57, 3, 3, 6), 'd2cbbd', 'e3ddd0', 'ebe6db'), H('9f9788'), ss(.018, 0, np.abs(fbm(58, 3, 3, 6) - .5)) * .5))
# window band for the outside: 16 windows, some lit
q = np.random.default_rng(9).random(16)[(X * 16).astype(int) % 16]; wi = (np.abs((X * 16) % 1 - .5) < .38) & (np.abs(Y - .5) < .4); L = np.where(q[..., None] > .72, H('ffc873'), H('1a2430')); save('window_band_c', mix(np.broadcast_to(H('d9d2c0'), L.shape), L, wi.astype(np.float32))); save('window_band_e', L * (wi & (q > .72))[..., None])
save('cream_panel_c', ramp(fbm(60, 3, 3, 5), 'cbbd9b', 'ddd1b4', 'e6dbc1'))
