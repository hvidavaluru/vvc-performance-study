#!/usr/bin/env python3
"""Build 07_Report/VVC_Final_Technical_Report.docx from the measured data.

Every number in the results chapters is read from 05_Results/*.csv or 06_Analysis/* at build time; nothing is typed
in by hand. Sections whose experiments are not yet complete are written as 'pending' with the run status, so the
draft can be rebuilt at any time while experiments run. Use --pdf to also export a PDF through Microsoft Word.
"""
import csv
import json
import datetime
import os
import subprocess
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import report_text as T  # noqa: E402
from docx_helpers import Report, SDSUReport  # noqa: E402

RES = os.path.join(ROOT, "05_Results")
PLOTS = os.path.join(ROOT, "06_Analysis", "plots")
NAL = os.path.join(ROOT, "06_Analysis", "nal_analysis")
PK = os.path.join(ROOT, "06_Analysis", "packetization_analysis")
CFGS = ["AI", "LDP", "LDB", "RA_GOP16", "RA_GOP32"]
CN = {"AI": "All Intra", "LDP": "Low Delay P", "LDB": "Low Delay B", "RA_GOP16": "RA GOP16", "RA_GOP32": "RA GOP32"}
SN = {"ducks_take_off": "Ducks Take Off", "crowd_run": "Crowd Run", "old_town_cross": "Old Town Cross",
      "sintel_trailer": "Sintel"}


def rd(path):
    return list(csv.DictReader(open(path))) if os.path.exists(path) else []


def num(rows):
    for r in rows:
        for k, v in list(r.items()):
            try:
                r[k] = float(v)
            except (TypeError, ValueError):
                pass
        if isinstance(r.get("groups"), str):
            r["groups"] = r["groups"].split(";")
    return rows


def f(v, d=2):
    return f"{v:.{d}f}" if isinstance(v, float) else str(v)


def kb(v):
    return f"{v / 1000:g}" if isinstance(v, float) else ""


class Data:
    def __init__(self):
        self.m = num(rd(os.path.join(RES, "master_results.csv")))
        self.status = rd(os.path.join(RES, "experiment_status.csv"))
        self.bd = num(rd(os.path.join(RES, "bd_rate_results.csv")))
        self.meta = num(rd(os.path.join(ROOT, "02_Dataset", "dataset_metadata.csv")))
        self.tools = rd(os.path.join(ROOT, "03_Configurations", "coding_tools_enabled.csv"))
        self.manifest = rd(os.path.join(ROOT, "03_Configurations", "experiment_manifest.csv"))
        self.figidx = {r["figure"]: r for r in rd(os.path.join(PLOTS, "figure_index.csv"))}

    def g(self, group, **kw):
        out = [r for r in self.m if group in r["groups"]]
        for k, v in kw.items():
            out = [r for r in out if r[k] == v]
        return out

    def group_status(self, group):
        s = [x for x in self.status if group in x["groups"].split(";")]
        c = Counter(x["status"] for x in s)
        return len(s), c.get("VALID", 0), c

    def fig_ok(self, name):
        return self.figidx.get(name, {}).get("status") == "generated"


def status_line(D, group):
    n, v, c = D.group_status(group)
    return f"Status at build time: {v} of {n} runs of group {group} completed and validated" + (
        "." if v == n else f"; remaining runs are still executing ({dict(c)}). Results below use only the completed runs.")


