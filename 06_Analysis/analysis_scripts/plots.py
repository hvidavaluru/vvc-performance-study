#!/usr/bin/env python3
"""Generate every results figure from 05_Results/master_results.csv (and packetization CSV).

Each figure F is written as F.png (300 dpi) and F.pdf, together with F_data.csv holding exactly the
plotted values and the run_ids they came from. figure_index.csv lists every figure and its run_ids.
A figure whose data are not complete yet is skipped and listed as 'pending' in the index; lines are drawn
only through >= 2 measured points.
Palette: reference categorical palette (slots 1-5 in fixed order), each series also has its own marker and
line style so identity never depends on colour alone.
"""
import csv
import os
import sys
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, LogLocator, NullFormatter  # noqa: E402

RATE_TICKS = [125, 250, 500, 1000, 2000, 4000, 8000, 16000, 32000]

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(ROOT, "05_Results")
OUT = os.path.join(ROOT, "06_Analysis", "plots")
os.makedirs(OUT, exist_ok=True)

SLOTS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
CFGS = ["AI", "LDP", "LDB", "RA_GOP16", "RA_GOP32"]
CFG_STYLE = {c: dict(color=SLOTS[i], marker="osD^v"[i], ls=["-", "--", "-.", ":", "-"][i]) for i, c in enumerate(CFGS)}
CFG_NAME = {"AI": "All Intra", "LDP": "Low Delay P", "LDB": "Low Delay B", "RA_GOP16": "Random Access, groups of 16",
            "RA_GOP32": "Random Access, groups of 32"}
SEQS = ["ducks_take_off", "crowd_run", "old_town_cross", "sintel_trailer"]
SEQ_NAME = {"ducks_take_off": "Ducks Take Off (texture)", "crowd_run": "Crowd Run (high motion)",
            "old_town_cross": "Old Town Cross (low motion)", "sintel_trailer": "Sintel (animation)"}
SEQ_STYLE = {s: dict(color=SLOTS[i], marker="osD^"[i], ls=["-", "--", "-.", ":"][i]) for i, s in enumerate(SEQS)}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10, "legend.fontsize": 8.5,
                     "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 2,
                     "lines.markersize": 6, "figure.dpi": 100, "savefig.bbox": "tight",
                     "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans"})
INDEX = []


def load():
    p = os.path.join(RES, "master_results.csv")
    if not os.path.exists(p):
        return []
    rows = list(csv.DictReader(open(p)))
    for r in rows:
        for k, v in list(r.items()):
            try:
                r[k] = float(v)
            except (TypeError, ValueError):
                pass
        r["groups"] = str(r["groups"]).split(";")
        r["tbr_kbps"] = r["target_bitrate"] / 1000 if isinstance(r["target_bitrate"], float) else None
    return rows


def sel(rows, group=None, **kw):
    out = [r for r in rows if (group is None or group in r["groups"])]
    for k, v in kw.items():
        out = [r for r in out if (r[k] in v if isinstance(v, (list, tuple, set)) else r[k] == v)]
    return out


def save(fig, name, title, used, cols, note=""):
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), dpi=300)
    plt.close(fig)
    with open(os.path.join(OUT, f"{name}_data.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run_id"] + cols)
        for r in used:
            w.writerow([r["run_id"]] + [r.get(c, "") for c in cols])
    INDEX.append({"figure": name, "title": title, "status": "generated", "n_runs": len(used),
                  "run_ids": " ".join(r["run_id"] for r in used), "note": note})


def pending(name, title, why):
    INDEX.append({"figure": name, "title": title, "status": "pending", "n_runs": 0, "run_ids": "", "note": why})


def series(ax, pts, x, y, style, label, logx=False):
    pts = sorted(pts, key=lambda r: r[x])
    xs, ys = [p[x] for p in pts], [p[y] for p in pts]
    if len(pts) >= 2:
        ax.plot(xs, ys, label=label, **style)
    elif pts:
        st = {k: v for k, v in style.items() if k != "ls"}
        ax.plot(xs, ys, ls="none", label=label + " (1 point)", **st)
    if logx:
        ax.set_xscale("log")
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))


def kbps_axis(ax, label="Actual bitrate (kbps, log scale; whole bitstream incl. hash SEI)"):
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(FixedLocator(RATE_TICKS))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel(label)


def plain_logy(ax):
    """Log y-axis labelled with plain numbers at 1-2-5 steps (no 10^x / 2x10^y labels)."""
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.yaxis.set_minor_formatter(NullFormatter())


