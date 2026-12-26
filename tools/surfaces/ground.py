"""Flat ground textures at 512 px, tinted from the sets in base/textures/ground, surface (sources in base/README.md), into base/textures/terrain.
  python3 tools/surfaces/ground.py      needs pillow and numpy
Each line: name here, texture it comes from, average colour it gets (None: as it is)."""
import os, sys
import numpy as np
from PIL import Image
from names import path
S = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'base/textures')
T = [('concrete', 'surface/concrete', (141, 138, 131)), ('weedy_soil', 'ground/dirt_weedy_1024', (98, 84, 66)), ('weeds', 'ground/grass_hi_1024', (84, 96, 48)),
     ('grass', 'ground/grass_hi_1024', (78, 92, 42)), ('garden', 'ground/grass_hi_1024', (76, 90, 44)), ('manicured_grass', 'ground/grass_hi_1024', (66, 88, 36)),
     ('pitch_generic', 'ground/grass_hi_1024', (72, 86, 40)), ('soil', 'ground/dirt_hi_1024', (112, 86, 64)), ('forest_floor', 'ground/moss_soil_1024', (72, 74, 40)),
     ('gravel', 'ground/gravel_1024', (104, 98, 88)), ('sand', 'ground/sand_fine_1024', (164, 142, 108)), ('rock', 'ground/cliff_rock_1024', (92, 88, 82)),
     ('dirt_road', 'ground/dirt_weedy_1024', (104, 90, 74)), ('sand_road', 'ground/sand_fine_1024', (142, 122, 94))]
def load(name, size=512):
    for e in ('webp', 'jpg'):
        if os.path.exists(f'{S}/{name}.{e}'): return np.asarray(Image.open(f'{S}/{name}.{e}').convert('RGB').resize((size, size), Image.LANCZOS)).astype(np.float32)
def save(a, name):
    out = f"{S}/{path('surfaces/' + name)}"; os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out, method=6, exact=True, quality=90 if 'normal' in name else 84)
def tone(a, mean, colour=.55):
    grey = a.mean(2, keepdims=True); a = grey + (a - grey) * colour          # keep some of the difference in colour between leaves and soil
    return a / a.mean((0, 1)) * np.array(mean, np.float32)
for ours, theirs, mean in T:
    save(tone(load(theirs + '_c'), mean), ours + '_diffuse'); save(load(theirs + '_n'), ours + '_normal')
    orm = load(theirs + '_orm'); rough = orm[..., 1] if orm is not None else load(theirs + '_r')[..., 0]
    save(np.stack([rough, rough * 0, rough * 0], 2), ours + '_mask')
a = tone(load('ground/grass_hi_1024_c', 1024), (190, 190, 190)); save(a, 'generic_terrain_color'); save(load('ground/grass_hi_1024_n', 1024), 'generic_terrain_normal')