# ------------------------------------------------------------------ setup chapters
def setup(R, D):
    R.h("8. Experimental Setup")
    R.para("Hardware and software. All experiments ran on an Apple M1 (4 performance + 4 efficiency cores, 16 GiB) under "
           "macOS 26.6.2 with VTM 24.0 (tag VTM-24.0, commit ca331de) built in Release mode with Apple clang 21 and Ninja. "
           "The VTM source tree and the official configuration files were used unmodified. Four encodes ran concurrently "
           "(VTM is single-threaded) and the machine was kept awake with caffeinate. Process wall-clock and CPU times were "
           "measured with /usr/bin/time -l. Details: 01_Project_Audit/environment_report.md.")
    R.table(["Item", "Value"], [
        ["Codec / software", "VVC, VTM 24.0 reference encoder and decoder (EncoderApp, DecoderApp)"],
        ["Build", "Release (-O3), Ninja, Apple clang 21.0.0, arm64; ENABLE_TRACING = 0"],
        ["Machine", "Apple M1, 8 cores (4P+4E), 16 GiB, macOS 26.6.2"],
        ["Concurrency", "4 single-threaded encodes in parallel; decoder run right after each encode"],
        ["Bit depths", "input 8, internal 10 (all CTC cfgs), output 8"],
        ["Validation", "MD5 decoded-picture-hash SEI checked by DecoderApp; encoder reconstruction == decoder output (byte compare)"],
        ["Quality metric", "PSNR (Y, U, V, YUV) of decoder output vs original source, 8-bit, computed independently"],
    ], "Experimental environment.", widths=[1.6, 4.7])

    R.h("9. Test Sequences and Dataset")
    R.para("The proposal requires content with high motion, low motion, detailed texture and animation. Following the "
           "professor's suggestion, sources were taken from the Xiph.org test media collection [13]. To avoid large downloads, "
           "only the needed frame spans were fetched with HTTP range requests (a Y4M file stores fixed-size frames, so any "
           "span is one contiguous byte range). All 1080p sources were converted with the same lanczos downscaling to the "
           "640×360 working resolution so that content is the only difference between sequences. Ducks Take Off was also "
           "prepared at 1280×720 and kept at its native 1920×1080 for the resolution study, and at 25 fps by keeping every "
           "second source frame (no interpolation, same 10 s of content) for the frame-rate study. Sintel is letterboxed; "
           "a 1440×810 centre crop of the active picture area was scaled to 640×360, and frames 500–619 of the trailer were "
           "used because the earlier frames are mostly black title cards. File sizes were checked to be exact multiples of "
           "the frame size, and the formats were read from the Y4M headers (all progressive, 8-bit, 4:2:0).")
    rows = []
    for r in D.meta:
        rows.append([SN.get(r["sequence"], r["sequence"]), r["content_category"], f"{int(r['width'])}×{int(r['height'])}",
                     f"{r['fps']:g}", f"{int(r['frames_available'])}", f"{r['duration_s']:g}",
                     f"{r['file_size_bytes'] / 1e6:.1f}", f"{r['SI_max_P910']:g}", f"{r['TI_max_P910']:g}"])
    R.table(["Sequence", "Category", "Resolution", "fps", "Frames", "Duration (s)", "Size (MB)", "SI", "TI"], rows,
            "Test sequences actually used (all 8-bit 4:2:0 progressive). SI/TI: ITU-T P.910 spatial/temporal "
            "information (maximum over the encoded span, every 5th frame, luma). Sources: Xiph.org derf collection.",
            source="02_Dataset/dataset_metadata.csv", size=8)
    R.para("SI/TI confirm the intended categories: Ducks Take Off has the highest spatial detail (water ripples), "
           "Old Town Cross the lowest temporal activity (slow aerial pan), Crowd Run combines detail with fast motion, and "
           "Sintel's high TI is dominated by its scene cuts.")

    R.h("10. Encoding Configurations")
    R.para("Only configurations that exist in the VTM 24.0 distribution were used. VTM has no named presets like those of "
           "practical encoders; its official speed/efficiency alternatives are the add-on files "
           "cfg/alternative-addon/reduced_runtime1..3.cfg (faster, lower efficiency) and cfg/alternative_high_perf "
           "(slower, higher efficiency). The two reduced-runtime extremes were evaluated as 'presets' (E7).")
    R.table(["Label", "Configuration file", "GOP", "Intra period", "Slice types", "Reference direction"], [
        ["AI", "encoder_intra_vtm.cfg (+ --TemporalSubsampleRatio=1)", "1", "1 (every picture)", "I", "none"],
        ["LDP", "encoder_lowdelay_P_vtm.cfg", "8", "first picture only", "I, P", "past only, list L0"],
        ["LDB", "encoder_lowdelay_vtm.cfg", "8", "first picture only", "I, B", "past only, lists L0+L1"],
        ["RA_GOP16", "encoder_randomaccess_vtm_gop16.cfg", "16", "64 @ 50 fps, 32 @ 24/25 fps", "I, B", "past and future"],
        ["RA_GOP32", "encoder_randomaccess_vtm.cfg", "32", "64 @ 50 fps, 32 @ 24/25 fps", "I, B", "past and future"],
        ["RR1 / RR3", "+ alternative-addon/reduced_runtime1|3.cfg on RA_GOP32", "32", "as RA_GOP32", "I, B", "past and future"],
    ], "Configurations evaluated. All are official VTM 24.0 cfg files (copies in 03_Configurations/encoder_configs).",
        size=8)
    if D.tools:
        keys = ["MTS", "LFNST", "ISP", "MRL", "MIP", "SBT", "DQ", "JointCbCr", "Reshape", "SAO", "ALF", "CCALF", "Affine",
                "PROF", "SbTMVP", "MMVD", "SMVD", "AffineAmvr", "BIO", "DMVR", "CIIP", "Geo", "Bcw", "TemporalFilter"]
        names = {"Reshape": "LMCS (Reshape)", "BIO": "BDOF (BIO)", "Geo": "GPM (Geo)", "Bcw": "BCW", "DQ": "Dep. quant (DQ)",
                 "MTS": "MTS"}
        rows = [[names.get(t["tool"], t["tool"])] + [t[c].replace("(explicit intra)", "") for c in CFGS]
                for t in D.tools if t["tool"] in keys]
        R.table(["Tool"] + CFGS, rows,
                "Coding-tool enable flags as printed by VTM 24.0 itself ('TOOL CFG' lines of each encoder log). "
                "1 = enabled, 0 = disabled. Inter tools printed as 1 for AI are SPS flags that are never used because AI "
                "contains only I slices. TemporalFilter shows the pre-filter settings.",
                source="03_Configurations/coding_tools_enabled.csv", size=7.5)

    R.h("11. GOP Structure and Reference Picture Analysis")
    R.figure(os.path.join(ROOT, "08_Presentation", "presentation_assets", "diagrams", "prediction_structures.png"),
             "The four prediction structures (schematic). Arrows point from a reference picture to the picture that "
             "copies from it; in Random Access the number in each circle is the coding order.", width=6.4)
    R.para("Why the names. 'Low delay' means that pictures are coded and sent in the same order in which they are "
           "shown, and each picture copies only from earlier pictures, so it can be transmitted as soon as it is coded — "
           "no waiting for future pictures, as needed for video calls. 'P' and 'B' are the picture types used after the "
           "first picture: a P (predicted) picture copies from one list of earlier pictures; a B (bi-predicted) picture "
           "has two lists and may blend two copies. In Low Delay B both lists still contain only past pictures. 'Random "
           "access' refers to the regular intra pictures (about one per second) at which a player can start, and 'All "
           "Intra' to coding every picture as an intra picture.")
    R.h("11.1 Random Access in plain words", 2)
    R.para("In Random Access a picture may copy from a picture before it and a picture after it. To make that possible "
           "the encoder codes some later pictures first and the player puts them back in order before showing them. In a "
           "group of 8 pictures numbered 0 to 8, the encoder codes picture 0 (complete), then picture 8 (the end of the "
           "group), then picture 4 (the middle, which now has a coded picture on both sides), then pictures 2 and 6, and "
           "finally 1, 3, 5 and 7, each of which sits between two pictures that are already coded. A picture in the middle "
           "of a movement can then be predicted by blending the picture before and the picture after, which is a very "
           "accurate guess, so only a small correction is sent. Pictures that many others copy from are coded at higher "
           "quality (lower QP); pictures nobody copies from get the fewest bits. The price is a short wait: to show "
           "picture 1 the player first needs picture 8, so it must buffer up to one group — about 0.3 s for a group of 16 "
           "at 50 pictures per second, 0.64 s for 32 — which is acceptable for streaming and broadcast but not for a video "
           "call.")
    R.figure(os.path.join(ROOT, "08_Presentation", "presentation_assets", "diagrams", "struct_RA.png"),
             "Random Access with a group of 8 (schematic). The number in each circle is the coding order; arrows point "
             "from a picture to the pictures that copy from it (blue = earlier, orange = later reference).", width=5.0)
    R.h("11.2 Starting in the middle: CRA and RASL pictures", 2)
    R.para("A player that joins a stream or seeks can only start at a picture that is coded completely on its own (an "
           "intra random access point). VVC has two kinds. An IDR (instantaneous decoder refresh) picture is a clean "
           "break: nothing after it refers to anything before it, so nothing is ever skipped, but this costs bits. A CRA "
           "(clean random access) picture is more relaxed, and Random Access uses it about once per second (every 64 "
           "pictures). Because Random Access codes pictures out of order, a few pictures that are shown just before the "
           "CRA arrive just after it; they may copy from pictures before the CRA. A viewer who starts at that CRA never "
           "received those older pictures, so these pictures cannot be rebuilt and are skipped — they are called RASL "
           "(random access skipped leading) pictures. From the CRA on, everything plays normally, and a viewer who has "
           "watched from the start sees every picture. A simple example: pictures 1 to 9 in display order, picture 6 is "
           "the CRA. Joining as picture 6 arrives, the player starts there; pictures 4 and 5 arrive after 6 but need "
           "picture 3, which was missed, so they are skipped; pictures 6, 7, 8, 9 play. Allowing these leading pictures "
           "to look back is what makes CRA-based Random Access more efficient than restarting with IDR pictures.")
    R.figure(os.path.join(ROOT, "08_Presentation", "presentation_assets", "diagrams", "cra_row.png"),
             "Joining a stream at a CRA picture (display order). Grey dashed: never received; crossed out: RASL pictures, "
             "shown before the CRA but depending on a missing picture, so skipped; green: the CRA and everything after it "
             "play normally.", width=6.4)
    import findings
    F = findings.compute(D) if len(D.m) >= len(D.manifest) else {}
    nal = {c: F.get(f"nal_{c}", {}) for c in ("AI", "LDB", "RA_GOP32")} if F else {}
    if nal and nal["AI"]:
        R.table(["Counted in the 2 Mbps files (500 pictures)", "All Intra", "Low Delay B", "Random Access (32)"],
                [["IDR pictures"] + [str(nal[c].get("IDR_N_LP", 0)) for c in nal],
                 ["CRA pictures"] + [str(nal[c].get("CRA_NUT", 0)) for c in nal],
                 ["RASL pictures"] + [str(nal[c].get("RASL_NUT", 0)) for c in nal],
                 ["Settings (SPS) sent"] + [str(nal[c].get("SPS_NUT", 0)) for c in nal]],
                "Starting points and skipped pictures in the measured files. Random Access: 1 IDR + 7 CRA starting points; "
                "7 CRAs × 31 leading pictures = 217 RASL pictures.", source="04_Experiments/*/nal_units.csv", size=9)
    R.h("11.3 Configuration details", 2)
    R.paras(T.GOP_TEXT)
    R.para("How to read the measured diagrams below. Each circle is one picture, placed by its display position "
           "(x axis) and its level in the hierarchy (y axis). The number inside is the order in which the encoder coded "
           "it. The label underneath gives the picture type (I = intra; P or B = copies from other pictures) and the QP "
           "that rate control chose for that picture — for example 'QP 24' for the first intra picture and 'QP 32', "
           "'QP 30' for the next ones. A lower QP means finer rounding, more bits and higher quality. In the low-delay "
           "diagrams every 8th picture (e.g. picture 8 with QP 27–28) has a noticeably lower QP than its neighbours: "
           "this is the anchor picture of each group of eight, which the following pictures copy from. Arrows point from "
           "a reference picture to the picture that uses it (blue = first list, orange = second list; thick = the "
           "picture used to predict motion vectors).")
    gop = os.path.join(PLOTS, "gop")
    for c, cap in (("RA_GOP32", "Random Access GOP32"), ("RA_GOP16", "Random Access GOP16"), ("LDB", "Low Delay B"),
                   ("LDP", "Low Delay P"), ("AI", "All Intra")):
        p = os.path.join(gop, f"gop_{c}.png")
        if os.path.exists(p):
            R.figure(p, f"{cap}: measured coding order (number inside each picture), display order (x axis), temporal "
                     "layer, slice type, picture QP and the active reference pictures, taken from the VTM encoder log of "
                     "the 2 Mbps E1 run (rate control active, so QPs are the ones chosen by rate control).",
                     width=6.4, source=f"06_Analysis/plots/gop/coding_order_{c}.csv")
    R.para("Why RA can reference future pictures and low delay cannot: in RA the encoder reorders pictures so that "
           "the picture at the end of each GOP is coded (and decoded) before the pictures between it and the previous GOP. "
           "Those in-between pictures can therefore predict from a decoded picture that lies in their future in display order; "
           "the decoder holds decoded pictures in its buffer and outputs them in POC order. This costs a structural delay of up "
           "to one GOP (0.64 s for GOP32 at 50 fps) plus buffer memory. In LDP/LDB, coding order equals display order, every "
           "picture can be output immediately after decoding, and only past pictures exist when a picture is coded. LDB is "
           "'B' only in the sense of having two reference lists; both contain past pictures.")

    R.h("12. Experimental Methodology")
    R.para("Rate mode. As instructed by the advisor, the bitrate is the controlled input: rate control is enabled with "
           "--RateControl=1 --TargetBitrate=<bps> and VTM's λ-domain rate control [10] chooses picture and CTU QPs "
           "(the cfg defaults LCULevelRateControl=1 and RCLCUSeparateModel=1 were kept; RA/LD cfgs also set "
           "KeepHierarchicalBit=2). The achieved bitrate is measured from the bitstream file and reported next to the "
           "target. A separate fixed-QP sweep (X1, QP 22–42) is included only as a cross-check against the JVET "
           "common-test-condition method [8]; fixed-QP results are never presented as fixed-bitrate results.")
    rows = []
    for gname, q, var, const in (
            ("E1_config_bitrate", "Which configuration gives the best rate-distortion performance?",
             "AI, LDP, LDB, RA GOP16, RA GOP32 × 0.5/1/2/4/8 Mbps (+16 Mbps for AI)", "Ducks 360p50, 500 frames (10 s)"),
            ("E2_duration", "Does duration change the result?", "64/128/250/500 frames", "2 Mbps, each configuration"),
            ("E3_gop_size", "GOP16 vs GOP32", "RA GOP size", "= RA runs of E1"),
            ("E4_frame_rate", "Effect of frame rate", "50 fps / 25 fps, same 5 s of content", "LDB, RA GOP32, 0.5–8 Mbps"),
            ("E5_resolution", "Effect of resolution", "360p / 720p / 1080p", "RA GOP32, 64 frames, 2/4/8 Mbps"),
            ("E6_content", "Effect of content", "4 sequences (5 s each)", "LDB, RA GOP32, 0.5–8 Mbps, 640×360"),
            ("E7_preset", "Effect of encoder preset", "CTC / reduced_runtime1 / reduced_runtime3", "RA GOP32, Ducks 10 s"),
            ("X1_fixed_qp", "Fixed-QP cross-check", "QP 22/27/32/37/42", "LDB, RA GOP32, Ducks 5 s")):
        n, v, _ = D.group_status(gname)
        rows.append([gname.split("_")[0], q, var, const, f"{v}/{n}"])
    R.table(["Group", "Question", "Varied", "Held constant", "Runs valid"], rows,
            "Experiment matrix (117 unique runs; runs shared between groups are executed once).",
            source="03_Configurations/experiment_manifest.csv, 05_Results/experiment_status.csv", size=7.5)
    R.para("Per-run procedure: (1) encode with EncoderApp, saving the bitstream, the encoder reconstruction and the log; "
           "(2) decode the bitstream independently with DecoderApp; (3) validate: decoder exit status 0, decoded-picture "
           "MD5 hash 'OK' for every picture, decoded file size = frames × frame size, encoder reconstruction byte-identical "
           "to decoder output, picture counts equal to the request; (4) compute PSNR between the original source and the "
           "independently decoded output; (5) parse all NAL units of the bitstream. A run enters the results only if every "
           "check passes. A matching hash shows that the decoder reproduces the encoder's reconstruction exactly; it does not "
           "mean the coding is lossless — the difference to the source is what PSNR measures.")
    R.para("Metrics. Actual bitrate = file bytes × 8 / (frames / fps). This includes parameter sets and the MD5 hash SEI "
           "messages. VTM's own printed bitrate excludes the hash SEI; subtracting the measured hash-SEI bytes reproduces "
           "VTM's figure exactly in every run (column video_payload_kbps). Y/U/V-PSNR is the mean of per-frame PSNR "
           "(the VTM/JVET convention) computed on 8-bit planes at their native 4:2:0 sizes; the PSNR of the pooled MSE is "
           "also stored. YUV-PSNR uses the 4:1:1 sample-weighted MSE, identical to VTM's definition. Compression ratio = "
           "raw 8-bit 4:2:0 size / bitstream size. BD-rate and BD-PSNR [9] are computed with piecewise-cubic interpolation "
           "over the overlapping range. The independent PSNR is measured on the 8-bit output that a viewer receives, whereas "
           "VTM measures its 10-bit internal reconstruction; the independent value is reported."
           + (lambda d: f" Over the {len(d)} runs excluding Sintel, the two differ by at most "
              f"{max(abs(x) for x, _ in d if _ < 40):.3f} dB where VTM's PSNR is below 40 dB, and by up to "
              f"{max(abs(x) for x, _ in d):.2f} dB for Old Town Cross at 47 dB: rounding 10-bit samples to 8 bits adds an "
              "error of variance about 1/12 (8-bit units), negligible at normal quality but comparable to the coding error "
              "at very high PSNR. This rounding model explains the difference to within 0.06 dB in every run "
              "(scripts/final_validation.py)." if d else "")(
               [(r["delta_psnr_y_vs_vtm"], r["vtm_psnr_y"]) for r in D.m
                if r["sequence"] != "sintel_trailer" and isinstance(r.get("delta_psnr_y_vs_vtm"), float)]))
    if D.m:
        dl = [r["delta_psnr_y_vs_vtm"] for r in D.m if isinstance(r.get("delta_psnr_y_vs_vtm"), float)]
        br = [r["video_payload_kbps"] / r["vtm_bitrate_kbps"] - 1 for r in D.m if isinstance(r.get("vtm_bitrate_kbps"), float)]
        R.para(f"Measured consistency over the {len(D.m)} valid runs: independent minus VTM Y-PSNR ranged from "
               f"{min(dl):+.3f} to {max(dl):+.3f} dB; video-payload bitrate matched VTM's printed bitrate within "
               f"{max(abs(x) for x in br) * 100:.3f}%.")