# ------------------------------------------------------------------ Bjøntegaard delta (derived metric)
def bd(r1, p1, r2, p2, mode):
    """BD-rate (%) of curve 2 vs anchor 1, or BD-PSNR (dB). Piecewise-cubic (PCHIP) interpolation, as used in
    JVET common test conditions; integration over the overlapping interval only."""
    from scipy.interpolate import PchipInterpolator
    lr1, lr2 = np.log10(r1), np.log10(r2)
    if mode == "rate":
        o1, o2 = np.argsort(p1), np.argsort(p2)
        f1, f2 = PchipInterpolator(np.array(p1)[o1], lr1[o1]), PchipInterpolator(np.array(p2)[o2], lr2[o2])
        lo, hi = max(min(p1), min(p2)), min(max(p1), max(p2))
        if hi <= lo:
            return float("nan")
        xs = np.linspace(lo, hi, 400)
        d = np.trapezoid(f2(xs) - f1(xs), xs) / (hi - lo)
        return (10 ** d - 1) * 100
    o1, o2 = np.argsort(lr1), np.argsort(lr2)
    f1, f2 = PchipInterpolator(lr1[o1], np.array(p1)[o1]), PchipInterpolator(lr2[o2], np.array(p2)[o2])
    lo, hi = max(lr1.min(), lr2.min()), min(lr1.max(), lr2.max())
    if hi <= lo:
        return float("nan")
    xs = np.linspace(lo, hi, 400)
    return np.trapezoid(f2(xs) - f1(xs), xs) / (hi - lo)


def bd_table(rows):
    """BD-rate / BD-PSNR of every configuration vs RA_GOP32 (anchor) for E1, and of presets / GOP16."""
    out = []
    groups = [("E1_config_bitrate", {"preset": "CTC"}, "configuration", CFGS),
              ("E7_preset", {"configuration": "RA_GOP32"}, "preset", ["CTC", "RR1", "RR3"])]
    for g, flt, key, members in groups:
        data = defaultdict(list)
        for r in sel(rows, g, **flt):
            data[r[key]].append(r)
        anchor = "RA_GOP32" if key == "configuration" else "CTC"
        if len(data.get(anchor, [])) < 4:
            continue
        a = sorted(data[anchor], key=lambda r: r["actual_bitrate_kbps"])
        for m in members:
            if m == anchor or len(data.get(m, [])) < 4:
                continue
            b = sorted(data[m], key=lambda r: r["actual_bitrate_kbps"])
            for rate_col in ("actual_bitrate_kbps", "video_payload_kbps"):
                out.append({"group": g, "anchor": anchor, "test": m, "rate_definition": rate_col,
                            "n_anchor": len(a), "n_test": len(b),
                            "bd_rate_pct_Y": bd([r[rate_col] for r in a], [r["psnr_y"] for r in a],
                                                [r[rate_col] for r in b], [r["psnr_y"] for r in b], "rate"),
                            "bd_psnr_dB_Y": bd([r[rate_col] for r in a], [r["psnr_y"] for r in a],
                                               [r[rate_col] for r in b], [r["psnr_y"] for r in b], "psnr"),
                            "anchor_runs": " ".join(r["run_id"] for r in a),
                            "test_runs": " ".join(r["run_id"] for r in b)})
    if out:
        with open(os.path.join(RES, "bd_rate_results.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
            w.writeheader()
            w.writerows(out)
    return out


# ------------------------------------------------------------------ figures
def fig_rd_e1(rows):
    name, title = "fig01_rd_config", "Rate-distortion: Y-PSNR vs actual bitrate, five configurations (Ducks 360p50, 500 frames)"
    d = sel(rows, "E1_config_bitrate")
    if len(d) < 6:
        return pending(name, title, "E1 incomplete")
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    for c in CFGS:
        series(ax, sel(d, configuration=c), "actual_bitrate_kbps", "psnr_y", CFG_STYLE[c], CFG_NAME[c])
    kbps_axis(ax)
    ax.set_ylabel("Y-PSNR (dB)")
    ax.set_title("VTM 24.0 rate-distortion, Ducks Take Off 640x360 50 fps, 500 frames (10 s)")
    ax.legend(frameon=False, loc="lower right")
    save(fig, name, title, d, ["configuration", "target_bitrate", "actual_bitrate_kbps", "video_payload_kbps",
                               "psnr_y", "psnr_u", "psnr_v", "psnr_yuv", "qp_mean"])


def fig_target_vs_qp_psnr(rows):
    name, title = "fig02_target_bitrate_effects", "Effect of target bitrate on chosen QP, Y-PSNR and rate-control accuracy (E1)"
    d = sel(rows, "E1_config_bitrate")
    if len(d) < 6:
        return pending(name, title, "E1 incomplete")
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.0))
    for c in CFGS:
        p = sel(d, configuration=c)
        series(axs[0], p, "tbr_kbps", "qp_mean", CFG_STYLE[c], CFG_NAME[c])
        series(axs[1], p, "tbr_kbps", "psnr_y", CFG_STYLE[c], CFG_NAME[c])
        series(axs[2], p, "tbr_kbps", "rc_error_pct", CFG_STYLE[c], CFG_NAME[c])
    for ax, yl in zip(axs, ("Mean picture QP chosen by rate control", "Y-PSNR (dB)",
                            "Achieved vs target bitrate (%)")):
        kbps_axis(ax, "Target bitrate (kbps, log scale)")
        ax.set_ylabel(yl)
    axs[2].axhline(0, color=INK2, lw=0.8)
    axs[0].set_title("Rate control picks the QP")
    axs[1].set_title("Quality vs target")
    axs[2].set_title("Rate-control accuracy")
    axs[0].legend(frameon=False, fontsize=7.5)
    fig.tight_layout()
    save(fig, name, title, d, ["configuration", "target_bitrate", "qp_mean", "qp_min", "qp_max", "psnr_y",
                               "actual_bitrate_kbps", "rc_error_pct"])


