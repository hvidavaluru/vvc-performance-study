#!/usr/bin/env bash
# Derive controlled resolution / frame-rate variants of Ducks Take Off from the
# original Xiph 1080p50 Y4M. Source file is read-only; outputs go to 02_Dataset/yuv.
#   Scaling : ffmpeg lanczos, yuv420p 8-bit, progressive, same 500 source frames
#   25 fps  : temporal decimation, keep every 2nd frame (source frames 0,2,4,...);
#             no blending/interpolation, so the 25 fps clip covers the same 10 s of content.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SRC="$HOME/VVC_Project/sequences/ducks_take_off_1080p50.y4m"
OUT="$ROOT/02_Dataset/yuv"
LOG="$ROOT/02_Dataset/preprocessing_logs"
mkdir -p "$OUT" "$LOG"

run() { echo "+ $*" | tee -a "$LOG/ducks_variants.log"; "$@" 2>>"$LOG/ducks_variants.log"; }

for res in 640x360 1280x720; do
  w=${res%x*}; h=${res#*x}
  f="$OUT/ducks_${w}x${h}_50fps_8bit_420.yuv"
  [ -s "$f" ] || run ffmpeg -nostdin -y -i "$SRC" -vf "scale=${w}:${h}:flags=lanczos" -pix_fmt yuv420p -f rawvideo "$f"
  f25="$OUT/ducks_${w}x${h}_25fps_8bit_420.yuv"
  [ -s "$f25" ] || run ffmpeg -nostdin -y -i "$SRC" -vf "select='not(mod(n\,2))',scale=${w}:${h}:flags=lanczos" -fps_mode passthrough -pix_fmt yuv420p -f rawvideo "$f25"
done
# 1080p50: the existing raw file is used as-is (verified identical to Y4M payload by verify step)
ls -l "$OUT" | tee -a "$LOG/ducks_variants.log"