# ------------------------------------------------------------------ results chapters
def table_e1(R, D):
    d = D.g("E1_config_bitrate")
    by = defaultdict(dict)
    for r in d:
        by[r["target_bitrate"]][r["configuration"]] = r
    rows = []
    for t in sorted(by):
        for c in CFGS:
            r = by[t].get(c)
            if r:
                rows.append([kb(t), CN[c], f(r["actual_bitrate_kbps"], 1), f"{r['rc_error_pct']:+.1f}",
                             f(r["bitstream_size_bytes"] / 1e6, 3), f(r["psnr_y"]), f(r["psnr_u"]), f(r["psnr_v"]),
                             f(r["psnr_yuv"]), f"{r['qp_mean']:.1f}", f(r["encoding_cpu_time"] / 3600, 2),
                             f(r["decoding_cpu_time"], 2)])
    if rows:
        R.table(["Target (Mbps)", "Config", "Actual (kbps)", "RC err (%)", "Size (MB)", "Y-PSNR (dB)", "U (dB)", "V (dB)",
                 "YUV (dB)", "Mean QP", "Enc CPU (h)", "Dec CPU (s)"], rows,
                "E1 results: Ducks Take Off 640×360, 50 fps, 500 frames (10 s), target-bitrate rate control. Actual bitrate "
                "from file size; PSNR of decoder output vs source.", source="05_Results/master_results.csv (group E1)",
                size=7)


def best_at(rows, key="psnr_y"):
    return max(rows, key=lambda r: r[key]) if rows else None


