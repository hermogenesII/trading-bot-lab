#!/bin/bash
# Assembles the first-cut TrendRider 2024 video:
#   hook -> rules -> chart run -> results -> monthly
#
# Requires: the frame MP4 and the PNG cards to exist.
# Usage: bash tools/build_video.sh

set -euo pipefail

CARDS="$HOME/TrendRiderCaptures/cards"
CHART="$HOME/TrendRiderCaptures/trendrider_2024_24fps.mp4"
OUT="$HOME/TrendRiderCaptures/trendrider_2024_draft.mp4"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

BG="0x0B0F14"
ENC=(-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -r 30)

echo "1/5 hook"
ffmpeg -y -loglevel error -loop 1 -t 5 -i "$CARDS/hook_card.png" \
  -vf "scale=1920:1080,fade=t=in:st=0:d=0.4,format=yuv420p" \
  "${ENC[@]}" "$TMP/00.mp4"

echo "2/5 rules"
ffmpeg -y -loglevel error -loop 1 -t 7 -i "$CARDS/rules_card.png" \
  -vf "scale=1920:1080,format=yuv420p" \
  "${ENC[@]}" "$TMP/01.mp4"

echo "3/5 chart run"
ffmpeg -y -loglevel error -loop 1 -i "$CARDS/chart_frame.png" -i "$CHART" \
  -filter_complex "[1:v]crop=iw:ih-16:0:0,scale=1920:-2,setsar=1[c];[0:v][c]overlay=0:190:shortest=1,fps=30,format=yuv420p" \
  "${ENC[@]}" "$TMP/02.mp4"

echo "4/5 results"
ffmpeg -y -loglevel error -loop 1 -t 7 -i "$CARDS/results_card.png" \
  -vf "scale=1920:1080,format=yuv420p" \
  "${ENC[@]}" "$TMP/03.mp4"

echo "5/5 monthly"
ffmpeg -y -loglevel error -loop 1 -t 8 -i "$CARDS/monthly_card.png" \
  -vf "scale=1920:1080,fade=t=out:st=7.4:d=0.6,format=yuv420p" \
  "${ENC[@]}" "$TMP/04.mp4"

for f in "$TMP"/0*.mp4; do
  echo "file '$f'"
done > "$TMP/list.txt"

ffmpeg -y -loglevel error -f concat -safe 0 -i "$TMP/list.txt" \
  -c copy -movflags +faststart "$OUT"

echo
echo "Built: $OUT"
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height,r_frame_rate \
  -show_entries format=duration,size -of default=nw=1 "$OUT"
