# modern/realistic

## People

`athlete_normal.glb`, `athlete_slim.glb`, `athlete_power.glb`, `athlete_heavy.glb`: one man in four builds, plain shirt, knee-length sports trousers and socks. No logo, no hair on top (made to wear a cap), no animation.

- About 27,100 triangles, 1.86 m, metres, +Y up, facing +Z, 24 bones with identity rest rotation. All four share the same topology and bones.
- Recolour by material: `Shirt`, `Pants`, `Leather` (belt and feet), `Socks`, `Hair`, `Skin`, `EyeWhite`, `Iris`.
- The skin texture is not embedded: it loads from `../../base/textures/skin/`. Keep the folder layout or set your own map.
- The rig is not the 15-bone Three Kingdoms rig; those clips do not play on it without retargeting.

CC0 1.0: derived from the MakeHuman base mesh and targets (CC0) through cloudball `assets/players.b64.txt`. Rebuild with `base/tools/pack_to_glb.py`.

## Cruise-ship furniture and fittings (26)

An ageing luxury liner: mahogany, brass, red velvet, cream paint. `index.json` lists every model with Chinese name, size, triangle count, and its movable parts.

- Metres, base at y = 0, front faces +z. Things that hang on a wall have their back at z = 0; the ceiling lamp has its top at y = 0.
- Movable parts (doors, trunk lid, slot lever, roulette wheel, shower curtain, seat) are separate nodes with the origin on the hinge or axle: just rotate the node.
- `buffet_table`, `kitchen_counter` and `balcony_railing` are 1.6 m wide and can be placed end to end.
- Textures are shared in `tex/`, not embedded: keep the folder layout. Soft shadows are baked into vertex colours (`COLOR_0`).
- All geometry and textures are made by code: `tools/cruise/textures.py` and `tools/cruise/shapes.py` (`pip install bpy opencv-python-headless`). Change a shape there and run `python3 tools/cruise/shapes.py <name>`. `display_case` and `costume_rack` (with its `_mid`) come from `tools/cruise/showcase.py`, `beach_cabin` and `ad_board` from `tools/cruise/leisure.py`. `roulette_table`, and `roulette_skirt`, `lounger_towel` (each with its `_mid`) come from `tools/cruise/hiding.py`. `grand_piano`, and `folding_screen`, `theatre_seat`, `prop_trunk` (each with its `_mid`) come from `tools/cruise/salon.py`, their pictures from `python3 tools/cruise/salon_tex.py styles/modern/realistic/tex`; they have material names of their own (`FrenchPolish`, `Plush`, `PianoLacquer`, `Hide` ...). `watertight_door`, `fire_box` and `emergency_phone` (with its `_mid`) come from `tools/cruise/alarms.py`; `trash_cart` from `tools/cruise/carts.py`, `staff_locker`, `laundry_cart` and `roll_cage` (both with `_mid`) and `towel_cart` from `tools/cruise/backstage.py`, `bookcase` and `double_bed` (with its `_mid`) from `tools/cruise/cabin.py`; the door's `leaf` is one mesh, a child of `body`.
- Reference sheets: `docs/refs/cruise/`.
- People in `characters/`: 8 passengers and crew, each with a `_zombie` on the same body, first person hands, and `people_clips.glb` with every motion. `people_moves.glb`: everyday walking, jogging, running and three ways of standing with both hands free, feet that do not slide, and holding a forearm up to be looked at (`tools/moves/moves.py`). Made by `tools/cruise/people.py` (needs the MakeHuman data, see its top); 15-bone rig shared with the `civ_*` villagers. The two crew members then get their uniform from `tools/cruise/crew.py`: running `people.py` for them brings the old torn shirt back.

CC0 1.0, original work: designed with the owner's own AI-generated reference images.

## The liner and its decks

`vehicles/ocean_liner.glb` is the whole ship from outside: 330 m, bow towards +z, waterline at y = 0. The other parts build four walkable decks (crew passage, indoor street, cabins, top deck).