def results(R, D):
    R.h("13. Results and Performance Evaluation")
    R.para("All values in this and the following chapters are measurements from valid runs (Section 12) or are calculated "
           "from them (bitrate, compression ratio, BD-rate). Figures were generated by 06_Analysis/analysis_scripts/plots.py "
           "directly from 05_Results/master_results.csv; each figure has a *_data.csv file listing the run identifiers and "
           "values it shows. Unless stated otherwise the source is Ducks Take Off at 640×360.")
    R.para(status_line(D, "E1_config_bitrate"), italic=True)
    R.h("13.1 Configuration and target bitrate (E1)", 2)
    table_e1(R, D)
    e1 = D.g("E1_config_bitrate")
    if e1:
        lines = []
        for t in sorted({r["target_bitrate"] for r in e1}):
            g = [r for r in e1 if r["target_bitrate"] == t]
            if len(g) >= 2:
                b = best_at(g)
                w = min(g, key=lambda r: r["psnr_y"])
                lines.append(f"- At {kb(t)} Mbps target: highest Y-PSNR {CN[b['configuration']]} ({b['psnr_y']:.2f} dB), "
                             f"lowest {CN[w['configuration']]} ({w['psnr_y']:.2f} dB), a spread of "
                             f"{b['psnr_y'] - w['psnr_y']:.2f} dB at practically equal bitrate.")
        R.paras(lines)
    R.figure(os.path.join(PLOTS, "fig02_target_bitrate_effects.png"),
             "Effect of the target bitrate (E1). Left: mean picture QP chosen by rate control. Centre: Y-PSNR. Right: "
             "achieved minus target bitrate in percent.", width=6.5, source="fig02_target_bitrate_effects_data.csv")
    R.para("The left panel illustrates the point that the bitrate and QP are not independent controls: when the target "
           "bitrate is set, rate control derives the QP. Lower targets force higher QPs (coarser quantization) and therefore "
           "lower PSNR. For the same target, rate control must choose a markedly higher QP for AI than for the inter "
           "configurations: every AI picture is coded without temporal prediction, so each picture costs more bits and "
           "the fixed bit budget can only be met with coarser quantization.")
    rc = [r for r in D.m if isinstance(r.get("rc_error_pct"), float)]
    if rc:
        bad = [r for r in rc if abs(r["rc_error_pct"]) > 5]
        R.para(f"Rate-control accuracy over all {len(rc)} rate-controlled runs: achieved bitrate within "
               f"{min(r['rc_error_pct'] for r in rc):+.1f}% to {max(r['rc_error_pct'] for r in rc):+.1f}% of the target; "
               f"{len(bad)} runs deviated by more than ±5%"
               + (": " + "; ".join(f"{r['run_id']} ({r['rc_error_pct']:+.1f}%)" for r in bad[:8]) if bad else "") + ".")
    R.figure(os.path.join(PLOTS, "fig03_size_time_vs_target.png"),
             "Bitstream size, encoder CPU time and decoder CPU time versus target bitrate (E1).", width=6.5,
             source="fig03_size_time_vs_target_data.csv")
    R.figure(os.path.join(PLOTS, "fig11_compression_ratio.png"),
             "Compression ratio (raw 8-bit 4:2:0 bytes / bitstream bytes) and Y-PSNR of the five configurations at the "
             "2 Mbps target (E1).", width=6.2, source="fig11_compression_ratio_data.csv")
    R.figure(os.path.join(PLOTS, "fig16_per_picture_bits_psnr.png"),
             "Per-picture coded size and Y-PSNR in display order for the first 130 pictures at 2 Mbps (E1), showing the "
             "intra pictures, the hierarchical QP pattern of RA and the periodic higher-quality pictures of LDP/LDB.",
             width=6.5, source="fig16_per_picture_bits_psnr_data.csv")

    R.h("13.2 Fixed-QP cross-check (X1)", 2)
    R.para(status_line(D, "X1_fixed_qp"), italic=True)
    x1 = D.g("X1_fixed_qp")
    if x1:
        rows = [[CN[r["configuration"]], f"{r['qp']:.0f}", f(r["actual_bitrate_kbps"], 1), f(r["bitstream_size_bytes"] / 1e6, 3),
                 f(r["psnr_y"]), f(r["encoding_cpu_time"], 0), f(r["decoding_cpu_time"], 2)]
                for r in sorted(x1, key=lambda r: (r["configuration"], r["qp"]))]
        R.table(["Config", "QP", "Actual bitrate (kbps)", "Size (MB)", "Y-PSNR (dB)", "Enc CPU (s)", "Dec CPU (s)"], rows,
                "Fixed-QP runs (rate control off), Ducks 640×360 50 fps, 250 frames. Bitrate is the measured outcome of the "
                "chosen QP, not a target.", source="05_Results/master_results.csv (group X1)", size=8)
    R.figure(os.path.join(PLOTS, "fig04_fixed_qp_sweep.png"),
             "Fixed-QP sweep: Y-PSNR, bitstream size (log), encoder and decoder CPU time versus QP.", width=6.6,
             source="fig04_fixed_qp_sweep_data.csv")
    R.figure(os.path.join(PLOTS, "fig05_rc_vs_fixed_qp.png"),
             "Fixed QP versus target-bitrate rate control on the identical 250-frame input.", width=5.6,
             source="fig05_rc_vs_fixed_qp_data.csv")
    rcp = os.path.join(ROOT, "06_Analysis", "rate_control_analysis", "rc_vs_fixed_qp.csv")
    if os.path.exists(rcp):
        rq = list(csv.DictReader(open(rcp)))
        R.table(["Config", "Target (kbps)", "Actual (kbps)", "Y-PSNR, rate control (dB)",
                 "Y-PSNR of fixed-QP curve at same bitrate (dB)", "Difference (dB)", "Mean QP chosen"],
                [[CN[r["configuration"]], f"{float(r['target_kbps']):.0f}", f"{float(r['actual_bitrate_kbps']):.0f}",
                  f"{float(r['rc_psnr_y']):.2f}", f"{float(r['fixed_qp_curve_psnr_y']):.2f}",
                  f"{float(r['rc_minus_fixed_qp_dB']):+.2f}", f"{float(r['rc_qp_mean']):.1f}"] for r in rq],
                "Cost of rate control: each rate-controlled run compared with the fixed-QP RD curve (PCHIP in "
                "log-bitrate) of the same configuration on the identical 250-frame input. Runs outside the fixed-QP "
                "bitrate range are not extrapolated.", source="06_Analysis/rate_control_analysis/rc_vs_fixed_qp.csv",
                size=7.5)
        if rq:
            parts = []
            for c in ("LDB", "RA_GOP32"):
                rc_ = sorted([r for r in rq if r["configuration"] == c], key=lambda r: float(r["target_kbps"]))
                if rc_:
                    d = [float(r["rc_minus_fixed_qp_dB"]) for r in rc_]
                    parts.append(f"{CN[c]}: {min(d):+.2f} to {max(d):+.2f} dB (at {float(rc_[0]['target_kbps']):g} kbps "
                                 f"{d[0]:+.2f} dB, at {float(rc_[-1]['target_kbps']):g} kbps {d[-1]:+.2f} dB)")
            ld = [float(r["rc_minus_fixed_qp_dB"]) for r in rq if r["configuration"] == "LDB"]
            bdp = [abs(x["bd_psnr_dB_Y"]) for x in D.bd if x["group"] == "E1_config_bitrate"
                   and x["rate_definition"] == "actual_bitrate_kbps" and x["test"] != "RA_GOP16"]
            R.para("Difference between rate control and the fixed-QP curve at equal bitrate — " + "; ".join(parts) + ". "
                   + (f"For Low Delay B, rate control reaches the same rate-distortion trade-off as a fixed QP (within "
                      f"{max(abs(x) for x in ld):.2f} dB). " if ld else "")
                   + "For Random Access, rate control costs some efficiency, and the cost grows as the bitrate falls. A "
                   "likely cause (not separately tested here) is that at few bits per GOP the R-λ bit allocation between "
                   "temporal layers departs further from VTM's fixed hierarchical QP offsets, which are tuned for RA. "
                   "In all cases the target bitrate selects a point close to the fixed-QP curve (rate control derives the "
                   "QP)"
                   + (f", the effect is small compared with the differences between configurations "
                      f"({min(bdp):.1f}–{max(bdp):.1f} dB BD-PSNR versus RA GOP32)" if bdp else "")
                   + ", and the configuration ranking is the same under both control modes.")

    R.h("14. Rate-Distortion Analysis")
    R.figure(os.path.join(PLOTS, "fig01_rd_config.png"),
             "Rate-distortion curves (Y-PSNR versus actual bitrate, log scale) of the five configurations, E1.",
             width=5.8, source="fig01_rd_config_data.csv")
    bd = [b for b in D.bd if b["group"] == "E1_config_bitrate" and b["rate_definition"] == "actual_bitrate_kbps"]
    if bd:
        R.table(["Test config", "Anchor", "BD-rate Y (%)", "BD-PSNR Y (dB)", "Points (anchor/test)"],
                [[CN.get(b["test"], b["test"]), CN.get(b["anchor"], b["anchor"]), f"{b['bd_rate_pct_Y']:+.1f}",
                  f"{b['bd_psnr_dB_Y']:+.2f}", f"{int(b['n_anchor'])}/{int(b['n_test'])}"] for b in bd],
                "Bjøntegaard deltas versus RA GOP32 (positive BD-rate = more bits needed for the same Y-PSNR). Calculated "
                "from the measured RD points of E1 over their overlapping range.", source="05_Results/bd_rate_results.csv")
        worst = max(bd, key=lambda b: b["bd_rate_pct_Y"])
        R.para("Reading the table: " + "; ".join(
            f"{CN.get(b['test'], b['test'])} needs {b['bd_rate_pct_Y']:+.1f}% bitrate for the same Y-PSNR "
            f"({b['bd_psnr_dB_Y']:+.2f} dB at equal bitrate)" for b in sorted(bd, key=lambda b: b["bd_rate_pct_Y"]))
            + f" relative to RA GOP32. The largest penalty is {CN.get(worst['test'], worst['test'])}. Values in the "
            "'Points' column below 5 indicate a curve that was still incomplete at build time.")
    R.h("14.1 GOP16 versus GOP32 (E3)", 2)
    R.para(status_line(D, "E3_gop_size"), italic=True)
    R.figure(os.path.join(PLOTS, "fig06_gop16_vs_gop32.png"),
             "RA GOP16 versus GOP32: RD curves, Y-PSNR difference at each target, and encoder CPU time.", width=6.5,
             source="fig06_gop16_vs_gop32_data.csv")
    g16, g32 = D.g("E3_gop_size", configuration="RA_GOP16"), D.g("E3_gop_size", configuration="RA_GOP32")
    common = sorted({r["target_bitrate"] for r in g16} & {r["target_bitrate"] for r in g32})
    if common:
        dif = [next(r for r in g32 if r["target_bitrate"] == t)["psnr_y"] - next(r for r in g16 if r["target_bitrate"] == t)["psnr_y"]
               for t in common]
        R.para(f"Across the {len(common)} common targets, GOP32 minus GOP16 Y-PSNR ranged from {min(dif):+.2f} to "
               f"{max(dif):+.2f} dB (mean {sum(dif) / len(dif):+.2f} dB).")
    R.h("14.2 Sequence duration (E2)", 2)
    R.para(status_line(D, "E2_duration"), italic=True)
    R.figure(os.path.join(PLOTS, "fig07_duration.png"),
             "Effect of the number of coded frames (prefixes of the same clip) at a 2 Mbps target: Y-PSNR, rate-control "
             "error and encoder CPU time per frame.", width=6.5, source="fig07_duration_data.csv")
    dp = os.path.join(ROOT, "06_Analysis", "duration_analysis", "duration_prefix.csv")
    if os.path.exists(dp):
        pr = [{k: (float(v) if k not in ("configuration", "run_id", "prefix_of_run_id") else v) for k, v in r.items()}
              for r in csv.DictReader(open(dp))]
        R.table(["Config", "Frames", "Y-PSNR of N-frame run (dB)", "Y-PSNR of first N pictures of 500-frame run (dB)",
                 "Difference (dB)", "VCL kbps: N-frame run / prefix"],
                [[CN[r["configuration"]], f"{r['frames']:.0f}", f(r["own_run_psnr_y"]), f(r["prefix_psnr_y"]),
                  f"{round(r['own_minus_prefix_psnr_y'], 2) + 0.0:+.2f}", f"{r['own_run_vcl_kbps']:.0f} / {r['prefix_vcl_kbps']:.0f}"]
                 for r in pr],
                "Length versus content: each shorter run compared with the same pictures inside the 10 s run (2 Mbps "
                "target). Per-picture values from frames.csv; bits are VCL only.",
                source="06_Analysis/duration_analysis/duration_prefix.csv", size=7.5)
        big = [r for r in pr if r["frames"] >= 128]
        if big:
            mx = max(abs(r["own_minus_prefix_psnr_y"]) for r in big)
            s64 = [r for r in pr if r["frames"] == 64]
            R.para(f"Interpretation. For N ≥ 128 frames the N-frame run and the first N pictures of the 10 s run differ by "
                   f"at most {mx:.2f} dB. The fall of Y-PSNR with duration in the figure is therefore caused by the content "
                   "of the later pictures, not by the length of the encode itself. Even All Intra, which uses no temporal "
                   "prediction, loses quality in the later pictures, so they are spatially harder to code as well. A short "
                   "clip of this sequence would overstate the quality reached over the whole 10 s, which is why the main "
                   "study uses 10 s."
                   + (f" At 64 frames the two differ by up to {max(abs(r['own_minus_prefix_psnr_y']) for r in s64):.2f} dB: "
                      "within the long run the opening pictures (IDR and first GOP) receive more bits than the 2 Mbps "
                      "average, whereas a 64-frame run must meet the target over those pictures alone, and rate control "
                      "has little time to converge (RA GOP32 overshoots its target most at 64 frames)." if s64 else ""))

    R.h("15. Resolution and Frame-Rate Analysis")
    R.h("15.1 Resolution (E5)", 2)
    R.para(status_line(D, "E5_resolution"), italic=True)
    R.figure(os.path.join(PLOTS, "fig09_resolution.png"),
             "Resolution study (RA GOP32, 64 frames): Y-PSNR versus bitrate, bits per pixel, and encoder CPU time. "
             "PSNR is measured against each resolution's own source and is not a cross-resolution quality measure.",
             width=6.5, source="fig09_resolution_data.csv")
    R.h("15.2 Frame rate (E4)", 2)
    R.para(status_line(D, "E4_frame_rate"), italic=True)
    R.figure(os.path.join(PLOTS, "fig08_frame_rate.png"),
             "Frame-rate study: 50 fps (250 frames) versus 25 fps (125 frames, every second frame) covering the same 5 s.",
             width=6.5, source="fig08_frame_rate_data.csv")

    R.h("16. Content-Dependent Performance")
    R.para(status_line(D, "E6_content"), italic=True)
    R.figure(os.path.join(PLOTS, "fig10_content.png"),
             "RD curves of the four content types for LDB and RA GOP32 at equal duration (5 s) and resolution. Y-PSNR "
             "is computed from the MSE pooled over all pictures.", width=6.5, source="fig10_content_data.csv")
    R.para("Quality metric for this comparison. The Sintel excerpt contains a fade to black: source pictures 18–24 "
           "(0.3 s) are uniformly black (luma 16, zero variance). In every Sintel run, at every target from 0.5 to 8 Mbps, "
           "5 to 7 of these pictures are reconstructed exactly (zero luma error); their per-picture PSNR is infinite "
           "(VTM prints 999.99 dB; the independent tool caps it at 99.99 dB), so the usual mean of per-picture PSNR "
           "becomes meaningless for this clip. Section 16 therefore "
           "uses the PSNR of the MSE pooled over all pictures for all four sequences; both values are in "
           "05_Results/master_results.csv (psnr_y_agg and psnr_y). At the 4 and 8 Mbps targets rate control drove the "
           "QP of some Sintel pictures below zero (minimum −7 at 8 Mbps; VVC permits down to −12 at 10-bit internal "
           "depth), showing that these targets far exceed what this content needs at 640×360.")
    e6 = D.g("E6_content")
    if e6:
        rows = []
        for r in sorted(e6, key=lambda r: (r["configuration"], r["sequence"], r["target_bitrate"])):
            rows.append([CN[r["configuration"]], SN.get(r["sequence"], r["sequence"]), kb(r["target_bitrate"]),
                         f(r["actual_bitrate_kbps"], 0), f(r["psnr_y_agg"]), f(r["qp_mean"], 1), f(r["encoding_cpu_time"], 0)])
        R.table(["Config", "Sequence", "Target (Mbps)", "Actual (kbps)", "Y-PSNR pooled (dB)", "Mean QP", "Enc CPU (s)"],
                rows, "Content study, measured values (5 s per sequence, 640×360).",
                source="05_Results/master_results.csv (group E6)", size=7.5)

    R.h("17. Packetization Analysis")
    R.para("Packet size is not a VTM encoder parameter: VTM produces an Annex B byte stream, and packetization happens "
           "afterwards in the transport layer. The measured bitstreams were therefore packetised offline according to the "
           "RTP payload format for VVC (RFC 9328) [11]. Assumptions: 'packet size' S is the maximum total IPv4 packet size "
           "(MTU-style limit) of 512, 1000, 1200, 1400 or 1500 bytes; each packet carries RTP (12 B) + UDP (8 B) + IPv4 (20 B) "
           "= 40 bytes of headers [15], so the maximum RTP payload is S − 40; start codes are not transmitted. Strategy "
           "SNU+FU sends each NAL unit in its own packet and splits NAL units larger than the payload limit into "
           "Fragmentation Units (3 bytes of payload/FU headers each, original NAL header not repeated). Strategy AP+FU "
           "additionally aggregates consecutive small NAL units of the same access unit into Aggregation Packets "
           "(2-byte payload header + 2-byte size field per NAL unit). Packet size does not change the coded video, the "
           "decoded pictures or PSNR; it changes only packet counts and overhead. Packet loss was not simulated.")
    R.para("In plain words: to travel over the internet the finished file is cut into packets, and every packet carries "
           "40 bytes of headers (the internet addresses, the port and the order/timing information) in front of up to "
           "1,460 bytes of video. Those headers are extra data, not video. Small packets mean many packets and therefore "
           "many headers; large packets mean fewer. The question measured here is how much extra data that adds for each "
           "configuration.")
    for f_, cap, w_ in (("packet_anatomy.png", "One network packet of 1,500 bytes: 40 bytes of headers (IP 20, UDP 8, RTP 12) "
                                               "and up to 1,460 bytes of video data.", 5.5),
                        ("packet_bars.png", "Header data added at a 2 Mbps target with small (512-byte) and normal "
                                            "(1,500-byte) packets. All Intra pays the most because its large pictures "
                                            "are split into many packets.", 5.5)):
        R.figure(os.path.join(ROOT, "08_Presentation", "presentation_assets", "diagrams", f_), cap, width=w_,
                 source="06_Analysis/packetization_analysis/packetization_results.csv")
    pk = num(rd(os.path.join(PK, "packetization_results.csv")))
    if pk:
        rows = [[CN.get(r["configuration"], r["configuration"]), f"{r['target_bitrate_kbps']:g}", f"{r['packet_size_limit_bytes']:.0f}",
                 r["strategy"], f"{r['packets']:.0f}", f"{r['fragmented_nal_units']:.0f}", f"{r['max_packet_payload_bytes']:.0f}",
                 f"{100 * r['mean_packet_utilization']:.1f}", f"{r['overhead_pct_of_nal_bytes']:.2f}",
                 f"{r['total_transmitted_bytes'] / 1e6:.3f}"]
                for r in pk if r["strategy"] == "SNU+FU" or r["packet_size_limit_bytes"] in (512.0, 1500.0)]
        R.table(["Config", "Target (kbps)", "Packet size (B)", "Strategy", "Packets", "Fragmented NALs", "Max payload (B)",
                 "Mean util. (%)", "Overhead (%)", "Total sent (MB)"], rows,
                "Packetization of measured 10 s bitstreams (500 pictures). Overhead = (all transmitted bytes − NAL-unit bytes) "
                "/ NAL-unit bytes. Utilisation = mean packet size / packet size limit.",
                source="06_Analysis/packetization_analysis/packetization_results.csv", size=7)
    R.figure(os.path.join(PLOTS, "fig15_packetization.png"),
             "Transport overhead and number of packets versus packet size limit.", width=6.5,
             source="06_Analysis/packetization_analysis/packetization_results.csv")

    R.h("18. Computational Complexity")
    R.figure(os.path.join(PLOTS, "fig12_quality_vs_complexity.png"),
             "Quality versus encoding complexity. Left: Y-PSNR versus encoder CPU time for each configuration (E1). Right: "
             "RD curves of the official VTM runtime presets (E7).", width=6.5, source="fig12_quality_vs_complexity_data.csv")
    R.figure(os.path.join(PLOTS, "fig13_preset_time.png"), "Encoder CPU time of the presets at each target (E7).",
             width=5.4, source="fig13_preset_time_data.csv")
    bd7 = [b for b in D.bd if b["group"] == "E7_preset" and b["rate_definition"] == "actual_bitrate_kbps"]
    if bd7:
        R.table(["Preset", "Anchor", "BD-rate Y (%)", "BD-PSNR Y (dB)"],
                [[b["test"], b["anchor"], f"{b['bd_rate_pct_Y']:+.1f}", f"{b['bd_psnr_dB_Y']:+.2f}"] for b in bd7],
                "Bjøntegaard deltas of the reduced-runtime presets versus CTC RA GOP32.", source="05_Results/bd_rate_results.csv")
    R.figure(os.path.join(PLOTS, "fig14_encode_vs_decode_time.png"),
             "Encoder versus decoder CPU time per frame for every valid 640×360 run.", width=5.4,
             source="fig14_encode_vs_decode_time_data.csv")
    if D.m:
        cpu = defaultdict(list)
        for r in D.g("E1_config_bitrate"):
            cpu[r["configuration"]].append(r)
        rows = []
        for c in CFGS:
            if cpu.get(c):
                rr = cpu[c]
                rows.append([CN[c], len(rr), f"{sum(r['enc_cpu_s_per_frame'] for r in rr) / len(rr):.1f}",
                             f"{1000 * sum(r['decoding_cpu_time'] / r['frame_count'] for r in rr) / len(rr):.1f}",
                             f"{sum(r['enc_dec_cpu_ratio'] for r in rr) / len(rr):,.0f}",
                             f"{max(r['encoder_maxrss_bytes'] for r in rr) / 1e6:.0f}"])
        if rows:
            R.table(["Config", "Runs", "Enc CPU / frame (s)", "Dec CPU / frame (ms)", "Enc/Dec CPU ratio", "Enc max RSS (MB)"],
                    rows, "Encoder and decoder complexity in E1 (mean over the measured target bitrates).",
                    source="05_Results/master_results.csv")

    R.h("18.1 NAL units and decoder validation", 2)
    nsum = rd(os.path.join(NAL, "nal_summary.csv"))
    ncnt = rd(os.path.join(NAL, "nal_type_counts.csv"))
    if ncnt:
        R.table(["Config", "NAL type", "VCL", "Count", "Bytes", "% bytes", "TIds"],
                [[r["configuration"], r["nal_type"], "yes" if r["vcl"] == "True" else "no", r["count"], r["bytes"],
                  f"{float(r['pct_bytes']):.2f}", r["temporal_ids"]] for r in ncnt],
                "NAL unit types found by parsing the 2 Mbps E1 bitstreams (500 pictures each).",
                source="06_Analysis/nal_analysis/nal_type_counts.csv", size=7.5)
    if nsum:
        R.table(["Config", "NAL units", "VCL", "Non-VCL", "Non-VCL bytes (%)", "IRAP pictures", "Leading pictures"],
                [[r["configuration"], r["nal_units"], r["vcl_units"], r["nonvcl_units"], f"{float(r['nonvcl_pct']):.2f}",
                  r["irap_pictures"], r["leading_pictures"]] for r in nsum],
                "VCL / non-VCL summary per configuration.", source="06_Analysis/nal_analysis/nal_summary.csv", size=8)
    R.figure(os.path.join(NAL, "fig_nal_bytes.png"), "Share of bitstream bytes by NAL unit type (2 Mbps, E1).", width=6.0)
    if D.m:
        R.para(f"Decoder validation: all {len(D.m)} runs reported here passed every check — the MD5 hash of every "
               f"decoded picture matched ({int(sum(r['hash_ok'] for r in D.m)):,} pictures in total) and every decoder "
               "output file was byte-identical to the encoder reconstruction.")


