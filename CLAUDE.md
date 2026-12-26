# meshmoor: the parts factory. 3D models and textures shared by the owner's games; every push to `main` is copied to Cloudflare R2.
Before adding, moving or renaming any file, read `docs/tree-rules.md` (where it goes, names). Before moving anything or changing how games download, read `docs/r2-plan.md`. Before improving a model, read `docs/refine.md`. Before making or changing character voices, read `docs/voice.md`.
Pull before you push, never force-push, never touch another game's `games/` folder or version file; after changing models run `python3 tools/catalog.py --update`. New or changed models also need a new photo: `tools/shots.mjs` (how to run is at its top).
Before collecting models from game repos into this library, read `docs/intake.md` (licence and sensitivity rules).
Before committing any GLB, run `python3 tools/bake.py <file.glb>` on it (weld + quantize; `COLOR_0`/`NORMAL` must not be stored as float — see the spec in `docs/refine.md`).
