#!/usr/bin/env python3
"""GOP / reference-structure diagrams drawn from MEASURED encoder output (frames.csv of real runs).

For each configuration: x = display order (POC), y = temporal layer (TId); each picture box is labelled
with its coding order index; arrows point from every active reference picture (L0 blue, L1 orange)
to the picture that uses it. A 'c' in the VTM log marks the collocated picture for TMVP (drawn bold).
Also writes a coding-order table CSV per configuration.
usage: gop_diagrams.py OUTDIR CONFIG=run_dir [CONFIG=run_dir ...]  [--max-poc N]
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch  # noqa: E402

COL = {"I": "#c0392b", "P": "#2471a3", "B": "#1e8449"}


NICE = {"AI": "All Intra", "LDP": "Low Delay P", "LDB": "Low Delay B", "RA_GOP16": "Random Access, group of 16",
        "RA_GOP32": "Random Access, group of 32"}


def draw(label, run_dir, out, max_poc, slide=False):
    rows = list(csv.DictReader(open(os.path.join(run_dir, "frames.csv"))))
    pics = [r for r in rows if int(r["poc"]) <= max_poc]
    with open(os.path.join(out, f"coding_order_{label}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["coding_index", "poc", "tid", "nal_type", "slice_type", "qp", "bits", "L0", "L1"])
        w.writeheader()
        for p in pics:
            w.writerow({k: p[k] for k in w.fieldnames})
    pos = {int(p["poc"]): (int(p["poc"]), int(p["tid"])) for p in pics}
    maxt = max(int(p["tid"]) for p in pics)
    flat = maxt == 0
    big = max_poc <= 16
    if slide:   # compact version for slides: same content, larger relative text
        fs = {"AI": (9, 3.1), "LDP": (7.4, 3.1), "LDB": (7.4, 3.1)}.get(label, (7.6, 6.3))
    else:
        fs = (12, 4.4 if flat else 1.25 * (maxt + 1) + 2.0)
    fig, ax = plt.subplots(figsize=fs)
    for p in pics:
        poc = int(p["poc"])
        for lst, colr, off in (("L0", "#2471a3", 0.25), ("L1", "#e67e22", -0.25)):
            for ref in p[lst].split():
                col = ref.endswith("c")
                rp = int(ref.rstrip("c"))
                if rp not in pos:
                    continue
                a = FancyArrowPatch(pos[rp], pos[poc], connectionstyle=f"arc3,rad={off if not flat else (-0.3 if lst == 'L0' else -0.24)}",
                                    arrowstyle="-|>", mutation_scale=10, lw=2.0 if col else 0.8, color=colr,
                                    alpha=0.85 if col else 0.45, shrinkA=13, shrinkB=13, zorder=1)
                ax.add_patch(a)
    for p in pics:
        x, y = pos[int(p["poc"])]
        ax.scatter([x], [y], s=(330 if slide else 620) if big else 330, color=COL[p["slice_type"]], zorder=3, edgecolor="black",
                   linewidth=0.7)
        ax.text(x, y, p["coding_index"], ha="center", va="center", color="white", fontsize=(9 if slide else 11) if big else 8,
                zorder=4, weight="bold")
        ax.text(x, y + (0.42 if flat else 0.36), p['slice_type'] if slide else f"{p['slice_type']}\nQP {p['qp']}",
                ha="center", va="top",
                fontsize=(8.5 if slide else 10) if big else 7, zorder=5,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.set_xlim(-0.8, max_poc + 0.8)
    ax.set_ylim((maxt + 1.2) if not flat else 1.3, -0.9 if not flat else -2.6)
    ax.set_xticks(range(0, max_poc + 1, 1 if max_poc <= 16 else 2))
    ax.set_xlabel("Display order (picture number)", fontsize=11)
    if flat:
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
    else:
        ax.set_yticks(range(maxt + 1))
        ax.set_ylabel("Hierarchy level", fontsize=11)
    ax.tick_params(labelsize=10)
    ax.set_title(f"{NICE.get(label, label)} — measured from the encoder log (2 Mbps run)", fontsize=11 if slide else 13,
                 loc="left")
    if not slide:
      fig.text(0.01, 0.01, "Number in circle = order in which the picture was coded.  Label below = picture type "
             "(I = intra, P/B = copies from other pictures) and the QP chosen for it (lower QP = finer rounding = more "
             "bits).  Arrows point from a reference to the picture that copies from it: blue = first list, orange = "
             "second list, thick = picture used to predict motion.", fontsize=9, color="#444444", wrap=True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(rect=(0, 0 if slide else (0.09 if flat else 0.05), 1, 1))
    for ext in (("png",) if slide else ("png", "pdf")):
        fig.savefig(os.path.join(out, f"gop_{label}{'_slide' if slide else ''}.{ext}"), dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    maxp = 32
    args = sys.argv[2:]
    if "--max-poc" in args:
        i = args.index("--max-poc")
        maxp = int(args[i + 1])
        args = args[:i] + args[i + 2:]
    for a in args:
        lab, d = a.split("=", 1)
        mp = {"AI": 8, "LDP": 16, "LDB": 16}.get(lab, maxp)
        draw(lab, d, out, mp)
        draw(lab, d, out, mp, slide=True)
        print("drew", lab)