def fig_size_time_vs_target(rows):
    name, title = "fig03_size_time_vs_target", "Bitstream size, encoding and decoding time vs target bitrate (E1)"
    d = sel(rows, "E1_config_bitrate")
    if len(d) < 6:
        return pending(name, title, "E1 incomplete")
    for r in d:
        r["size_mb"] = r["bitstream_size_bytes"] / 1e6
        r["enc_cpu_h"] = r["encoding_cpu_time"] / 3600
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.0))
    for c in CFGS:
        p = sel(d, configuration=c)
        series(axs[0], p, "tbr_kbps", "size_mb", CFG_STYLE[c], CFG_NAME[c])
        series(axs[1], p, "tbr_kbps", "enc_cpu_h", CFG_STYLE[c], CFG_NAME[c])
        series(axs[2], p, "tbr_kbps", "decoding_cpu_time", CFG_STYLE[c], CFG_NAME[c])
    for ax, yl, t in zip(axs, ("Bitstream size (MB)", "Encoder CPU time (h)", "Decoder CPU time (s)"),
                         ("File size", "Encoding complexity", "Decoding complexity")):
        kbps_axis(ax, "Target bitrate (kbps, log scale)")
        ax.set_ylabel(yl)
        ax.set_title(t)
    axs[0].legend(frameon=False, fontsize=7.5)
    fig.tight_layout()
    save(fig, name, title, d, ["configuration", "target_bitrate", "bitstream_size_bytes", "encoding_cpu_time",
                               "encoding_wall_time", "decoding_cpu_time", "decoding_wall_time"])


def fig_fixed_qp(rows):
    name, title = "fig04_fixed_qp_sweep", "Fixed-QP cross-check: Y-PSNR, size, encoding and decoding time vs QP (X1)"
    d = sel(rows, "X1_fixed_qp")
    if len(d) < 4:
        return pending(name, title, "X1 incomplete")
    for r in d:
        r["size_mb"] = r["bitstream_size_bytes"] / 1e6
    fig, axs = plt.subplots(1, 4, figsize=(16, 3.8))
    for c in ("LDB", "RA_GOP32"):
        p = sel(d, configuration=c)
        for ax, y in zip(axs, ("psnr_y", "size_mb", "encoding_cpu_time", "decoding_cpu_time")):
            series(ax, p, "qp", y, CFG_STYLE[c], CFG_NAME[c])
    for ax, yl in zip(axs, ("Y-PSNR (dB)", "Bitstream size (MB)", "Encoder CPU time (s)", "Decoder CPU time (s)")):
        ax.set_xlabel("QP (fixed, --RateControl=0)")
        ax.set_ylabel(yl)
        ax.set_xticks([22, 27, 32, 37, 42])
    axs[1].set_yscale("log")
    axs[1].yaxis.set_major_locator(FixedLocator([0.1, 0.2, 0.5, 1, 2, 5, 10]))
    axs[1].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    axs[1].yaxis.set_minor_formatter(NullFormatter())
    axs[0].legend(frameon=False)
    fig.suptitle("Fixed-QP cross-check, Ducks 640x360 50 fps, 250 frames (5 s)", y=1.02)
    fig.tight_layout()
    save(fig, name, title, d, ["configuration", "qp", "psnr_y", "actual_bitrate_kbps", "bitstream_size_bytes",
                               "encoding_cpu_time", "decoding_cpu_time"])


