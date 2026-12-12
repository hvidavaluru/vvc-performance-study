"""On-slide explanations for every result figure: how to read it, what the shape is, why, and the takeaway.

build(D, F) returns {slide title: [(lead, text), ...]}. All numbers are computed from the measured results.
"""
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _e1(D, c):
    p = [r for r in D.g("E1_config_bitrate", configuration=c) if r["preset"] == "CTC"]
    return sorted(p, key=lambda r: r["actual_bitrate_kbps"])


def _per_doubling(p, key):
    return [(b[key] - a[key]) / math.log2(b["actual_bitrate_kbps"] / a["actual_bitrate_kbps"]) for a, b in zip(p, p[1:])]


def build(D, F):
    """Plain-English explanation bullets for each chart slide (lead, sentence)."""
    E = {}
    ai, ra = _e1(D, "AI"), _e1(D, "RA_GOP32")
    dai, dra = _per_doubling(ai, "psnr_y"), _per_doubling(ra, "psnr_y")
    qai = _per_doubling(ai, "qp_mean")
    e1 = [r for r in D.g("E1_config_bitrate") if r["preset"] == "CTC"]
    by_t = {}
    for r in e1:
        by_t.setdefault(r["target_bitrate"], {})[r["configuration"]] = r["psnr_y"]
    gaps, spreads = [], []
    for t, v in by_t.items():
        inter = [v[c] for c in ("LDP", "LDB", "RA_GOP16", "RA_GOP32") if c in v]
        if "AI" in v and len(inter) >= 2:
            gaps += [min(inter) - v["AI"], max(inter) - v["AI"]]
            spreads.append(max(inter) - min(inter))
    sei50 = max((r["actual_bitrate_kbps"] - r["video_payload_kbps"]) for r in e1)
    rq = _rows("06_Analysis/rate_control_analysis/rc_vs_fixed_qp.csv")
    ldb = [float(r["rc_minus_fixed_qp_dB"]) for r in rq if r["configuration"] == "LDB"]
    rag = [float(r["rc_minus_fixed_qp_dB"]) for r in rq if r["configuration"] == "RA_GOP32"]
    rr = F.get("res", {})
    fl, fr = F.get("fr_LDB", [(0, 0)]), F.get("fr_RA_GOP32", [(0, 0)])
    pk = {}
    for r in _rows("06_Analysis/packetization_analysis/packetization_results.csv"):
        pk[(r["configuration"], float(r["target_bitrate_kbps"]), int(float(r["packet_size_limit_bytes"])),
            r["strategy"])] = float(r["overhead_pct_of_nal_bytes"])
    g = lambda c, t, s_, st="SNU+FU": pk.get((c, t, s_, st), 0)  # noqa: E731

    E["Rate-distortion: five configurations"] = [
        ("How to read it:", "each dot is one complete 10-second encode. Further right means more data per second; "
                            "higher up means better quality. Higher and further left is better."),
        ("Result:", "at every bitrate the order is the same: Random Access is best, then Low Delay B, then Low Delay "
                    "P, and All Intra is far below."),
        ("Why this order:", "the more pictures a configuration may copy from — and Random Access may also copy from "
                            "the future — the less new information it has to send."),
        ("Why the curves bend upward:", f"doubling the bitrate buys more quality at high rates than at low rates. For "
                                        f"All Intra one doubling adds {dai[0]:.1f} dB at the low end but {dai[-1]:.1f} "
                                        f"dB at the high end; for Random Access it grows from {dra[0]:.1f} to {dra[-1]:.1f} dB."),
        ("Size of the gap:", f"for the same quality, All Intra needs about {1 + F.get('bd_AI', 0) / 100:.1f} times the "
                             f"data of Random Access, and Low Delay B needs {F.get('bd_LDB', 0):.0f} % more."),
    ]
    E["Bitrate controls the QP"] = [
        ("Left:", "as I allowed more bits, the encoder chose finer rounding (a lower QP). All Intra always needs much "
                  f"coarser rounding — from QP {ai[0]['qp_mean']:.0f} at 0.5 Mbps to {ai[-1]['qp_mean']:.0f} at 16 Mbps — "
                  "because every picture is coded from scratch."),
        ("Middle:", f"quality rises as the rounding gets finer. The three configurations that copy between pictures "
                    f"stay within {max(spreads):.1f} dB of each other; All Intra is {min(gaps):.1f}–{max(gaps):.1f} dB "
                    "lower."),
        ("Right:", f"how far the real bitrate landed above the target. The small fixed amount of checking data I added "
                   f"(about {sei50:.0f} kbps) is a big share of 0.5 Mbps but almost nothing at 16 Mbps — so the line "
                   "falls."),
        ("Takeaway:", f"the bitrate decides the rounding; the video itself was within {F.get('rc_pay_max', 0):.1f} % "
                      "of every target."),
    ]
    E["Rate control vs fixed QP"] = [
        ("How to read it:", "solid lines: I fixed the rounding level (QP 22 to 42) and the bitrate came out by itself. "
                            "Hollow points: I set a target bitrate and the encoder chose the rounding."),
        ("Low Delay B:", f"both ways land on the same curve (differences of {min(ldb):+.2f} to {max(ldb):+.2f} dB)."
         if ldb else ""),
        ("Random Access:", f"setting a bitrate costs a little quality ({max(rag):+.2f} to {min(rag):+.2f} dB), most at "
                           "the lowest bitrate — probably because it shares the bits between picture levels a bit "
                           "differently." if rag else ""),
        ("Takeaway:", "Random Access is ahead of Low Delay B with either method, so my conclusions do not depend on "
                      "how the encoder was controlled."),
    ]
    E["RA GOP16 vs GOP32"] = [
        ("Left:", "the two quality curves lie on top of each other: the group size hardly matters on this video."),
        ("Middle:", f"each bar is the quality of groups of 32 minus groups of 16. All bars are slightly below zero "
                    f"({abs(F.get('gop_dpsnr_max', 0)):.2f}–{abs(F.get('gop_dpsnr_min', 0)):.2f} dB), so the longer "
                    "group is marginally worse."),
        ("Right:", f"the longer group also took {100 * (F.get('gop_cpu_ratio', 1) - 1):.0f} % more encoding time."),
        ("Likely reason:", "with moving water, a picture 32 frames away looks too different to be a useful copy. This "
                           "is one video, so it should not be generalised."),
    ]
    E["Does clip length matter?"] = [
        ("Left:", "quality drops as more of the clip is coded — for every configuration."),
        ("Why:", f"it is not the length itself. Each short encode matches the same pictures inside the 10-second "
                 f"encode to within {F.get('dur_prefix_maxdiff', 0):.2f} dB (from 128 pictures on). The later part of "
                 "the video, where the ducks take off, is simply harder."),
        ("Middle:", "how far each run landed above its target. The 64-picture Random Access run overshoots most, "
                    "because 1.3 seconds is too short for rate control to settle."),
        ("Right:", "encoding time per picture hardly changes: total time simply grows with the number of pictures."),
    ]
    E["Resolution"] = [
        ("Left:", "at the same bitrate, bigger pictures score lower"
                  + (f" (at 2 Mbps: {rr[(360, 2e6)]['psnr_y']:.1f}, {rr[(720, 2e6)]['psnr_y']:.1f} and "
                     f"{rr[(1080, 2e6)]['psnr_y']:.1f} dB)" if (360, 2e6) in rr and (1080, 2e6) in rr else "")
                  + ". Each is compared with its own original, so this is not a comparison of what looks better."),
        ("Middle:", "bits per pixel: the same bits are shared by 4 times (720p) and 9 times (1080p) as many pixels, "
                    "so the lines sit 4 and 9 times lower."),
        ("Right:", f"encoding time per picture grew only about "
                   f"{F['res_cpu_pf'][1080] / F['res_cpu_pf'][360]:.1f} times for 9 times the pixels — probably "
                   "because big pictures have more large, simple areas that the encoder handles quickly."
         if "res_cpu_pf" in F else ""),
    ]
    E["Frame rate: 50 vs 25 fps"] = [
        ("Middle:", "at 25 pictures per second each picture gets exactly twice the bits, because the same bitrate is "
                    "shared by half as many pictures."),
        ("Left:", f"but quality gains only a little at low bitrates ({fl[0][1]:+.1f} dB for Low Delay B and "
                  f"{fr[0][1]:+.1f} dB for Random Access at 0.5 Mbps) and more at high bitrates ({fl[-1][1]:+.1f} and "
                  f"{fr[-1][1]:+.1f} dB at 8 Mbps)."),
        ("Why:", "at 25 per second the pictures are twice as far apart in time, so copying from neighbours works "
                 "less well. At low bitrates that cancels out the extra bits."),
        ("Right:", f"coding half the pictures saved only {100 * (1 - F.get('fr_cpu_LDB', 1)):.0f} % of the encoding "
                   "time for Low Delay B, probably because each picture now gets more bits and more options are tried."),
    ]
    E["Content dependence"] = [
        ("Result:", f"at the same bitrate the four videos are up to {F.get('content_spread', 0):.0f} dB apart — far more "
                    "than any difference between configurations."),
        ("Easy content:", "the slow pan over Old Town and the clean animation of Sintel are easy to predict, so they "
                          "score high."),
        ("Hard content:", "the rippling water in Ducks and the many runners in Crowd Run are almost random, so "
                          "prediction keeps failing and they score low."),
        ("Note:", "Sintel includes a fade to black that is coded perfectly; the quality score used here is not thrown "
                  "off by that."),
    ]
    E["Encoding complexity and presets"] = [
        ("Left:", "each line is one configuration and each point one bitrate. Moving right means more encoding time; "
                  "higher bitrates take longer."),
        ("Left (why):", "All Intra is fastest because it never searches for motion; Random Access and Low Delay B are "
                        "slowest."),
        ("Right:", f"the standard setting and the two faster settings give almost the same quality: the faster one "
                   f"needs {F.get('bd_RR1', 0):.1f} % more data, the fastest {F.get('bd_RR3', 0):.1f} %."),
        ("Takeaway:", f"they save {F.get('save_RR1', 0):.0f} % and {F.get('save_RR3', 0):.0f} % of the encoding time. "
                      f"Overall, encoding took {F.get('encdec_min', 0):,.0f}–{F.get('encdec_max', 0):,.0f} times longer "
                      "than decoding."),
    ]
    E["Packet size (transport layer)"] = [
        ("Left:", "every network packet carries 40 bytes of addressing data. Bigger packets mean fewer packets, so "
                  "this overhead shrinks; it levels off around 1400–1500 bytes."),
        ("Why All Intra is highest:", f"each of its pictures is bigger than one packet and must be split up "
                                      f"({g('AI', 2000.0, 1500):.1f} % overhead at 2 Mbps with 1500-byte packets, "
                                      f"against {g('RA_GOP32', 2000.0, 1500):.1f} % for Random Access)."),
        ("Why Random Access at 0.5 Mbps is high:", f"it has many tiny pictures, and each one pays a whole header "
                                                   f"({g('RA_GOP32', 500.0, 1500):.1f} %). Packing several small "
                                                   "pieces into one packet (dotted lines) helps most here."),
        ("Right:", "the number of packets: more data or smaller packets means more packets. The video itself is "
                   "identical in every case."),
    ]
    out = {}
    for k, v in E.items():
        out[k] = [(plain(a, False), plain(b, False)) for a, b in v if b]
    return out


