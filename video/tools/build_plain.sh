#!/bin/bash
# Plain cut: raw chart (watermark removed), no title band, no captions,
# cost summary at the end.
#
#   [ 0:00 - 0:43 ]  raw chart run, 1920x582 strip centred on background
#   [ 0:43 - 0:49 ]  cost card
#
# Usage: bash tools/build_plain.sh

set -euo pipefail

CLEAN="$HOME/TrendRiderCaptures_clean"
CARDS="$HOME/TrendRiderCaptures/cards"
RAW="$HOME/TrendRiderCaptures/trendrider_2024_raw_clean.mp4"
OUT="$HOME/TrendRiderCaptures/trendrider_2024_plain.mp4"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

BG="0x0B0F14"
ENC=(-c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -r 30)

if [ ! -d "$CLEAN" ]; then
  echo "missing $CLEAN - run tools/remove_watermark.py first" >&2
  exit 1
fi

echo "1/3 raw chart (clean)"
ffmpeg -y -loglevel error -framerate 24 -i "$CLEAN/frame_%06d.png" \
  -vf "crop=iw:ih-32:0:0" \
  -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p \
  -movflags +faststart "$RAW"

echo "2/3 chart run"
ffmpeg -y -loglevel error -i "$RAW" \
  -vf "scale=1920:-2,pad=1920:1080:0:(oh-ih)/2:color=$BG,fps=30,format=yuv420p" \
  "${ENC[@]}" "$TMP/00.mp4"

echo "3/3 cost card"
ffmpeg -y -loglevel error -loop 1 -t 6 -i "$CARDS/cost_card.png" \
  -vf "scale=1920:1080,fade=t=in:st=0:d=0.35,fade=t=out:st=5.4:d=0.6,format=yuv420p" \
  "${ENC[@]}" "$TMP/01.mp4"

for f in "$TMP"/0*.mp4; do
  echo "file '$f'"
done > "$TMP/list.txt"

ffmpeg -y -loglevel error -f concat -safe 0 -i "$TMP/list.txt" \
  -c copy -movflags +faststart "$OUT"

echo
echo "raw: $RAW"
echo "cut: $OUT"
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height,r_frame_rate \
  -show_entries format=duration,size -of default=nw=1 "$OUT"
