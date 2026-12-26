# people：隨機台灣人

`male.bin`、`female.bin`（頭、38 條捏臉滑桿、髮型、衣服、手臂，各三個精細度）加一張共用貼圖 `people.webp`。
用編號生人的程式是 partmoor 的 `people` 零件；15 根骨頭跟 `styles/modern/realistic/characters/people_clips.glb` 同名，動作直接套。
身體以 MakeHuman（CC0）為底，皮膚、頭髮、衣服花紋是程式畫的，沒有用任何照片。CC0 1.0。

`survivor_man.glb`：固定長相的主角（有貼圖、有骨架，約 5.4 萬面，身高 1.75 m），骨頭名稱和動作跟上面同一套。衣服身體取自 `modern/realistic/characters/guest_5`（改色、加畫），頭取自 `three-kingdoms/realistic/characters/army_cloth`，短髮和背包是程式做的；改 `tools/hero/hero.py` 重跑。CC0 1.0。

`survivor_*.glb`（青年、中年、老年，男女各一，穿外套）和 `student_man`、`office_woman`、`uncle`、`auntie`、`grandpa`、`grandma`、`worker`、`shopkeeper`（短袖的路人）：寫實的一整個人，近中遠三級、底色／法線／ORM 三張貼圖、可換衣服顏色，由 `tools/people` 做，做法和怎麼加人看那裡的 README。路人另有 `mask`、`sleeves` 兩個網格（口罩、長袖），預設不在場景裡。`<名>_dead.webp` 是同一個人死後的底色圖，換上去就是殭屍。沒有照任何真人做。身體網格取自 MakeHuman（CC0，用到的檔列在 `SOURCES_people.json`），衣服、頭髮、鞋和所有貼圖都是程式做的。CC0 1.0。
