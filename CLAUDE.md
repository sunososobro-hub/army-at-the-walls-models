# meshmoor: the parts factory. 3D models and textures shared by the owner's games; every push to `main` is copied to Cloudflare R2.
Before adding, moving or renaming any file, read `docs/tree-rules.md` (where it goes, names). Before moving anything or changing how games download, read `docs/r2-plan.md`.
Pull before you push, never force-push, never touch another game's `games/` folder or version file; after changing models run `python3 tools/catalog.py --update`. New or changed models also need a new photo: `tools/shots.mjs` (how to run is at its top).
