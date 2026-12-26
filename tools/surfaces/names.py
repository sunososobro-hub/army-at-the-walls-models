"""Where each flat surface texture lives under base/textures/. The scripts here think in old-style names
('surfaces/asphalt_diffuse', 'buildings/roofs/tiles_mask', 'starmap/px'); path() gives the file in this library."""
TERRAIN = 'concrete dirt_road forest_floor garden generic_terrain grass gravel manicured_grass pitch_generic rock sand sand_road soil weeds weedy_soil'.split()
ROAD = 'asphalt asphalt_road asphalt_unmarked_road cobblestone concrete_intersection concrete_road concrete_unmarked_road cycleway drain_grate manhole pavement rail railway railway_top wood_road'.split()
FENCE = 'chainlink_fence concrete_fence concrete_wall hedge metal_fence stone_wall wood_fence'.split()
FIELD = 'basketball_pitch common farmland farmland0 farmland1 farmland2 football_pitch helipad tennis_pitch water'.split()
ENDINGS = {'diffuse': 'c', 'color': 'c', 'normal': 'n', 'mask': 'mask', 'glow': 'glow'}

def path(old):
    """'surfaces/soil_normal' -> 'terrain/soil_n.webp'"""
    folder, name = old.rsplit('/', 1)
    if folder == 'data': return f'data/{name}.webp'
    if folder == 'starmap': return f'sky/stars_{name}.webp'
    part, end = name.rsplit('_', 1)
    if folder.startswith('buildings/'):
        node = folder.split('/')[1].rstrip('s')      # roofs -> roof, facades -> facade
        if name == 'no_glow': return 'facade/no_glow.webp'
    else:
        node = next(n for n, l in (('terrain', TERRAIN), ('road', ROAD), ('fence', FENCE), ('field', FIELD)) if part in l)
    return f'{node}/{part}_{ENDINGS[end]}.webp'