- Wall pieces (`interiors/walls/`) are 1.6 m wide and 3.4 m high with their back at z = 0; `gallery_edge` has the floor at y = 0 and hangs 0.6 m below it; stairs rise 4 m over 6.4 m from +z to -z.
- `<name>_mid.glb` is a light copy for scenes with hundreds of pieces. Made by `tools/cruise/lod.mjs`.
- Rebuild: `python3 tools/cruise/ship_textures.py styles/modern/realistic/tex`, then `python3 tools/cruise/ship.py [name ...]`. The lifeboat (node `cover` is the lid, hinge on the +x side): `python3 tools/cruise/lifeboat.py`. The bar (`bar_counter`, `bar_shelf`): `python3 tools/cruise/bar.py`. The dining set (`round_table`, `buffet_table`, both with `_mid`, `kitchen_counter`, `kitchen_cupboard`): `python3 tools/cruise/dining.py`. Its own materials `SteelSheet`, `Napery`, `Jacquard`, `GoldSatin`, `Gilt` and `Crystal` get their pictures from `python3 tools/cruise/dining_tex.py styles/modern/realistic/tex`. The generator set and the washing machine (`engine_block`, `washing_machine`): `python3 tools/cruise/machines.py`. The two planters (`planter_tree`, `round_planter`): `python3 tools/cruise/planters.py`. The chandelier, `tube_lamp` and `lamp_post`: `python3 tools/cruise/lamps.py`. `cargo_crates`, `luggage_pile` and `ceiling_lamp` (with its `_mid`): `python3 tools/cruise/freight.py`; their boards, stitched hide and sheet of stencils and labels (all names invented) come from `python3 tools/cruise/freight_tex.py styles/modern/realistic/tex`.

All original, CC0. Layout follows how large liners are arranged in general; no real ship, name or logo is copied.

## Off-road trucks and river valley (20)

An old off-road truck and a grey slate valley in the rain. `index.json` lists sizes, triangle counts, movable parts and their pivots. Most have `_mid` and `_far` copies. Pictures are inside the files, except the leaves and bark in `nature/tex/`.

**Truck** (`vehicles/offroad_*`), our own design: no real make, badge or plate.
- `offroad_body` comes without wheels. Recolour with the colour of material `Paint` (default yellow). Moves: `door_l`, `door_r` (about y), `tailgate` (hinge at its foot, about x), `hood`. The mud on the paint is a thin see-through layer of its own (material `Mud`, webp picture), so it stays mud-coloured when `Paint` changes.
- `offroad_wheel` turns about x, outside towards +x; turn it 180 degrees about y for the right side. Places: x = +-0.80, y = 0.44, z = 1.20 (front) and -1.15 (rear).
- `offroad_roof_rack` goes at (0, 1.846, -0.68).
- `offroad_cockpit` is the inside seen by the driver, same origin as the body. Hide the body's `cabin` and `windshield` when it is in. Eye about (0.36, 1.50, -0.12) looking to +z. Moves: `wiper_l`, `wiper_r` (about the glass normal), `steering_wheel`, `mirror`.

**Pickup** (`vehicles/pickup_body`), double cab, also our own design; made to be flooded, with a full `cabin` behind the glass.
- Uses `offroad_wheel` at x = +-0.85, y = 0.44, z = 1.62 (front) and -1.68 (rear). Recolour with `Paint` (default dark grey).
- Moves: `door_fl`, `door_rl` (left, about y, open = -1.0 rad), `door_fr`, `door_rr` (right, +1.0), `tailgate` (about x, open = -1.4), `hood`. `bed_rack` (rack, boards, water cans) can be hidden.
- 56,000 triangles: use `_mid` beyond about 15 m.

**Props**: `crate_tool` (moves: `lid`), `duffel_bag`, `radio_mobile` (loose part `mic`), `tow_rope`.