def _rows(rel):
    import csv
    p = os.path.join(ROOT, rel)
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


import re as _re

_PLAIN = [
    (r"\bRA GOP32\b", "Random Access (groups of 32)"), (r"\bRA GOP16\b", "Random Access (groups of 16)"),
    (r"\bRA32\b", "Random Access"), (r"\bGOP32\b", "groups of 32"), (r"\bGOP16\b", "groups of 16"),
    (r"\bGOPs\b", "picture groups"), (r"\bGOP\b", "picture group"),
    (r"\bAI\b", "All Intra"), (r"\bLDB\b", "Low Delay B"), (r"\bLDP\b", "Low Delay P"), (r"\bRA\b", "Random Access"),
    (r"\bRD curves\b", "quality-vs-bitrate curves"), (r"\bRD curve\b", "quality-vs-bitrate curve"),
    (r"\bCPU\b", "processor"), (r"% BD-rate", "% more data for the same quality"),
    (r"\bBD-rate\b", "extra data for the same quality"), (r"\bNAL units\b", "pieces of the coded file"),
    (r"\bB-pictures\b", "predicted pictures"), (r"\bcfg's\b", "settings file's"),
]


def plain(text, explain_qp=True):
    """Write out the configuration codes and other short forms in full; explain QP at its first use."""
    for rx, rep in _PLAIN:
        text = _re.sub(rx, rep, text)
    if explain_qp:
        text = _re.sub(r"\bQP\b(?! \()", "QP (how coarsely detail is rounded)", text, count=1)
    return text