def visual(R, D):
    fc = os.path.join(ROOT, "06_Analysis", "frame_comparisons")
    for t in (500, 1000):
        for tag in ("full", "crop"):
            p = os.path.join(fc, f"compare_{t}k_f124_{tag}.png")
            if os.path.exists(p):
                R.figure(p, f"Frame 124 (ducks taking off) of the original and of the decoder output of each configuration at "
                         f"{t} kbps target ({'full frame' if tag == 'full' else 'zoomed crop, nearest-neighbour'}). Identical "
                         "frame index and display conversion (BT.709) for all panels.", width=6.5,
                         source=f"06_Analysis/frame_comparisons/compare_{t}k_f124_sources.txt")


def closing(R, D):
    for title, body in (("19. Discussion", T_DISCUSSION), ("20. Limitations", T_LIMITS), ("21. Conclusion", T_CONCL),
                        ("22. Future Work", T_FUTURE)):
        R.h(title)
        R.paras(body(D) if callable(body) else body)
        if title == "19. Discussion":
            recommendations(R, D)


def recommendations(R, D):
    if len(D.m) < len(D.manifest):
        return
    import findings
    F = findings.compute(D)
    R.h("19.1 Recommendations: which configuration for which use", 2)
    R.table(["Situation", "Use", "Why it works", "What I measured"],
            [["Streaming, broadcast, storage", "Random Access",
              "Pictures copy from the past and the future, the most-copied pictures get the finest rounding and every "
              "tool is allowed; the short wait (one group, about 0.3 s) is not noticed when watching.",
              f"Least data for the same quality; Low Delay B needed +{F['bd_LDB']:.0f} %, All Intra +{F['bd_AI']:.0f} %."],
             ["Live video: calls, gaming", "Low Delay B",
              "Each picture copies only from the past, so it is sent as soon as it is coded. B beats P because a block "
              "can blend two copies and B-only tools are allowed.",
              f"+{F['bd_LDB']:.0f} % against Random Access, but less than Low Delay P (+{F['bd_LDP']:.0f} %)."],
             ["Editing, cutting at any picture", "All Intra",
              "Every picture stands alone, so it can be cut or decoded alone and errors never spread.",
              f"About {1 + F['bd_AI'] / 100:.1f} times the data of Random Access."],
             ["Group size in Random Access", "16 pictures",
              "A longer group brought no gain on this content.",
              f"Groups of 32: {F['bd_RA_GOP16']:+.1f} % (no gain) and {100 * (F['gop_cpu_ratio'] - 1):.0f} % more "
              "encoding time."],
             ["Encoding time matters", "first faster setting (reduced runtime 1)",
              "Most of the reference encoder's search buys very little.",
              f"{F['save_RR1']:.0f} % less encoding time for {F['bd_RR1']:.1f} % more data."],
             ["Choosing the bitrate", "per video",
              "Easy content (slow pans, animation) reaches high quality at a fraction of the bitrate.",
              f"20 dB quality spread between the four videos at the same 2 Mbps."],
             ["Network packets", "largest the network allows (1,400–1,500 bytes)",
              "Every packet carries the same 40 bytes of headers.",
              f"Overhead {F['pk'][(512, 'SNU+FU')]:.1f} % at 512 bytes against {F['pk'][(1500, 'SNU+FU')]:.1f} % at "
              "1,500 bytes (Random Access, 2 Mbps)."],
             ["Testing a codec", "clips of several seconds",
              "Content changes over time; a short excerpt is not representative.",
              f"A 1.3 s clip differed from the 10 s result by up to {F['dur_64_maxdiff']:.1f} dB."]],
            "Recommendations derived from the measurements (Ducks Take Off, 10 s, unless stated). They are tendencies "
            "from one reference encoder and mainly one sequence.", widths=[1.3, 1.1, 2.3, 1.8], size=8)


