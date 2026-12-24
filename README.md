# meshmoor

Shared 3D models and textures for our games, stored as a pyramid: the lower the layer, the more games can use it.

```
games/     3  one game only             army-at-the-walls
styles/    2  one look, several games   three-kingdoms-realistic, three-kingdoms-lowpoly, modern-realistic,
                                        taiwan-lowpoly, taiwan-realistic
base/      1  any game, any style       textures: ground, surface, skin
```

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

## Use the models in your project

1. Open [`catalog.json`](catalog.json), the map: every style with its repository, folder, version, licence and file list.
2. Build the address: `https://cdn.jsdelivr.net/gh/<repo>@<ref>/<path>/<file>`. Example:
   `https://cdn.jsdelivr.net/gh/sunososobro-hub/meshmoor@69e50d98b95a772b893795042e4e36e347b11ed4/styles/taiwan-lowpoly/buildings/house_tin.glb`
3. Write `repo` and `ref` into your project. The map can change, a commit never does, so your game keeps looking the same. Do not read the map every time your game starts.
4. Credit what `credit` says.

Our own games download from a Cloudflare R2 copy of this repository, with jsDelivr and GitHub as backups ([plan](docs/r2-plan.md), Chinese). Styles stay in this one repository.

## Where a new file goes

1. Only one game can use it (loaded by name, first-person hand, special marks): `games/<game>/`.
2. It has a recognisable era or look: `styles/<era>-<look>/`. Never mix two looks in one folder; make a new one.
3. Neither: `base/`.
4. When a second game starts using a file, move it down one layer.
5. A file may refer only to its own folder or a lower layer, never up or sideways.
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

## Connecting a game

Read [`docs/connect-a-game.md`](docs/connect-a-game.md) (Chinese): one deploy, then models go live by changing one line in `games/<game>/version.json`.

## Pin a version

`main` changes whenever files are updated or moved. To keep your game looking the same, load from a commit hash:

`https://cdn.jsdelivr.net/gh/sunososobro-hub/meshmoor@<commit hash>/styles/three-kingdoms-lowpoly/manifest.json`

## Releasing to Army at the Walls

The game reads `version.json` from `main` at startup and loads models from `cdn.jsdelivr.net/gh/sunososobro-hub/meshmoor@<ref>/`.

- `{"ref":"<commit sha>","dir":"models"}`: commits from before this folder layout.
- `{"ref":"<commit sha>","dir":"","layout":2}`: commits with this layout. **Only use it once the live game includes the layered loader (`MODLIB.layers` in `game/index.html`)**; older builds cannot find the files and fall back to their built-in models.

1. Commit and push the model changes. Note the full 40-character sha.
2. In a second commit, set `version.json` to that sha and push to `main`.
3. Players get it within a few minutes (raw.githubusercontent.com caches for about 5 minutes). To roll back, restore the previous `version.json`.

If you move files between layers, update `MODLIB.layers` in the game too.

## License

CC BY 4.0, credit "Army at the Walls by sunososobro-hub" (for `styles/taiwan-*`: "Yunlian Temple by sunososobro-hub"), except files marked CC0 in `base/README.md`, `styles/modern-realistic/README.md` and the `SOURCES*.json` files. For cloudball's grass and dirt textures credit "cloudball (https://github.com/sunososobro-hub/cloudball)".
