# modern-realistic

## People

`athlete_normal.glb`, `athlete_slim.glb`, `athlete_power.glb`, `athlete_heavy.glb`: one man in four builds, plain shirt, knee-length sports trousers and socks. No logo, no hair on top (made to wear a cap), no animation.

- About 27,100 triangles, 1.86 m, metres, +Y up, facing +Z, 24 bones with identity rest rotation. All four share the same topology and bones.
- Recolour by material: `Shirt`, `Pants`, `Leather` (belt and feet), `Socks`, `Hair`, `Skin`, `EyeWhite`, `Iris`.
- The skin texture is not embedded: it loads from `../../base/textures/skin/`. Keep the folder layout or set your own map.
- The rig is not the 15-bone Three Kingdoms rig; those clips do not play on it without retargeting.

CC0 1.0: derived from the MakeHuman base mesh and targets (CC0) through cloudball `assets/players.b64.txt`. Rebuild with `base/tools/pack_to_glb.py`.

## Cruise-ship furniture and fittings (26)

An ageing luxury liner: mahogany, brass, red velvet, cream paint. `index.json` lists every model with Chinese name, size, triangle count, and its movable parts.

- Metres, base at y = 0, front faces +z. Things that hang on a wall have their back at z = 0; the ceiling lamp has its top at y = 0.
- Movable parts (doors, trunk lid, slot lever, roulette wheel, shower curtain, seat) are separate nodes with the origin on the hinge or axle: just rotate the node.
- `buffet_table`, `kitchen_counter` and `balcony_railing` are 1.6 m wide and can be placed end to end.
- Textures are shared in `tex/`, not embedded: keep the folder layout. Soft shadows are baked into vertex colours (`COLOR_0`).
- All geometry and textures are made by code: `tools/cruise/textures.py` and `tools/cruise/shapes.py` (`pip install bpy opencv-python-headless`). Change a shape there and run `python3 tools/cruise/shapes.py <name>`.
- Reference sheets, and what is left to make (passengers and zombies): `docs/refs/cruise/`.

CC0 1.0, original work: designed with the owner's own AI-generated reference images.

## The liner and its decks

`vehicles/ocean_liner.glb` is the whole ship from outside: 330 m, bow towards +z, waterline at y = 0. The other parts build four walkable decks (crew passage, indoor street, cabins, top deck).

- Wall pieces (`interiors/wall_*`, `shop_window_*`) are 1.6 m wide and 3.4 m high with their back at z = 0; `gallery_edge` has the floor at y = 0 and hangs 0.6 m below it; stairs rise 4 m over 6.4 m from +z to -z.
- `<name>_mid.glb` is a light copy for scenes with hundreds of pieces. Made by `tools/cruise/lod.mjs`.
- Rebuild: `python3 tools/cruise/ship_textures.py styles/modern-realistic/tex`, then `python3 tools/cruise/ship.py [name ...]`.

All original, CC0. Layout follows how large liners are arranged in general; no real ship, name or logo is copied.

