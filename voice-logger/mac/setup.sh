#!/bin/bash
# MindClip: MacBook だけで「録音 → 文字起こし → 要約 → Obsidian の日記」を自動で回すための準備。
#
#   bash voice-logger/mac/setup.sh                       # 保管庫は ~/MindClipVault
#   MINDCLIP_VAULT=~/別の保管庫 bash voice-logger/mac/setup.sh
#
# 何度実行してもよい（既存の config.toml は上書きしない）。やること:
#   1. Homebrew で ffmpeg・ollama・Python を入れる
#   2. メモリ量に合わせて要約用のモデルを取得（Ollama は Mac の GPU を使う）
#   3. voice-logger を ~/MindClip/venv に入れ、文字起こしモデルを先に取得
#   4. ~/MindClip/config.toml を作る
#   5. inbox 監視をログイン時に自動起動する (launchd)
#   6. 録音の切り替えスクリプト ~/MindClip/bin/mindclip-rec を置く
#
# ネットにつなぐのは、この準備（ソフトとモデルの取得）のときだけ。
# 準備のあとの録音・文字起こし・要約は Mac の中だけで行う。
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
VL="$(cd "$HERE/.." && pwd)"
BASE="${MINDCLIP_HOME:-$HOME/MindClip}"
VAULT="${MINDCLIP_VAULT:-$HOME/MindClipVault}"
LABEL="local.mindclip.watch"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

say() { printf '\n== %s\n' "$*"; }
die() { printf '\n!! %s\n' "$*" >&2; exit 1; }

[ "$(uname -s)" = Darwin ] || die "macOS で実行してください"
[ "$(uname -m)" = arm64 ] || echo "注意: Intel Mac です。Apple シリコンより大幅に遅くなります"

# 日記の書き込み先がクラウド同期フォルダなら止める（録音の要約が家の外へ出るため）
case "$VAULT" in
  *"/Library/Mobile Documents/"*|*"/Library/CloudStorage/"*|"$HOME/Documents"*|"$HOME/Desktop"*)
    die "保管庫 $VAULT は iCloud などで同期される場所です。同期されない場所（既定の ~/MindClipVault など）を指定してください" ;;
esac

command -v brew >/dev/null || die "Homebrew が必要です。https://brew.sh の手順で入れてから、もう一度実行してください"
BREW="$(brew --prefix)"

say "1/6 ffmpeg・ollama・Python を入れます"
brew install ffmpeg ollama python@3.12
brew services start ollama
FFMPEG="$BREW/bin/ffmpeg"
PY="$BREW/bin/python3.12"

MEM_GB=$(( $(sysctl -n hw.memsize) / 1073741824 ))
if   [ "$MEM_GB" -ge 24 ]; then MODEL="qwen3:14b"; CHUNK=8000; CTX=16384
elif [ "$MEM_GB" -ge 16 ]; then MODEL="qwen3:8b";  CHUNK=6000; CTX=12288
else                            MODEL="qwen3:4b";  CHUNK=4000; CTX=8192
fi

say "2/6 要約用モデル $MODEL を取得します（メモリ ${MEM_GB}GB）"
for _ in $(seq 1 30); do
  curl -fsS http://127.0.0.1:11434/api/version >/dev/null 2>&1 && break
  sleep 1
done
"$BREW/bin/ollama" pull "$MODEL"

say "3/6 voice-logger を入れて、文字起こしモデルを取得します"
mkdir -p "$BASE"/{bin,logs,inbox,archive,state,failed,recording}
[ -x "$BASE/venv/bin/python" ] || "$PY" -m venv "$BASE/venv"
"$BASE/venv/bin/pip" install -q --upgrade pip
"$BASE/venv/bin/pip" install -q "$VL"
"$BASE/venv/bin/python" -c \
  "from faster_whisper import WhisperModel; WhisperModel('large-v3-turbo', device='cpu', compute_type='int8')"

say "4/6 設定ファイル $BASE/config.toml"
mkdir -p "$VAULT/Daily Notes"
if [ -e "$BASE/config.toml" ]; then
  echo "既にあるので変更しません"
else
  cat >"$BASE/config.toml" <<EOF
# MindClip (Mac) の設定。setup.sh が作成。
[paths]
inbox = "$BASE/inbox"
archive = "$BASE/archive"
state = "$BASE/state"
failed = "$BASE/failed"
obsidian_vault = "$VAULT"
daily_notes_dir = "Daily Notes"

[whisper]
model = "large-v3-turbo"
device = "cpu"
compute_type = "int8"
language = "ja"
offline = "auto"           # 取得済みのモデルがあれば一切通信しない

[ollama]
url = "http://127.0.0.1:11434"
model = "$MODEL"           # メモリ ${MEM_GB}GB に合わせて選んだもの
chunk_chars = $CHUNK
num_ctx = $CTX
timeout_sec = 600
num_predict = 1536
think = false

[watch]
max_failures = 5
retry_base_sec = 60
retry_max_sec = 3600
min_age_sec = -1
EOF
fi

say "5/6 inbox の監視をログイン時に自動起動します"
mkdir -p "$HOME/Library/LaunchAgents"
cat >"$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$BASE/venv/bin/voice-logger</string>
    <string>--config</string><string>$BASE/config.toml</string>
    <string>watch</string>
    <string>--interval</string><string>10</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key><string>$BREW/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
    <key>HF_HUB_DISABLE_TELEMETRY</key><string>1</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ProcessType</key><string>Background</string>
  <key>StandardOutPath</key><string>$BASE/logs/watch.log</string>
  <key>StandardErrorPath</key><string>$BASE/logs/watch.log</string>
</dict>
</plist>
EOF
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"

say "6/6 録音の切り替えスクリプトを置きます"
sed "s|__FFMPEG__|$FFMPEG|" "$HERE/mindclip-rec" >"$BASE/bin/mindclip-rec"
chmod +x "$BASE/bin/mindclip-rec"

cat <<EOF

完了しました。
  録音の開始／停止 : $BASE/bin/mindclip-rec
  日記の保管庫     : $VAULT （Obsidian の「保管庫を開く」→「フォルダを保管庫として開く」）
  処理のログ       : $BASE/logs/watch.log
  要約モデル       : $MODEL

次に「ショートカット」アプリで録音ボタンを作ります（voice-logger/mac/README.md の手順 3）。
EOF
