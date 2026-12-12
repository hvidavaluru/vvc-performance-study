#!/usr/bin/env python3
"""How much does rate control cost? Compares each rate-controlled run with the fixed-QP RD curve of the same
configuration and the identical input (Ducks 640x360, 250 frames, CTC preset).

The fixed-QP points (X1, QP 22..42) are interpolated piecewise-cubically (PCHIP) in log-bitrate, the same
interpolation used for BD-rate; each rate-controlled run's Y-PSNR is compared with the curve at its own actual
bitrate. Positive difference = rate control better than fixed QP at that bitrate.

Output: 06_Analysis/rate_control_analysis/rc_vs_fixed_qp.csv
"""
import csv
import os

import numpy as np
from scipy.interpolate import PchipInterpolator

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MASTER = os.path.join(ROOT, "05_Results", "master_results.csv")
OUT = os.path.join(ROOT, "06_Analysis", "rate_control_analysis")


def main():
    rows = [r for r in csv.DictReader(open(MASTER))
            if r["validation_status"] == "VALID" and r["sequence"] == "ducks_take_off"
            and r["frame_count"] == "250" and r["preset"] == "CTC" and r["fps"] == "50"]
    out = []
    for c in ("LDB", "RA_GOP32"):
        fq = sorted((float(r["actual_bitrate_kbps"]), float(r["psnr_y"]), r["run_id"])
                    for r in rows if r["configuration"] == c and r["rate_control_mode"] == "fixed_QP")
        rc = [r for r in rows if r["configuration"] == c and r["rate_control_mode"] != "fixed_QP"]
        if len(fq) < 3 or not rc:
            continue
        f = PchipInterpolator(np.log10([b for b, _, _ in fq]), [p for _, p, _ in fq])
        lo, hi = fq[0][0], fq[-1][0]
        for r in sorted(rc, key=lambda r: float(r["actual_bitrate_kbps"])):
            b, p = float(r["actual_bitrate_kbps"]), float(r["psnr_y"])
            if not lo <= b <= hi:
                continue
            curve = float(f(np.log10(b)))
            out.append({"configuration": c, "run_id": r["run_id"], "target_kbps": float(r["target_bitrate"]) / 1000,
                        "actual_bitrate_kbps": b, "rc_psnr_y": p, "fixed_qp_curve_psnr_y": curve,
                        "rc_minus_fixed_qp_dB": p - curve, "rc_qp_mean": float(r["qp_mean"]),
                        "fixed_qp_runs": " ".join(i for _, _, i in fq)})
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "rc_vs_fixed_qp.csv")
    if out:
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
            w.writeheader()
            w.writerows(out)
    print(path, len(out))


if __name__ == "__main__":
    main()
