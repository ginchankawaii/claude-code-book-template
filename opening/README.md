# オープニングムービー

`taki-opening.mp4` — 90秒 / 1920x1080 / 30fps / インスト曲つき。

絵と曲はすべて `src/` のコードから生成しています(画像・音源の外部素材なし)。
フォントのみ Zen Maru Gothic / Kaisei Decol / Dela Gothic One(SIL OFL 1.1、`src/fonts/LICENSE-*.txt`)を使用。

| ファイル | 役割 |
|---|---|
| `src/char.js` | 早瀬タキの立ち絵(表情10種・ポーズ7種・後ろ姿) |
| `src/scenes.js` | 全カット、セリフ、ロゴ、場面転換 |
| `src/music.py` | 曲の合成(BPM160・60小節) |
| `src/render.cjs` | MP4書き出し |

## 作り直し方

Python(numpy, scipy)、Node.js(playwright)、ffmpeg が必要です。

```bash
cd opening/src
python3 music.py /tmp/bgm.wav
node render.cjs /tmp/bgm.wav /tmp/master.mp4
ffmpeg -i /tmp/master.mp4 -c:v libx264 -preset fast -crf 22 -pix_fmt yuv420p -c:a copy -movflags +faststart ../taki-opening.mp4
```

`src/index.html` をブラウザで開くと、音なしでプレビューできます。
