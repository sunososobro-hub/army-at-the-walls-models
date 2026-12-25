# cloudball

Models only [cloudball](https://github.com/sunososobro-hub/cloudball) can use: the game finds them by file name and part name. `styles/modern/lowpoly/index.json` lists every shape with its Chinese name, triangle count, size and parts.

- `version.json`: `{"ref":"<40-character commit>"}`. The live game draws the files of that commit. To release a change, push the model, then put that commit here.
- `body/`: the players' bodies as cloudball's own packed files (four builds, clothes, skin coordinates, cloth folds). They belong together: rebuild them with the tools in cloudball `assets/tools/` (chain in its `assets/HANDOFF.md`) and replace all six at once. CC0 (MakeHuman).
- `styles/modern/lowpoly/sports_gear/`, `ballpark/simple/` (the game still asks for `shapes/gear/`, `shapes/park/`; `tools/r2/moved.json` answers with the new place): held gear and the park objects most visitors see.
- `styles/modern/lowpoly/ballpark/detailed/` (`shapes/props/` in the game): the same kind of objects at the highest picture quality only.

The game also takes `base/textures/ground`, `surface` and `skin` from the same commit.

## Editing a shape

- Keep the file name, the node names, the origin and the axes. Units are metres, +Y up. Origins are the game's own (bat: end of the handle; park objects: where the game places them), not always y = 0.
- The game keeps its own materials (team colours, dirt, logos). It takes the shape, UVs and vertex colours. Only bat, glove web and mask also take the material's colour and roughness.
- `_NAME` vertex attributes are for the game's shaders. If they get lost they are filled with 0.
- `ballpark/detailed/`: the parts `g0`, `g1`, ... must stay complete; scene `extras.geos` is their count. If the count does not fit the game, the whole prop stays built-in.

Look before releasing: `https://dev.cloudball-3uy.pages.dev/play.html?lib=main` (newest here) or `?lib=<commit>`; `?lib=0` = built-in.

Shapes: CC0. No team names, logos or songs here.
