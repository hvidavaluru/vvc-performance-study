#!/usr/bin/env python3
"""Build 03_Configurations/experiment_manifest.csv: the controlled experiment matrix (Option C).

Primary control variable is the TARGET BITRATE (VTM rate control, --RateControl=1 --TargetBitrate=<bps>);
the encoder chooses QP per picture/CTU. A small fixed-QP set (group X1) is a cross-check.
A run is defined by (sequence variant, frames, configuration, preset, rate mode, target/QP). Runs shared by
several groups appear once; `groups` lists every group using the run.
est_cpu_s is a scheduling estimate from the measured benchmark (benchmark/), never a result.
"""
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vvc_lib as V  # noqa: E402

Y = os.path.join(V.ROOT, "02_Dataset", "yuv")
SEQ = {  # key: (sequence, category, path, w, h, fps)
    "ducks360p50": ("ducks_take_off", "detailed texture (water) + motion", f"{Y}/ducks_640x360_50fps_8bit_420.yuv", 640, 360, 50),
    "ducks360p25": ("ducks_take_off", "detailed texture (water) + motion", f"{Y}/ducks_640x360_25fps_8bit_420.yuv", 640, 360, 25),
    "ducks720p50": ("ducks_take_off", "detailed texture (water) + motion", f"{Y}/ducks_1280x720_50fps_8bit_420.yuv", 1280, 720, 50),
    "ducks1080p50": ("ducks_take_off", "detailed texture (water) + motion",
                     os.path.expanduser("~/VVC_Project/sequences/ducks_take_off_1080p50_8bit_420.yuv"), 1920, 1080, 50),
    "crowdrun360p50": ("crowd_run", "high motion", f"{Y}/crowd_run_640x360_50fps_8bit_420.yuv", 640, 360, 50),
    "oldtown360p50": ("old_town_cross", "low motion (slow pan), detailed", f"{Y}/old_town_cross_640x360_50fps_8bit_420.yuv", 640, 360, 50),
    "sintel360p24": ("sintel_trailer", "animation (CGI), scene cuts", f"{Y}/sintel_640x360_24fps_8bit_420.yuv", 640, 360, 24),
}
CFG = {"AI": ("encoder_intra_vtm.cfg", 1, "--TemporalSubsampleRatio=1"),
       "LDP": ("encoder_lowdelay_P_vtm.cfg", 8, ""),
       "LDB": ("encoder_lowdelay_vtm.cfg", 8, ""),
       "RA_GOP16": ("encoder_randomaccess_vtm_gop16.cfg", 16, ""),
       "RA_GOP32": ("encoder_randomaccess_vtm.cfg", 32, "")}
ADDON = {"": "", "RR1": "alternative-addon/reduced_runtime1.cfg", "RR3": "alternative-addon/reduced_runtime3.cfg"}
SPP = {"AI": 40, "LDP": 26, "LDB": 34, "RA_GOP16": 29, "RA_GOP32": 30}   # measured 360p QP32 CPU s/picture
LADDER = [500, 1000, 2000, 4000, 8000]                                   # kbps, 640x360 studies
NOMINAL_QP = 32   # passed as -q in RC runs (constant across all RC runs); RC with InitialQP=0 derives its own QPs
MAIN, SIDE = 500, 250                                                     # 10 s / 5 s at 50 fps
runs = {}


START = {"sintel360p24": 120}  # skip the black/fade-in opening of the downloaded Sintel span (source frames 500-619)


def add(group, seq, cfg, frames, kbps=None, qp=None, addon=""):
    s, cat, path, w, h, fps = SEQ[seq]
    mode = f"tbr{kbps}k" if kbps else f"qp{qp}"
    tag = f"{seq}_{cfg}{'_' + addon if addon else ''}_{mode}_f{frames}" + (f"_s{START[seq]}" if seq in START else "")
    if tag in runs:
        if group not in runs[tag]["groups"].split(";"):
            runs[tag]["groups"] += ";" + group
        return
    cfgf, gop, extra = CFG[cfg]
    if addon:
        extra = (extra + f" -c {os.path.join(V.CFG_DIR, ADDON[addon])}").strip()
    if kbps:
        extra = (extra + f" --RateControl=1 --TargetBitrate={kbps * 1000}").strip()
        q = NOMINAL_QP
        speed = 1.3 if kbps >= 8000 else 1.0 if kbps >= 2000 else 0.8
    else:
        q = qp
        speed = 1.4 if qp <= 27 else 1.0 if qp == 32 else 0.7
    est = SPP[cfg] * frames * (w * h) / (640 * 360) * speed * {"": 1, "RR1": 0.7, "RR3": 0.35}[addon]
    runs[tag] = dict(run_id=tag, groups=group, sequence=s, content_category=cat, yuv_path=path, width=w, height=h,
                     fps=fps, frame_count=frames, start_frame=START.get(seq, 0), duration_s=round(frames / fps, 4), bit_depth=8,
                     chroma_format="420", codec_version="VTM-24.0 (ca331de)", configuration=cfg, cfg_file=cfgf,
                     addon_cfg=ADDON[addon], preset=addon or "CTC", gop_size=gop, qp=q,
                     rate_control_mode="RC_CTU_R-lambda" if kbps else "fixed_QP",
                     target_bitrate=kbps * 1000 if kbps else "", extra_args=extra, est_cpu_s=round(est))


