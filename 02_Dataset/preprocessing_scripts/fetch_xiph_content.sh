#!/usr/bin/env bash
# Download only the needed frame span of Xiph (media.xiph.org/video/derf) 1080p Y4M sources with HTTP
# range requests, then convert to 640x360 8-bit 4:2:0 raw YUV with the same lanczos pipeline as Ducks.
# Y4M layout: header line, then per frame "FRAME\n" (6 bytes) + W*H*3/2 bytes, so any frame span is a
# contiguous byte range. Downloads land in their own directory and are only read by ffmpeg.
#   usage: fetch_xiph_content.sh NFRAMES_50FPS NFRAMES_SINTEL
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DL="$ROOT/02_Dataset/downloads"; OUT="$ROOT/02_Dataset/yuv"; LOG="$ROOT/02_Dataset/preprocessing_logs/xiph.log"
mkdir -p "$DL" "$OUT"
N50=${1:-500}; NS=${2:-240}
FB=$((1920*1080*3/2))

fetch() {  # name url header_len first_frame nframes
  local name=$1 url=$2 hl=$3 f0=$4 n=$5
  local out="$DL/${name}_f${f0}_n${n}.y4m"
  [ -s "$out" ] && return
  local hdr; hdr=$(curl -sf -r 0-$((hl-1)) "$url")
  local a=$((hl + f0*(FB+6))) b=$((hl + (f0+n)*(FB+6) - 1))
  echo "+ curl -r $a-$b $url  ($n frames from $f0)" | tee -a "$LOG"
  { printf '%s\n' "$hdr"; curl -sf -r $a-$b "$url"; } > "$out.part"
  local want=$((hl + n*(FB+6)))
  [ "$(stat -f%z "$out.part")" -eq "$want" ] || { echo "size mismatch $out" | tee -a "$LOG"; exit 1; }
  mv "$out.part" "$out"
}

B=https://media.xiph.org/video/derf/y4m
fetch crowd_run       $B/crowd_run_1080p50.y4m        36 0 "$N50"
fetch old_town_cross  $B/old_town_cross_1080p50.y4m   36 0 "$N50"
fetch sintel          $B/sintel_trailer_2k_1080p24.y4m 45 380 "$NS"

conv() {  # in out vf
  [ -s "$2" ] || { echo "+ ffmpeg -i $1 -vf $3 -> $2" | tee -a "$LOG"; ffmpeg -nostdin -loglevel error -y -i "$1" -vf "$3" -pix_fmt yuv420p -f rawvideo "$2"; }
}
conv "$DL/crowd_run_f0_n${N50}.y4m"      "$OUT/crowd_run_640x360_50fps_8bit_420.yuv"      "scale=640:360:flags=lanczos"
conv "$DL/old_town_cross_f0_n${N50}.y4m" "$OUT/old_town_cross_640x360_50fps_8bit_420.yuv" "scale=640:360:flags=lanczos"
# Sintel: letterboxed (active rows 132-947); centre 16:9 crop 1440x810 at (240,135) then scale to 640x360
conv "$DL/sintel_f380_n${NS}.y4m"        "$OUT/sintel_640x360_24fps_8bit_420.yuv"         "crop=1440:810:240:135,scale=640:360:flags=lanczos"
ls -l "$OUT" | tee -a "$LOG"
