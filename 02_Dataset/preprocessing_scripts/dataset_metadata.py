#!/usr/bin/env python3
"""Write 02_Dataset/dataset_metadata.csv. Frame counts are computed from file sizes (must divide exactly),
source formats are read from the Y4M headers of the files actually used, plus simple measured content
statistics (spatial information SI and temporal information TI, ITU-T P.910 definitions, luma only,
computed on every 5th frame of the encoded span)."""
import csv
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import vvc_lib as V  # noqa: E402

H = os.path.expanduser("~")
DL = os.path.join(ROOT, "02_Dataset", "downloads")
Y = os.path.join(ROOT, "02_Dataset", "yuv")
XIPH = "https://media.xiph.org/video/derf/y4m/"
SETS = [  # file, name, category, w, h, fps, master Y4M, url, derivation, (si/ti start, count)
    (f"{H}/VVC_Project/sequences/ducks_take_off_1080p50_8bit_420.yuv", "ducks_take_off", "detailed texture (water) + motion",
     1920, 1080, 50, f"{H}/VVC_Project/sequences/ducks_take_off_1080p50.y4m", XIPH + "ducks_take_off_1080p50.y4m",
     "pre-existing raw extraction of the Xiph Y4M (byte-identical payload checked)", (0, 64)),
    (f"{Y}/ducks_1280x720_50fps_8bit_420.yuv", "ducks_take_off", "detailed texture (water) + motion", 1280, 720, 50,
     f"{H}/VVC_Project/sequences/ducks_take_off_1080p50.y4m", XIPH + "ducks_take_off_1080p50.y4m", "lanczos downscale", (0, 64)),
    (f"{Y}/ducks_640x360_50fps_8bit_420.yuv", "ducks_take_off", "detailed texture (water) + motion", 640, 360, 50,
     f"{H}/VVC_Project/sequences/ducks_take_off_1080p50.y4m", XIPH + "ducks_take_off_1080p50.y4m", "lanczos downscale", (0, 500)),
    (f"{Y}/ducks_640x360_25fps_8bit_420.yuv", "ducks_take_off", "detailed texture (water) + motion", 640, 360, 25,
     f"{H}/VVC_Project/sequences/ducks_take_off_1080p50.y4m", XIPH + "ducks_take_off_1080p50.y4m",
     "every 2nd source frame (0,2,4,...) + lanczos downscale", (0, 125)),
    (f"{Y}/crowd_run_640x360_50fps_8bit_420.yuv", "crowd_run", "high motion", 640, 360, 50,
     f"{DL}/crowd_run_f0_n500.y4m", XIPH + "crowd_run_1080p50.y4m", "HTTP range download frames 0-499, lanczos downscale", (0, 250)),
    (f"{Y}/old_town_cross_640x360_50fps_8bit_420.yuv", "old_town_cross", "low motion (slow pan), detailed", 640, 360, 50,
     f"{DL}/old_town_cross_f0_n500.y4m", XIPH + "old_town_cross_1080p50.y4m", "HTTP range download frames 0-499, lanczos downscale", (0, 250)),
    (f"{Y}/sintel_640x360_24fps_8bit_420.yuv", "sintel_trailer", "animation (CGI), scene cuts", 640, 360, 24,
     f"{DL}/sintel_f380_n240.y4m", XIPH + "sintel_trailer_2k_1080p24.y4m",
     "HTTP range download source frames 380-619, centre crop 1440x810 at (240,135) of letterboxed 1920x1080, lanczos downscale; "
     "experiments use frames 120-239 of this file = source frames 500-619", (120, 120)),
]


def si_ti(path, w, h, start, count):
    si, ti, prev = [], [], None
    from scipy.ndimage import sobel
    for i, (y, _, _) in enumerate(V.iter_frames(path, w, h, start, count)):
        if i % 5:
            prev = y.astype(np.float32)
            continue
        f = y.astype(np.float32)
        si.append(np.std(np.hypot(sobel(f, 0), sobel(f, 1))))
        if prev is not None:
            ti.append(np.std(f - prev))
        prev = f
    return max(si), max(ti) if ti else float("nan")


rows = []
for path, name, cat, w, h, fps, master, url, how, (s0, n) in SETS:
    size = os.path.getsize(path)
    fb = V.frame_bytes(w, h)
    assert size % fb == 0, path
    nf = size // fb
    hdr = open(master, "rb").read(80).split(b"\n")[0].decode()
    si, ti = si_ti(path, w, h, s0, n)
    rows.append({"sequence": name, "file": path, "content_category": cat, "width": w, "height": h, "fps": fps,
                 "bit_depth": 8, "chroma_format": "4:2:0 planar (I420)", "scan": "progressive",
                 "frames_available": nf, "duration_s": nf / fps, "file_size_bytes": size, "frame_size_bytes": fb,
                 "source_y4m_header": hdr, "source_url": url, "derivation": how,
                 "SI_max_P910": round(float(si), 1), "TI_max_P910": round(float(ti), 1),
                 "si_ti_frames": f"{s0}-{s0 + n - 1} (every 5th)"})
out = os.path.join(ROOT, "02_Dataset", "dataset_metadata.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r["file"].split("/")[-1], r["frames_available"], r["duration_s"], r["SI_max_P910"], r["TI_max_P910"])
