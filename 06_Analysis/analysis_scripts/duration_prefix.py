#!/usr/bin/env python3
"""Separate the effect of sequence length from the effect of content in E2.

The E2 runs are prefixes of the same clip (64/128/250/500 frames). For each configuration this compares the
N-frame run with the first N pictures (display order) of the 500-frame run at the same target: if the two
agree, a PSNR change with N is caused by the content of the later pictures, not by the length of the encode.
Per-picture values come from each run's frames.csv (independent Y-PSNR; VTM per-picture bits, VCL only).

Output: 06_Analysis/duration_analysis/duration_prefix.csv
"""
import csv
import os
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXP = os.path.join(ROOT, "04_Experiments")
OUT = os.path.join(ROOT, "06_Analysis", "duration_analysis")
CFGS = ["AI", "LDP", "LDB", "RA_GOP16", "RA_GOP32"]
LENGTHS = [64, 128, 250, 500]
FPS = 50


def frames(cfg, n):
    p = os.path.join(EXP, cfg, f"ducks360p50_{cfg}_tbr2000k_f{n}")
    if not os.path.exists(os.path.join(p, "result.json")) or '"VALID"' not in open(os.path.join(p, "result.json")).read():
        return None
    return sorted(csv.DictReader(open(os.path.join(p, "frames.csv"))), key=lambda r: int(r["poc"]))


def main():
    rows = []
    for c in CFGS:
        long = frames(c, 500)
        if not long:
            continue
        for n in LENGTHS:
            own = frames(c, n)
            if not own:
                continue
            pre = long[:n]
            rows.append({
                "configuration": c, "frames": n, "target_kbps": 2000,
                "run_id": f"ducks360p50_{c}_tbr2000k_f{n}", "prefix_of_run_id": f"ducks360p50_{c}_tbr2000k_f500",
                "own_run_psnr_y": st.mean(float(r["ind_psnr_y"]) for r in own),
                "own_run_vcl_kbps": sum(int(r["bits"]) for r in own) / (n / FPS) / 1000,
                "prefix_psnr_y": st.mean(float(r["ind_psnr_y"]) for r in pre),
                "prefix_vcl_kbps": sum(int(r["bits"]) for r in pre) / (n / FPS) / 1000,
            })
            rows[-1]["own_minus_prefix_psnr_y"] = rows[-1]["own_run_psnr_y"] - rows[-1]["prefix_psnr_y"]
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "duration_prefix.csv")
    if rows:
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print(path, len(rows))


if __name__ == "__main__":
    main()
