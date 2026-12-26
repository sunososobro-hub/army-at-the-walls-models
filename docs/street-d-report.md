# Taiwan realistic street props — Task D

Original procedural mesh and textures, CC0 1.0. No external assets/photos/logos. All models are separate, glTF Y-up, metres, front +Z. Existing low-poly models untouched; these are an alternative visual style, not a drop-in replacement. Pole-mounted transformer is integrated with the distribution pole; cabinet is separate. The traffic light is unpowered/static. No fixed directional illumination was baked. AO is object-only baked in Cycles. PBR: base color, tangent normal, packed ORM (R AO, G roughness, B metallic). Textures: 512/256/128 px. Each GLB uses one primitive/material.

## Comparison

| Prop | Old triangles / KiB | New triangles near/mid/far | New KiB near/mid/far | New near W × H × D (m) |
|---|---:|---:|---:|---:|
| utility_pole | 436 / 22.5 | 3760 / 2200 / 576 | 734.9 / 284.4 / 57.9 | 2.35 × 10.293 × 0.477 |
| street_lamp | 256 / 14.8 | 1128 / 516 / 216 | 310.8 / 96.9 / 33.5 | 0.52 × 8.65 × 2.365 |
| transformer_box | 793 / 61.5 | 3108 / 1552 / 144 | 718.1 / 270.8 / 52.6 | 1.74 × 1.798 × 0.98 |
| traffic_light | 1004 / 54.1 | 2208 / 1062 / 510 | 744.4 / 249.2 / 89.8 | 5.043 × 6.79 × 0.775 |
| traffic_cone | 140 / 7.2 | 628 / 304 / 152 | 690.0 / 198.4 / 64.7 | 0.38 × 0.701 × 0.38 |

Total GLB bytes: 4706740 (4.49 MiB). All 15 were parsed and verified (GLB header, indexed triangles, three embedded images and PBR bindings). Imported and rendered on identical neutral lighting; front/side/three-quarter and LOD views inspected. Models use physical placement with underground footings where appropriate. Pole and signal depth and details differ from low-poly; preserve the existing low-poly models for games depending on exact shape. Low-end mobile frame-rate and in-game forest visual parity are not tested.

![Before and after](shots/street-d-comparison.jpg)

![Multi-view LOD inspection](shots/street-d-lod.jpg)

Rebuild: `blender -b -t 7 -P tools/street/realistic_d.py`. Preview: `blender -b -t 7 -P tools/street/realistic_d_preview.py` (outputs to /tmp/dviews). All images are actual renders of imported GLBs.