def fig_rc_vs_qp(rows):
    name, title = "fig05_rc_vs_fixed_qp", "Rate control vs fixed QP: RD curves on identical 250-frame input"
    q = sel(rows, "X1_fixed_qp")
    rc = [r for r in rows if r["sequence"] == "ducks_take_off" and r["width"] == 640 and r["fps"] == 50
          and r["frame_count"] == 250 and r["rate_control_mode"] != "fixed_QP" and r["preset"] == "CTC"
          and r["configuration"] in ("LDB", "RA_GOP32")]
    if len(q) < 4 or len(rc) < 4:
        return pending(name, title, "X1 or 250-frame RC runs incomplete")
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    for c in ("LDB", "RA_GOP32"):
        st = dict(CFG_STYLE[c])
        series(ax, sel(q, configuration=c), "actual_bitrate_kbps", "psnr_y", {**st, "ls": "-"}, f"{CFG_NAME[c]} fixed QP")
        series(ax, sel(rc, configuration=c), "actual_bitrate_kbps", "psnr_y",
               {**st, "ls": ":", "markerfacecolor": "white"}, f"{CFG_NAME[c]} rate control")
    kbps_axis(ax)
    ax.set_ylabel("Y-PSNR (dB)")
    ax.set_title("Fixed QP (solid) vs target-bitrate rate control (dotted, hollow)")
    ax.legend(frameon=False, loc="lower right")
    save(fig, name, title, q + rc, ["configuration", "rate_control_mode", "qp", "target_bitrate",
                                    "actual_bitrate_kbps", "psnr_y"])


def fig_gop(rows):
    name, title = "fig06_gop16_vs_gop32", "RA GOP16 vs GOP32: RD, PSNR difference and encoder time (E3)"
    d = sel(rows, "E3_gop_size")
    g16, g32 = sel(d, configuration="RA_GOP16"), sel(d, configuration="RA_GOP32")
    if len(g16) < 2 or len(g32) < 2:
        return pending(name, title, "E3 incomplete")
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.0))
    for c, p in (("RA_GOP16", g16), ("RA_GOP32", g32)):
        series(axs[0], p, "actual_bitrate_kbps", "psnr_y", CFG_STYLE[c], CFG_NAME[c])
        series(axs[2], p, "tbr_kbps", "encoding_cpu_time", CFG_STYLE[c], CFG_NAME[c])
    kbps_axis(axs[0])
    axs[0].set_ylabel("Y-PSNR (dB)")
    axs[0].legend(frameon=False)
    common = sorted(set(r["tbr_kbps"] for r in g16) & set(r["tbr_kbps"] for r in g32))
    diffs = [next(r for r in g32 if r["tbr_kbps"] == t)["psnr_y"] - next(r for r in g16 if r["tbr_kbps"] == t)["psnr_y"]
             for t in common]
    axs[1].bar([f"{t:g}" for t in common], diffs, color=CFG_STYLE["RA_GOP32"]["color"], width=0.6)
    axs[1].axhline(0, color=INK2, lw=0.8)
    axs[1].set_xlabel("Target bitrate (kbps)")
    axs[1].set_ylabel("Y-PSNR(GOP32) - Y-PSNR(GOP16) (dB)")
    for i, v in enumerate(diffs):
        axs[1].text(i, v, f"{v:+.2f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=8, color=INK)
    kbps_axis(axs[2], "Target bitrate (kbps, log scale)")
    axs[2].set_ylabel("Encoder CPU time (s)")
    axs[0].set_title("Rate-distortion")
    axs[1].set_title("Quality: groups of 32 minus groups of 16")
    axs[2].set_title("Encoding complexity")
    fig.tight_layout()
    save(fig, name, title, g16 + g32, ["configuration", "target_bitrate", "actual_bitrate_kbps", "psnr_y",
                                       "encoding_cpu_time", "decoding_cpu_time"])


def fig_duration(rows):
    name, title = "fig07_duration", "Effect of sequence duration (64/128/250/500 frames) at 2 Mbps target (E2)"
    d = sel(rows, "E2_duration")
    if len(d) < 4 or len({r["frame_count"] for r in d}) < 2:
        return pending(name, title, "E2 incomplete (needs >= 2 durations)")
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.0))
    for c in CFGS:
        p = sel(d, configuration=c)
        series(axs[0], p, "frame_count", "psnr_y", CFG_STYLE[c], CFG_NAME[c])
        series(axs[1], p, "frame_count", "rc_error_pct", CFG_STYLE[c], CFG_NAME[c])
        series(axs[2], p, "frame_count", "enc_cpu_s_per_frame", CFG_STYLE[c], CFG_NAME[c])
    for ax, yl in zip(axs, ("Y-PSNR (dB)", "Achieved vs target bitrate (%)", "Encoder CPU time per frame (s)")):
        ax.set_xscale("log", base=2)
        ax.set_xticks([64, 128, 250, 500])
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.set_xlabel("Frames encoded (50 fps; 64 = 1.28 s, 500 = 10 s)")
        ax.set_ylabel(yl)
    axs[1].axhline(0, color=INK2, lw=0.8)
    axs[0].legend(frameon=False, fontsize=7.5)
    fig.tight_layout()
    save(fig, name, title, d, ["configuration", "frame_count", "duration_s", "psnr_y", "actual_bitrate_kbps",
                               "rc_error_pct", "enc_cpu_s_per_frame", "intra_pictures"])


