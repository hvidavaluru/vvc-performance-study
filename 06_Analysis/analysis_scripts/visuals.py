#!/usr/bin/env python3
"""Side-by-side frame comparisons and preview videos built from decoder output (dec_output.yuv).

frames  : python3 visuals.py frames TARGET_KBPS FRAME [x y w h]
          -> 06_Analysis/frame_comparisons/compare_<target>k_f<frame>.png (+ crops), identical frame index and
             identical display settings (no scaling filter other than nearest-neighbour zoom of crops) for all panels.
videos  : python3 visuals.py video TARGET_KBPS [CONFIG ...]
          -> 06_Analysis/videos/ducks_<target>k_grid.mp4 : 2x2 grid Original | configs, full 500 frames (10 s, 50 fps).
The MP4 previews are a re-encode with x264 at CRF 12 for viewing only; every metric in this project is computed
on the raw decoder output, never on the previews.
"""
import csv
import os
import subprocess
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import vvc_lib as V  # noqa: E402

W, H, N = 640, 360, 500
SRC = os.path.join(ROOT, "02_Dataset", "yuv", "ducks_640x360_50fps_8bit_420.yuv")
NAME = {"AI": "All Intra", "LDP": "Low Delay P", "LDB": "Low Delay B", "RA_GOP16": "RA GOP16", "RA_GOP32": "RA GOP32"}


def run_dir(cfg, kbps):
    return os.path.join(ROOT, "04_Experiments", cfg, f"ducks360p50_{cfg}_tbr{kbps}k_f{N}")


def rgb(path, idx):
    y, u, v = next(V.iter_frames(path, W, H, idx, 1))
    y = y.astype(np.float32)
    u = np.repeat(np.repeat(u, 2, 0), 2, 1).astype(np.float32) - 128
    v = np.repeat(np.repeat(v, 2, 0), 2, 1).astype(np.float32) - 128
    # BT.709 limited range -> full-range RGB (Xiph SVT sources are BT.709)
    yy = (y - 16) * 1.164
    r, g, b = yy + 1.793 * v, yy - 0.213 * u - 0.533 * v, yy + 2.112 * u
    return np.clip(np.dstack([r, g, b]), 0, 255).astype(np.uint8)


def frame_info(d, poc):
    for f in csv.DictReader(open(os.path.join(d, "frames.csv"))):
        if int(f["poc"]) == poc:
            return f
    return None


def frames(kbps, idx, crop):
    out = os.path.join(ROOT, "06_Analysis", "frame_comparisons")
    os.makedirs(out, exist_ok=True)
    cfgs = [c for c in ("AI", "LDP", "LDB", "RA_GOP16", "RA_GOP32") if os.path.exists(os.path.join(run_dir(c, kbps), "result.json"))]
    panels = [("Original (source)", rgb(SRC, idx), None)]
    used = []
    for c in cfgs:
        d = run_dir(c, kbps)
        f = frame_info(d, idx)
        panels.append((f"{NAME[c]}: {f['slice_type']}-slice, QP {f['qp']}, {int(f['bits']) / 1000:.1f} kbit, "
                       f"Y {float(f['ind_psnr_y']):.2f} dB", rgb(os.path.join(d, "dec_output.yuv"), idx), d))
        used.append(d)
    x, y, w, h = crop
    for tag, sub in (("full", None), ("crop", (x, y, w, h))):
        n = len(panels)
        cols = 3
        rows = (n + cols - 1) // cols
        fig, axs = plt.subplots(rows, cols, figsize=(cols * 4.6, rows * (2.9 if sub is None else 4.6 * h / w + 0.5)))
        for ax in axs.flat:
            ax.axis("off")
        for ax, (title, img, _) in zip(axs.flat, panels):
            im = img if sub is None else img[y:y + h, x:x + w]
            ax.imshow(im, interpolation="nearest")
            if sub is None:
                ax.add_patch(plt.Rectangle((x, y), w, h, fill=False, ec="white", lw=1, ls="--"))
            ax.set_title(title, fontsize=7.5)
        fig.suptitle(f"Ducks Take Off 640x360, frame {idx} (display order), target {kbps} kbps, decoder output"
                     + ("" if sub is None else f" - {w}x{h} crop at ({x},{y}), nearest-neighbour zoom"), fontsize=9)
        fig.tight_layout()
        p = os.path.join(out, f"compare_{kbps}k_f{idx}_{tag}.png")
        fig.savefig(p, dpi=200)
        plt.close(fig)
        print(p)
    with open(os.path.join(out, f"compare_{kbps}k_f{idx}_sources.txt"), "w") as fh:
        fh.write(f"source: {SRC} frame {idx}\n" + "\n".join(f"{d}/dec_output.yuv frame {idx}" for d in used) + "\n")