def setup(D, F):
    """For each chart / video slide: (what it shows, sweep = what changes and its values, data = what is fixed)."""
    duck10 = "Ducks Take Off, 640×360 pixels, 50 pictures/s, 10 s (500 pictures)"
    duck5 = "Ducks Take Off, 640×360, 50 pictures/s, 5 s (250 pictures)"
    return {
        "Rate-distortion: five configurations": (
            "quality (PSNR) against the bitrate each configuration actually produced",
            "4 configurations (+ Random Access with groups of 16 or 32) × target 0.5, 1, 2, 4, 8 Mbps (All Intra also "
            "16) — 26 encodes", duck10),
        "Bitrate controls the QP": (
            "the rounding level (QP) the encoder chose, the resulting quality, and how close it got to the target",
            "the same 26 encodes: configuration × target 0.5–16 Mbps", duck10),
        "Rate control vs fixed QP": (
            "two ways of controlling the encoder: a target bitrate, or a fixed rounding level (QP) set by hand",
            "QP fixed at 22, 27, 32, 37, 42 — or target 0.5, 1, 2, 4, 8 Mbps; Low Delay B and Random Access", duck5),
        "RA GOP16 vs GOP32": (
            "Random Access with groups of 16 vs 32 pictures: quality, the difference, and encoding time",
            "group size 16 or 32 × target 0.5, 1, 2, 4, 8 Mbps", duck10),
        "Does clip length matter?": (
            "quality, bitrate accuracy and encoding time when only the first part of the clip is coded",
            "64, 128, 250 or 500 pictures (1.3 s to 10 s) × all 5 configurations",
            "Ducks Take Off, 640×360, 50 pictures/s, same start, target 2 Mbps"),
        "Resolution": (
            "the same scene at three picture sizes: quality, bits per pixel, encoding time",
            "640×360, 1280×720, 1920×1080 × target 2, 4, 8 Mbps",
            "Ducks Take Off, first 64 pictures, Random Access (groups of 32)"),
        "Frame rate: 50 vs 25 fps": (
            "the same 5 seconds at 50 and at 25 pictures per second",
            "50 or 25 pictures/s × target 0.5, 1, 2, 4, 8 Mbps × Low Delay B / Random Access",
            "Ducks Take Off, 640×360, the same 5 s (250 or 125 pictures)"),
        "Content dependence": (
            "quality against bitrate for four different videos",
            "4 videos × target 0.5, 1, 2, 4, 8 Mbps (left Low Delay B, right Random Access)",
            "640×360, 5 s per video (Sintel at its own 24 pictures/s)"),
        "Encoding complexity and presets": (
            "left: quality against encoding time; right: the encoder's standard setting vs two faster settings",
            "left: configuration × bitrate; right: speed setting × target 0.5–8 Mbps (Random Access, groups of 32)",
            duck10),
        "Watch: same bitrate, different configurations": (
            "the decoded videos side by side, as a viewer would see them", "the configuration",
            "Ducks Take Off, 10 s, target 1 Mbps"),
        "Watch: All Intra vs Random Access at 0.5 Mbps": (
            "two decoded videos side by side", "the configuration", "Ducks Take Off, 10 s, target 0.5 Mbps"),
        "Watch: what the bitrate buys": (
            "the original next to three decoded versions", "target bitrate 0.5, 2 and 8 Mbps",
            "Ducks Take Off, 10 s, Random Access (groups of 32)"),
        "Watch: four contents at the same bitrate": (
            "four different videos after coding", "the video",
            "Random Access (groups of 32), target 1 Mbps, 5 s each"),
        "Watch: Crowd Run — Low Delay B vs Random Access": (
            "a second video, with fast irregular motion, after coding", "the configuration",
            "Crowd Run, 640×360, 5 s, target 1 Mbps"),
    }
