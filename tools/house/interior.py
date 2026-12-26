"""Inside a room: skirting board and door frame (styles/taiwan/lowpoly/house_parts/interior/) and the floor tile picture.
  python3 tools/house/interior.py        needs numpy and Pillow
Back against the wall at z = 0, front +z, base at y = 0. Both are nearly white `tint` nodes: the game gives the colour.
skirting: 1 m long around x = 0, stretch x to the wall. door_frame: for an opening 1.4 wide and 2.4 high around x = 0."""
import json, os
import numpy as np
from PIL import Image
from build import Mesh, OUT, ROOT, KIND

WHITE = '#f4f2ec'

def skirting():
    m = Mesh()
    m.box('tint', -.5, 0, 0, .5, .085, .014, WHITE, 'klr')
    m.quad('tint', (-.5, .085, .014), (.5, .085, .014), (.5, .1, .004), (-.5, .1, .004), WHITE, (0, 1, 1))
    m.quad('tint', (-.5, .1, .004), (.5, .1, .004), (.5, .1, 0), (-.5, .1, 0), WHITE, (0, 1, 0))
    return m

def door_frame():
    m = Mesh(); w, h, f, d = .7, 2.4, .09, .035
    # a flat casing with a raised outer lip, mitred by laying the head over both jambs
    for a, b in ((-w - f, -w), (w, w + f)): m.box('tint', a, 0, 0, b, h, d * .7, WHITE, 'kb')
    m.box('tint', -w - f, h, 0, w + f, h + f, d * .7, WHITE, 'k')
    for a, b in ((-w - f, -w - f + .025), (w + f - .025, w + f)): m.box('tint', a, 0, d * .7, b, h + f - .025, d, WHITE, 'kb')
    m.box('tint', -w - f, h + f - .025, d * .7, w + f, h + f, d, WHITE, 'k')
    return m

def floor_tile(n=1024, tiles=4):
    """cream polished tiles with thin grout, 60 cm each when the picture covers 2.4 m"""
    r = np.random.default_rng(7)
    def cloud(cell):
        a = r.random((cell, cell)); a = np.tile(a, (3, 3))
        im = Image.fromarray((a * 255).astype(np.uint8)).resize((n * 3, n * 3), Image.BICUBIC)
        return np.asarray(im, float)[n:2 * n, n:2 * n] / 255 - .5
    size = n // tiles; base = np.array([214, 203, 182], float)
    rgb = np.zeros((n, n, 3)) + base + (cloud(12) * 16 + cloud(48) * 10 + cloud(256) * 7)[..., None]
    speck = r.random((n, n)); rgb[speck > .995] -= 22; rgb[speck < .004] += 14
    for i in range(tiles):
        for j in range(tiles): rgb[i * size:(i + 1) * size, j * size:(j + 1) * size] += r.uniform(-7, 7)
    at = np.arange(n) % size; edge = np.minimum(at, size - 1 - at)
    near = np.minimum(edge[None, :], edge[:, None])
    rgb[near < 2] = np.array([152, 143, 127])
    rgb[(near >= 2) & (near < 5)] *= .96
    path = os.path.join(ROOT, 'base/textures/surface/floor_tile_1024_c.webp')
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(path, quality=86)

if __name__ == '__main__':
    floor_tile()
    f = os.path.join(OUT, 'index.json'); raw = open(f, encoding='utf8').read(); ix = json.loads(raw); items = ix['categories'][KIND]['items']
    for fn, zh in ((skirting, '踢腳板'), (door_frame, '室內門框')):
        n = fn.__name__; items[n] = {'zh': zh, **fn().save(n, 'interior')}; print(n, items[n]['tris'], items[n]['size'])
    open(f, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else ''))
