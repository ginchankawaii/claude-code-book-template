# MacBook だけで使う（録音 → 文字起こし → 要約 → Obsidian）

MacBook のマイクで録音し、停止したら**自動で**文字起こし・要約して Obsidian の日記に追記する。
録音も処理も Mac の中だけで完結し、家の外（インターネット）には出さない。

```
[ショートカットのボタン] → mindclip-rec が録音 (~/MindClip/recording)
        ↓ もう一度押して停止
~/MindClip/inbox  ← 録音ファイルが移る
        ↓ 常駐の voice-logger watch が 10秒ごとに見る
文字起こし (faster-whisper) → 要約 (Ollama、Mac の GPU) → ~/MindClipVault/Daily Notes/YYYY-MM-DD.md
        ↓
~/MindClip/archive へ移動
```

## 1. リポジトリを Mac に置く

ターミナルで:

```bash
git clone -b claude/local-llm-voice-device-0hcvx9 https://github.com/ginchankawaii/claude-code-book-template.git ~/mindclip
```

## 2. セットアップを実行する

[Homebrew](https://brew.sh) が無ければ先に入れる。それから:

```bash
bash ~/mindclip/voice-logger/mac/setup.sh
```

- ffmpeg・Ollama・Python を入れ、メモリ量に合わせて要約モデルを取る
  （8GB → `qwen3:4b`、16GB → `qwen3:8b`、24GB 以上 → `qwen3:14b`）。
- 初回はモデルの取得で数 GB をダウンロードする。**ネットにつなぐのはこの準備のときだけ。**
- 日記の保管庫は `~/MindClipVault`。別の場所にするなら `MINDCLIP_VAULT=~/どこか bash ...`。
  iCloud Drive・「書類」「デスクトップ」（iCloud 同期の対象になりうる）は拒否する。

## 3. まずターミナルで試す

ボタンを作る前に、ターミナルだけで最後まで通ることを確かめる。

```bash
~/MindClip/bin/mindclip-rec        # 録音開始（初回は「ターミナルがマイクにアクセス」を許可）
# 30秒ほど話す
~/MindClip/bin/mindclip-rec        # 録音停止 → inbox へ
tail -f ~/MindClip/logs/watch.log  # 「Daily Note 追記」「完了」が出れば成功（Ctrl-C で抜ける）
```

`~/MindClipVault/Daily Notes/今日の日付.md` に追記されていれば、録音から日記まで通っている。

## 4. 録音ボタンを作る（ショートカット アプリ）

1. 「ショートカット」アプリ →「＋」で新規ショートカット。名前は「MindClip 録音」。
2. アクションの検索で「**シェルスクリプトを実行**」を追加し、中身を次の 1行にする:
   ```
   ~/MindClip/bin/mindclip-rec
   ```
   （シェルスクリプトの実行が許可されていないと出たら、ショートカット アプリの
   設定 →「詳細」→「スクリプトの実行を許可」をオン。）
3. 右側の「ⓘ（ショートカットの詳細）」で
   - 「**メニューバーにピン固定**」をオン → メニューバーから 1クリックで開始／停止
   - 「**キーボードショートカットを追加**」で好きなキー（例: ⌃⌥R）
4. 1回目の実行で「マイクへのアクセス」を求められるので許可する。

押すたびに **開始 ↔ 停止** が切り替わり、右上に通知が出る。

ボタンで録音できないとき（ターミナルでは録れたのに）:
- `~/MindClip/bin/mindclip-rec status` で録音中かを見る。
- `cat ~/MindClip/recording/.log` に ffmpeg のエラーが出ている。
- 「システム設定」→「プライバシーとセキュリティ」→「マイク」で「ショートカット」がオンか。

## 5. Obsidian で保管庫を開く

Obsidian の「保管庫を開く」→「フォルダを保管庫として開く」→ `~/MindClipVault`。
**この保管庫に Obsidian Sync や iCloud を設定しない**（録音の要約が家の外へ出るため）。

## 知っておくこと

- **フタを閉じるとスリープして録音も処理も止まる。** 録音中はアイドルスリープだけを止めている。
  停止後の処理はスリープ中は止まり、起きたら続きから進む（音声は消えない）。
- **マイクを変える**（外付けマイクなど）: `ffmpeg -f avfoundation -list_devices true -i ""` で番号を見て、
  `echo ":1" > ~/MindClip/mic` のように書く。
- **うまくいかなかった音声**は 5回失敗すると `~/MindClip/failed` に移る。
- **監視の再起動**: `launchctl kickstart -k gui/$(id -u)/local.mindclip.watch`
- **リポジトリを更新したら** `setup.sh` をもう一度実行する（config.toml は上書きしない）。
- **やめるとき**: `launchctl bootout gui/$(id -u)/local.mindclip.watch` と
  `rm ~/Library/LaunchAgents/local.mindclip.watch.plist`。`brew services stop ollama`。