**Valley** (`nature/`)
- `slate_bank` is a 6 x 4 m patch with sunken edges: overlap them. `slate_cliff` (14 x 9 m) and `forest_slope` (90 x 62 m, for 40 m away or more) have a front only; put trees in front of the slope.
- Trees and shrub: cut-out leaves (`MASK`), webp pictures (`EXT_texture_webp`). Always draw them with InstancedMesh. `silvergrass` is real blades with `uv` and `uv1` like the dry grass in `three-kingdoms/realistic/nature`.
- Water, spray, drops on the glass and mist belong to the game.

CC0 1.0, original work, all made by code: `tools/offroad/` (`vehicles.py`, `pickup.py`, `gear.py`, `river.py`, `plants.py`, then `pack.py`). Body, wheel and roof rack now come from `truck.py` (run it after `vehicles.py` and `pack.py`); `slate_cliff`, `slate_bank` and `forest_slope` from `valley_field.py`.

## Everyday cars (`vehicles/cars/`): saloon, hatchback, city car, coupe, nineties saloon

Our own designs: no real make, no badge, the plates are blank. Made by `tools/cars/sedans.py` (then `sedans_pack.py`), CC0.

- `sedan_body`, `hatchback_body`, `citycar_body`, `coupe_body`, `sedan_90s_body` come without wheels. Empty nodes `wheel_fl`, `wheel_fr`, `wheel_rl`, `wheel_rr` mark the hubs (right-hand ones are already turned round): hang a copy of the wheel there. `index.json` -> `wheels` says which wheel, its places and its scale.
- `car_wheel_alloy` and `car_wheel_cap` turn about x, outside towards +x, radius 0.32 m.
- Recolour with the colour of material `Paint`: its picture is white, the default colour is only a factor.
- Nodes: `door_*` (left ones open with about -1.0 rad about y, right ones +1.0), `hood`, `trunk` or `tailgate`, `headlight_l`, `headlight_r`, `taillight_l`, `taillight_r`, `bumper_front`, `bumper_rear`, `steering_wheel`, `cabin`, `plate_f`, `plate_r` (hide them or put your own text on `Plate`). Pivots are in `index.json`.
- Lamps: make `Headlight`, `Taillight` and `Indicator` glow to switch them on.
- Around 50,000 / 13,500 / 3,500 triangles: use `_mid` beyond about 12 m, `_far` beyond about 40 m.

## Work trucks (`vehicles/cars/truck_*`): drop-side, canvas, box, garbage, concrete mixer

Lorries as they are seen in Taiwanese streets. Our own designs: no real make, badge, office name or plate (plates are blank: nodes `plate_f`, `plate_r`). Made by `tools/cars/trucks.py`, CC0.

- Bodies: `truck_flatbed`, `truck_canvas`, `truck_box`, `truck_garbage`, `truck_mixer`, each with `_mid` (beyond about 12 m) and `_far` (beyond about 40 m). They come without wheels.
- Wheels: empty nodes `wheel_*` carry place, turn and scale: hang a copy of the wheel named in `index.json` (`wheel`) on each. A wheel turns about its own x. Outer rear wheels of a pair are put on the other way round, so they show their hollow side, as on real lorries.
- Recolour with the colour of the materials `Paint` (cab), `Canvas`, `Box` (cargo box), `Body` (garbage container), `Drum` and `Stripe` (mixer): the pictures under them are white.
- Moves (radians, from the pivots in `index.json`): `door_l` about y -1.0, `door_r` +1.0; `gate_l` about z -1.57, `gate_r` +1.57, `tailgate` of the two open lorries about x -1.57; `cargo_door_l` about y -1.8, `cargo_door_r` +1.8, `side_door` -1.8; garbage: `tailgate` about x +0.9, `packer` about x (it hangs on `tailgate`, with the foot boards and back lamps); mixer: `drum` spins about its own z (the slant is in the node), `chute` swings about y.
- Lamps are nodes (`headlight_l`, `headlight_r`, `taillight_l`, `taillight_r`, `marker_lamps`, `beacon*`): light up `Headlight`, `Taillight`, `Indicator`, `Reverse`, `Beacon`. Seats, dash and `steering_wheel` are inside; hide `cabin` far away.
- Hide `canvas` on `truck_canvas` for the bare hoops.

## The drowned, a truck driver and a rescue rope (11)

