# modern-realistic

`athlete_normal.glb`, `athlete_slim.glb`, `athlete_power.glb`, `athlete_heavy.glb`: one man in four builds, plain shirt, knee-length sports trousers and socks. No logo, no hair on top (made to wear a cap), no animation.

- About 27,100 triangles, 1.86 m, metres, +Y up, facing +Z, 24 bones with identity rest rotation. All four share the same topology and bones.
- Recolour by material: `Shirt`, `Pants`, `Leather` (belt and feet), `Socks`, `Hair`, `Skin`, `EyeWhite`, `Iris`.
- The skin texture is not embedded: it loads from `../../base/textures/skin/`. Keep the folder layout or set your own map.
- The rig is not the 15-bone Three Kingdoms rig; those clips do not play on it without retargeting.

CC0 1.0: derived from the MakeHuman base mesh and targets (CC0) through cloudball `assets/players.b64.txt`. Rebuild with `base/tools/pack_to_glb.py`.
