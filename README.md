# Army at the Walls models

Modular low-poly characters (.glb) set in the Three Kingdoms era, from the game Army at the Walls (兵臨城下).

All model files are in `models/`; paths below are relative to it. Commits before this layout keep them at the repo root.

![preview: top row original characters, bottom row mixed parts](docs/preview.png)

- `parts/<character>/<slot>.glb`: head, outfit, shoes, plus helmet / armor / items where present
- `anims/basic.glb` (soldiers) and `anims/<civilian>.glb`: Idle, Walk, Run, Fear (all parts share one 15-bone rig)
- `manifest.json`: list of parts per character

- `lod/<Name>_mid.glb`, `lod/<Name>_far.glb`: merged low-detail characters (about 3000 and 500 triangles) with Idle, Walk, Run, Fear
- `weapons/sword.glb`, `weapons/shield.glb`: hand items; origin is the grip point, upright. Attach to the `Grip.R` / `Grip.L` bone
- `weapons/crossbow.glb`: first-person crossbow. Keep the part names (bolt, bow, fittings, stock, string_L, string_R, trigger)
- `mh/wei_spear.glb`: realistic Wei spearman sample (textured, same 15-bone rig) with Idle, Walk, Run, Fear. Face shapes are morph targets, beards are separate meshes (`beard_*`), skin uses material `MHSkin`; keep these names and `scene.extras.faces` / `.beards`. Built on the MakeHuman base mesh (CC0 1.0), sources in `mh/SOURCES.json`
- `mh/wei_sword.glb`, `mh/civ_*.glb`: sword-and-shield soldier and four civilians on the same pipeline, sharing `mh/tex/`; sources in `mh/SOURCES_kit.json` and `mh/SOURCES.json`.
- `mh/army_armor.glb`, `mh/army_cloth.glb`: soldiers shared by both armies on the same pipeline. Robe (material `Cloth`) is neutral, tint it per army. Hand items are separate meshes `w_*` (show only what you need). Clips are prefixed: `xb_` crossbow, `bw_` bow, `st_` stone, `sp_` spear, `sw_` sword and shield, `em_` empty hands; all original, no Mixamo.
- `mh/lod/soldier_t<team>_w<weapon>.glb`: low-poly versions (about 700-1100 triangles, vertex colors, `_ATAG` limb marks); `mh/lod/far_*.glb`: about 100 triangles

Load every part you want and play the same clip on each one (one AnimationMixer per part).

Known limits (v1): civilians' hats are part of `head`, so hair can poke through a soldier helmet. Armor is fitted to the recruit body.

## Headwear (swappable)

![helmets and hairstyles](docs/preview-heads.png)

`manifest.headwear` lists 3 helmets and 3 hairstyles (`parts/common/`). Use one with `recruit/head_bare` in place of `head` + `helmet`. Styles are stylised, not historically verified.

## Shapes (`models/mods/`)

One `.glb` per shape the game otherwise draws from code: soldier figures (`soldier_t<team>_w<weapon>`; team 0 Wei, 1 Shu, 2 civilians; weapon 0 crossbow, 1 bow, 2 spear, 3 stone, 4 sword and shield, 5 unarmed), corpses, first-person hand and forearm, horse, ladder, bridge parts, arrows, mantlet. `mods/index.json` lists the files the game loads.

Edit in Blender, keep the file name, origin and axes, and export as glTF binary with vertex colors. `_ATAG` on soldiers marks limbs for animation; if it gets lost the game copies it from the nearest original vertex.

## Pin a version

`main` changes whenever the models are updated. To keep your game looking the same, load from a commit hash:

`https://cdn.jsdelivr.net/gh/sunososobro-hub/meshmoor@<commit hash>/models/manifest.json`

## Releasing to the game

The game reads `version.json` from `main` at startup (`{"ref":"<commit sha>","dir":"models"}`) and loads models from `cdn.jsdelivr.net/gh/sunososobro-hub/meshmoor@<ref>/<dir>`. No game redeploy is needed.

1. Commit and push the model changes. Note the full 40-character sha of that commit.
2. In a second commit, set `ref` in `version.json` to that sha and `dir` to `models` (commits before the `models/` layout use `""`). Push to `main`.
3. Players get it within a few minutes (raw.githubusercontent.com caches for about 5 minutes). To roll back, set `ref` and `dir` to the previous values.

## Game settings

`config/army-at-the-walls.json` holds display settings the game reads from `main` at startup (live in about 5 minutes, no redeploy): `nearK` realistic soldiers near the camera, `enterM` their radius in metres, `midK` / `farK` mid and far crowd limits, `fps` below this the game reduces detail by itself, `btnIn` pixels the phone buttons sit in from the right edge. Out-of-range values are clamped.

This repo is public: never add Mixamo-derived animations or anything private.

## Styles

Files in `models/` are the default style. Another style goes in `styles/<name>/` with the same folder layout and file names.

License: CC BY 4.0. Credit "Army at the Walls by sunososobro-hub".