def fig_framerate(rows):
    name, title = "fig08_frame_rate", "50 fps vs 25 fps at equal target bitrates, same 5 s of content (E4)"
    d = sel(rows, "E4_frame_rate")
    if len(d) < 4 or len({r["fps"] for r in d}) < 2:
        return pending(name, title, "E4 incomplete (needs both frame rates)")
    for r in d:
        r["bits_per_frame_kbit"] = r["bitstream_size_bytes"] * 8 / r["frame_count"] / 1000
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.0))
    for c in ("LDB", "RA_GOP32"):
        for fps, mfc, ls in ((50, None, "-"), (25, "white", ":")):
            p = sel(d, configuration=c, fps=float(fps))
            st = {**CFG_STYLE[c], "ls": ls}
            if mfc:
                st["markerfacecolor"] = mfc
            lab = f"{CFG_NAME[c]}, {fps} fps"
            series(axs[0], p, "actual_bitrate_kbps", "psnr_y", st, lab)
            series(axs[1], p, "tbr_kbps", "bits_per_frame_kbit", st, lab)
            series(axs[2], p, "tbr_kbps", "encoding_cpu_time", st, lab)
    kbps_axis(axs[0])
    axs[0].set_ylabel("Y-PSNR (dB)")
    for ax, yl in ((axs[1], "Average coded size per frame (kbit)"), (axs[2], "Encoder CPU time (s)")):
        kbps_axis(ax, "Target bitrate (kbps, log scale)")
        ax.set_ylabel(yl)
        plain_logy(ax)
    axs[0].legend(frameon=False, fontsize=7.5)
    axs[0].set_title("Rate-distortion")
    axs[1].set_title("Bits available per picture")
    axs[2].set_title("Encoding complexity")
    fig.tight_layout()
    save(fig, name, title, d, ["configuration", "fps", "frame_count", "target_bitrate", "actual_bitrate_kbps",
                               "psnr_y", "bits_per_frame_kbit", "encoding_cpu_time"])


def fig_resolution(rows):
    name, title = "fig09_resolution", "Resolution: 360p / 720p / 1080p at equal target bitrates, RA GOP32, 64 frames (E5)"
    d = sel(rows, "E5_resolution")
    if len(d) < 3 or len({r["height"] for r in d}) < 2:
        return pending(name, title, "E5 incomplete (needs >= 2 resolutions)")
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.0))
    for i, (h, lab) in enumerate(((360, "640x360"), (720, "1280x720"), (1080, "1920x1080"))):
        st = dict(color=SLOTS[i], marker="osD"[i], ls=["-", "--", "-."][i])
        p = sel(d, height=float(h))
        series(axs[0], p, "actual_bitrate_kbps", "psnr_y", st, lab)
        series(axs[1], p, "tbr_kbps", "bits_per_pixel", st, lab)
        series(axs[2], p, "tbr_kbps", "encoding_cpu_time", st, lab)
    kbps_axis(axs[0])
    axs[0].set_ylabel("Y-PSNR (dB)")
    for ax, yl in ((axs[1], "Bits per pixel"), (axs[2], "Encoder CPU time (s)")):
        kbps_axis(ax, "Target bitrate (kbps, log scale)")
        ax.set_ylabel(yl)
        plain_logy(ax)
    axs[0].legend(frameon=False)
    axs[0].set_title("PSNR at each resolution's own size")
    axs[1].set_title("Bits per pixel")
    axs[2].set_title("Encoding complexity")
    fig.tight_layout()
    save(fig, name, title, d, ["width", "height", "target_bitrate", "actual_bitrate_kbps", "psnr_y",
                               "bits_per_pixel", "encoding_cpu_time", "decoding_cpu_time"],
         note="PSNR is measured against each resolution's own downscaled source; it is not a cross-resolution quality metric.")


