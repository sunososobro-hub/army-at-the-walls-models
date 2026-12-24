# taiwan-lowpoly

108 low-poly scenery models from the Yunlian Temple (雲蓮寺) web game, sorted by folder.

![all models of both Taiwan styles](../../docs/preview-taiwan.png)

| Folder | 分類 | What is in it |
|---|---|---|
| `nature/` | 植物石頭 | trees, bamboo, fern, flower pots, rock, tetrapod |
| `buildings/` | 建築攤位 | old-street house, seven shops, stalls, pavilion, huts |
| `temple/` | 廟宇 | columns, furnace, incense burner, stone lions, offering table, lighthouse |
| `lighting/` | 燈籠路燈 | lanterns, stone lanterns, lamp posts |
| `festival/` | 節慶 | dragon and lion dance, glove puppets, Christmas trees, snowman |
| `figures/` | 神像人像 | Maitreya, Kaizhang Shengwang, nine arhats, moai |
| `vehicles/` | 交通工具 | scooter, bicycle, boats, cable car cabin, hang glider, helicopter |
| `animals/` | 動物 | dolphin, hawk, tiger deity |
| `outdoor/` | 戶外家具 | bench, railing, tables, tent, telescope, basketball hoop |
| `handheld/` | 手持小物 | broom, umbrella, camera, helmet, street snacks |

- `index.json`: catalogue with Chinese name, file, triangle count, size in metres, and `mid` / `far` files where they exist. Paths are relative to this folder
- Units are metres, base at y = 0, front faces +z. `animals/dolphin` and `animals/hawk` have their origin at the body instead
- `<name>_mid.glb` and `<name>_far.glb` are lower-detail versions; the game switches at about 30 m and 80 m
- Colours are standard glTF, so they look right in Blender and in three.js with sRGB output. The copies inside the Yunlian Temple repo hold unconverted numbers: do not swap these files into that game without changing its colour handling
- Static, no animations. Original work: drawn by the game's code, or remodelled from it in Blender
- CC BY 4.0, credit "Yunlian Temple by sunososobro-hub"
