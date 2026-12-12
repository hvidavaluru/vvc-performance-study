"""Shared helpers for the VTM 24.0 experiment pipeline.

Everything here operates on measured artefacts only (bitstreams, YUV files, logs).
"""
import csv
import hashlib
import json
import math
import os
import re
import subprocess

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VTM = os.path.expanduser("~/VVC_Project/software/VVCSoftware_VTM")
BIN = os.path.join(VTM, "bin/ninja/clang-21.0/arm64/release")
ENC = os.path.join(BIN, "EncoderApp")
DEC = os.path.join(BIN, "DecoderApp")
CFG_DIR = os.path.join(VTM, "cfg")

# ---------------------------------------------------------------- YUV / PSNR

def frame_bytes(w, h, bitdepth=8):
    return w * h * 3 // 2 * (1 if bitdepth <= 8 else 2)


def iter_frames(path, w, h, start, count):
    """Yield (Y, U, V) uint8 planes of an 8-bit 4:2:0 planar file."""
    fb = frame_bytes(w, h)
    ys, cs = w * h, (w // 2) * (h // 2)
    with open(path, "rb") as f:
        f.seek(start * fb)
        for _ in range(count):
            buf = f.read(fb)
            if len(buf) != fb:
                raise ValueError(f"{path}: short read")
            a = np.frombuffer(buf, dtype=np.uint8)
            yield (a[:ys].reshape(h, w), a[ys:ys + cs].reshape(h // 2, w // 2),
                   a[ys + cs:].reshape(h // 2, w // 2))


def psnr_from_mse(mse, peak=255.0):
    return 99.99 if mse == 0 else 10.0 * math.log10(peak * peak / mse)


def compute_psnr(orig, orig_start, recon, w, h, n):
    """Independent 8-bit PSNR of `recon` (frames 0..n-1) against `orig` (frames start..start+n-1).

    Returns per-frame list and sequence values computed two ways:
      *_avg : arithmetic mean of per-frame PSNR (the convention VTM and JVET CTC report)
      *_agg : PSNR of the MSE accumulated over all frames (aggregate squared error)
    YUV combination = 4:1:1 sample-weighted MSE (identical to VTM calculateCombinedValues for 4:2:0).
    """
    sse = np.zeros(3)
    per = []
    npx = np.array([w * h, w * h // 4, w * h // 4], dtype=np.float64)
    for i, (o, r) in enumerate(zip(iter_frames(orig, w, h, orig_start, n), iter_frames(recon, w, h, 0, n))):
        fs = np.array([np.sum((o[c].astype(np.int32) - r[c].astype(np.int32)) ** 2) for c in range(3)], dtype=np.float64)
        sse += fs
        mse = fs / npx
        per.append({"frame": i, "psnr_y": psnr_from_mse(mse[0]), "psnr_u": psnr_from_mse(mse[1]),
                    "psnr_v": psnr_from_mse(mse[2]),
                    "psnr_yuv": psnr_from_mse((4 * mse[0] + mse[1] + mse[2]) / 6)})
    if len(per) != n:
        raise ValueError("frame count mismatch in PSNR")
    mse_seq = sse / (npx * n)
    out = {}
    for k, c in (("y", 0), ("u", 1), ("v", 2)):
        out[f"psnr_{k}_avg"] = float(np.mean([p[f"psnr_{k}"] for p in per]))
        out[f"psnr_{k}_agg"] = psnr_from_mse(mse_seq[c])
    out["psnr_yuv_avg"] = float(np.mean([p["psnr_yuv"] for p in per]))
    out["psnr_yuv_agg"] = psnr_from_mse((4 * mse_seq[0] + mse_seq[1] + mse_seq[2]) / 6)
    out["psnr_yuv_ctc611"] = (6 * out["psnr_y_avg"] + out["psnr_u_avg"] + out["psnr_v_avg"]) / 8
    return out, per


def sha256(path, chunk=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()

# ---------------------------------------------------------------- timing


def timed(cmd, log_path, cwd=None):
    """Run cmd under /usr/bin/time -l; stdout+stderr -> log. Returns dict with rc, wall, user, sys, maxrss."""
    tfile = log_path + ".time"
    with open(log_path, "w") as lf:
        rc = subprocess.call(["/usr/bin/time", "-l", "-o", tfile] + cmd, stdout=lf, stderr=subprocess.STDOUT, cwd=cwd)
    t = open(tfile).read()
    g = lambda pat: float(re.search(pat, t).group(1)) if re.search(pat, t) else float("nan")
    return {"rc": rc, "wall": g(r"([\d.]+) real"), "user": g(r"([\d.]+) user"), "sys": g(r"([\d.]+) sys"),
            "maxrss_bytes": g(r"(\d+)\s+maximum resident set size")}

# ---------------------------------------------------------------- VTM log parsing

# QP may be negative (down to -6*(InternalBitDepth-8) = -12 at 10 bit): rate control at a generous target on
# near-static content selects such QPs (seen on Sintel at 2-8 Mbps)
POC_RE = re.compile(r"^POC\s+(\d+)\s+LId:\s*\d+\s+TId:\s*(\d+)\s+\(\s*(\S+),\s*([IPB])-SLICE,\s*QP\s+(-?\d+)\s*\)\s+(\d+)\s+bits"
                    r"\s+\[Y\s+([\d.]+)\s+dB\s+U\s+([\d.]+)\s+dB\s+V\s+([\d.]+)\s+dB\]")


def parse_encoder_log(path):
    txt = open(path, errors="replace").read()
    res = {"frames": []}
    for line in txt.splitlines():
        m = POC_RE.match(line.strip())
        if m:
            res["frames"].append({"coding_index": len(res["frames"]), "poc": int(m.group(1)), "tid": int(m.group(2)),
                                  "nal_type": m.group(3), "slice_type": m.group(4), "qp": int(m.group(5)),
                                  "bits": int(m.group(6)), "psnr_y": float(m.group(7)), "psnr_u": float(m.group(8)),
                                  "psnr_v": float(m.group(9)),
                                  "L0": re.search(r"\[L0([^\]]*)\]", line).group(1).split(),
                                  "L1": re.search(r"\[L1([^\]]*)\]", line).group(1).split()})
    m = re.search(r"Total Frames \|.*\n\s*(\d+)\s+a\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", txt)
    if m:
        res.update(vtm_frames=int(m.group(1)), vtm_bitrate_kbps=float(m.group(2)), vtm_psnr_y=float(m.group(3)),
                   vtm_psnr_u=float(m.group(4)), vtm_psnr_v=float(m.group(5)), vtm_psnr_yuv=float(m.group(6)))
    m = re.search(r"Bytes written to file:\s*(\d+)", txt)
    if m:
        res["vtm_bytes_written"] = int(m.group(1))
    m = re.search(r"Total Time:\s+([\d.]+) sec. \[user\]\s+([\d.]+) sec. \[elapsed\]", txt)
    if m:
        res["vtm_time_user"], res["vtm_time_elapsed"] = float(m.group(1)), float(m.group(2))
    return res


def parse_decoder_log(path):
    txt = open(path, errors="replace").read()
    pocs = re.findall(r"^POC\s+(\d+)\s+LId:.*$", txt, re.M)
    ok = len(re.findall(r"\(OK\)", txt))
    bad = len(re.findall(r"\b(MISMATCH|FAIL|\(unk\))", txt))
    m = re.search(r"Total Time:\s+([\d.]+) sec", txt)
    return {"decoded_pictures": len(pocs), "hash_ok": ok, "hash_bad": bad,
            "vtm_dec_time": float(m.group(1)) if m else float("nan")}


# ---------------------------------------------------------------- CSV utils

def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields=None):
    fields = fields or list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def dump_json(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f, indent=2, default=str)
