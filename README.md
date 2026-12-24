# meshmoor

**The model factory.** Shared 3D models and textures for our games are made, changed and kept here. Every push to `main` is copied automatically to Cloudflare R2, and games load from there.

**模型工廠**：在這裡改模型、留舊版；推到 `main` 就自動送到 R2，玩家從 R2 下載。這裡不是路由，R2 也不用手動維護。

> Switch-over in progress: the copy to R2 is on, the games are being moved to it one by one (status: [`docs/r2-plan.md`](docs/r2-plan.md)). Until then live games still load from jsDelivr and GitHub, so this repository stays public.

```
you change a model ──push──> meshmoor (originals, history, inventory, docs)
                                 │ automatic
                                 v
                             Cloudflare R2 (finished files) ──> games ──> players
```

| I want to | Go to |
|---|---|
| see what models exist | [`catalog.json`](catalog.json), the inventory |
| change or add a model | "Where a new file goes" and "Release a model" below |
| connect a game | [`docs/connect-a-game.md`](docs/connect-a-game.md) (Chinese) |
| know how R2 works, and what is switched on so far | [`docs/r2-plan.md`](docs/r2-plan.md) (Chinese) |

## Shelves

A pyramid: the higher the layer, the more common it is. 越上層越共用。

```
   base/               1  common: any game, any style    textures: ground, surface, skin
  styles/              2  one look, several games        three-kingdoms-realistic, three-kingdoms-lowpoly,
                                                                    modern-realistic, taiwan-lowpoly, taiwan-realistic
 games/              3  NOT common: one game only      army-at-the-walls, cloudball, yunlian-temple
```

`games/` is not shared stock. It is here only so that a game's own models get the same history and automatic copy to R2, and to hold `version.json` (which commit the game uses). Never load a file from another game's folder.

| Folder | Look | What is inside |
|---|---|---|
| [`base/`](base/README.md) | any | grass, dirt, concrete, cloth, leather and skin textures |
| [`styles/modern-realistic/`](styles/modern-realistic/README.md) | realistic, present day | athlete in four builds |
| `styles/three-kingdoms-realistic/` | realistic, textured, 3rd century China | soldiers, civilians, low-poly versions for distance |
| `styles/three-kingdoms-lowpoly/` | stylised low-poly, same era | modular characters, headwear, sword, shield, animations |
| [`styles/taiwan-lowpoly/`](styles/taiwan-lowpoly/README.md) | low-poly, Taiwanese old street and temple | 114 scenery models: buildings, trees, lanterns, vehicles, figures, props |
| [`styles/taiwan-realistic/`](styles/taiwan-realistic/README.md) | textured stone and bronze, same setting | 11 temple pieces: stone lions, dragon column, furnace, incense burner |
| `games/yunlian-temple/` | that game only | `version.json`: which commit of this library the live temple uses |
| `games/army-at-the-walls/` | that game only | shapes the game replaces by name, first-person crossbow |
| [`games/cloudball/`](games/cloudball/README.md) | that game only | bodies, gear and park shapes the game loads by name |

## Release a model

1. Change the model and push to `main`. Note the full 40-character commit, and wait until the `r2` check on that commit is green.
2. In a second commit, put that commit in `games/<game>/version.json`: `{"ref":"<commit>"}`. Players get it in about 5 minutes.
3. Something wrong? Put the previous commit back.

Run `python3 tools/catalog.py --update` after adding or changing models, then push `catalog.json`. Never force-push: released games point at old commits.

## Where a new file goes

1. Bottom layer. Only one game can use it (loaded by name, first-person hand, special marks): `games/<game>/`.
2. Middle layer. It has a recognisable era or look: `styles/<era>-<look>/`. Never mix two looks in one folder; make a new one.
3. Top layer. Neither: `base/`.
4. When a second game starts using a file, move it up one layer: copy it there, release every game that uses it, and leave the old file until no live game needs it.
5. A file may refer only to its own folder or a more common layer above it, never down or sideways.
6. Logos, team names, songs and Mixamo-derived animations never go in this repo; it is public.