def fig_content(rows):
    name, title = "fig10_content", "Content dependence: RD curves of four content types, LDB and RA GOP32, 5 s (E6)"
    d = sel(rows, "E6_content")
    if len(d) < 4 or len({r["sequence"] for r in d}) < 2:
        return pending(name, title, "E6 incomplete (needs >= 2 contents)")
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for ax, c in zip(axs, ("LDB", "RA_GOP32")):
        for s in SEQS:
            series(ax, sel(d, configuration=c, sequence=s), "actual_bitrate_kbps", "psnr_y_agg", SEQ_STYLE[s],
                   SEQ_NAME[s])
        kbps_axis(ax)
        ax.set_title(CFG_NAME[c])
    # pooled-MSE PSNR for every sequence: Sintel contains 7 pure-black pictures, 5-7 of them coded losslessly per run
    # (MSE 0), which makes the mean of per-picture PSNR meaningless for it
    axs[0].set_ylabel("Y-PSNR of pooled MSE (dB)")
    axs[1].legend(frameon=False, loc="lower right")
    fig.tight_layout()
    save(fig, name, title, d, ["sequence", "content_category", "configuration", "fps", "frame_count",
                               "target_bitrate", "actual_bitrate_kbps", "psnr_y_agg", "psnr_y", "encoding_cpu_time"],
         note="Sintel is 24 fps (120 frames = 5 s); the other three are 50 fps (250 frames = 5 s). Y-PSNR is "
              "computed from the MSE pooled over all pictures (psnr_y_agg) because Sintel contains 7 black pictures, 5-7 of them "
              "coded losslessly in each run; psnr_y (mean of per-picture PSNR) is listed for reference.")


def fig_compression_ratio(rows):
    name, title = "fig11_compression_ratio", "Compression ratio (raw 8-bit 4:2:0 size / bitstream size) at 2 Mbps target (E1)"
    d = sel(rows, "E1_config_bitrate", target_bitrate=2000000.0)
    if len(d) < 2:
        return pending(name, title, "E1 2 Mbps incomplete")
    d = sorted(d, key=lambda r: CFGS.index(r["configuration"]))
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.8))
    labels = [CFG_NAME[r["configuration"]].replace("Random Access ", "RA ") for r in d]
    cols = [CFG_STYLE[r["configuration"]]["color"] for r in d]
    axs[0].bar(labels, [r["compression_ratio"] for r in d], color=cols, width=0.6)
    axs[1].bar(labels, [r["psnr_y"] for r in d], color=cols, width=0.6)
    for ax, key, fmt in ((axs[0], "compression_ratio", "{:.0f}:1"), (axs[1], "psnr_y", "{:.2f} dB")):
        for i, r in enumerate(d):
            ax.text(i, r[key], fmt.format(r[key]), ha="center", va="bottom", fontsize=8, color=INK)
        ax.tick_params(axis="x", labelrotation=20)
        ax.grid(axis="x", visible=False)
    axs[0].set_ylabel("Compression ratio (x:1)")
    axs[1].set_ylabel("Y-PSNR (dB)")
    axs[1].set_ylim(min(r["psnr_y"] for r in d) - 2, max(r["psnr_y"] for r in d) + 1)
    axs[0].set_title("Same target -> similar ratio")
    axs[1].set_title("...but very different quality")
    fig.tight_layout()
    save(fig, name, title, d, ["configuration", "raw_size_bytes", "bitstream_size_bytes", "compression_ratio", "psnr_y"])


