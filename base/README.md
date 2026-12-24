# base: usable by any game, in any style

| Path | What | Source and license |
|---|---|---|
| `textures/ground/grass_hi_*`, `dirt_hi_*` | tileable grass and clay, 1024 and 2048 px | owner's own AI-generated images, processed in cloudball; CC BY 4.0 |
| `textures/ground/grass_{c,n,orm}.jpg` | grass, 1K | ambientCG Grass004, CC0 |
| `textures/ground/dirt_{c,n,orm}.jpg` | dirt, 1K | ambientCG Ground103, CC0 |
| `textures/surface/concrete_*` | concrete | ambientCG Concrete048, CC0 |
| `textures/surface/fabric_*` | woven cloth, normal and ORM only | ambientCG Fabric083, CC0 |
| `textures/surface/leather_*` | leather | ambientCG Leather038, CC0 |
| `textures/skin/skin_{light,dark,old}.jpg` | skin colour for the MakeHuman base mesh UVs; areas under clothes are flat colour | MakeHuman community Skins 02 (MargaretToigo, Mindfront, onlytheghosts), CC0 |
| `tools/pack_to_glb.py` | converts cloudball's packed bodies to `.glb` | this repo |

File endings: `_c` colour (sRGB), `_n` normal map (OpenGL, +Y), `_orm` R = occlusion, G = roughness, B = metalness.
Copied from [cloudball](https://github.com/sunososobro-hub/cloudball) `assets/tex/` at d3ccf47; originals are listed in its `assets/SOURCES.md`.