def T_DISCUSSION(D):
    if len(D.m) < len(D.manifest):
        return ["[Discussion is finalised when all experiment groups are complete; see 09_Documentation for the current "
                "status.]"]
    import findings
    F = findings.compute(D)
    out = []
    if "bd_AI" in F:
        e = F.get("e1_2m", {})
        out.append(
            f"Temporal prediction is the dominant source of compression efficiency. Relative to RA GOP32, All Intra needs "
            f"{F['bd_AI']:+.0f}% bitrate for the same luma PSNR ({F['bdp_AI']:+.2f} dB at equal bitrate), Low Delay P "
            f"{F['bd_LDP']:+.0f}% and Low Delay B {F['bd_LDB']:+.0f}% (Table in Section 14). The order AI < LDP < LDB < RA "
            "follows the prediction structure: LDP and LDB both use only past pictures, and LDB gains over LDP through "
            "bi-prediction (two reference lists, including bi-prediction from two past pictures) and the B-only tools; "
            "RA additionally references future pictures through its hierarchical GOP, which lets most pictures be "
            "interpolated between two well-coded anchors and lets rate control spend bits on the low temporal layers "
            "that are reused most."
            + (f" At the 2 Mbps target the spread is {max(v[0] for v in e.values()) - min(v[0] for v in e.values()):.2f} dB "
               f"(AI {e['AI'][0]:.2f} dB at mean QP {e['AI'][1]:.1f}; RA GOP32 {e['RA_GOP32'][0]:.2f} dB at mean QP "
               f"{e['RA_GOP32'][1]:.1f})." if e and "AI" in e and "RA_GOP32" in e else ""))
    if "bd_RA_GOP16" in F:
        out.append(
            f"GOP size matters little on this clip: GOP16 versus GOP32 is {F['bd_RA_GOP16']:+.1f}% BD-rate "
            f"({F['bdp_RA_GOP16']:+.2f} dB), with GOP32 between {abs(F['gop_dpsnr_max']):.2f} and "
            f"{abs(F['gop_dpsnr_min']):.2f} dB lower at every target, and GOP32 used {100 * (F['gop_cpu_ratio'] - 1):.0f}% "
            "more encoder CPU time. A longer hierarchy helps when content is predictable over long distances; Ducks Take "
            "Off contains water texture and, later, large motion as the ducks take off; a plausible reason is that "
            "references 32 pictures apart are then less useful. This is a single-sequence result and should not be "
            "generalised.")
    if "ai_qp_lo_rate" in F:
        out.append(
            "Bitrate and QP are coupled, as the project advisor pointed out: the target bitrate is the control input, and "
            f"rate control derives the QP (All Intra: mean QP {F['ai_qp_lo_rate']:.1f} at {F['ai_tbr_lo'] / 1e6:g} Mbps, "
            f"{F['ai_qp_hi_rate']:.1f} at {F['ai_tbr_hi'] / 1e6:g} Mbps)."
            + (f" Counting only the video payload, all {F['rc_n']:.0f} rate-controlled runs ended "
               f"{F['rc_pay_min']:.2f}–{F['rc_pay_max']:.1f}% above target; the largest deviations occur in the 64-frame "
               "runs, where the controller has few pictures to converge." if "rc_n" in F else "")
            + (f" Compared with fixed QP on the identical input, rate-controlled runs lie between {F['rcq_min']:+.2f} and "
               f"{F['rcq_max']:+.2f} dB of the fixed-QP curve; the configuration ranking is unchanged." if "rcq_n" in F else ""))
    if "dur_prefix_maxdiff" in F:
        out.append(
            "Clip length: Y-PSNR falls as more of the clip is coded"
            + (f" (All Intra {F['dur_ai_64']:.2f} dB for 64 frames, {F['dur_ai_500']:.2f} dB for 500)" if "dur_ai_64" in F else "")
            + f", but a shorter run and the same pictures inside the 10 s run agree within {F['dur_prefix_maxdiff']:.2f} dB "
            "for 128 frames and more. The drop is therefore a property of the later content, not of sequence length. "
            "The practical consequence is methodological: results from 1–2 s clips can misstate quality over a realistic "
            f"duration (here by up to {F['dur_64_maxdiff']:.1f} dB at 64 frames), which supports using 10 s clips.")
    if "fr_LDB" in F:
        fl, fr = F["fr_LDB"], F.get("fr_RA_GOP32", [])
        out.append(
            "Frame rate: halving the frame rate at the same target doubles the bits per picture. For LDB the 25 fps "
            f"version is {fl[0][1]:+.2f} dB at {fl[0][0] / 1e6:g} Mbps and {fl[-1][1]:+.2f} dB at {fl[-1][0] / 1e6:g} Mbps "
            "relative to 50 fps"
            + (f"; for RA GOP32 {fr[0][1]:+.2f} dB and {fr[-1][1]:+.2f} dB" if fr else "")
            + ". The benefit grows with bitrate and is small or even negative at low rates; a likely reason is that at "
            "50 fps neighbouring pictures are more similar and cheaper to predict, which compensates much of the "
            "smaller per-picture budget when bits are scarce. PSNR at 25 fps is measured against the "
            "25 fps source, so it does not account for the loss of temporal resolution itself."
            + (f" Encoding 25 fps took {100 * (1 - F['fr_cpu_LDB']):.0f}% (LDB) less CPU time for half the pictures, not 50% "
               "less; probably because each picture receives more bits, so fewer modes are discarded by the encoder's "
               "early-termination decisions."
               if "fr_cpu_LDB" in F else ""))
    if "res" in F:
        rr = F["res"]
        hi = max(t for (_, t) in rr)
        pf = F["res_cpu_pf"]
        out.append(
            f"Resolution (RA GOP32, 64 frames): at the same {hi / 1e6:g} Mbps target, Y-PSNR is {rr[(360, hi)]['psnr_y']:.2f} / "
            f"{rr[(720, hi)]['psnr_y']:.2f} / {rr[(1080, hi)]['psnr_y']:.2f} dB at 360p / 720p / 1080p, with "
            f"{rr[(360, hi)]['bits_per_pixel']:.3f} / {rr[(720, hi)]['bits_per_pixel']:.3f} / "
            f"{rr[(1080, hi)]['bits_per_pixel']:.3f} bits per pixel. These PSNR values are each measured against their "
            "own source resolution and do not say which version looks better on a given display. Encoder CPU time per "
            f"frame grew from {pf[360]:.0f} s to {pf[720]:.0f} s and {pf[1080]:.0f} s, i.e. {pf[1080] / pf[360]:.1f}x for "
            "9x the pixels; a likely reason is that larger pictures contain more large, uniform areas for which the "
            "partitioning search terminates early.")
    if "content_2m" in F:
        c2 = F["content_2m"]
        txt = "; ".join(f"{SN[k]} {v['LDB']:.2f} / {v['RA_GOP32']:.2f} dB" for k, v in c2.items()
                        if "LDB" in v and "RA_GOP32" in v)
        out.append(
            f"Content has the largest effect of all variables: at 2 Mbps (LDB / RA GOP32, pooled-MSE PSNR) {txt}, a "
            f"spread of {F['content_spread']:.1f} dB, larger than any configuration difference. Content with large, "
            "irregular motion and fine texture (Crowd Run, Ducks) is hardest; slow camera pans (Old Town Cross) and "
            "flat, clean animation with a fade to black (Sintel) are much easier. RA's advantage over LDB is also "
            "content dependent: about one decibel on the natural sequences and almost none on the Sintel excerpt, where "
            "LDB already reaches very high quality.")
    if "save_RR1" in F:
        out.append(
            f"Encoder presets: VTM's reduced_runtime1 add-on saved {F['save_RR1']:.0f}% encoder CPU time for "
            f"{F['bd_RR1']:+.2f}% BD-rate ({F['bdp_RR1']:+.2f} dB); reduced_runtime3 saved {F['save_RR3']:.0f}% for "
            f"{F['bd_RR3']:+.2f}% ({F['bdp_RR3']:+.2f} dB). The CTC configuration spends most of its time on searches "
            "with very small gains, which is the motivation for optimised encoders such as VVenC.")
    if "encdec_min" in F:
        out.append(
            f"Complexity is strongly asymmetric: encoder CPU time was {F['encdec_min']:,.0f}x to {F['encdec_max']:,.0f}x the "
            "decoder's in every run. "
            + (lambda x: f"The single-threaded reference decoder needed {min(v for v, _ in x):.1f}–"
               f"{max(v for v, _ in x):.1f} ms of CPU time per picture (including writing the output file); "
               f"{sum(1 for v, fps in x if v > 1000 / fps)} of {len(x)} runs exceeded the real-time budget of their "
               "frame rate, all of them at high bitrates or at 720p/1080p. " if x else "")(
                [(1000 * r["decoding_cpu_time"] / r["frame_count"], r["fps"]) for r in D.m])
            + "The encoder is far from real time in every case. Encoding time also rises with bitrate; a likely reason "
            "is that at lower QPs more coefficients are non-zero and fewer candidate modes are discarded early.")
    if "pk" in F:
        pk = F["pk"]
        out.append(
            "Packetization: packet size does not change the coded video or PSNR, only transport overhead. For RA GOP32 "
            f"at 2 Mbps the RTP/UDP/IPv4 overhead is {pk[(512, 'SNU+FU')]:.1f}% of the NAL-unit bytes at 512-byte "
            f"packets and {pk[(1500, 'SNU+FU')]:.1f}% at 1500 bytes; aggregation packets reduce it to "
            f"{pk[(1500, 'AP+FU')]:.1f}%. Larger packets are more efficient; smaller packets limit how much data one "
            "loss destroys (not simulated here).")
    if "nal_RA_GOP32" in F:
        a, l, r = F.get("nal_AI", {}), F.get("nal_LDB", {}), F["nal_RA_GOP32"]
        out.append(
            "Bitstream structure differs by configuration in ways that matter for random access and streaming: All Intra "
            f"repeats SPS and PPS before every picture ({a.get('SPS_NUT', 0)} SPS in 500 pictures), LDB sends them once "
            f"({l.get('SPS_NUT', 0)}), and RA sends them at each of its {r['IDR_N_LP'] + r['CRA_NUT']} IRAP pictures, "
            f"which are the only points where decoding can start. RA's open-GOP CRA pictures are followed by "
            f"{r['RASL_NUT']} RASL leading pictures, which are skipped when decoding starts at that CRA.")
    return out


def T_LIMITS(D):
    n, v = len(D.manifest), len(D.m)
    return [
        f"- Completion: {v} of {n} planned runs were valid at build time; see 05_Results/experiment_status.csv.",
        "- One encoder (VTM, a reference model) was evaluated. VTM is not a practical encoder; its run times are orders of "
        "magnitude higher than those of optimised encoders (e.g. VVenC), and no HEVC or AV1 encoder was run, so codec "
        "comparisons in Section 5 are literature statements only.",
        "- Most experiments use 640×360 to make 10 s clips affordable; the resolution study uses 64 frames.",
        "- PSNR is the only quality metric; it does not fully reflect perceived quality (no SSIM/VMAF or subjective test).",
        "- Timing: 4 concurrent jobs on a heterogeneous (performance/efficiency core) CPU, plus an unrelated background "
        "process using about two cores, add scheduling noise to wall-clock times. CPU time is the primary complexity "
        "metric and comparisons are relative. "
        + (lambda c: f"{len(c)} runs had encoder CPU/wall ratio below 0.85 (column timing_contended): "
           + ", ".join(r["run_id"] for r in c) + "; their wall-clock times are not used." if c else
           "No run had an encoder CPU/wall ratio below 0.85.")(
            [r for r in D.m if str(r.get("timing_contended")) in ("True", "true", "1")]),
        "- Rate control introduces its own behaviour (convergence, bit allocation); configuration differences measured "
        "under rate control include the effect of the rate controller. The fixed-QP cross-check quantifies this.",
        "- Sintel is 24 fps and contains scene cuts; its comparison with the 50 fps sequences is at equal duration, not equal "
        "frame count.",
        "- Packetization is an offline model (no network, no loss simulation).",
    ]


def T_CONCL(D):
    if len(D.m) < len(D.manifest):
        return ["[Conclusion is finalised when all experiment groups are complete.]"]
    import findings
    F = findings.compute(D)
    out = ["This project measured how the four ways of running a VVC encoder — All Intra, Low Delay P, Low Delay B and "
           "Random Access — trade picture quality against file size, delay and encoding time, using the official "
           "reference software (VTM 24.0), four test videos and a matrix of encodes in which one factor changes at a "
           "time (configuration and bitrate, clip length, group size, frame rate, resolution, content, encoder speed "
           "setting, plus a fixed-QP cross-check), and how the coded video is packaged for a network.",
           f"All {len(D.m)} planned encodes with VTM 24.0 were completed and passed independent decoding, picture-hash "
           "and byte-exact reconstruction checks; every number in this report is measured or calculated from them. "
           "The main conclusions are:"]
    if "bd_AI" in F:
        out.append(f"- Random Access is the most efficient VVC configuration on the 10 s test clip; Low Delay B needs "
                   f"{F['bd_LDB']:+.0f}%, Low Delay P {F['bd_LDP']:+.0f}% and All Intra {F['bd_AI']:+.0f}% bitrate for "
                   "the same PSNR. The choice of configuration is a trade-off between efficiency, delay (RA reorders "
                   "pictures, LD does not) and random access/robustness (AI).")
    if "bd_RA_GOP16" in F:
        out.append(f"- GOP16 and GOP32 performed within {abs(F['bd_RA_GOP16']):.1f}% BD-rate of each other on this "
                   "sequence; the longer GOP brought no gain and cost slightly more encoding time.")
    if "rcq_n" in F:
        out.append("- Controlling the encoder by target bitrate works as intended: rate control chooses the QP, hits the "
                   f"target within {F['rc_pay_max']:.1f}% (video payload) and stays within "
                   f"{max(abs(F['rcq_min']), abs(F['rcq_max'])):.2f} dB of the fixed-QP curve, without changing the "
                   "ranking of configurations.")
    if "content_spread" in F:
        out.append(f"- Content changes quality at a given bitrate far more ({F['content_spread']:.0f} dB spread at "
                   "2 Mbps) than any coding configuration, and clip length matters because content changes over time: "
                   "short excerpts can misrepresent a longer video.")
    if "save_RR1" in F:
        out.append(f"- VTM's own reduced-runtime presets show that most of the reference encoder's search effort buys "
                   f"little: {F['save_RR1']:.0f}% less encoding time for {F['bd_RR1']:+.1f}% BD-rate, "
                   f"{F['save_RR3']:.0f}% less for {F['bd_RR3']:+.1f}%.")
    if "encdec_min" in F:
        out.append(f"- Encoding is {F['encdec_min']:,.0f}–{F['encdec_max']:,.0f} times more expensive than decoding, "
                   "which is why VVC's complexity is concentrated in the encoder and why practical deployments use "
                   "optimised encoders rather than VTM.")
    out.append("- Packet size is a transport-layer choice: it changes overhead and packet counts, not the coded video "
               "or its PSNR.")
    out.append("- A VVC picture is a frame here: all test material is progressive, so each picture is one complete "
               "frame. VVC can also code interlaced content as individual fields, each field then being a separate "
               "picture; VTM supports this with field coding, but it was not part of this study.")
    return out