def fig_complexity(rows):
    name, title = "fig12_quality_vs_complexity", "Quality vs encoding complexity: configurations (E1) and presets (E7)"
    d1, d7 = sel(rows, "E1_config_bitrate"), sel(rows, "E7_preset")
    if len(d1) < 4:
        return pending(name, title, "E1 incomplete")
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.4))
    for c in CFGS:
        series(axs[0], sel(d1, configuration=c), "encoding_cpu_time", "psnr_y", CFG_STYLE[c], CFG_NAME[c])
    axs[0].set_xscale("log")
    axs[0].xaxis.set_major_locator(FixedLocator([1000, 2000, 5000, 10000, 20000, 50000]))
    axs[0].xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    axs[0].xaxis.set_minor_formatter(NullFormatter())
    axs[0].set_xlabel("Encoder CPU time for 500 frames (s, log scale)")
    axs[0].set_ylabel("Y-PSNR (dB)")
    axs[0].set_title("Each point = one target bitrate")
    axs[0].legend(frameon=False, fontsize=7.5)
    for i, (p, lab) in enumerate((("CTC", "standard setting"), ("RR1", "+ faster preset 1"), ("RR3", "+ fastest preset (3)"))):
        st = dict(color=SLOTS[[0, 6, 7][i]], marker="o^s"[i], ls=["-", "--", ":"][i])
        series(axs[1], sel(d7, preset=p), "actual_bitrate_kbps", "psnr_y", st, lab)
    kbps_axis(axs[1])
    axs[1].set_ylabel("Y-PSNR (dB)")
    axs[1].set_title("Encoder speed settings (Random Access, groups of 32)")
    axs[1].legend(frameon=False, loc="lower right")
    fig.tight_layout()
    save(fig, name, title, d1 + d7, ["configuration", "preset", "target_bitrate", "actual_bitrate_kbps", "psnr_y",
                                     "encoding_cpu_time", "decoding_cpu_time"])


def fig_preset_time(rows):
    name, title = "fig13_preset_time", "Encoder CPU time of VTM presets at each target bitrate (E7)"
    d = sel(rows, "E7_preset")
    if len(d) < 4 or len({r["preset"] for r in d}) < 2:
        return pending(name, title, "E7 incomplete (needs >= 2 presets)")
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    tbrs = sorted(set(r["tbr_kbps"] for r in d))
    w = 0.26
    for i, p in enumerate(("CTC", "RR1", "RR3")):
        vals = [next((r["encoding_cpu_time"] / 3600 for r in d if r["preset"] == p and r["tbr_kbps"] == t), np.nan) for t in tbrs]
        ax.bar(np.arange(len(tbrs)) + (i - 1) * w, vals, w, color=SLOTS[[0, 6, 7][i]],
               label={"CTC": "standard settings", "RR1": "faster preset 1",
                      "RR3": "fastest preset (3)"}[p], edgecolor="white", linewidth=1)
    ax.set_xticks(range(len(tbrs)), [f"{t:g}" for t in tbrs])
    ax.set_xlabel("Target bitrate (kbps)")
    ax.set_ylabel("Encoder CPU time, 500 frames (h)")
    ax.legend(frameon=False)
    ax.grid(axis="x", visible=False)
    save(fig, name, title, d, ["preset", "target_bitrate", "encoding_cpu_time", "psnr_y", "actual_bitrate_kbps"])


def fig_enc_dec(rows):
    name, title = "fig14_encode_vs_decode_time", "Encoder vs decoder CPU time per frame for all valid runs at 640x360"
    d = [r for r in rows if r["width"] == 640]
    if len(d) < 4:
        return pending(name, title, "too few runs")
    for r in d:
        r["dec_ms_per_frame"] = 1000 * r["decoding_cpu_time"] / r["frame_count"]
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    for c in CFGS:
        p = [r for r in d if r["configuration"] == c]
        if p:
            st = CFG_STYLE[c]
            ax.scatter([r["dec_ms_per_frame"] for r in p], [r["enc_cpu_s_per_frame"] for r in p], color=st["color"],
                       marker=st["marker"], s=36, label=CFG_NAME[c], edgecolor="white", linewidth=0.8, zorder=3)
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 3.0, 5.0)))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_minor_formatter(NullFormatter())
    plain_logy(ax)
    ax.set_xlabel("Decoder CPU time per frame (ms, log)")
    ax.set_ylabel("Encoder CPU time per frame (s, log)")
    q = [r["enc_dec_cpu_ratio"] for r in d]
    ax.set_title(f"Encoder CPU time = {min(q):,.0f}x to {max(q):,.0f}x decoder CPU time ({len(d)} runs)")
    ax.legend(frameon=False, fontsize=8)
    save(fig, name, title, d, ["configuration", "sequence", "frame_count", "target_bitrate", "qp",
                               "enc_cpu_s_per_frame", "dec_ms_per_frame", "enc_dec_cpu_ratio"])


