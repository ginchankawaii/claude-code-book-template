# 「14:46」（仮題）30秒プロモ映像

2011年3月11日の東日本大震災を題材にした津波避難ゲームのプロモ映像。伝えたいことは「揺れたら、すぐ高台へ」。
舞台は架空の三陸の港町で、実在の町名・店名・ロゴは出していない。全編CG、音は全て合成。

- 完成動画: `out/promo_1446.mp4`（1920x1080、24fps、720フレーム＝30.0秒、H.264 + AAC）
- 調査資料と出典: `reference.md`
- 素材のライセンス: `ASSETS.md`
- 各カットの静止画: `stills/final/`

## 作り直す手順

必要なもの: Python 3、`pip install bpy numpy pillow`、ffmpeg、IPAゴシック（`fonts-ipafont-gothic`）。GPUは不要（Cycles CPU）。

```sh
python3 scripts/build_scene.py          # 町を生成 → blend/town.blend（約15秒）
python3 scripts/sim_water.py --t0 22    # カット6の水の計算 → data/flood.npz（約30秒）
python3 scripts/render.py --frames 0-647  # PNG連番 → frames/（4コアCPUで約4.7時間。中断しても続きから再開）
python3 scripts/audio.py                # 音の合成 → out/soundtrack.wav
python3 scripts/finish.py               # 暗転・ディゾルブ・色調整・字幕 → seq/
sh scripts/assemble.sh                  # MP4書き出し → out/promo_1446.mp4
```

`blend/`、`frames/`、`seq/` は上の手順で再生成できるため Git に入れていない。
Blender で `blend/town.blend` を開いた場合、フレームを動かすには内蔵テキスト `anim.py` を一度実行する
（キーフレームを使わず、フレームごとに `anim.apply()` が全ての位置を決める方式）。

## スクリプト

| ファイル | 役割 |
|---|---|
| `scripts/layout.py` | 町の寸法、地形、カット表（共通定義） |
| `scripts/build_scene.py` | 町・港・室内のモデルと質感を手続き生成 |
| `scripts/anim.py` | カメラ、揺れ、人物、水位などフレームごとの動き |
| `scripts/sim_water.py` | 防潮堤を越える水の浅水流計算（画面に映る範囲だけ） |
| `scripts/render.py` | 再開可能な連番描画 |
| `scripts/audio.py` | 音の合成 |
| `scripts/finish.py` | 字幕・注意表示・色調整・1080pへの拡大 |
| `scripts/assemble.sh` | ffmpeg での書き出し |

## 制約と既知の限界

- 描画は 1280x720 で行い、仕上げで 1920x1080 に拡大している（1080p で直接描くと約21時間かかるため）
- モデルは簡素なローポリ。人物は遠景の後ろ姿だけ
- 水の速さ・色・音などは `reference.md` に「仮の設定」と明記したものを含む。実測の再現ではない
- 映像資料は1本も取得・分析していない
