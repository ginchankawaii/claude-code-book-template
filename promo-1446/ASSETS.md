# 素材の出典とライセンス

取得日: 2026-12-25。全て無料。有料の素材・サービスは使っていない。

## Poly Haven（CC0）

Poly Haven は全アセットを CC0（パブリックドメイン相当、表示義務なし）で配布している。
各ファイルは Poly Haven の公開API（`https://api.polyhaven.com/files/<ID>`）が返したURLから取得した。
取得URLの一覧は `assets/assets.json`。
注意: ライセンスページ（polyhaven.com/license）はこの作業環境から開けなかったため、
CC0 であることは Poly Haven の公表方針に基づく記載で、ページ本文を今回確認したものではない。

| ファイル（assets/） | アセットID | 名称 | 作者 | 用途 | ライセンス |
|---|---|---|---|---|---|
| kloofendal_overcast_puresky_2k.hdr | kloofendal_overcast_puresky | Kloofendal Overcast (Pure Sky) | Greg Zaal | 曇天の空と環境光 | CC0 |
| asphalt_02_{diff,rough}.jpg | asphalt_02 | Asphalt 02 | Rob Tuytel | 道路 | CC0 |
| concrete_wall_008_{diff,rough}.jpg | concrete_wall_008 | Concrete Wall 008 | Dario Barresi, Charlotte Baglioni | 防潮堤、階段、基礎 | CC0 |
| concrete_floor_worn_001_{diff,rough}.jpg | concrete_floor_worn_001 | Concrete Floor Worn 001 | Dimitrios Savva, Rico Cilliers | 岸壁、町の地面 | CC0 |
| grey_roof_tiles_02_{diff,rough}.jpg | grey_roof_tiles_02 | Grey Roof Tiles 02 | Rob Tuytel | 屋根 | CC0 |
| painted_plaster_wall_{diff,rough}.jpg | painted_plaster_wall | Painted Plaster Wall | Amal Kumar | 外壁、室内の壁 | CC0 |
| forest_leaves_03_{diff,rough}.jpg | forest_leaves_03 | Forest Leaves 03 | Rob Tuytel, Dimitrios Savva | 冬枯れの山肌 | CC0 |
| corrugated_iron_02_{diff,rough}.jpg | corrugated_iron_02 | Corrugated Iron 02 | Jenelle van Heerden, Sergej Majboroda | 港の上屋 | CC0 |
| wood_planks_grey_{diff,rough}.jpg | wood_planks_grey | Wood Planks Grey | Rob Tuytel | 予備（最終版では未使用） | CC0 |

各アセットの `_nor.jpg`（法線マップ）も取得したが、最終版では使っていない。

## フォント

| 素材 | 用途 | ライセンス |
|---|---|---|
| IPAゴシック（ipag.ttf、作業環境に同梱） | 字幕・注意表示・タイトル | IPAフォントライセンス v1.0（映像への利用可。フォントファイル自体は同梱・再配布していない） |

## ソフトウェア

| 名称 | 版 | ライセンス | 用途 |
|---|---|---|---|
| Blender（Python モジュール bpy） | 5.3.1 | GPL | モデル生成、Cycles での描画 |
| ffmpeg（libx264、aac） | 6.1.1 | GPL/LGPL | MP4 書き出し |
| NumPy、Pillow | 2.5.3、13.0.0 | BSD、HPND | 水の計算、音の合成、字幕と色調整 |

## 自作したもの（外部素材なし）

- 町・港・防潮堤・家・電柱・車・船・人物・室内などのモデル: `scripts/build_scene.py` が全て手続き生成
- 水の動き（カット6）: `scripts/sim_water.py` の浅水流計算
- 音: `scripts/audio.py` が全て数値合成。録音素材、実在の警報音・放送・人の声は不使用
- 実在の町名、店名、企業ロゴ、ナンバープレートは描いていない

## 使わなかったもの

- 報道機関・YouTube の映像: 取得していない
- 東北地方整備局 震災伝承館の写真・動画: 転載に事前申込みが必要なため取得していない