def fig_packet(rows):
    name, title = "fig15_packetization", "Packetization overhead and packet count vs packet size limit (RTP/UDP/IPv4)"
    p = os.path.join(ROOT, "06_Analysis", "packetization_analysis", "packetization_results.csv")
    if not os.path.exists(p):
        return pending(name, title, "packetization not run")
    pk = list(csv.DictReader(open(p)))
    for r in pk:
        for k in ("packet_size_limit_bytes", "packets", "overhead_pct_of_nal_bytes", "target_bitrate_kbps"):
            if k in r and r[k] != "":
                r[k] = float(r[k])
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.2))
    combos = sorted(set((r["configuration"], r["target_bitrate_kbps"]) for r in pk))
    for i, (c, t) in enumerate(combos):
        for strat, ls, mfc in (("SNU+FU", "-", None), ("AP+FU", ":", "white")):
            q = sorted([r for r in pk if r["configuration"] == c and r["target_bitrate_kbps"] == t and r["strategy"] == strat],
                       key=lambda r: r["packet_size_limit_bytes"])
            st = dict(color=SLOTS[i], marker="osD^v"[i % 5], ls=ls)
            if mfc:
                st["markerfacecolor"] = mfc
            lab = f"{CFG_NAME.get(c, c)}, {t:g} kbps" + ("" if strat == "SNU+FU" else ", with aggregation")
            for ax, y in ((axs[0], "overhead_pct_of_nal_bytes"), (axs[1], "packets")):
                ax.plot([r["packet_size_limit_bytes"] for r in q], [r[y] for r in q], label=lab, **st)
    for ax, yl in ((axs[0], "Header overhead (% of video data)"), (axs[1], "Number of packets")):
        ax.set_xlabel("Maximum IP packet size (bytes)")
        ax.set_ylabel(yl)
        ax.set_xticks([512, 1000, 1200, 1400, 1500])
    plain_logy(axs[1])
    axs[0].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    save(fig, name, title, pk, [c for c in pk[0] if c != "run_id"],
         note="source: 06_Analysis/packetization_analysis/packetization_results.csv (one row per run, packet size "
              "and strategy)")
    INDEX[-1]["n_runs"] = len(set(r["run_id"] for r in pk))
    INDEX[-1]["run_ids"] = " ".join(sorted(set(r["run_id"] for r in pk)))


def fig_per_frame(rows):
    name, title = "fig16_per_picture_bits_psnr", "Per-picture bits and Y-PSNR in display order, first 130 pictures at 2 Mbps (E1)"
    d = sel(rows, "E1_config_bitrate", target_bitrate=2000000.0)
    if len(d) < 2:
        return pending(name, title, "E1 2 Mbps incomplete")
    d = sorted(d, key=lambda r: CFGS.index(r["configuration"]))
    fig, axs = plt.subplots(2, 1, figsize=(12, 6.2), sharex=True)
    for r in d:
        fr = sorted(csv.DictReader(open(os.path.join(r["log_directory"], "frames.csv"))), key=lambda f: int(f["poc"]))
        fr = [f for f in fr if int(f["poc"]) < 130]
        st = CFG_STYLE[r["configuration"]]
        x = [int(f["poc"]) for f in fr]
        axs[0].plot(x, [int(f["bits"]) / 1000 for f in fr], color=st["color"], lw=1.1, ls=st["ls"],
                    label=CFG_NAME[r["configuration"]])
        axs[1].plot(x, [float(f["ind_psnr_y"]) for f in fr], color=st["color"], lw=1.1, ls=st["ls"])
    plain_logy(axs[0])
    axs[0].set_ylabel("Coded size of picture (kbit, log)")
    axs[1].set_ylabel("Y-PSNR of picture (dB)")
    axs[1].set_xlabel("Display order (POC); 50 fps")
    axs[0].legend(frameon=False, ncol=5, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.18))
    fig.tight_layout()
    save(fig, name, title, d, ["configuration", "target_bitrate", "log_directory"])


def main():
    rows = load()
    if not rows:
        print("no results yet")
        return
    bdt = bd_table(rows)
    for f in (fig_rd_e1, fig_target_vs_qp_psnr, fig_size_time_vs_target, fig_fixed_qp, fig_rc_vs_qp, fig_gop,
              fig_duration, fig_framerate, fig_resolution, fig_content, fig_compression_ratio, fig_complexity,
              fig_preset_time, fig_enc_dec, fig_packet, fig_per_frame):
        try:
            f([dict(r) for r in rows])
        except Exception as e:  # keep going; record the failure in the index
            INDEX.append({"figure": f.__name__, "title": "", "status": f"error: {e}", "n_runs": 0, "run_ids": "", "note": ""})
    with open(os.path.join(OUT, "figure_index.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["figure", "title", "status", "n_runs", "run_ids", "note"])
        w.writeheader()
        w.writerows(INDEX)
    for i in INDEX:
        print(f"{i['figure']:32s} {i['status']:10s} {i['n_runs']}")
    print(f"BD rows: {len(bdt)}")


if __name__ == "__main__":
    main()