# E1 main study: 5 configurations x 5 target bitrates, full 10 s Ducks (+ one extra high point for AI,
#    whose rates are ~5x the inter configurations at equal quality)
for c in CFG:
    for b in LADDER:
        add("E1_config_bitrate", "ducks360p50", c, MAIN, kbps=b)
add("E1_config_bitrate", "ducks360p50", "AI", MAIN, kbps=16000)
# E3 GOP16 vs GOP32 = the RA rows of E1
for c in ("RA_GOP16", "RA_GOP32"):
    for b in LADDER:
        add("E3_gop_size", "ducks360p50", c, MAIN, kbps=b)
# E2 duration: same clip prefix, 64/128/250/500 frames, one target (2 Mbps), all configurations
for c in CFG:
    for n in (64, 128, SIDE, MAIN):
        add("E2_duration", "ducks360p50", c, n, kbps=2000)
# E7 encoder presets: official reduced-runtime add-ons on RA GOP32, 10 s (CTC rows shared with E1)
for a in ("", "RR1", "RR3"):
    for b in LADDER:
        add("E7_preset", "ducks360p50", "RA_GOP32", MAIN, kbps=b, addon=a)
# E6 content: equal 5 s duration, LDB and RA GOP32, same absolute targets
for c in ("LDB", "RA_GOP32"):
    for b in LADDER:
        for s in ("ducks360p50", "crowdrun360p50", "oldtown360p50"):
            add("E6_content", s, c, SIDE, kbps=b)
        add("E6_content", "sintel360p24", c, 120, kbps=b)
# E4 frame rate: same 5 s of content at 50 fps (250 frames) and 25 fps (125 frames, every 2nd frame)
for c in ("LDB", "RA_GOP32"):
    for b in LADDER:
        add("E4_frame_rate", "ducks360p50", c, SIDE, kbps=b)
        add("E4_frame_rate", "ducks360p25", c, SIDE // 2, kbps=b)
# E5 resolution: RA GOP32, 64 frames, same absolute targets at 360p / 720p / 1080p
for b in (2000, 4000, 8000):
    for s in ("ducks360p50", "ducks720p50", "ducks1080p50"):
        add("E5_resolution", s, "RA_GOP32", 64, kbps=b)
# X1 fixed-QP cross-check (add-on): RA GOP32 and LDB, QP 22-42, 5 s -> compare with E6/E4 RC runs
for c in ("LDB", "RA_GOP32"):
    for q in (22, 27, 32, 37, 42):
        add("X1_fixed_qp", "ducks360p50", c, SIDE, qp=q)

if __name__ == "__main__":
    PRIO = {"E1_config_bitrate": 1, "E3_gop_size": 1, "E2_duration": 2, "X1_fixed_qp": 3, "E7_preset": 3,
            "E4_frame_rate": 4, "E6_content": 4, "E5_resolution": 5}
    rows = list(runs.values())
    for r in rows:
        r["priority"] = min(PRIO[g] for g in r["groups"].split(";"))
    out = os.path.join(V.ROOT, "03_Configurations", "experiment_manifest.csv")
    V.write_csv(out, rows)
    tot = sum(r["est_cpu_s"] for r in rows)
    print(f"{out}: {len(rows)} runs, est CPU {tot / 3600:.1f} h, ~{tot / 3600 / 4:.1f} h wall at 4 workers")
    g = defaultdict(lambda: [0, 0])
    for r in rows:
        for x in r["groups"].split(";"):
            g[x][0] += 1
            g[x][1] += r["est_cpu_s"]
    for k, (n, s) in sorted(g.items()):
        print(f"  {k:18s} {n:3d} runs  {s / 3600:6.1f} CPU-h (shared runs counted in each group)")