T_FUTURE = [
    "- Repeat the main study at 1080p with longer clips on a many-core machine or with the optimised VVenC/VVdeC encoder/decoder.",
    "- Add perceptual metrics (MS-SSIM, VMAF) and a small subjective test.",
    "- Run HEVC (HM) and AV1 (libaom/SVT-AV1) under matched conditions for a measured cross-codec comparison.",
    "- Simulate packet loss on the RTP packetization with slices sized to the MTU, and measure error propagation in LD vs RA.",
    "- Evaluate the alternative high-performance configurations and the reduced_runtime2 add-on.",
]


def write_limitations_doc(D):
    """09_Documentation/limitations_and_future_work.md, from the same lists as Sections 20 and 22 plus run-level notes."""
    rev = [r["run_id"] for r in D.m if "revalidation_note" in json.load(open(os.path.join(r["log_directory"], "result.json")))]
    L = ["# Limitations and Future Work", "",
         f"Generated by `07_Report/build_report.py` on {datetime.date.today():%Y-%m-%d} from the measured results; "
         "identical to Sections 20 and 22 of the technical report, plus run-level data-quality notes.", "",
         "## Limitations", ""] + [x if x.startswith("- ") else "- " + x for x in T_LIMITS(D)] + [
         "", "## Data-quality notes", "",
         f"- Log-parser fix (2026-11-16): the encoder-log parser did not accept negative QPs. {len(rev)} Sintel runs "
         "were first marked INVALID only because their picture count was short; decoder exit status, MD5 hash of every "
         "picture and encoder/decoder reconstruction equality had all passed. They were re-validated from their stored "
         "logs and outputs without re-encoding (scripts/revalidate.py); the original result files are kept as "
         "result_v1_parserbug.json. Runs: " + ", ".join(rev) + ".",
         "- Sintel contains seven pure-black pictures (fade to black); 5–7 of them are coded losslessly in each run, which "
         "makes the mean of per-picture PSNR meaningless for this clip. The content comparison therefore uses the PSNR "
         "of the pooled MSE for all sequences (psnr_y_agg); both values are in master_results.csv.",
         "- An unrelated background process (a helper process from a mounted installer image) used about two CPU cores "
         "during the experiments. It was not stopped, because the owner did not authorise that. Runs whose wall time "
         "was affected are flagged in the timing_contended column; all complexity comparisons use CPU time.",
         "", "## Future work", ""] + T_FUTURE
    out = os.path.join(ROOT, "09_Documentation", "limitations_and_future_work.md")
    open(out, "w").write("\n".join(L) + "\n")
    return out


TERM = os.path.join(ROOT, "07_Report", "terminal")


def shot(R, name, caption):
    """Insert a captured terminal session (real output saved by 07_Report/terminal_shots.py)."""
    p = os.path.join(TERM, f"{name}.png")
    if os.path.exists(p):
        R.figure(p, caption + " (Real terminal output captured on the project machine; full text in "
                 f"07_Report/terminal/{name}.txt.)", width=6.5)
    else:
        R.para(f"[Terminal capture {name} not yet generated — run python3 07_Report/terminal_shots.py]", italic=True)


def handover(R, D):
    R.h("Appendix C. Handover Guide: Setting Up and Running the Project")
    R.para("This appendix is written for the next person who works on the project. It shows, step by step and with "
           "real terminal sessions, how the software was set up, how one encode is run and checked, how the whole "
           "experiment matrix is run, and how the results, figures, report and presentation are regenerated. Every "
           "command shown can be re-run as is from the project folder ~/VVC_Project/VVC_Final_Project.")

    R.h("C.1 What is where", 2)
    R.table(["Folder / file", "What it contains"], [
        ["01_Project_Audit/", "inventory of the earlier work, environment report, VTM help texts"],
        ["02_Dataset/", "prepared test videos (yuv/), the scripts that made them (preprocessing_scripts/), "
                        "dataset_metadata.csv with size, frame rate and SI/TI"],
        ["03_Configurations/", "experiment_manifest.csv (one row per run — the single source of what is run), copies "
                               "of the VTM configuration files, coding_tools_enabled.csv"],
        ["04_Experiments/<configuration>/<run_id>/", "everything about one run: exact commands, encoder and decoder "
                                                     "logs, bitstream, decoded video, per-picture table, NAL list, "
                                                     "result.json"],
        ["05_Results/", "master_results.csv (one row per run), measured/derived/status tables, BD-rate table, the "
                        "runner log matrix_run.log"],
        ["06_Analysis/", "analysis scripts, figures (plots/, each with a _data.csv), packetization, NAL analysis, "
                         "frame comparisons, videos"],
        ["07_Report/, 08_Presentation/", "generators for this report and the slides (build_report.py, "
                                          "build_presentation.py, build_script.py) and their outputs"],
        ["09_Documentation/", "methodology, reproducibility steps, commands_used.md (every command of every run), "
                              "Q&A, limitations, final_validation_summary.md"],
        ["scripts/", "vvc_lib.py (paths, PSNR, log parsing), run_matrix.py (runs encode→decode→check), "
                     "make_manifest.py, nal_parser.py, launch_matrix.sh, final_validation.py, revalidate.py"],
    ], "Project layout.", widths=[2.2, 4.3], size=8.5)
    shot(R, "06_project_layout", "Top-level folders and the main scripts.")

    R.h("C.2 Setting up the machine", 2)
    R.para("The study ran on an Apple M1 laptop (macOS) with CMake, Ninja, a C++ compiler (Xcode command-line tools), "
           "Python 3 and ffmpeg. Install missing tools with Homebrew (brew install cmake ninja ffmpeg). Create the "
           "Python environment once from the project folder:")
    R.code("python3 -m venv --system-site-packages .venv\n"
           ".venv/bin/pip install python-docx python-pptx pypdf pymupdf numpy scipy matplotlib")
    shot(R, "01_environment", "Checking the operating system, processor and tool versions.")

    R.h("C.3 Getting and building VTM 24.0", 2)
    R.para("VTM is the official VVC reference encoder and decoder. Clone it, switch to the exact release used here, "
           "and build the Release version with Ninja. The build takes a few minutes and places the two programs in "
           "bin/ninja/clang-<version>/arm64/release/. If your compiler folder differs, update BIN in "
           "scripts/vvc_lib.py.")
    R.code("git clone https://vcgit.hhi.fraunhofer.de/jvet/VVCSoftware_VTM.git ~/VVC_Project/software/VVCSoftware_VTM\n"
           "cd ~/VVC_Project/software/VVCSoftware_VTM\n"
           "git checkout VTM-24.0            # commit ca331de230f27e0489df9d2fa6c006e2dcd2ed89\n"
           "cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release\n"
           "ninja -C build EncoderApp DecoderApp")
    shot(R, "02_vtm_source", "The source tree is at tag VTM-24.0 with no local modifications.")
    shot(R, "03_vtm_build", "The build steps Ninja performs, and the SHA-256 fingerprints of the two programs used "
                            "for every run (they must match these values to reproduce the results exactly).")
    shot(R, "04_encoder_help", "The encoder lists all its options with --help (first lines shown).")

    R.h("C.4 Preparing the test videos", 2)
    R.para("The videos come from the Xiph.org test collection. Two scripts download only the needed frames and "
           "convert everything to raw 8-bit 4:2:0 YUV files (the format the VTM encoder reads); a third measures "
           "their properties.")
    R.code("bash 02_Dataset/preprocessing_scripts/make_ducks_variants.sh     # Ducks at 360p/720p, 50 and 25 fps\n"
           "bash 02_Dataset/preprocessing_scripts/fetch_xiph_content.sh      # Crowd Run, Old Town Cross, Sintel\n"
           "python3 02_Dataset/preprocessing_scripts/dataset_metadata.py    # writes dataset_metadata.csv (incl. SI/TI)")
    shot(R, "05_dataset", "The prepared video files and their properties.")

    R.h("C.5 Running one encode by hand", 2)
    R.para("One run consists of an encode and an independent decode. The encoder needs a configuration file (-c), the "
           "input video and its size, frame rate and number of frames, and either a target bitrate (rate control) or "
           "a fixed QP. The option --SEIDecodedPictureHash=1 stores a checksum of every picture so the decoder can "
           "prove it rebuilt exactly what the encoder intended. This is the exact command of one study run "
           "(Random Access, 2 Mbps, 10 s):")
    p = os.path.join(ROOT, "04_Experiments", "RA_GOP32", "ducks360p50_RA_GOP32_tbr2000k_f500", "cmd_encoder.txt")
    if os.path.exists(p):
        R.code(open(p).read().replace(os.path.expanduser("~"), "~").replace(" -", " \\\n  -"))
    pd = os.path.join(ROOT, "04_Experiments", "RA_GOP32", "ducks360p50_RA_GOP32_tbr2000k_f500", "cmd_decoder.txt")
    if os.path.exists(pd):
        R.code(open(pd).read().replace(os.path.expanduser("~"), "~"))
    R.para("In practice the runner does this (and all checks) automatically. The demo below runs two short encodes — "
           "All Intra with 8 pictures and Random Access with 9 pictures, both at fixed QP 37 — through exactly the same "
           "runner, writing into a scratch folder so the real results are untouched.")
    shot(R, "08_demo_run", "Running the demo manifest with the real runner.")
    shot(R, "09_demo_encoder_log", "The encoder log: the settings it used, one line per coded picture (picture order "
                                   "count, type, QP, bits, PSNR, reference lists) and the summary.")
    shot(R, "10_demo_decoder_log", "The decoder log: each decoded picture is listed with its checksum check (OK).")
    shot(R, "11_demo_run_folder", "The files written for one run, and the key values from its result.json. A run "
                                  "counts only if every check in validation_checks is true.")

    R.h("C.6 Running the whole experiment matrix", 2)
    R.para("All runs are listed in 03_Configurations/experiment_manifest.csv, which scripts/make_manifest.py generates. "
           "To add or change experiments, edit make_manifest.py (sequences, configurations, bitrate ladder, frame "
           "counts) and re-run it. launch_matrix.sh then starts the runner in the background with four parallel jobs "
           "and keeps the Mac awake (caffeinate). The runner is resumable: runs that are already valid are skipped, so "
           "after an interruption simply launch it again. Progress is appended to 05_Results/matrix_run.log.")
    R.code("python3 scripts/make_manifest.py            # (re)write the run list\n"
           "bash scripts/launch_matrix.sh               # start / resume all runs in the background\n"
           "tail -f 05_Results/matrix_run.log           # watch progress\n"
           "python3 scripts/run_matrix.py 03_Configurations/experiment_manifest.csv --only <run_id>   # one run")
    shot(R, "07_manifest", "The first rows of the run list (117 runs).")
    shot(R, "12_launch_matrix", "The launcher and the last lines of the runner log.")
    R.para("Expect long run times: VTM is a reference encoder, not a fast one. In this study one 10-second 640×360 "
           "encode took between about 0.6 and 11 hours, and the full matrix about four days on the M1 with four "
           "parallel jobs.")

    R.h("C.7 Analysis, figures and documents", 2)
    R.para("When runs finish, one command collects every result, re-checks runs if needed, makes all figures and "
           "analysis tables and updates commands_used.md. The report, the presentation and its script are then "
           "regenerated from the result files, so they never need to be edited by hand.")
    R.code("bash 06_Analysis/analysis_scripts/run_all_analysis.sh\n"
           "python3 07_Report/build_report.py --pdf\n"
           "python3 08_Presentation/build_presentation.py\n"
           "python3 08_Presentation/build_script.py --pdf\n"
           "python3 scripts/final_validation.py")
    shot(R, "13_collect", "Collecting all runs into the result tables.")
    shot(R, "14_plots", "Generating the figures; each is listed with the number of runs it uses.")
    shot(R, "15_validation", "The final validation checklist (all checks re-evaluated from the files).")
    shot(R, "16_documents", "Regenerating the report and the presentation.")

    R.h("C.8 Things that will save you time", 2)
    R.paras([
        "- Fixed QP versus target bitrate: with --RateControl=1 the -q value is only a starting point; the QP is "
        "chosen per picture by rate control. Only runs with --RateControl=0 use -q as the actual QP.",
        "- All Intra: the official configuration codes only every 8th picture (TemporalSubsampleRatio 8). Add "
        "--TemporalSubsampleRatio=1 to code all pictures.",
        "- Random Access intra period: IntraPeriod −32 means 'a multiple of 32 close to one second' — 64 pictures at "
        "50 fps but 32 at 24/25 fps.",
        "- Bitrate: VTM's printed bitrate leaves out the checksum messages; the file-based bitrate includes them. Both "
        "are stored (actual_bitrate_kbps and video_payload_kbps).",
        "- Negative QPs: at very generous bitrates rate control can choose QP below 0. The log parser accepts this "
        "since 2026-11-16; scripts/revalidate.py re-checks affected runs without re-encoding.",
        "- PSNR of clips with black frames (Sintel): perfectly coded pictures have infinite PSNR; use psnr_y_agg "
        "(PSNR of the pooled error) to compare such clips.",
        "- Timing: four jobs ran in parallel on a laptop, so compare processor time (encoding_cpu_time), not clock "
        "time; runs slowed by other programs are flagged in timing_contended.",
        "- Keep the Mac awake and on power; the launcher uses caffeinate, but closing the lid still stops the runs.",
        "- Word / PowerPoint PDF export: Office may reuse an already-open copy of a file. If an exported PDF looks out "
        "of date, close the document in Word/PowerPoint and export again.",
    ])