- `apparitions/drowned_1` to `drowned_9`: nine different people, men and women, standing still, faces turned into a spiral. Turn the picture of material `SpiralFace` (centre 0.5, 0.5) to make the face move; share it with the emissive map. Meant for murky water, 3.5 m or more away. Feet at y = 0.
- `characters/driver_man`: a man seated with his hands out to a wheel, same 24 bones as `athletes/`. Turn bone `head`. In `vehicles/pickup_body` he sits at (0.40, 0.02, 0.13).
- `props/rescue_rope`: hangs down, origin at the top of its `loop`. Flat tow strap with a sewn eye; made by `tools/drowned/rope.py` (run it again after `build.mjs`, which still writes the old round one).
- All made by `tools/drowned/build.mjs`: change a line in `PEOPLE` and run it again. The driver's clothes, boots, cap and hair come from `tools/drowned/driver.py`: run it after, on the file `build.mjs` made.

CC0 1.0. Bodies derived from `athletes/athlete_normal.glb` (MakeHuman, CC0); the rest is original work.

## Bank beside a road (7): `nature/bank/`

What covers a slope beside a road: knee-high grass, low grass that lies over the kerb, grass with seeds, a patch 2.7 m wide for further away, and three slate stones (boulder, slab, shard) that sit half in the earth. The grass is bent blades coloured by their corners, 144 triangles near, 32 to 48 `_mid`, 26 to 39 `_far`, no picture; base at 0. `TEXCOORD_0.y` and `TEXCOORD_1.x` = how much a corner moves in the wind. The stones share one picture, `tex/bank_stone_c.webp`, so all of them fit in one draw call. Made by `tools/nature/bank.py`; laid out and drawn by `bankRules` and `createForestAround` of partmoor. CC0 1.0.

## Hill wood (13): `nature/forest/`

Trees and undergrowth of a warm, wet hill wood, made to be drawn by the thousand: two slim broadleaf trees with bare limbs, two round ones, two Japanese cedars, two saplings, a clump of bamboo, a wild shrub, roadside weeds with small white flowers, a fern, a giant taro. `nature/silvergrass` goes with them.

| | triangles | use |
|---|---|---|
| `<name>` | trees 900 to 2,100, undergrowth 100 to 260 | up to about 30 m |
| `<name>_mid` | trees 180 to 450, undergrowth 20 to 46 | 30 to 85 m |
| `<name>_far` | trees 48, undergrowth 6 | beyond: pictures of the near one, three from the sides and one from above |

- One mesh and one material each. All near and mid files share `tex/forest_c.webp` and `forest_n.webp`, all far ones `tex/forest_far_c.webp`: load each picture once and draw with instancing.
- Normals point out from the crown, so a tree is lit as one round thing. For the best look do not turn the normal round on the back of a leaf, and fade a card that is seen from its edge.
- `COLOR_0` is how much light gets in there. `TEXCOORD_1`: x = how much it moves in the wind (0 is wood, above 0.05 is leaf), y = a number per branch.
- Small copies of a cut-out picture lose their leaves: lower the alpha cut-off with distance.
- Metres, foot at y = 0 (trunks go 0.35 m into the ground), +y up. Scale 0.75 to 1.25 for more sizes.
- Remake: `python3 tools/forest/atlas.py`, `python3 tools/forest/trees.py`, `node tools/forest/bake.mjs`, `python3 tools/forest/trees.py far`.

CC0 1.0, original work, all drawn by code; no photograph and nobody else's model.

## Street pots (3): `nature/pots/`

A clay pot, a brown plastic pot and a polystyrene box grown full, as they stand along Taiwanese house fronts. `<name>` 140 to 240 triangles (up to about 20 m), `<name>_mid` 74 to 120.

