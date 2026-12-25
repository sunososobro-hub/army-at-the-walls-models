# Model details

Part names, animations and limits of each shelf. The tree and the full list are on the [front page](../README.md).

## styles/three-kingdoms/lowpoly

![preview: top row original characters, bottom row mixed parts](preview.png)

- `characters/<character>/<slot>.glb`: head, outfit, shoes, plus helmet / armor / items where present
- `anims/basic.glb` (soldiers) and `anims/<civilian>.glb`: Idle, Walk, Run, Fear (all parts share one 15-bone rig)
- `manifest.json`: list of parts per character, paths relative to this folder
- `characters/assembled/<Name>_mid.glb`, `<Name>_far.glb`: merged low-detail characters (about 3000 and 500 triangles) with the same clips
- `weapons/sword.glb`, `weapons/shield.glb`: origin is the grip point, upright. Attach to the `Grip.R` / `Grip.L` bone

Load every part you want and play the same clip on each one (one AnimationMixer per part).

Known limits (v1): civilians' hats are part of `head`, so hair can poke through a soldier helmet. Armor is fitted to the recruit body.

### Headwear (swappable)

![helmets and hairstyles](preview-heads.png)

`manifest.headwear` lists 3 helmets and 3 hairstyles (`headwear/`). Use one with `recruit/head_bare` in place of `head` + `helmet`. Styles are stylised, not historically verified.

## styles/three-kingdoms/realistic/characters

Built on the MakeHuman base mesh (CC0 1.0), same 15-bone rig; sources in `SOURCES.json` and `SOURCES_kit.json`.

- `wei_spear.glb`: Wei spearman with Idle, Walk, Run, Fear. Face shapes are morph targets, beards are separate meshes (`beard_*`), skin uses material `MHSkin`; keep these names and `scene.extras.faces` / `.beards`. Armour, helmet, spear and cloth are made by `tools/siege/spearman.py`
- `wei_sword.glb`, `civ_*.glb`: sword-and-shield soldier and four civilians, sharing `tex/`
<<<<<<< HEAD
- `army_armor.glb`, `army_cloth.glb`: soldiers shared by both armies. Robe (material `Cloth`) is neutral, tint it per army. Hand items are separate meshes `w_*` (show only what you need). Clips are prefixed: `xb_` crossbow, `bw_` bow, `st_` stone, `sp_` spear, `sw_` sword and shield, `em_` empty hands; all original, no Mixamo. Armour, helmet and body cloth of `army_armor` are made by `tools/siege/army_kit.py` (textures `tex/army_kit_*.jpg`; the hand items still use `tex/gear_*.jpg`)
- [`nature/`](../styles/three-kingdoms-realistic/nature/README.md): 5 dry grass clumps and 3 rocks, each with `_mid` and `_far`; the ground textures that go with them (mud, dry grass, gravel, cliff rock) are in `base/textures/ground/`
=======
- `army_armor.glb`, `army_cloth.glb`: soldiers shared by both armies. Robe (material `Cloth`) is neutral, tint it per army. Hand items are separate meshes `w_*` (show only what you need). Clips are prefixed: `xb_` crossbow, `bw_` bow, `st_` stone, `sp_` spear, `sw_` sword and shield, `em_` empty hands; all original, no Mixamo
- [`../nature/`](../styles/three-kingdoms/realistic/nature/README.md): 5 dry grass clumps and 3 rocks, each with `_mid` and `_far`; the ground textures that go with them (mud, dry grass, gravel, cliff rock) are in `base/textures/ground/`
>>>>>>> origin/main
- `army_clips.glb`, `wei_sword_clips.glb`, `wei_spear_clips.glb`: extra motions with no mesh (15 bones only): Climb, AtkSlash, ShieldBlock, DeathFront (the spear file has Climb and DeathFront). All original, hand-keyed with IK, no Mixamo. Add the clips to the matching body: `army_clips` for `army_*`, the others by name. `scene.extras.climb` = `{r0, z, m}`: rung height at phase 0, distance to the ladder, metres climbed per loop (rungs 0.4 m apart)
- `../crowd/soldier_t<team>_w<weapon>.glb`: low-poly versions (about 700-1100 triangles, vertex colors, `_ATAG` limb marks); `../crowd/far_*.glb`: about 100 triangles

## Siege shapes, in styles/three-kingdoms/lowpoly

`weapons/crossbow.glb`: first-person crossbow. Keep the part names (bolt, bow, fittings, stock, string_L, string_R, trigger).

### Shapes a game can swap in (`characters/soldiers`, `civilians`, `fallen`, `first_person`, `animals`, `siege`, `camp`, `buildings`, `nature`, `weapons`)

One `.glb` per shape the game otherwise draws from code: soldier figures (`soldier_t<team>_w<weapon>`; team 0 Wei, 1 Shu, 2 civilians; weapon 0 crossbow, 1 bow, 2 spear, 3 stone, 4 sword and shield, 5 unarmed), corpses, first-person hand and forearm, horse, ladder, bridge parts, arrows, mantlet. `games/army-at-the-walls/mods/index.json` lists the files the game loads.

Edit in Blender, keep the file name, origin and axes, and export as glTF binary with vertex colors. `_ATAG` on soldiers marks limbs for animation; if it gets lost the game copies it from the nearest original vertex.
