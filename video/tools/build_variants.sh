#!/bin/bash
# Builds the same cut in three framings so they can be compared side by side.
#
#   A  1920x1080  chart centred, black bands
#   B  1920x570   chart only, no padding (raw clip for editing)
#   D  1920x1080  zoomed 1.17x, chart nearly fills the frame
#
# Usage: bash tools/build_variants.sh

set -euo pipefail

CAP="$HOME/TrendRiderCaptures"
RAW="$CAP/trendrider_2024_raw_clean.mp4"
CARD="$CAP/cards/cost_card.png"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

BG="0x0B0F14"
ENC=(-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -r 30)

echo "card segment"
ffmpeg -y -loglevel error -loop 1 -t 6 -i "$CARD" \
  -vf "scale=1920:1080,fade=t=in:st=0:d=0.35,fade=t=out:st=5.4:d=0.6,format=yuv420p" \
  "${ENC[@]}" "$TMP/card.mp4"

build () {  # name, filter
  local name="$1" vf="$2"
  echo "chart segment: $name"
  ffmpeg -y -loglevel error -i "$RAW" \
    -vf "$vf,fps=30,format=yuv420p" "${ENC[@]}" "$TMP/$name.mp4"
  printf "file '%s'\n" "$TMP/$name.mp4" "$TMP/card.mp4" > "$TMP/$name.txt"
  ffmpeg -y -loglevel error -f concat -safe 0 -i "$TMP/$name.txt" \
    -c copy -movflags +faststart "$CAP/trendrider_2024_$name.mp4"
}

build "A_16x9"   "scale=1920:-2,pad=1920:1080:0:(oh-ih)/2:color=$BG"
build "D_zoom"   "crop=1640:816:1104:0,scale=1920:-2,pad=1920:1080:0:(oh-ih)/2:color=$BG"

echo "raw clip: B_strip"
ffmpeg -y -loglevel error -i "$RAW" \
  -vf "scale=1920:-2,fps=30,format=yuv420p" "${ENC[@]}" \
  -movflags +faststart "$CAP/trendrider_2024_B_strip.mp4"

echo
for f in "$CAP"/trendrider_2024_[ABD]_*.mp4; do
  echo "$(basename "$f")"
  ffprobe -v error -select_streams v:0 \
    -show_entries stream=width,height -show_entries format=duration,size \
    -of default=nw=1 "$f" | tr '\n' ' '
  echo
done