- One mesh, one material, one shared picture `tex/pots_c.webp` (its leaves are cut from the hill wood's). Draw them like the hill wood: cut-out, both sides, do not turn the normal round; `COLOR_0` is how much light gets in.
- Metres, foot at y = 0. CC0 1.0, made by `tools/nature/pots_real.py`.

## Street cars: SUVs, vans, taxi

`vehicles/cars/`, made by `tools/cars/vans.py`. Our own designs: no real make, badge, plate or company name. All have `_mid` and `_far`; sizes, moving parts and wheel places (`note`) are in `index.json`.

- Bodies come without wheels. A wheel turns about x, outside towards +x; turn it 180 degrees about y for the right side.
- Recolour with the colour of material `Paint` (white picture underneath). Number plates are blank.
- Moves: `door_fl`, `door_rl` (left, about y, open = -1.0 rad), `door_fr`, `door_rr` (right, +1.0), `tailgate` (about x, open = +1.2), `hood` (about x, open = -0.7), `steering_wheel`.
- `mpv` and `van_box` have sliding rear doors: move `door_rl` / `door_rr` 0.07 out in x, then back in z (`note` says how far). `van_box` has no `hood`.
- `taxi_estate`: `roof_sign` is the light box (material `SignLamp`); hide it for an ordinary estate car.
- Lamps are nodes of their own (`headlight_l`, `headlight_r`, `taillight_l`, `taillight_r`): light up their materials `Headlight`, `Taillight`, `Indicator`.
- Seats, dashboard and wheel are in `cabin` and `steering_wheel`; hide both far away.

CC0 1.0, original work, all made by code.

## Big and official cars: city bus, coach, ambulance, patrol car, fire engine

`vehicles/cars/`, made by `tools/cars/service.py`, CC0. Our own designs: no real make, badge, unit name or plate; the ambulance has no protected emblem. Letters (救護車, 警察, 消防車) sit in node `marking`, those on a door or bonnet in `marking_<door>` (a child of it, so they move along); hide them if not wanted.

- `bus_city`, `coach`, `ambulance`, `police_car`, `fire_engine` come without wheels. `index.json` -> `wheels` says which wheel goes where (`file`, and `file_rear` where the back axle has twin tyres; places are for the left side, put a second one at -x turned 180 degrees about y). Wheels turn about x: `service_wheel_large` (front of big ones), `service_wheel_dual` (twin, behind), `service_wheel_small`.
- Recolour with materials `Paint` and `Accent` (second colour); their pictures are white.
- Flashing lights are nodes: `beacon_l`, `beacon_r` (roof bar), and `beacon_front_*`, `beacon_side_*`, `beacon_rear_*` where fitted. They share materials `Beacon_red` / `Beacon_blue`: clone the material before making one node glow. Lamps: `headlight_*`, `taillight_*`, `indicator_*`; `worklight` on the ambulance and fire engine.
- Doors, `steering_wheel`, `monitor` (water cannon), `stretcher`, `hood` turn or move about the pivots in `index.json`. Route signs of the bus: `sign_front`, `sign_side`, `sign_rear`.
- Use `_mid` beyond about 20 m and `_far` beyond about 60 m.

## Townhouse furniture (`furniture/home/`)

`sofa`, `coffee_table`, `tv_cabinet`, `fridge`: a living room and kitchen of today. Metres, base at y = 0, front +z, centred (put the -z side against the wall), shared textures in `tex/`, soft shadows in `COLOR_0`. The family altar is `../../taiwan/realistic/furniture/altar_table.glb`. CC0 1.0, all made by code: `python3 tools/house/furniture.py`.

## Ruined-city street pieces

`street/`, `vehicles/wrecks/` and two things in `props/` (military backpack, arm bandage). Metres, front +z; `fire_escape` has its back at z = 0, its drop ladder ends 0.9 m above y = 0; `pole_fallen` starts at its stump (origin) and runs towards +x; `litter_*` are patches meant to be repeated and turned. One shared picture, `tex/debris_c.jpg` (16 tiles), with tint and soft shadow in `COLOR_0`. All made by code: `python3 tools/street/apocalypse.py [name ...]` (needs numpy, scipy, pillow); `vehicles/wrecks/sedan_wrecked.glb` is our `sedan_body_mid` crumpled and rusted by `python3 tools/street/wreck.py`. No text, no logo.
