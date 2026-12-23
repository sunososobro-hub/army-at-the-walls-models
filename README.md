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

This repo is public: never add Mixamo-derived animations or anything private.

## Styles

Two layers: one shared base, and any number of styles on top of it.

```
base/                 shared by every style
  spec.json           bones, proportions of each build, base colours
  rig.glb             the 16-bone rig alone
  parts/              body, head, arms, hair_short (plain skin and hair)
  tools/              meshkit.py (body, garments, weights, export), build_base.py, render_preview.py
styles/<name>/        only what makes the style different
  manifest.json       which parts make a character; may point into base/
  parts/<character>/<slot>.glb
  tools/build.py      garments cut from the base body, so they already follow the rig
models/               the Three Kingdoms style, in its original place
```

`models/` is older than this layout and has its own 15-bone rig. It will move to `styles/sanguo/` later; until then its paths stay as they are, because the game loads them.

![cloudball: generic ballplayer](docs/cloudball-front.png)

`styles/cloudball/` is the first style on the base: a generic ballplayer with no team name or logo, about 11,700 triangles with every part on. Recolour it through the material names listed under `recolor` in its manifest.

### Naming parts

- File name = slot, lower case with underscores: `head`, `hair_short`, `arms`, `jersey`, `pants`, `shoes`, `cap`, `glove`. The path gives style and character; do not repeat them in the file name.
- One `.glb` per slot, holding the mesh and the full rig. Load the parts you want and drive all rigs with the same pose.
- Use `base/parts/body.glb` alone for an unclothed figure. Under clothes use `head` + `arms` instead, so skin cannot poke through.
- Materials are named by role (`Skin`, `Hair`, `Jersey`, `Trim`), not by colour.
- Metres, +Y up, +Z front. `L` bones are at -X.

### Bones: 15-bone rig to the 16-bone base

| `models/` (15) | `base/` (16) |
|---|---|
| Root | root |
| (none) | pelvis: new, turns the hips separately from the chest |
| Chest | spine |
| Head | neck |
| UpperArm.L / .R | shL / shR |
| Forearm.L / .R | elL / elR |
| Grip.L / .R | handL / handR |
| Thigh.L / .R | thL / thR |
| Shin.L / .R | knL / knR |
| Foot.L / .R | ftL / ftR |

The same table is in `base/spec.json` (`from_15_bone_rig`). It maps names only: joint positions differ, and clips from `models/anims/` have not been tested on the base rig. Every base bone rests with identity rotation. `thL`, `thR` and `pelvis` hang from `root`, not from `spine`.

### Rebuild

With Blender 5.2, from the repo root:

```
blender -b --factory-startup -P base/tools/build_base.py
blender -b --factory-startup -P styles/cloudball/tools/build.py
blender -b --factory-startup -P base/tools/render_preview.py -- styles/cloudball/manifest.json docs/cloudball front,side,back,twist
```

Add `-- --build slim|normal|power|heavy --out <dir>` to either build script for another physique (build names are in `base/spec.json`).

License: CC BY 4.0. Credit "Army at the Walls by sunososobro-hub".
