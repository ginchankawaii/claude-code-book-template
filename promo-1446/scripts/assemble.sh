#!/bin/sh
# Encode the final sequence + soundtrack to MP4 (H.264 + AAC), exactly 720 frames at 24 fps.
#   sh scripts/assemble.sh [seq_dir] [output.mp4]
set -e
cd "$(dirname "$0")/.."
SEQ="${1:-seq}"
OUT="${2:-out/promo_1446.mp4}"
mkdir -p out
ffmpeg -y -loglevel error -framerate 24 -start_number 0 -i "$SEQ/s%04d.png" -i out/soundtrack.wav \
  -frames:v 720 -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -r 24 \
  -c:a aac -b:a 192k -ar 48000 -t 30 -movflags +faststart "$OUT"
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate,nb_frames -of default=nw=1 "$OUT"
