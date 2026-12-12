#!/usr/bin/env python3
"""Side-by-side videos for the content study (viewing copies for the presentation).

  dataset_originals.mp4      2x2: the four source clips (5 s each)
  content_ra32_1000k.mp4     2x2: the four clips decoded with RA GOP32 at a 1 Mbps target, labelled with measured
                             bitrate and pooled-MSE Y-PSNR (same measure as the content figure)
  crowdrun_ldb_ra_1000k.mp4  1x3: Crowd Run original | LDB 1 Mbps | RA GOP32 1 Mbps

Sintel (24 fps) is shown at 50 fps by repeating pictures (viewing copy only); all metrics come from the raw decoder
output in 05_Results/master_results.csv. Output: 06_Analysis/videos/<name>.mp4 + <name>_poster.png.
"""
import csv
import os
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
YUV = os.path.join(ROOT, "02_Dataset", "yuv")
OUT = os.path.join(ROOT, "06_Analysis", "videos")
W, H = 640, 360
SEQ = {  # label, source file, fps, start frame, frames, run-id prefix
    "ducks": ("Ducks Take Off — water texture + motion", "ducks_640x360_50fps_8bit_420.yuv", 50, 0, 250, "ducks360p50"),
    "crowd": ("Crowd Run — high motion", "crowd_run_640x360_50fps_8bit_420.yuv", 50, 0, 250, "crowdrun360p50"),
    "oldtown": ("Old Town Cross — slow pan", "old_town_cross_640x360_50fps_8bit_420.yuv", 50, 0, 250, "oldtown360p50"),
    "sintel": ("Sintel — animation", "sintel_640x360_24fps_8bit_420.yuv", 24, 120, 120, "sintel360p24"),
}
CFGNAME = {"LDB": "Low Delay B", "RA_GOP32": "RA GOP32"}


def master():
    return {r["run_id"]: r for r in csv.DictReader(open(os.path.join(ROOT, "05_Results", "master_results.csv")))}


def run(seq, cfg, kbps):
    lab, src, fps, start, n, pre = SEQ[seq]
    rid = f"{pre}_{cfg}_tbr{kbps}k_f{n}" + ("_s120" if seq == "sintel" else "")
    return rid, os.path.join(ROOT, "04_Experiments", cfg, rid, "dec_output.yuv")


def label_png(text, path):
    fig = plt.figure(figsize=(W / 100, 0.28), dpi=100)
    fig.patch.set_facecolor("black")
    fig.text(0.01, 0.5, text, color="white", fontsize=11, va="center", ha="left", weight="bold")
    fig.savefig(path, dpi=100, facecolor="black")
    plt.close(fig)


def build(name, panels, crf=20):
    """panels: list of (label, yuv path, fps, first frame in file, frames). 2 or 3 → row, 4 → 2x2."""
    os.makedirs(OUT, exist_ok=True)
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y"]
    for _, p, fps, _, _ in panels:
        cmd += ["-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(fps), "-i", p]
    labels = []
    for i, (t, *_rest) in enumerate(panels):
        lp = os.path.join(OUT, f".lab_{name}_{i}.png")
        label_png(t, lp)
        labels.append(lp)
        cmd += ["-i", lp]
    k = len(panels)
    fc = []
    for i, (_, _, fps, first, n) in enumerate(panels):
        fc.append(f"[{i}:v]trim=start_frame={first}:end_frame={first + n},setpts=PTS-STARTPTS,fps=50,"
                  f"trim=duration=5[t{i}];[t{i}][{k + i}:v]overlay=0:0[v{i}]")
    fc = ";".join(fc)
    if k == 4:
        fc += ";[v0][v1][v2][v3]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0[o]"
    else:
        fc += ";" + "".join(f"[v{i}]" for i in range(k)) + f"hstack=inputs={k}[o]"
    path = os.path.join(OUT, f"{name}.mp4")
    cmd += ["-filter_complex", fc, "-map", "[o]", "-c:v", "libx264", "-crf", str(crf), "-preset", "slow",
            "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path]
    subprocess.check_call(cmd)
    for lp in labels:
        os.remove(lp)
    subprocess.check_call(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", path, "-vf", "select=eq(n\\,100)",
                           "-frames:v", "1", path[:-4] + "_poster.png"])
    print(path)


def main():
    m = master()
    order = ["ducks", "crowd", "oldtown", "sintel"]
    build("dataset_originals", [(SEQ[s][0], os.path.join(YUV, SEQ[s][1]), SEQ[s][2], SEQ[s][3], SEQ[s][4])
                                for s in order])
    pan = []
    for s in order:
        rid, p = run(s, "RA_GOP32", 1000)
        r = m[rid]
        pan.append((f"{SEQ[s][0].split(' —')[0]}  {float(r['actual_bitrate_kbps']):.0f} kbps  "
                    f"PSNR {float(r['psnr_y_agg']):.1f} dB", p, SEQ[s][2], 0, SEQ[s][4]))
    build("content_ra32_1000k", pan)
    lab, src, fps, start, n, _ = SEQ["crowd"]
    pan = [("Crowd Run — original", os.path.join(YUV, src), fps, start, n)]
    for c in ("LDB", "RA_GOP32"):
        rid, p = run("crowd", c, 1000)
        r = m[rid]
        pan.append((f"{CFGNAME[c]}  {float(r['actual_bitrate_kbps']):.0f} kbps  Y-PSNR {float(r['psnr_y']):.2f} dB", p,
                    fps, 0, n))
    build("crowdrun_ldb_ra_1000k", pan)


if __name__ == "__main__":
    sys.exit(main())