def label_png(text, path, width):
    fig = plt.figure(figsize=(width / 100, 0.28), dpi=100)
    fig.patch.set_facecolor("black")
    fig.text(0.01, 0.5, text, color="white", fontsize=11, va="center", ha="left", weight="bold")
    fig.savefig(path, dpi=100, facecolor="black")
    plt.close(fig)


def video(kbps, cfgs):
    out = os.path.join(ROOT, "06_Analysis", "videos")
    os.makedirs(out, exist_ok=True)
    srcs = [("Original source", SRC)]
    for c in cfgs:
        d = run_dir(c, kbps)
        r = V.read_csv(os.path.join(ROOT, "05_Results", "master_results.csv"))
        m = next(x for x in r if x["run_id"] == os.path.basename(d))
        srcs.append((f"{NAME[c]}  {float(m['actual_bitrate_kbps']):.0f} kbps  Y-PSNR {float(m['psnr_y']):.2f} dB",
                     os.path.join(d, "dec_output.yuv")))
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y"]
    for _, p in srcs:
        cmd += ["-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", "50", "-i", p]
    labels = []
    for i, (t, _) in enumerate(srcs):
        lp = os.path.join(out, f".label{i}.png")
        label_png(t, lp, W)
        labels.append(lp)
        cmd += ["-i", lp]
    k = len(srcs)
    fc = ";".join(f"[{i}:v][{k + i}:v]overlay=0:0[v{i}]" for i in range(k))
    if k == 4:
        fc += ";[v0][v1][v2][v3]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0[o]"
    else:
        fc += ";" + "".join(f"[v{i}]" for i in range(k)) + f"hstack=inputs={k}[o]"
    name = os.path.join(out, f"ducks_{kbps}k_{'_'.join(cfgs)}.mp4")
    cmd += ["-filter_complex", fc, "-map", "[o]", "-c:v", "libx264", "-crf", "12", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", name]
    subprocess.check_call(cmd)
    for lp in labels:
        os.remove(lp)
    print(name)


def panels(name, crf, specs):
    """Generic side-by-side video: specs are 'orig' or 'CFG:KBPS' (e.g. RA_GOP32:1000). 2 or 3 panels are placed in a
    row, 4 in a 2x2 grid. Each coded panel is labelled with its measured bitrate and 10 s mean Y-PSNR from
    master_results.csv. Output: 06_Analysis/videos/<name>.mp4 (x264 at the given CRF, for viewing only)."""
    out = os.path.join(ROOT, "06_Analysis", "videos")
    os.makedirs(out, exist_ok=True)
    r = V.read_csv(os.path.join(ROOT, "05_Results", "master_results.csv"))
    srcs = []
    for sp in specs:
        if sp == "orig":
            srcs.append(("Original source", SRC))
            continue
        c, kbps = sp.split(":")
        d = run_dir(c, int(kbps))
        m = next(x for x in r if x["run_id"] == os.path.basename(d))
        srcs.append((f"{NAME[c]}  {float(m['actual_bitrate_kbps']):.0f} kbps  Y-PSNR {float(m['psnr_y']):.2f} dB",
                     os.path.join(d, "dec_output.yuv")))
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y"]
    for _, p in srcs:
        cmd += ["-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", "50", "-i", p]
    labels = []
    for i, (t, _) in enumerate(srcs):
        lp = os.path.join(out, f".label_{name}_{i}.png")
        label_png(t, lp, W)
        labels.append(lp)
        cmd += ["-i", lp]
    k = len(srcs)
    fc = ";".join(f"[{i}:v][{k + i}:v]overlay=0:0[v{i}]" for i in range(k))
    if k == 4:
        fc += ";[v0][v1][v2][v3]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0[o]"
    else:
        fc += ";" + "".join(f"[v{i}]" for i in range(k)) + f"hstack=inputs={k}[o]"
    path = os.path.join(out, f"{name}.mp4")
    cmd += ["-filter_complex", fc, "-map", "[o]", "-c:v", "libx264", "-crf", str(crf), "-preset", "slow",
            "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path]
    subprocess.check_call(cmd)
    for lp in labels:
        os.remove(lp)
    # poster frame (picture 124, the frame used in the still comparisons) for the slide thumbnail
    subprocess.check_call(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", path, "-vf", "select=eq(n\\,124)",
                           "-frames:v", "1", path[:-4] + "_poster.png"])
    print(path)


if __name__ == "__main__":
    if sys.argv[1] == "panels":
        panels(sys.argv[2], int(sys.argv[3]), sys.argv[4:])
        sys.exit(0)
    if sys.argv[1] == "frames":
        crop = tuple(map(int, sys.argv[4:8])) if len(sys.argv) >= 8 else (200, 20, 200, 140)
        frames(int(sys.argv[2]), int(sys.argv[3]), crop)
    else:
        video(int(sys.argv[2]), sys.argv[3:] or ["AI", "LDB", "RA_GOP32"])