## styles/three-kingdoms-lowpoly

![preview: top row original characters, bottom row mixed parts](docs/preview.png)

- `parts/<character>/<slot>.glb`: head, outfit, shoes, plus helmet / armor / items where present
- `anims/basic.glb` (soldiers) and `anims/<civilian>.glb`: Idle, Walk, Run, Fear (all parts share one 15-bone rig)
- `manifest.json`: list of parts per character, paths relative to this folder
- `lod/<Name>_mid.glb`, `lod/<Name>_far.glb`: merged low-detail characters (about 3000 and 500 triangles) with the same clips
- `weapons/sword.glb`, `weapons/shield.glb`: origin is the grip point, upright. Attach to the `Grip.R` / `Grip.L` bone

Load every part you want and play the same clip on each one (one AnimationMixer per part).

Known limits (v1): civilians' hats are part of `head`, so hair can poke through a soldier helmet. Armor is fitted to the recruit body.

### Headwear (swappable)

![helmets and hairstyles](docs/preview-heads.png)

`manifest.headwear` lists 3 helmets and 3 hairstyles (`parts/common/`). Use one with `recruit/head_bare` in place of `head` + `helmet`. Styles are stylised, not historically verified.

## styles/three-kingdoms-realistic

Built on the MakeHuman base mesh (CC0 1.0), same 15-bone rig; sources in `SOURCES.json` and `SOURCES_kit.json`.

- `wei_spear.glb`: Wei spearman with Idle, Walk, Run, Fear. Face shapes are morph targets, beards are separate meshes (`beard_*`), skin uses material `MHSkin`; keep these names and `scene.extras.faces` / `.beards`
- `wei_sword.glb`, `civ_*.glb`: sword-and-shield soldier and four civilians, sharing `tex/`
- `army_armor.glb`, `army_cloth.glb`: soldiers shared by both armies. Robe (material `Cloth`) is neutral, tint it per army. Hand items are separate meshes `w_*` (show only what you need). Clips are prefixed: `xb_` crossbow, `bw_` bow, `st_` stone, `sp_` spear, `sw_` sword and shield, `em_` empty hands; all original, no Mixamo
- `lod/soldier_t<team>_w<weapon>.glb`: low-poly versions (about 700-1100 triangles, vertex colors, `_ATAG` limb marks); `lod/far_*.glb`: about 100 triangles

## games/army-at-the-walls

`weapons/crossbow.glb`: first-person crossbow. Keep the part names (bolt, bow, fittings, stock, string_L, string_R, trigger).

### Shapes (`mods/`)

One `.glb` per shape the game otherwise draws from code: soldier figures (`soldier_t<team>_w<weapon>`; team 0 Wei, 1 Shu, 2 civilians; weapon 0 crossbow, 1 bow, 2 spear, 3 stone, 4 sword and shield, 5 unarmed), corpses, first-person hand and forearm, horse, ladder, bridge parts, arrows, mantlet. `mods/index.json` lists the files the game loads.

Edit in Blender, keep the file name, origin and axes, and export as glTF binary with vertex colors. `_ATAG` on soldiers marks limbs for animation; if it gets lost the game copies it from the nearest original vertex.

## Use the models in another project

Pick a shelf in [`catalog.json`](catalog.json), copy its `ref` into your project and credit what `credit` says. A commit never changes, so your project keeps looking the same. Address: `https://cdn.jsdelivr.net/gh/sunososobro-hub/meshmoor@<ref>/<path>/<file>`.

## Old files kept on purpose

`version.json` in the root is read only by an older live build of Army at the Walls. Do not edit or delete it until that build is replaced.

## License

CC BY 4.0, credit "Army at the Walls by sunososobro-hub" (for `styles/taiwan-*`: "Yunlian Temple by sunososobro-hub"), except files marked CC0 in `base/README.md`, `styles/modern-realistic/README.md` and the `SOURCES*.json` files. For cloudball's grass and dirt textures credit "cloudball (https://github.com/sunososobro-hub/cloudball)".
