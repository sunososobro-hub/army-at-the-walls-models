# people：隨機台灣人

`male.bin`、`female.bin`（頭、38 條捏臉滑桿、髮型、衣服、手臂，各三個精細度）加一張共用貼圖 `people.webp`。
用編號生人的程式是 partmoor 的 `people` 零件；15 根骨頭跟 `styles/modern/realistic/characters/people_clips.glb` 同名，動作直接套。
身體以 MakeHuman（CC0）為底，皮膚、頭髮、衣服花紋是程式畫的，沒有用任何照片。CC0 1.0。

`survivor_man.glb`：固定長相的主角（有貼圖、有骨架，約 5.4 萬面，身高 1.75 m），骨頭名稱和動作跟上面同一套。衣服身體取自 `modern/realistic/characters/guest_5`（改色、加畫），頭取自 `three-kingdoms/realistic/characters/army_cloth`，短髮和背包是程式做的；改 `tools/hero/hero.py` 重跑。CC0 1.0。