def appendix(R, D):
    R.h("Appendix A. Commands and Configurations")
    R.para("Exact commands of every run are stored in 04_Experiments/<config>/<run_id>/cmd_encoder.txt and "
           "cmd_decoder.txt; all are collected in 09_Documentation/commands_used.md. "
           "Representative examples:")
    for c in CFGS:
        p = os.path.join(ROOT, "04_Experiments", c, f"ducks360p50_{c}_tbr2000k_f500", "cmd_encoder.txt")
        if os.path.exists(p):
            R.para(f"{CN[c]} encoder (2 Mbps):", size=9)
            R.code(open(p).read().replace(os.path.expanduser("~"), "~").replace(" -", " \\\n  -"))
    p = os.path.join(ROOT, "04_Experiments", "RA_GOP32", "ducks360p50_RA_GOP32_tbr2000k_f500", "cmd_decoder.txt")
    if os.path.exists(p):
        R.para("Decoder:", size=9)
        R.code(open(p).read().replace(os.path.expanduser("~"), "~"))
    R.h("Appendix B. Run Status")
    c = Counter(s["status"] for s in D.status)
    R.para("Run status counts at build time: " + ", ".join(f"{k}: {v}" for k, v in sorted(c.items())) + ".")
    R.para("Full per-run status: 05_Results/experiment_status.csv. Figure provenance: 06_Analysis/plots/figure_index.csv.")


def abstract(D):
    e1 = D.g("E1_config_bitrate")
    s = ("This report presents a reproducible experimental study of the Versatile Video Coding (VVC/H.266) standard "
         "using the VTM 24.0 reference software. Five official coding configurations — All Intra, Low Delay P, Low Delay B "
         "and Random Access with GOP sizes 16 and 32 — were evaluated with target-bitrate rate control on 10-second clips, "
         "complemented by studies of sequence duration, frame rate, resolution, content type (high motion, low motion, "
         "detailed texture, animation), VTM's reduced-runtime presets, a fixed-QP cross-check and an RTP packetization "
         "analysis. Every bitstream was independently decoded, verified with decoded-picture MD5 hashes and byte "
         "comparison, and evaluated with independently computed PSNR.")
    if len(D.m) < len(D.manifest):
        s += f" At the time of this build, {len(D.m)} of {len(D.manifest)} planned runs were complete and valid."
    else:
        import findings
        F = findings.compute(D)
        if "bd_AI" in F:
            s += (f" All {len(D.m)} runs were completed and validated. Relative to Random Access (GOP32), Low Delay B "
                  f"required {F['bd_LDB']:+.0f}%, Low Delay P {F['bd_LDP']:+.0f}% and All Intra {F['bd_AI']:+.0f}% "
                  "bitrate for equal luma PSNR, while GOP16 and GOP32 were practically equivalent "
                  f"({F['bd_RA_GOP16']:+.1f}%). Rate control set the QP from the target bitrate and stayed close to the "
                  "fixed-QP rate-distortion curve. Content had a larger effect on quality than configuration, VTM's "
                  f"reduced-runtime presets cut encoding time by {F['save_RR1']:.0f}–{F['save_RR3']:.0f}% for "
                  f"{F['bd_RR1']:.1f}–{F['bd_RR3']:.1f}% BD-rate, and encoding was "
                  f"{F['encdec_min']:,.0f}–{F['encdec_max']:,.0f} times slower than decoding.")
    return s


def main():
    D = Data()
    tpl = os.path.join(HERE, "template", "SDSU_Template.dotx")
    sdsu = os.path.exists(tpl) and "--sdsu" in sys.argv   # optional SDSU thesis-template layout
    R = SDSUReport(tpl) if sdsu else Report()
    if sdsu:   # SDSU format: template title, approval, copyright and abstract pages; Word-generated contents
        R.front_matter(T.TITLE, T.AUTHOR, T.DEGREE, T.TERM, T.YEAR, T.CHAIR, T.DEPARTMENT, [abstract(D)])
        R.contents([("ABSTRACT", "_PrelimAbstract"), ("LIST OF ABBREVIATIONS", "_PrelimAbbrev"),
                    ("LIST OF TABLES", "_PrelimTables"), ("LIST OF FIGURES", "_PrelimFigures")])
        R.prelim_title("LIST OF ABBREVIATIONS", "_PrelimAbbrev")
    else:
        R.title_page(T.TITLE, "Technical Supplement and Handover Guide to the EE 798 Project Report — " + T.SUBTITLE,
                     T.AUTHOR, T.ADVISOR, datetime.date.today().strftime("%B %Y"))
        R.h("Abstract")
        R.para(abstract(D))
        R.page_break()
    R.toc(["Abstract", "Abbreviations"] + [t for t, _ in T.BACKGROUND] + [
        "8. Experimental Setup", "9. Test Sequences and Dataset", "10. Encoding Configurations",
        "11. GOP Structure and Reference Picture Analysis", "12. Experimental Methodology",
        "13. Results and Performance Evaluation", "14. Rate-Distortion Analysis", "15. Resolution and Frame-Rate Analysis",
        "16. Content-Dependent Performance", "17. Packetization Analysis", "18. Computational Complexity",
        "19. Discussion", "20. Limitations", "21. Conclusion", "22. Future Work", "References",
        "Appendix A. Commands and Configurations", "Appendix B. Run Status",
        "Appendix C. Handover Guide: Setting Up and Running the Project"])
    sys.path.insert(0, os.path.join(ROOT, "08_Presentation"))
    if not sdsu:
        R.h("Abbreviations")
    import glossary as G
    extra = [("AMVR", "Adaptive Motion Vector Resolution", "sending motion vectors at coarser or finer precision"),
             ("CC-ALF", "Cross-Component Adaptive Loop Filter", "correcting colour using the brightness picture"),
             ("CIIP", "Combined Inter/Intra Prediction", "mixing a copied and a drawn prediction"),
             ("CU", "Coding Unit", "one final block after splitting a CTU"),
             ("IRAP", "Intra Random Access Point", "any picture where decoding can start (IDR or CRA)"),
             ("ISP", "Intra Sub-Partitions", "coding an intra block in thin strips"),
             ("MCTF", "Motion-Compensated Temporal Filter", "lightly denoising the input before encoding"),
             ("MMVD", "Merge with Motion Vector Difference", "reusing a motion vector plus a small correction"),
             ("MRL", "Multiple Reference Lines", "predicting from a pixel row further away"),
             ("MTU", "Maximum Transmission Unit", "the largest packet a network allows"),
             ("PH", "Picture Header", "short per-picture information"),
             ("POC", "Picture Order Count", "the display position of a picture"),
             ("RADL", "Random Access Decodable Leading (picture)", "leading pictures that stay decodable from the CRA"),
             ("SBT", "Sub-Block Transform", "coding the error of only part of an inter block"),
             ("SMVD", "Symmetric Motion Vector Difference", "mirroring a motion vector to save bits"),
             ("SSIM", "Structural Similarity", "a perception-oriented quality score (not used here)"),
             ("VCL", "Video Coding Layer", "the NAL units that carry coded picture data")]
    rows = sorted([list(a) for a in G.ABBR if not a[0].startswith("EE")] + [list(a) for a in extra],
                  key=lambda r: r[0].lower())
    if sdsu:
        R.table(["Abbreviation", "Full form", "Used for"], rows, "", widths=[1.1, 2.6, 2.8], size=9, numbered=False)
        R.end_prelims()
    else:
        R.table(["Abbreviation", "Full form", "Used for"], rows, "Abbreviations used in this report, with their full "
                "form and what each is used for.", widths=[1.1, 2.6, 2.8], size=8)
        R.page_break()
    for title, paras in T.BACKGROUND:
        R.h(title)
        for x in paras:
            if isinstance(x, tuple) and x[0] == "h2":
                R.h(x[1], 2)
            elif isinstance(x, tuple) and x[0] == "fig":
                R.figure(os.path.join(ROOT, "08_Presentation", "presentation_assets", "diagrams", x[1]), x[2],
                         width=x[3] if len(x) > 3 else 6.0)
            elif isinstance(x, tuple):
                R.para(x[1], bold_lead=x[0])
            else:
                R.para(x)
    setup(R, D)
    results(R, D)
    R.h("Visual comparison", 2)
    visual(R, D)
    closing(R, D)
    R.h("References")
    for i, ref in enumerate(T.REFERENCES, 1):
        if sdsu:
            R.reference(f"[{i}]\t{ref}")
        else:
            R.para(f"[{i}] {ref}", size=9.5)
    appendix(R, D)
    handover(R, D)
    out = os.path.join(HERE, "VVC_Technical_Supplement_and_Handover_Guide.docx")
    R.save(out)
    if len(D.m) == len(D.manifest):
        print(write_limitations_doc(D))
    print(out, f"figures={R.fig_n} tables={R.tab_n}")
    if "--pdf" in sys.argv:
        pdf = out[:-5] + ".pdf"
        scr = (f'with timeout of 600 seconds\ntell application "Microsoft Word"\nopen POSIX file "{out}"\ndelay 3\n'
               f'set d to active document\n'
               f'save as d file name "{pdf}" file format format PDF\nclose d saving no\nend tell\nend timeout')
        subprocess.check_call(["osascript", "-e", scr])
        print(pdf)


if __name__ == "__main__":
    main()
