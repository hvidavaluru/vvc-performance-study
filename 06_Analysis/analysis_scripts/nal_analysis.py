#!/usr/bin/env python3
"""NAL-unit composition of measured bitstreams (E1, one target bitrate, all five configurations).

Outputs in 06_Analysis/nal_analysis/:
  nal_type_counts.csv   per configuration and NAL type: count, total bytes, VCL flag, temporal ids seen
  nal_summary.csv       per configuration: totals, VCL vs non-VCL bytes, IRAP pictures, leading pictures
  first_access_units.csv the NAL sequence of the first 3 access units of each configuration
  fig_nal_bytes.png/pdf  stacked share of bytes by NAL type
usage: nal_analysis.py [TARGET_KBPS]
"""
import csv
import os
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "06_Analysis", "nal_analysis")
CFGS = ["AI", "LDP", "LDB", "RA_GOP16", "RA_GOP32"]
VCL_DESC = {"TRAIL_NUT": "trailing picture", "STSA_NUT": "step-wise temporal sub-layer access",
            "RADL_NUT": "random-access decodable leading", "RASL_NUT": "random-access skipped leading",
            "IDR_W_RADL": "IDR (may have RADL)", "IDR_N_LP": "IDR, no leading pictures",
            "CRA_NUT": "clean random access (IRAP)", "GDR_NUT": "gradual decoding refresh"}
NONVCL_DESC = {"VPS_NUT": "video parameter set", "SPS_NUT": "sequence parameter set",
               "PPS_NUT": "picture parameter set", "PREFIX_APS_NUT": "adaptation parameter set (ALF/LMCS/scaling)",
               "SUFFIX_APS_NUT": "suffix APS", "PH_NUT": "picture header", "AUD_NUT": "access unit delimiter",
               "PREFIX_SEI_NUT": "prefix SEI", "SUFFIX_SEI_NUT": "suffix SEI (decoded picture hash)",
               "EOS_NUT": "end of sequence", "EOB_NUT": "end of bitstream", "FD_NUT": "filler data",
               "OPI_NUT": "operating point information", "DCI_NUT": "decoding capability information"}


def main(kbps):
    os.makedirs(OUT, exist_ok=True)
    counts, summ, first = [], [], []
    share = {}
    for c in CFGS:
        d = os.path.join(ROOT, "04_Experiments", c, f"ducks360p50_{c}_tbr{kbps}k_f500")
        if not os.path.exists(os.path.join(d, "nal_units.csv")):
            continue
        nals = list(csv.DictReader(open(os.path.join(d, "nal_units.csv"))))
        agg = defaultdict(lambda: [0, 0, set()])
        for n in nals:
            a = agg[n["name"]]
            a[0] += 1
            a[1] += int(n["size"])
            a[2].add(int(n["tid"]))
        tot = sum(int(n["size"]) for n in nals)
        for name, (k, b, tids) in sorted(agg.items()):
            vcl = name in VCL_DESC
            counts.append({"configuration": c, "run_id": os.path.basename(d), "nal_type": name, "vcl": vcl,
                           "description": (VCL_DESC if vcl else NONVCL_DESC).get(name, ""), "count": k, "bytes": b,
                           "pct_bytes": 100 * b / tot, "temporal_ids": " ".join(map(str, sorted(tids)))})
        share[c] = {name: 100 * v[1] / tot for name, v in agg.items()}
        vb = sum(int(n["size"]) for n in nals if n["vcl"] == "True")
        summ.append({"configuration": c, "run_id": os.path.basename(d), "nal_units": len(nals),
                     "vcl_units": sum(1 for n in nals if n["vcl"] == "True"),
                     "nonvcl_units": sum(1 for n in nals if n["vcl"] != "True"), "vcl_bytes": vb,
                     "nonvcl_bytes": tot - vb, "nonvcl_pct": 100 * (tot - vb) / tot,
                     "irap_pictures": sum(agg[t][0] for t in ("IDR_N_LP", "IDR_W_RADL", "CRA_NUT") if t in agg),
                     "leading_pictures": sum(agg[t][0] for t in ("RASL_NUT", "RADL_NUT") if t in agg),
                     "access_units": int(nals[-1]["au"]) + 1})
        for n in nals:
            if int(n["au"]) < 3:
                first.append({"configuration": c, "au": n["au"], "order_in_stream": n["index"], "nal_type": n["name"],
                              "tid": n["tid"], "bytes": n["size"]})
    for name, rows in (("nal_type_counts.csv", counts), ("nal_summary.csv", summ), ("first_access_units.csv", first)):
        if rows:
            with open(os.path.join(OUT, name), "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
    if share:
        types = sorted({t for s in share.values() for t in s}, key=lambda t: (t not in VCL_DESC, t))
        pal = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948", "#8a8984", "#c3c2b7"]
        fig, ax = plt.subplots(figsize=(8, 3.6))
        cs = [c for c in CFGS if c in share]
        left = [0.0] * len(cs)
        for i, t in enumerate(types):
            v = [share[c].get(t, 0) for c in cs]
            ax.barh(cs, v, left=left, color=pal[i % len(pal)], label=t, edgecolor="white", linewidth=1)
            left = [a + b for a, b in zip(left, v)]
        ax.set_xlabel("Share of bitstream bytes (%)")
        ax.set_title(f"Bytes by NAL unit type, Ducks 360p50, 500 frames, target {kbps} kbps")
        ax.legend(frameon=False, fontsize=7, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.2))
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        for ext in ("png", "pdf"):
            fig.savefig(os.path.join(OUT, f"fig_nal_bytes.{ext}"), dpi=300, bbox_inches="tight")
        plt.close(fig)
    print(f"{len(summ)} configurations analysed")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2000)
