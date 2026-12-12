#!/usr/bin/env python3
"""Teaching diagrams for the theory part of the presentation (schematics, not measurements).

Writes PNGs to 08_Presentation/presentation_assets/diagrams/. Every diagram illustrates a concept described in the
cited literature (Bross et al. 2021, Wang et al. 2021) or in the VTM configuration files; measured structures are the
separate diagrams in 06_Analysis/plots/gop/.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle, Circle  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "presentation_assets", "diagrams")
os.makedirs(OUT, exist_ok=True)

INK, MUTED, GRID = "#1b1b1b", "#5a636e", "#d5dbe1"
TEAL, AMBER, BLUE, RED, GREEN, PURPLE = "#0f8b8d", "#e08e2b", "#2a78d6", "#c0392b", "#1e8449", "#6c4fd6"
TINT = "#eef4f5"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK})


def save(fig, name):
    p = os.path.join(OUT, name)
    fig.savefig(p, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(p)


def box(ax, x, y, w, h, text, fc=TINT, ec=TEAL, fs=11, tc=INK, bold=False, r=0.04):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=1.6))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc,
            weight="bold" if bold else "normal", wrap=True)


def arrow(ax, x1, y1, x2, y2, c=INK, lw=1.6, ls="-", rad=0.0, ms=14):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=ms, color=c, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))


# ------------------------------------------------------------------ 1. 4:2:0 sampling
def sampling():
    fig, ax = plt.subplots(figsize=(11, 3.6))
    ax.set_xlim(0, 19)
    ax.set_ylim(-1.0, 4.4)
    ax.set_aspect("equal")
    ax.axis("off")
    for i in range(4):
        for j in range(4):
            ax.add_patch(Circle((0.5 + j, 3.5 - i), 0.28, fc=INK))
    ax.text(2.0, -0.6, "Y (luma): 4×4 samples", ha="center", fontsize=11)
    for x0, c, lab in ((5.0, BLUE, "Cb"), (9.0, RED, "Cr")):
        for i in range(2):
            for j in range(2):
                ax.add_patch(Circle((x0 + 0.5 + 2 * j, 3.0 - 2 * i), 0.42, fc=c, alpha=0.85))
        ax.text(x0 + 1.5, -0.6, f"{lab}: 2×2 samples", ha="center", fontsize=11)
    ax.text(15.6, 3.1, "4:2:0", fontsize=26, weight="bold", color=TEAL, ha="center")
    ax.text(15.6, 1.75, "chroma: half the width\nand half the height", fontsize=11, ha="center", color=MUTED)
    ax.text(15.6, 0.35, "1 pixel = 1.5 samples\n= 1.5 bytes at 8 bit", fontsize=11.5, ha="center")
    save(fig, "sampling_420.png")


# ------------------------------------------------------------------ 2. hybrid encoder
def hybrid():
    fig, ax = plt.subplots(figsize=(12, 5.2))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.2)
    ax.axis("off")
    box(ax, 0.1, 3.6, 1.5, 0.8, "Input\npicture", fc="white", ec=MUTED)
    ax.add_patch(Circle((2.3, 4.0), 0.25, fc="white", ec=INK, lw=1.6))
    ax.text(2.3, 4.0, "−", ha="center", va="center", fontsize=16, weight="bold")
    box(ax, 3.0, 3.6, 1.9, 0.8, "Transform\n(into frequencies)")
    box(ax, 5.3, 3.6, 1.7, 0.8, "Quantization\n(round off — QP)")
    box(ax, 7.6, 3.6, 2.0, 0.8, "Entropy coding\n(pack into bits)")
    box(ax, 10.1, 3.6, 1.7, 0.8, "Compressed\nfile", fc=DARK_FC, ec=DARK_FC, tc="white", bold=True)
    box(ax, 5.3, 2.2, 1.7, 0.8, "Undo rounding\n+ transform", fc="white")
    ax.add_patch(Circle((6.15, 1.3), 0.25, fc="white", ec=INK, lw=1.6))
    ax.text(6.15, 1.3, "+", ha="center", va="center", fontsize=16, weight="bold")
    box(ax, 7.3, 0.9, 2.3, 0.8, "Clean-up filters\n(smooth block edges)")
    box(ax, 10.1, 0.9, 1.7, 0.8, "Stored pictures\n(to copy from)", fc="white")
    box(ax, 2.6, 0.2, 2.4, 1.1, "Prediction\nintra: same picture\ninter: other pictures", fc="#fff4e6", ec=AMBER)
    # main path
    arrow(ax, 1.6, 4.0, 2.05, 4.0)
    arrow(ax, 2.55, 4.0, 3.0, 4.0)
    ax.text(2.78, 4.55, "residual", fontsize=9, color=MUTED, ha="center")
    arrow(ax, 4.9, 4.0, 5.3, 4.0)
    arrow(ax, 7.0, 4.0, 7.6, 4.0)
    arrow(ax, 9.6, 4.0, 10.1, 4.0)
    # reconstruction loop
    arrow(ax, 6.15, 3.6, 6.15, 3.0)
    arrow(ax, 6.15, 2.2, 6.15, 1.55)
    arrow(ax, 6.4, 1.3, 7.3, 1.3)
    arrow(ax, 9.6, 1.3, 10.1, 1.3)
    arrow(ax, 10.95, 0.9, 5.0, 0.55, rad=-0.25, c=AMBER)
    arrow(ax, 3.8, 1.3, 2.3, 3.75, c=AMBER)
    arrow(ax, 5.0, 0.95, 5.9, 1.25, c=AMBER)
    ax.text(10.4, 0.25, "reference pictures", fontsize=9, color=AMBER)
    ax.add_patch(Rectangle((4.85, 0.05), 7.05, 3.1, fc="none", ec=TEAL, lw=1.2, ls="--"))
    ax.text(11.85, 3.0, "decoder inside the encoder", fontsize=10, color=TEAL, ha="right", style="italic")
    save(fig, "hybrid_encoder.png")


DARK_FC = "#1b2430"


# ------------------------------------------------------------------ 3. partitioning
def partition():
    fig = plt.figure(figsize=(12, 5.2))
    # split types
    names = [("Quadtree", "QT"), ("Binary\nvertical", "BV"), ("Binary\nhorizontal", "BH"),
             ("Ternary\nvertical", "TV"), ("Ternary\nhorizontal", "TH")]
    for k, (lab, t) in enumerate(names):
        ax = fig.add_axes([0.01 + k * 0.095, 0.58, 0.08, 0.34])
        ax.set_xlim(0, 4)
        ax.set_ylim(0, 4)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.add_patch(Rectangle((0, 0), 4, 4, fc=TINT, ec=INK, lw=1.6))
        if t == "QT":
            ax.plot([2, 2], [0, 4], c=TEAL, lw=2)
            ax.plot([0, 4], [2, 2], c=TEAL, lw=2)
        elif t == "BV":
            ax.plot([2, 2], [0, 4], c=TEAL, lw=2)
        elif t == "BH":
            ax.plot([0, 4], [2, 2], c=TEAL, lw=2)
        elif t == "TV":
            ax.plot([1, 1], [0, 4], c=AMBER, lw=2)
            ax.plot([3, 3], [0, 4], c=AMBER, lw=2)
        else:
            ax.plot([0, 4], [1, 1], c=AMBER, lw=2)
            ax.plot([0, 4], [3, 3], c=AMBER, lw=2)
        ax.text(2, -0.6, lab, ha="center", va="top", fontsize=10)
    tx = fig.add_axes([0.01, 0.05, 0.47, 0.36])
    tx.axis("off")
    tx.text(0, 0.95, "Quadtree first, then a multi-type tree:", fontsize=12, weight="bold", va="top")
    tx.text(0, 0.68, "• each leaf of the quadtree may be split further by\n  binary (1:1) or ternary (1:2:1) splits, in either direction\n"
            "• blocks can be square or rectangular\n• the leaf is the coding unit (CU); prediction and transform\n"
            "  normally use the whole CU", fontsize=10.5, va="top")
    # example CTU
    ax = fig.add_axes([0.53, 0.04, 0.45, 0.92])
    ax.set_xlim(0, 128)
    ax.set_ylim(0, 128)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 128, 128, fc="white", ec=INK, lw=2.2))
    L = lambda xs, ys, c=TEAL: ax.plot(xs, ys, c=c, lw=1.8)  # noqa: E731
    L([64, 64], [0, 128])
    L([0, 128], [64, 64])
    # top-left 64: QT again
    L([32, 32], [64, 128])
    L([0, 64], [96, 96])
    L([16, 16], [96, 128], AMBER)
    L([48, 48], [96, 128], AMBER)        # TT vertical in a 32x32
    L([32, 64], [80, 80])                # BH in 32x32
    # top-right 64: binary vertical, then ternary horizontal on the right half
    L([96, 96], [64, 128])
    L([96, 128], [80, 80], AMBER)
    L([96, 128], [112, 112], AMBER)
    # bottom-left: ternary horizontal
    L([0, 64], [16, 16], AMBER)
    L([0, 64], [48, 48], AMBER)
    L([32, 32], [16, 48])
    # bottom-right: not split further except one BH
    L([64, 128], [32, 32])
    ax.text(64, -5, "Example: one 128×128 CTU (illustration)", ha="center", va="top", fontsize=11)
    save(fig, "partition_qtmtt.png")


# ------------------------------------------------------------------ 4. intra modes
def intra_modes():
    fig, ax = plt.subplots(figsize=(7.2, 6.4))
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-1.35, 1.25)
    ax.set_ylim(-1.45, 1.3)
    # angular modes 2..66: 2 = bottom-left (225 deg), 34 = top-left (135 deg), 66 = top-right (45 deg)
    for m in range(2, 67):
        ang = np.deg2rad(225 - (m - 2) * 180 / 64)
        major = m in (2, 18, 34, 50, 66)
        ax.plot([0, np.cos(ang)], [0, np.sin(ang)], c=TEAL if major else "#9fc9ca", lw=2.0 if major else 0.8)
        if major:
            ax.text(1.12 * np.cos(ang), 1.12 * np.sin(ang), str(m), ha="center", va="center", fontsize=12,
                    weight="bold", color=TEAL)
    for m, a in ((-1, 225 + 180 / 64), (-14, 225 + 14 * 180 / 64), (67, 45 - 180 / 64), (80, 45 - 14 * 180 / 64)):
        ang = np.deg2rad(a)
        ax.plot([0, 0.85 * np.cos(ang)], [0, 0.85 * np.sin(ang)], c=AMBER, lw=1.2, ls="--")
    ax.add_patch(Rectangle((-0.06, -0.06), 0.12, 0.12, fc="white", ec=INK, lw=1.4, zorder=5))
    ax.text(0.0, -1.22, "65 angular directions (2–66) + planar (0) + DC (1) = 67 modes\n"
            "dashed: wide-angle modes (−1…−14, 67…80) for non-square blocks\n"
            "18 = horizontal, 50 = vertical; angular spacing drawn uniformly for illustration", ha="center", fontsize=10.5,
            color=INK)
    save(fig, "intra_modes.png")


# ------------------------------------------------------------------ 5. prediction structures (teaching)
def structures():
    fig, axs = plt.subplots(4, 1, figsize=(12.5, 9.4), gridspec_kw={"height_ratios": [1.6, 1.6, 1.6, 5.5]})
    col = {"I": RED, "P": BLUE, "B": GREEN}

    def node(ax, x, y, t, lab=None, r=0.32):
        ax.add_patch(Circle((x, y), r, fc=col[t], ec=INK, lw=1, zorder=3))
        ax.text(x, y, lab if lab is not None else t, ha="center", va="center", color="white", fontsize=9.5,
                weight="bold", zorder=4)

    rows = [("All Intra (AI)", "every picture intra-coded; no references; coding order = display order"),
            ("Low Delay P (LDP)", "one reference list, past pictures only (up to 4); coding order = display order"),
            ("Low Delay B (LDB)", "two reference lists, both pointing to past pictures; coding order = display order"),
            ("Random Access (RA)", "hierarchical B: future pictures coded first, so most pictures have a past AND a future "
                                   "reference; display order ≠ coding order")]
    for ax, (t, sub) in zip(axs, rows):
        ax.axis("off")
        ax.set_title(f"{t}: {sub}", loc="left", fontsize=11.5, color=INK)
    for ax in axs[:3]:
        ax.set_xlim(-0.6, 16.6)
        ax.set_ylim(-0.7, 0.9)
        ax.set_aspect("equal")
    for i in range(17):
        node(axs[0], i, 0, "I")
        if i == 0:
            node(axs[1], i, 0, "I")
            node(axs[2], i, 0, "I")
        else:
            node(axs[1], i, 0, "P")
            node(axs[2], i, 0, "B")
            arrow(axs[1], i - 0.68, 0.12, i - 0.32, 0.05, c=BLUE, rad=-0.0, ms=10)
            arrow(axs[2], i - 0.68, 0.12, i - 0.32, 0.05, c=BLUE, ms=10)
            if i >= 2:
                arrow(axs[1], i - 1.7, 0.3, i - 0.25, 0.25, c=BLUE, rad=-0.35, ms=9, lw=1.0)
                arrow(axs[2], i - 1.7, 0.3, i - 0.25, 0.25, c=AMBER, rad=-0.35, ms=9, lw=1.0)
    # RA, GOP 16, temporal layers 0..4
    ax = axs[3]
    ax.set_xlim(-1.2, 16.6)
    ax.set_ylim(-5.0, 1.4)
    ax.set_aspect("equal")
    layer = {0: 0, 16: 0, 8: 1, 4: 2, 12: 2}
    for p in range(17):
        if p not in layer:
            layer[p] = 3 if p % 2 == 0 else 4
    order = [0, 16, 8, 4, 2, 1, 3, 6, 5, 7, 12, 10, 9, 11, 14, 13, 15]
    for p in range(17):
        node(ax, p, -layer[p], "I" if p == 0 else "B", str(order.index(p)))
    # nearest past/future references for each non-anchor picture
    for p in range(1, 16):
        step = 2 ** (4 - layer[p])
        lo, hi = p - step, p + step
        arrow(ax, lo + 0.2, -layer[lo] - 0.15, p - 0.25, -layer[p] + 0.2, c=BLUE, ms=8, lw=0.9)
        arrow(ax, hi - 0.2, -layer[hi] - 0.15, p + 0.25, -layer[p] + 0.2, c=AMBER, ms=8, lw=0.9)
    arrow(ax, 0.35, 0.05, 15.65, 0.05, c=BLUE, ms=9, lw=1.0, rad=-0.12)
    for L in range(5):
        ax.text(-0.55, -L, f"level {L}", ha="right", va="center", fontsize=9, color=MUTED)
    ax.text(8, -4.62, "number in node = coding order; x position = display order (POC 0–16); one GOP of 16 shown, "
            "nearest references only (illustration)", ha="center", fontsize=9.5, color=MUTED)
    fig.tight_layout()
    save(fig, "prediction_structures.png")


# ------------------------------------------------------------------ 6. in-loop filter chain
def filters():
    fig, ax = plt.subplots(figsize=(13.5, 2.6))
    ax.set_xlim(0, 13.5)
    ax.set_ylim(0, 2.6)
    ax.axis("off")
    items = [("Reconstruction\n(prediction\n+ residual)", "white", MUTED), ("LMCS\nluma mapping +\nchroma scaling", TINT, TEAL),
             ("Deblocking\nsmooths block edges", TINT, TEAL), ("SAO\nsample offsets", TINT, TEAL),
             ("ALF + CC-ALF\nadaptive\nWiener-type filters", TINT, TEAL), ("Decoded picture\nbuffer → output\n& reference", "white", MUTED)]
    w, gap = 1.9, 0.37
    for k, (t, fc, ec) in enumerate(items):
        x = 0.05 + k * (w + gap)
        box(ax, x, 0.7, w, 1.3, t, fc=fc, ec=ec, fs=9.2)
        if k:
            arrow(ax, x - gap + 0.02, 1.35, x - 0.02, 1.35)
    ax.text(6.75, 0.2, "filtered pictures are used as references, so the filters improve prediction as well as visual quality",
            ha="center", fontsize=10, color=MUTED, style="italic")
    save(fig, "filter_chain.png")


# ------------------------------------------------------------------ 7. NAL unit header + bitstream hierarchy
def nal():
    fig, ax = plt.subplots(figsize=(12, 5.0))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    fields = [("–", 1, "unused bit"), ("–", 1, "reserved bit"), ("layer ID", 6, ""),
              ("type of content", 5, ""), ("level", 3, "hierarchy level + 1")]
    x = 0
    for name, bits, full in fields:
        ax.add_patch(Rectangle((x, 4.6), bits, 0.9, fc=TINT if name != "type of content" else "#fff4e6",
                               ec=INK, lw=1.4))
        ax.text(x + bits / 2, 5.05, name, ha="center", va="center", fontsize=9.5 if bits > 1 else 9, weight="bold")
        ax.text(x + bits / 2, 4.42, f"{bits} bit" + ("s" if bits > 1 else ""), ha="center", va="top", fontsize=8.5,
                color=MUTED)
        for b in range(1, bits):
            ax.plot([x + b, x + b], [4.6, 4.75], c=MUTED, lw=0.8)
        x += bits
    ax.text(0, 5.85, "NAL unit header = 2 bytes (16 bits)", fontsize=12, weight="bold")
    # hierarchy
    lvls = [("Coded video sequence: starts at a random-access picture (IDR or CRA)", 3.3, 15.9, "white", MUTED),
            ("Access unit / picture unit: all NAL units of one picture", 2.25, 13.0, "white", MUTED)]
    for t, y, w, fc, ec in lvls:
        ax.add_patch(Rectangle((0, y - 0.35), w, 0.7, fc=fc, ec=ec, lw=1.2))
        ax.text(0.15, y, t, va="center", fontsize=10)
    units = [("SPS", TEAL), ("PPS", TEAL), ("APS", TEAL), ("PH*", PURPLE), ("slice\n(VCL)", BLUE), ("slice\n(VCL)", BLUE),
             ("SEI", AMBER)]
    for k, (u, c) in enumerate(units):
        box(ax, 0.1 + k * 1.82, 0.55, 1.6, 0.95, u, fc=c, ec=c, tc="white", bold=True, fs=10)
    ax.text(0.1, 0.15, "settings packets (SPS, PPS, APS), picture header (PH), extra information (SEI)   •   picture data "
            "(slices)   •   *the picture header can sit inside the slice", fontsize=9.2, color=MUTED)
    save(fig, "nal_structure.png")


# ------------------------------------------------------------------ 8. rate control
def rate_control():
    fig, ax = plt.subplots(figsize=(12, 3.0))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 3)
    ax.axis("off")
    steps = [("Target bitrate\n(bits/s)", "white", MUTED), ("Split into budgets\nper group, picture\nand block", TINT, TEAL),
             ("Model: budget →\nprice of a bit (λ)", TINT, TEAL), ("Pick QP from λ\n(per picture / block)", TINT, TEAL),
             ("Encode and count\nthe bits really used", TINT, TEAL)]
    w, gap = 1.95, 0.45
    for k, (t, fc, ec) in enumerate(steps):
        x = 0.05 + k * (w + gap)
        box(ax, x, 1.0, w, 1.3, t, fc=fc, ec=ec, fs=10)
        if k:
            arrow(ax, x - gap + 0.03, 1.65, x - 0.03, 1.65)
    arrow(ax, 11.0, 1.0, 5.3, 0.95, rad=-0.25, c=AMBER)
    ax.text(8.2, 0.12, "correct the model with the bits actually used", ha="center", fontsize=10, color=AMBER)
    save(fig, "rate_control.png")


if __name__ == "__main__":
    sampling()
    hybrid()
    partition()
    intra_modes()
    structures()
    filters()
    nal()
    rate_control()


# ------------------------------------------------------------------ 9. one illustration per new VVC tool
def tool_panels():
    rng = np.random.default_rng(3)

    def fig_ax(w=4.2, h=2.6):
        f, a = plt.subplots(figsize=(w, h))
        a.set_aspect("equal")
        a.axis("off")
        return f, a

    # 1 flexible blocks: same edge, squares only vs squares + rectangles
    f, axs = plt.subplots(1, 2, figsize=(4.6, 2.6))
    for ax, mode, lab in ((axs[0], "qt", "squares only (HEVC)"), (axs[1], "mtt", "+ rectangles (VVC)")):
        ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-1, 65); ax.set_ylim(-9, 65)
        ax.add_patch(Rectangle((0, 0), 64, 64, fc="#cfe3f5", ec=INK, lw=1.4))
        ax.add_patch(Rectangle((0, 0), 64, 24, fc="#8fb36b", ec="none"))          # grass below a horizon
        ax.plot([0, 64], [24, 24], c="#4d6b33", lw=1.5)
        if mode == "qt":
            for x in range(0, 64, 16):
                for y in (16,):
                    ax.add_patch(Rectangle((x, y), 16, 16, fc="none", ec=RED, lw=1.1))
            for x in range(0, 64, 8):
                for y in (16, 24):
                    ax.add_patch(Rectangle((x, y), 8, 8, fc="none", ec=RED, lw=0.8))
            for (x, y, s) in ((0, 32, 32), (32, 32, 32), (0, 0, 16), (16, 0, 16), (32, 0, 16), (48, 0, 16)):
                ax.add_patch(Rectangle((x, y), s, s, fc="none", ec=RED, lw=1.1))
        else:
            for (x, y, w_, h_) in ((0, 32, 64, 32), (0, 20, 64, 12), (0, 0, 64, 20)):
                ax.add_patch(Rectangle((x, y), w_, h_, fc="none", ec=RED, lw=1.4))
            ax.plot([0, 64], [26, 26], c=RED, lw=0.9)
        ax.text(32, -6, lab, ha="center", fontsize=10)
    save(f, "tool_blocks.png")

    # 2 directions: 33 vs 65
    f, axs = plt.subplots(1, 2, figsize=(4.6, 2.6))
    for ax, n, lab in ((axs[0], 33, "33 directions (HEVC)"), (axs[1], 65, "65 directions (VVC)")):
        ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-1.15, 1.15); ax.set_ylim(-1.35, 1.15)
        for k in range(n):
            a = np.deg2rad(225 - k * 180 / (n - 1))
            ax.plot([0, np.cos(a)], [0, np.sin(a)], c=TEAL, lw=1.0 if n == 33 else 0.7)
        ax.add_patch(Rectangle((-0.1, -0.1), 0.2, 0.2, fc="white", ec=INK, zorder=3))
        ax.text(0, -1.25, lab, ha="center", fontsize=10)
    save(f, "tool_directions.png")

    # 3 CCLM: brightness block -> straight-line fit -> colour block
    f, axs = plt.subplots(1, 3, figsize=(4.8, 2.0), gridspec_kw={"width_ratios": [1, 1.1, 1]})
    yy = np.outer(np.linspace(0.2, 1, 8), np.ones(8)) + np.eye(8)[::-1] * 0.25
    axs[0].imshow(yy, cmap="gray", vmin=0, vmax=1.3); axs[0].set_title("brightness\n(already decoded)", fontsize=9)
    xs = rng.uniform(0.2, 1.2, 25); axs[1].scatter(xs, 0.6 * xs + 0.2 + rng.normal(0, 0.04, 25), s=8, c=MUTED)
    axs[1].plot([0.2, 1.2], [0.32, 0.92], c=AMBER, lw=2); axs[1].set_title("straight-line fit\nfrom neighbours", fontsize=9)
    axs[1].set_xticks([]); axs[1].set_yticks([])
    axs[2].imshow(0.6 * yy + 0.2, cmap="Oranges", vmin=0, vmax=1.2); axs[2].set_title("predicted\ncolour", fontsize=9)
    for a in (axs[0], axs[2]):
        a.axis("off")
    save(f, "tool_cclm.png")

    # 4 MIP: edge pixels -> trained matrix -> predicted block
    f, ax = fig_ax(4.8, 2.0)
    ax.set_xlim(0, 12); ax.set_ylim(0, 5)
    for k in range(8):
        ax.add_patch(Rectangle((0.3, 0.5 + k * 0.5), 0.45, 0.45, fc=plt.cm.gray(0.3 + 0.08 * k), ec=INK, lw=0.4))
    ax.text(0.5, 4.75, "edge pixels", ha="center", fontsize=9)
    arrow(ax, 1.0, 2.5, 2.4, 2.5)
    m = rng.uniform(0, 1, (6, 6))
    ax.imshow(m, cmap="Blues", extent=(2.6, 5.4, 1.1, 3.9))
    ax.text(4.0, 4.3, "small trained\nmatrix", ha="center", fontsize=9)
    arrow(ax, 5.7, 2.5, 7.1, 2.5)
    pred = np.add.outer(np.linspace(0, 1, 8), np.sin(np.linspace(0, 3, 8)) * 0.4)
    ax.imshow(pred, cmap="gray", extent=(7.4, 10.4, 1.0, 4.0))
    ax.text(8.9, 4.3, "predicted block", ha="center", fontsize=9)
    save(f, "tool_mip.png")

    # 5 affine: translation vs zoom + rotation
    f, axs = plt.subplots(1, 2, figsize=(4.6, 2.6))
    sq = np.array([[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]], float)
    for ax, lab, aff in ((axs[0], "shift only (one arrow)", None), (axs[1], "zoom + rotate (corner arrows)", True)):
        ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-0.6, 2.2); ax.set_ylim(-0.9, 1.9)
        ax.plot(sq[:, 0], sq[:, 1], c=MUTED, lw=1.5, ls="--")
        if aff:
            th = np.deg2rad(20); R = 1.3 * np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
            q = (sq - 0.5) @ R.T + 0.5 + [0.35, 0.1]
            for p0, p1 in zip(sq[:3], q[:3]):
                arrow(ax, p0[0], p0[1], p1[0], p1[1], c=AMBER, lw=1.4, ms=9)
        else:
            q = sq + [0.6, 0.3]
            arrow(ax, 0.5, 0.5, 1.1, 0.8, c=AMBER, lw=1.4, ms=9)
        ax.plot(q[:, 0], q[:, 1], c=TEAL, lw=2)
        ax.text(0.8, -0.75, lab, ha="center", fontsize=9.5)
    save(f, "tool_affine.png")

    # 6 DMVR / BDOF: past - current - future, equal and opposite
    f, ax = fig_ax(4.8, 2.4)
    ax.set_xlim(0, 12); ax.set_ylim(0, 5.4)
    for k, (x, lab) in enumerate(((0.3, "picture before"), (4.3, "current picture"), (8.3, "picture after"))):
        ax.add_patch(Rectangle((x, 0.8), 3.4, 3.4, fc="#f4f6f8", ec=INK, lw=1))
        ax.text(x + 1.7, 0.3, lab, ha="center", fontsize=9)
        ax.add_patch(Circle((x + 0.9 + k * 0.8, 2.5), 0.38, fc=BLUE))
    arrow(ax, 6.6, 2.5, 2.2, 2.5, c=AMBER, lw=1.6, ms=10)
    arrow(ax, 6.6, 2.5, 10.6, 2.5, c=AMBER, lw=1.6, ms=10)
    ax.text(6.0, 4.6, "same distance back and forward →\ndecoder nudges both arrows until the copies match",
            ha="center", fontsize=9)
    save(f, "tool_dmvr.png")

    # 7 transform: noisy residual -> few large coefficients
    f, axs = plt.subplots(1, 2, figsize=(4.6, 2.4))
    x = np.linspace(0, 1, 8)
    res = np.outer(x, np.ones(8)) * 2 + np.outer(np.ones(8), x) - 1.5 + rng.normal(0, 0.08, (8, 8))
    axs[0].imshow(res, cmap="RdBu", vmin=-2, vmax=2); axs[0].set_title("prediction error\n(64 values)", fontsize=9)
    C = np.zeros((8, 8)); C[0, 0], C[1, 0], C[0, 1], C[2, 1] = 9, -5, -2.5, 0.8
    C += rng.normal(0, 0.06, (8, 8))
    axs[1].imshow(np.abs(C), cmap="Greys", vmin=0, vmax=3); axs[1].set_title("after transform:\na few big numbers", fontsize=9)
    for a in axs:
        a.set_xticks([]); a.set_yticks([])
    save(f, "tool_transform.png")

    # 8 filters: blocky vs smoothed edge
    f, axs = plt.subplots(1, 2, figsize=(4.6, 2.4))
    g = np.linspace(0, 1, 64)
    smooth = np.outer(np.ones(32), g)
    blocky = np.repeat(np.repeat(smooth[::8, ::8], 8, 0), 8, 1)[:, :64]
    axs[0].imshow(blocky, cmap="gray", aspect="auto"); axs[0].set_title("decoded: visible block edges", fontsize=9)
    axs[1].imshow(smooth, cmap="gray", aspect="auto"); axs[1].set_title("after clean-up filters", fontsize=9)
    for a in axs:
        a.set_xticks([]); a.set_yticks([])
    save(f, "tool_filters.png")


if __name__ == "__main__" and "tools" in __import__("sys").argv:
    tool_panels()


# ------------------------------------------------------------------ 10. random access illustration
def random_access_fig():
    fig, axs = plt.subplots(3, 1, figsize=(6.6, 5.7), gridspec_kw={"height_ratios": [1.15, 1.4, 1.0]})
    # (1) where playback can start
    ax = axs[0]
    ax.set_xlim(-36, 175); ax.set_ylim(-0.3, 3.0); ax.axis("off")
    ax.set_title("1  Where can a player start?", loc="left", fontsize=11, weight="bold")
    for row, (name, starts, col, note) in enumerate((("All Intra", range(0, 129, 4), RED, "every picture"),
                                                     ("Low Delay", [0], BLUE, "only the first"),
                                                     ("Random Access", [0, 64, 128], GREEN, "every 64 (≈1.3 s)"))):
        y = 2.4 - row * 1.0
        ax.text(-4, y, name, ha="right", va="center", fontsize=9.5)
        ax.plot([0, 128], [y, y], c=GRID, lw=6, solid_capstyle="butt")
        for x0 in starts:
            ax.plot([x0, x0], [y - 0.28, y + 0.28], c=col, lw=2.2 if name != "All Intra" else 1.2)
        ax.text(133, y, note, va="center", fontsize=9, color=col, weight="bold")
    # (2) joining at a CRA
    ax = axs[1]
    ax.set_xlim(-0.5, 22); ax.set_ylim(-2.2, 2.0); ax.axis("off")
    ax.set_title("2  Joining a stream at a CRA picture", loc="left", fontsize=11, weight="bold")
    for k in range(20):
        x = k + 0.5
        fc = "#d9d9d9" if k < 13 else (RED if k == 13 else GREEN)
        ax.add_patch(Rectangle((x - 0.42, 0), 0.84, 1.0, fc=fc, ec=INK, lw=0.6))
        if 6 <= k < 13:
            ax.plot([x - 0.4, x + 0.4], [0.05, 0.95], c=RED, lw=1.2)
            ax.plot([x - 0.4, x + 0.4], [0.95, 0.05], c=RED, lw=1.2)
    ax.text(13.5, 1.65, "player starts here (CRA)", ha="center", fontsize=9, color=RED, weight="bold")
    arrow(ax, 13.5, 1.5, 13.5, 1.08, c=RED, ms=10)
    for x0, x1, txt, col in ((0.1, 5.9, "not received", MUTED),
                             (6.1, 12.9, "RASL pictures: need older\npictures → skipped", RED),
                             (14.1, 19.9, "play normally", GREEN)):
        ax.plot([x0, x1], [-0.2, -0.2], c=col, lw=1.5)
        ax.text((x0 + x1) / 2, -0.4, txt, ha="center", va="top", fontsize=9, color=col)
    ax.text(20.3, 0.5, "display\norder →", fontsize=8, color=MUTED, va="center")
    # (3) dropping the top level
    ax = axs[2]
    ax.set_xlim(-2.2, 17.5); ax.set_ylim(-1.1, 3.1); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("3  Dropping the top hierarchy level halves the frame rate", loc="left", fontsize=11, weight="bold")
    lvl = {0: 0, 16: 0, 8: 1, 4: 2, 12: 2}
    for pnum in range(17):
        L = lvl.get(pnum, 3 if pnum % 2 == 0 else 4)
        y = 2.7 - L * 0.62
        top = L == 4
        ax.add_patch(Circle((pnum, y), 0.25, fc="#d9d9d9" if top else GREEN, ec=INK, lw=0.6))
        if top:
            ax.plot([pnum - 0.2, pnum + 0.2], [y - 0.2, y + 0.2], c=RED, lw=1.2)
    for L in range(5):
        ax.text(-0.6, 2.7 - L * 0.62, f"level {L}", fontsize=8, color=MUTED, va="center", ha="right")
    ax.text(8, -0.75, "nothing copies from the top level → remove it: 50 → 25 pictures per second",
            ha="center", fontsize=9)
    fig.tight_layout(h_pad=0.8)
    save(fig, "random_access.png")


if __name__ == "__main__" and "ra" in __import__("sys").argv:
    random_access_fig()


# ------------------------------------------------------------------ 11. CRA / RASL only
def cra_fig():
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ax.set_xlim(-3.2, 13.5); ax.set_ylim(-3.6, 3.4); ax.axis("off")

    def box(x, y, kind):
        fc = {"rasl": "#d9d9d9", "cra": RED, "ok": GREEN}[kind]
        ax.add_patch(Rectangle((x, y), 0.85, 1.0, fc=fc, ec=INK, lw=0.7))
        if kind == "rasl":
            ax.plot([x + 0.05, x + 0.8], [y + 0.05, y + 0.95], c=RED, lw=1.3)
            ax.plot([x + 0.05, x + 0.8], [y + 0.95, y + 0.05], c=RED, lw=1.3)
        ax.text(x + 0.425, y + 0.5, {"rasl": "R", "cra": "CRA", "ok": ""}[kind], ha="center", va="center",
                fontsize=7 if kind == "cra" else 8, color="white" if kind == "cra" else INK, weight="bold")
    # file order: CRA, then RASL, then later pictures
    file_ = ["cra"] + ["rasl"] * 5 + ["ok"] * 6
    show = ["rasl"] * 5 + ["cra"] + ["ok"] * 6
    for row, (seq, lab, y) in enumerate(((file_, "order in the file\n(as received)", 1.4),
                                         (show, "order on screen\n(as shown)", -1.6))):
        ax.text(-0.4, y + 0.5, lab, ha="right", va="center", fontsize=10)
        for k, kind in enumerate(seq):
            box(k * 1.0, y, kind)
    arrow(ax, 0.42, 3.15, 0.42, 2.48, c=RED, ms=11)
    ax.text(0.42, 3.25, "player starts here", ha="left", va="bottom", fontsize=10, color=RED, weight="bold")
    ax.text(3.0, 0.45, "the R (RASL) pictures arrive after the CRA but are shown before it",
            ha="center", fontsize=9.5, color=INK)
    ax.plot([0, 4.85], [-1.85, -1.85], c=RED, lw=1.5)
    ax.text(2.42, -2.0, "RASL: they copy from pictures\nbefore the CRA, which the player\nnever received → skipped",
            ha="center", va="top", fontsize=9.5, color=RED)
    ax.plot([6, 11.85], [-1.85, -1.85], c=GREEN, lw=1.5)
    ax.text(8.9, -2.0, "from the CRA on,\neverything plays normally", ha="center", va="top", fontsize=9.5, color=GREEN)
    save(fig, "cra_rasl.png")


# ------------------------------------------------------------------ 12. frame vs fields, from a real Ducks frame
def frame_field_fig():
    import os as _os
    W_, H_ = 640, 360
    src = _os.path.join(_os.path.dirname(HERE), "02_Dataset", "yuv", "ducks_640x360_50fps_8bit_420.yuv")
    fs = W_ * H_ * 3 // 2
    raw = np.fromfile(src, dtype=np.uint8, count=fs, offset=fs * 124)
    y = raw[:W_ * H_].reshape(H_, W_).astype(float)
    u = raw[W_ * H_:W_ * H_ * 5 // 4].reshape(H_ // 2, W_ // 2).repeat(2, 0).repeat(2, 1) - 128.0
    v = raw[W_ * H_ * 5 // 4:].reshape(H_ // 2, W_ // 2).repeat(2, 0).repeat(2, 1) - 128.0
    yy = (y - 16) * 1.164
    img = np.clip(np.dstack([yy + 1.793 * v, yy - 0.213 * u - 0.533 * v, yy + 2.112 * u]), 0, 255) / 255
    crop = img[60:300, 120:520]
    top, bot = crop[0::2], crop[1::2]
    fig = plt.figure(figsize=(12, 4.4))
    a = fig.add_axes([0.01, 0.12, 0.30, 0.72]); a.imshow(crop); a.axis("off")
    a.set_title("one frame = all lines\n→ coded as ONE picture", fontsize=12)
    fig.text(0.16, 0.95, "Progressive video (all videos in this project)", ha="center", fontsize=13, weight="bold",
             color=TEAL)
    b = fig.add_axes([0.40, 0.12, 0.27, 0.72]); b.imshow(crop); b.axis("off")
    for r in range(0, crop.shape[0], 6):
        b.axhline(r, color=AMBER, lw=0.8, alpha=0.9)
        b.axhline(r + 3, color=BLUE, lw=0.8, alpha=0.9)
    b.set_title("the frame is split into\nodd lines and even lines", fontsize=12)
    c1 = fig.add_axes([0.73, 0.50, 0.25, 0.34]); c1.imshow(top, aspect="auto"); c1.set_xticks([]); c1.set_yticks([])
    for sp in c1.spines.values():
        sp.set_color(AMBER); sp.set_linewidth(3)
    c1.set_title("field 1 (odd lines) → picture 1", fontsize=11, color=AMBER)
    c2 = fig.add_axes([0.73, 0.06, 0.25, 0.34]); c2.imshow(bot, aspect="auto"); c2.set_xticks([]); c2.set_yticks([])
    for sp in c2.spines.values():
        sp.set_color(BLUE); sp.set_linewidth(3)
    c2.set_title("field 2 (even lines) → picture 2", fontsize=11, color=BLUE)
    fig.text(0.69, 0.95, "Interlaced video (old TV broadcasts)", ha="center", fontsize=13, weight="bold", color=AMBER)
    fig.add_artist(FancyArrowPatch((0.675, 0.6), (0.725, 0.67), transform=fig.transFigure, arrowstyle="-|>",
                                   mutation_scale=16, color=INK))
    fig.add_artist(FancyArrowPatch((0.675, 0.4), (0.725, 0.24), transform=fig.transFigure, arrowstyle="-|>",
                                   mutation_scale=16, color=INK))
    fig.add_artist(plt.Line2D([0.355, 0.355], [0.05, 0.98], transform=fig.transFigure, color=GRID, lw=1.5))
    save(fig, "frame_field.png")


if __name__ == "__main__" and "cra" in __import__("sys").argv:
    cra_fig()
    frame_field_fig()


def frame_field_simple():
    fig, ax = plt.subplots(figsize=(6.2, 5.6))
    ax.set_xlim(0, 12); ax.set_ylim(0, 11.4); ax.axis("off")

    def frame(x, y, rows, colours, w=3.2, h=0.36):
        for k, c in enumerate(colours):
            ax.add_patch(Rectangle((x, y + (rows - 1 - k) * h), w, h, fc=c, ec="white", lw=1.5))
    # progressive
    ax.text(0.2, 11.0, "Progressive video (all videos in this project)", fontsize=12, weight="bold", color=TEAL)
    frame(0.6, 7.2, 8, [TEAL] * 8)
    ax.text(2.2, 6.75, "one frame (all 8 lines)", ha="center", fontsize=10)
    arrow(ax, 4.2, 8.6, 6.4, 8.6, ms=14)
    ax.add_patch(FancyBboxPatch((6.6, 7.9), 5.2, 1.4, boxstyle="round,pad=0.05", fc=TINT, ec=TEAL, lw=1.5))
    ax.text(9.2, 8.6, "coded as ONE picture", ha="center", va="center", fontsize=11, weight="bold")
    ax.plot([0.2, 11.8], [6.1, 6.1], c=GRID, lw=1.5)
    # interlaced
    ax.text(0.2, 5.6, "Interlaced video (old TV broadcasts)", fontsize=12, weight="bold", color=AMBER)
    frame(0.6, 1.7, 8, [AMBER, BLUE] * 4)
    ax.text(2.2, 1.25, "one frame: odd lines (orange)\nand even lines (blue)", ha="center", va="top", fontsize=10)
    frame(7.0, 3.3, 4, [AMBER] * 4, w=3.2, h=0.36)
    frame(7.0, 0.95, 4, [BLUE] * 4, w=3.2, h=0.36)
    arrow(ax, 4.2, 3.4, 6.7, 4.0, ms=14)
    arrow(ax, 4.2, 2.6, 6.7, 1.7, ms=14)
    ax.text(8.6, 4.85, "field 1 → picture 1", ha="center", fontsize=11, color=AMBER, weight="bold")
    ax.text(8.6, 2.55, "field 2 → picture 2", ha="center", fontsize=11, color=BLUE, weight="bold")
    save(fig, "frame_field_simple.png")


if __name__ == "__main__" and "ff" in __import__("sys").argv:
    frame_field_simple()


def cra_row_fig():
    fig, ax = plt.subplots(figsize=(12.3, 2.35))
    ax.set_xlim(-0.3, 25.6); ax.set_ylim(-1.55, 2.6); ax.axis("off")
    n_before, n_rasl, n_after = 6, 7, 10
    x = 0
    for k in range(n_before):
        ax.add_patch(Rectangle((x, 0), 0.85, 1.0, fc="white", ec=GRID, lw=1.2, ls="--"))
        x += 1
    miss_x = x - 1 + 0.42
    for k in range(n_rasl):
        ax.add_patch(Rectangle((x, 0), 0.85, 1.0, fc="#d9d9d9", ec=INK, lw=0.8))
        ax.plot([x + 0.08, x + 0.77], [0.08, 0.92], c=RED, lw=1.4)
        ax.plot([x + 0.08, x + 0.77], [0.92, 0.08], c=RED, lw=1.4)
        if k in (1, 4):
            ax.add_patch(FancyArrowPatch((x + 0.42, 1.05), (miss_x, 1.05), connectionstyle="arc3,rad=0.45",
                                         arrowstyle="-|>", mutation_scale=12, color=RED, lw=1.3))
        x += 1
    cra_x = x
    ax.add_patch(Rectangle((x, 0), 0.85, 1.0, fc=RED, ec=INK, lw=0.8))
    ax.text(x + 0.42, 0.5, "CRA", ha="center", va="center", color="white", fontsize=9, weight="bold")
    x += 1
    for k in range(n_after):
        ax.add_patch(Rectangle((x, 0), 0.85, 1.0, fc=GREEN, ec=INK, lw=0.8))
        x += 1
    ax.annotate("player starts here", xy=(cra_x + 0.42, 1.05), xytext=(cra_x + 0.42, 2.25), ha="center",
                fontsize=11, color=RED, weight="bold", arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.6))
    ax.text(5.2, 2.05, "RASL pictures copy from a picture\nthe player never received", ha="center", fontsize=10,
            color=RED)
    for x0, x1, txt, col in ((0, 5.85, "never received\n(before the player joined)", MUTED),
                             (6, 12.85, "RASL pictures: shown before the CRA,\nbut they need a missing picture → skipped", RED),
                             (13, 23.85, "the CRA and everything after it play normally", GREEN)):
        ax.plot([x0, x1], [-0.18, -0.18], c=col, lw=1.6)
        ax.text((x0 + x1) / 2, -0.32, txt, ha="center", va="top", fontsize=10, color=col)
    ax.text(25.5, 0.5, "time →", ha="right", va="center", fontsize=10, color=MUTED)
    save(fig, "cra_row.png")


if __name__ == "__main__" and "row" in __import__("sys").argv:
    cra_row_fig()


# ------------------------------------------------------------------ 13. big, simple structure panels
def structure_panels():
    col = {"I": RED, "P": BLUE, "B": GREEN}

    def node(ax, x, y, t, lab=None, r=0.36, alpha=1.0):
        ax.add_patch(Circle((x, y), r, fc=col[t], ec=INK, lw=1.0, zorder=3, alpha=alpha))
        ax.text(x, y, lab if lab is not None else t, ha="center", va="center", color="white", fontsize=13,
                weight="bold", zorder=4)

    def axis(w=9.6, h=2.2):
        f, a = plt.subplots(figsize=(w, h))
        a.set_aspect("equal"); a.axis("off")
        return f, a

    n = 9
    # All Intra
    f, a = axis(); a.set_xlim(-0.6, n - 0.4); a.set_ylim(-1.2, 1.0)
    for i in range(n):
        node(a, i, 0, "I")
    a.text((n - 1) / 2, -0.95, "no arrows: no picture copies from any other", ha="center", fontsize=12, color=MUTED)
    save(f, "struct_AI.png")
    # Low Delay P / B
    for kind, name in (("P", "struct_LDP.png"), ("B", "struct_LDB.png")):
        f, a = axis(); a.set_xlim(-0.6, n - 0.4); a.set_ylim(-1.2, 1.6)
        for i in range(n):
            node(a, i, 0, "I" if i == 0 else kind)
        for i in range(1, n):
            arrow(a, i - 0.62, 0.0, i - 0.38, 0.0, c=BLUE, lw=1.8, ms=12)
            if i >= 2:
                arrow(a, i - 1.65, 0.32, i - 0.2, 0.32, c=BLUE if kind == "P" else AMBER, lw=1.3, ms=10, rad=-0.45)
        a.text((n - 1) / 2, -0.95, "every arrow comes from the past" + (" (one list)" if kind == "P" else
               " — blue and orange = two lists, both in the past"), ha="center", fontsize=12, color=MUTED)
        save(f, name)
    # Random Access, group of 8, coding order in circles
    f, a = axis(9.6, 3.6); a.set_xlim(-0.6, 8.6); a.set_ylim(-3.8, 0.9)
    lvl = {0: 0, 8: 0, 4: 1, 2: 2, 6: 2, 1: 3, 3: 3, 5: 3, 7: 3}
    order = {0: 0, 8: 1, 4: 2, 2: 3, 1: 4, 3: 5, 6: 6, 5: 7, 7: 8}
    for p in range(9):
        if p not in (0, 8):
            step = {1: 4, 2: 2, 3: 1}[lvl[p]]
            for q, c in ((p - step, BLUE), (p + step, AMBER)):
                arrow(a, q, -lvl[q] * 0.85 - 0.3 * (1 if lvl[q] < lvl[p] else 0), p + (0.18 if q > p else -0.18),
                      -lvl[p] * 0.85 + 0.3, c=c, lw=1.4, ms=10)
    arrow(a, 0.38, 0.12, 7.62, 0.12, c=BLUE, lw=1.4, ms=10, rad=-0.15)
    for p in range(9):
        node(a, p, -lvl[p] * 0.85, "I" if p == 0 else "B", str(order[p]))
    a.text(4, -3.55, "number = coding order: the end of the group first, then the middle, then the rest",
           ha="center", fontsize=12, color=MUTED)
    save(f, "struct_RA.png")


if __name__ == "__main__" and "struct" in __import__("sys").argv:
    structure_panels()


# ------------------------------------------------------------------ 14. packet slide: how splitting works + one clean chart
def packet_slide():
    import csv as _csv
    import os as _os
    # (a) schematic
    fig, ax = plt.subplots(figsize=(6.0, 2.9))
    ax.set_xlim(0, 12); ax.set_ylim(1.6, 6.5); ax.axis("off")
    ax.add_patch(Rectangle((0.3, 5.3), 11.4, 1.0, fc=TINT, ec=TEAL, lw=1.5))
    ax.text(6.0, 5.8, "one coded picture (for example 4,000 bytes)", ha="center", va="center", fontsize=11)
    arrow(ax, 6.0, 5.2, 6.0, 4.45, ms=14)
    ax.text(6.3, 4.75, "cut to fit the network's maximum packet size", fontsize=9.5, color=MUTED)
    x = 0.3
    for k, w in enumerate((3.3, 3.3, 3.3, 1.2)):
        ax.add_patch(Rectangle((x, 3.0), 0.55, 1.0, fc=AMBER, ec=INK, lw=0.8))
        ax.add_patch(Rectangle((x + 0.55, 3.0), w - 0.55, 1.0, fc=TINT, ec=INK, lw=0.8))
        x += w + 0.1
    ax.text(0.3, 2.55, "orange = 40-byte label on every packet (addresses: where it goes, which stream, which order)",
            fontsize=9.3, color=INK, va="top", wrap=True)
    save(fig, "packet_split.png")
    # (b) chart
    p = _os.path.join(_os.path.dirname(HERE), "06_Analysis", "packetization_analysis", "packetization_results.csv")
    rows = [r for r in _csv.DictReader(open(p)) if r["strategy"] == "SNU+FU" and float(r["target_bitrate_kbps"]) == 2000]
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    names = {"AI": ("All Intra", RED), "LDB": ("Low Delay B", GREEN), "RA_GOP32": ("Random Access", "#6C4FD6")}
    for c, (lab, col) in names.items():
        q = sorted([r for r in rows if r["configuration"] == c], key=lambda r: float(r["packet_size_limit_bytes"]))
        if not q:
            continue
        xs = [float(r["packet_size_limit_bytes"]) for r in q]
        ys = [float(r["overhead_pct_of_nal_bytes"]) for r in q]
        ax.plot(xs, ys, color=col, lw=2.5, marker="o", ms=7)
        if c == "LDB":   # identical to Random Access at 2 Mbps; one shared label is drawn for both
            continue
        lab2 = "Low Delay B and\nRandom Access" if c == "RA_GOP32" else lab
        ax.text(xs[-1] + 30, ys[-1], f"{lab2}: {ys[-1]:.1f} %", color=col, fontsize=11, va="center", weight="bold")
        ax.text(xs[0] - 25, ys[0], f"{ys[0]:.1f} %", color=col, fontsize=11, va="center", ha="right")
    ax.set_xlim(200, 2150)
    ax.set_xticks([512, 1000, 1200, 1500])
    ax.set_xlabel("Maximum packet size (bytes)", fontsize=11)
    ax.set_ylabel("Extra label data (% of the video data)", fontsize=11)
    ax.set_title("At 2 Mbps: extra data spent on packet labels", fontsize=12, loc="left")
    ax.grid(alpha=0.3)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    save(fig, "packet_chart.png")


if __name__ == "__main__" and "packet" in __import__("sys").argv:
    packet_slide()


def packet_slide_v2():
    import csv as _csv
    import os as _os
    # packet anatomy (1,500-byte packet)
    fig, ax = plt.subplots(figsize=(6.4, 1.05))
    ax.set_xlim(0, 1500); ax.set_ylim(-0.55, 1.05); ax.axis("off")
    x = 0
    for lab, n, col in (("IP\n20", 20, AMBER), ("UDP\n8", 8, AMBER), ("RTP\n12", 12, AMBER),
                        ("video data: up to 1,460 bytes", 1460, TINT)):
        w = 110 if n < 100 else 1500 - x
        ax.add_patch(Rectangle((x, 0), w, 1.0, fc=col, ec=INK, lw=0.8))
        ax.text(x + w / 2, 0.5, lab, ha="center", va="center", fontsize=9 if n < 100 else 11)
        x += w
    ax.text(0, -0.1, "40 bytes of headers in every packet (addresses, port, order and timing)", fontsize=9.5,
            va="top", color=MUTED)
    save(fig, "packet_anatomy.png")
    # bars: 512 vs 1500 bytes per configuration at 2 Mbps
    p = _os.path.join(_os.path.dirname(HERE), "06_Analysis", "packetization_analysis", "packetization_results.csv")
    rows = [r for r in _csv.DictReader(open(p)) if r["strategy"] == "SNU+FU" and float(r["target_bitrate_kbps"]) == 2000]
    cfgs = [("AI", "All Intra"), ("LDB", "Low Delay B"), ("RA_GOP32", "Random Access")]
    val = {(r["configuration"], int(float(r["packet_size_limit_bytes"]))): float(r["overhead_pct_of_nal_bytes"])
           for r in rows}
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    xs = np.arange(len(cfgs))
    for k, (size, col, lab) in enumerate(((512, "#9aa5b1", "small packets (512 bytes)"),
                                          (1500, TEAL, "large packets (1,500 bytes, the usual internet maximum)"))):
        ys = [val[(c, size)] for c, _ in cfgs]
        b = ax.bar(xs + (k - 0.5) * 0.36, ys, 0.34, color=col, label=lab)
        for rect, y in zip(b, ys):
            ax.text(rect.get_x() + rect.get_width() / 2, y + 0.2, f"{y:.1f} %", ha="center", fontsize=11,
                    weight="bold")
    ax.set_xticks(xs, [n for _, n in cfgs], fontsize=11.5)
    ax.set_ylabel("Header data added (% of the video data)", fontsize=10.5)
    ax.set_ylim(0, 16)
    ax.legend(frameon=False, fontsize=10, loc="upper right")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    save(fig, "packet_bars.png")


if __name__ == "__main__" and "packet2" in __import__("sys").argv:
    packet_slide_v2()


# ------------------------------------------------------------------ 15. NAL units: the real start of a file + the label
def nal_slide():
    import csv as _csv
    import os as _os
    f = _os.path.join(_os.path.dirname(HERE), "04_Experiments", "RA_GOP32", "ducks360p50_RA_GOP32_tbr2000k_f500",
                      "nal_units.csv")
    units = list(_csv.DictReader(open(f)))[:9]
    kind = {"SPS_NUT": ("SPS", TEAL), "PPS_NUT": ("PPS", TEAL), "PREFIX_APS_NUT": ("APS", TEAL),
            "SUFFIX_SEI_NUT": ("SEI", AMBER)}
    fig, ax = plt.subplots(figsize=(12.4, 3.3))
    ax.set_xlim(0, 12.4); ax.set_ylim(-2.75, 1.55); ax.axis("off")
    x, pic = 0.05, 0
    for u in units:
        if u["vcl"] == "True":
            lab, col, w = f"picture {pic}", BLUE, 2.05
            pic += 1
        else:
            lab, col = kind.get(u["name"], (u["name"], MUTED))
            w = 0.95
        ax.add_patch(FancyBboxPatch((x, 0.2), w - 0.08, 0.9, boxstyle="round,pad=0.02", fc=col, ec="none"))
        ax.text(x + (w - 0.08) / 2, 0.65, lab, ha="center", va="center", color="white", fontsize=10.5, weight="bold")
        ax.text(x + (w - 0.08) / 2, 0.02, f"{int(u['size']):,} bytes", ha="center", va="top", fontsize=8.5, color=MUTED)
        x += w
    ax.text(x + 0.05, 0.65, "… 500 pictures", va="center", fontsize=10.5, color=MUTED)
    # legend
    for k, (col, txt) in enumerate(((TEAL, "settings"), (BLUE, "coded picture"), (AMBER, "checksum (SEI)"))):
        ax.add_patch(Rectangle((0.05 + k * 1.9, 1.3), 0.2, 0.2, fc=col))
        ax.text(0.32 + k * 1.9, 1.4, txt, fontsize=10.5, va="center")
    # zoom into one unit: label + content
    ax.annotate("", xy=(4.2, -0.95), xytext=(4.7, -0.3),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2))
    ax.text(0.05, -0.55, "Inside every NAL unit:", fontsize=11, weight="bold", va="center")
    fields = [("2 bits\nalways 0", 0.75, GRID), ("layer\n(6 bits, 0 here)", 1.55, "#d9e2ea"),
              ("TYPE: what is inside\n(5 bits)", 2.25, "#fde3c3"), ("hierarchy\nlevel (3 bits)", 1.5, "#d9e2ea")]
    x = 0.05
    for lab, w, col in fields:
        ax.add_patch(Rectangle((x, -1.95), w, 0.85, fc=col, ec=INK, lw=0.8))
        ax.text(x + w / 2, -1.52, lab, ha="center", va="center", fontsize=9)
        x += w
    ax.add_patch(Rectangle((x, -1.95), 12.3 - x, 0.85, fc=TINT, ec=INK, lw=0.8))
    ax.text(x + (12.3 - x) / 2, -1.52, "content: the settings, the coded picture or the checksum", ha="center",
            va="center", fontsize=10)
    ax.text(0.05 + 3.02, -2.25, "2-byte label (16 bits)", ha="center", va="top", fontsize=9.5, color=MUTED)
    ax.plot([0.05, 6.1], [-2.08, -2.08], color=MUTED, lw=1)
    save(fig, "nal_simple.png")


if __name__ == "__main__" and "nal" in __import__("sys").argv:
    nal_slide()
