# 道頓堀の3Dの町

戎橋のまわり 東西810m × 南北562m。見る：https://sorafjah.github.io/maps/doutonbori/

## 別のゲームに置く
three@0.169.0 を importmap で `three` として読み込んだページで：

```js
import { loadTown } from 'https://sorafjah.github.io/maps/doutonbori/town/town.js';
const town = await loadTown({ quality: 'high' });   // スマホで重いときは 'low'
scene.add(town.group);
town.setNight(1);          // 0=昼 1=夜（窓・看板・川が光る）。空と太陽の明かりはゲーム側で用意する
// 毎フレーム
town.update(dt);
```

- まわりの町なみ：`loadTown({ around: true })` で、外側 約700m の景色（約6,400軒、12万三角形、2MB）が付く。見るだけで、当たり判定なし、壊せない、影は落とさない。`town.around.visible=false` で消せる
- 遠くは `scene.fog` のかすみに溶ける作りなので、`around` を使うときは Fog を入れる（ビューアは 260〜1150m）。空の地平線と床も Fog と同じ色にすると切れ目が出ない

`town/` フォルダ（約6MB）をまるごとコピーして使ってもよい。

- 単位は m。x=東、z=南、y=標高。原点は戎橋の中央。範囲は `town.bounds` = [x最小, z最小, x最大, z最大]
- 影：`renderer.shadowMap` を使えばそのまま影が出る。建物は動かないので `shadowMap.autoUpdate=false` にして、壊したときだけ `needsUpdate=true` にすると軽い

### 建物を壊す・隠す（番号 id か、部品 o を渡す）
| 書き方 | すること |
|---|---|
| `town.buildings` / `town.objects` | 建物1,470軒／橋・アーケード・高速道路・並木・街灯も含む全部。`{id, kind, x, y, z, h, fp(足元の形), top, floors, hidden}` |
| `town.collapse(o, {dir:{x,z}, time, onEnd})` | くずれて沈む |
| `town.hide(o)` `town.show(o)` `town.reset()` | 隠す・戻す・全部もどす |
| `town.setTransform(o, {pos, quat, scaleY})` | ずらす・傾ける・低くする |
| `town.tint(o, 色)` `town.lights(o, 0)` | 色を変える・明かりを消す |
| `const m = town.detach(o); scene.add(m)` | 1軒だけ取り出す（投げる、持ち上げるなど）。原点は足元の中心 |

### 当たり判定と地面
| 書き方 | 返るもの |
|---|---|
| `town.ground(x, z)` | 地面の高さ。橋の上も含む。`{bridge:false}` で橋の下（川の水面・遊歩道） |
| `town.kindAt(x, z)` | `road` 車道、`walk` 歩道、`street` 商店街、`riverwalk` 遊歩道、`water` 川、`lot` 敷地 |
| `town.touching(x, z, 半径, y)` | 触れている建物・木の一覧（y より低いものは除く） |
| `town.pushOut(x, z, 半径, y)` | 建物にめり込まない位置 `{x, z, hit}` |
| `town.raycast(位置, 向き, 距離)` | 最初に当たる部品 `{object, point, distance}` |

隠した・壊した建物は判定からも消える。橋の柵と看板には当たり判定がない。

Blender などで使うときは、建物1軒＝1部品の GLB：https://sorafjah.github.io/threejs/doutonbori/doutonbori.glb

## データの出典と利用条件（使うゲームの中にも書くこと）
> 建物・道：「3D都市モデル（Project PLATEAU）大阪市（2025年度）」（国土交通省）を加工して作成
> 地面の高さ：「地理院タイル（標高タイル DEM5A）」（国土地理院）を加工して作成
> 川・橋・歩道・高速道路の位置：© OpenStreetMap contributors

- PLATEAU：[サイトポリシー](https://www.mlit.go.jp/plateau/site-policy/)。出典を書けば商用も加工もできる
- 地理院タイル：[利用規約](https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html)。出典を書く
- OpenStreetMap：[ODbL 1.0](https://www.openstreetmap.org/copyright)。表示が必要。`town.json` / `town.bin.gz` を作り変えて配るときは、その地図データも ODbL で公開する（Overture Maps Foundation 2026-12-16.0 版から取得）

## 本物のデータと、想像で作ったところ
- 本物：建物の位置・形・高さ（川の両側は屋根の形つき＝LOD2、南端は箱＝LOD1）、道の形、川と橋の位置、横断歩道、地面の高さ
- PLATEAU のこの範囲には壁の写真が入っていない（2025年度版で確認）。窓・壁の色・店先はコードで描いた
- まわりの町なみ（外側 約700m）も本物の位置と高さ（LOD1 の箱、小さな家は遠いほど省略）。道・川・高速道路の位置も実データ。壁の色と窓、橋の細部は想像
- 想像：看板（店名と絵はすべて架空）、屋上の設備、観覧車・橋・アーケードの細部、並木と街灯、水面（標高0.5m）・遊歩道（1.3mと2.3m）・高速道路（地面から11m）の高さ

## 作り直すとき（tools/）
`ex.py`（PLATEAU の CityGML を読む）→ `build.py <作業フォルダ> ../town <版>`（組み立て）、`art.mjs`（壁と看板の絵）、`glb.py`（GLB）。まわりは `around_ex.py`・`around_ov.py`・`around_dem.py` → `around.py <作業フォルダ> ../town`（build.py のあとに）。更新したら `?v=日付` と VERSION をそろえる。確認は `test/`。
