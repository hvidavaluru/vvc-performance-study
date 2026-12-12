#!/usr/bin/env python3
"""Capture real terminal sessions for the handover guide in the report.

Each step runs a real command on this machine, saves the exact output to 07_Report/terminal/<name>.txt and renders it
as a terminal-style image <name>.png (prompt + command + output; long outputs are shortened with a marked '…' line).
Nothing in the project is modified: the demo encode runs a 2-run manifest into a scratch folder through the same
runner (scripts/run_matrix.py) via the VVC_EXP_ROOT override.

usage: python3 07_Report/terminal_shots.py [step ...]      (no argument = all steps)
"""
import csv
import os
import subprocess
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "terminal")
VTM = os.path.expanduser("~/VVC_Project/software/VVCSoftware_VTM")
BIN = os.path.join(VTM, "bin/ninja/clang-21.0/arm64/release")
DEMO = os.path.join(ROOT, "07_Report", "terminal", "demo_run")   # scratch output of the demo runs
PY = os.path.join(ROOT, ".venv", "bin", "python3")
HOME = os.path.expanduser("~")

STEPS = [
    ("01_environment", "Check the machine and the tools", ROOT,
     "sw_vers; uname -m; sysctl -n machdep.cpu.brand_string; python3 --version; cmake --version | head -1; "
     "echo \"ninja $(ninja --version)\"; ffmpeg -version | head -1", 0, 0),
    ("02_vtm_source", "The VTM 24.0 source tree (tag, commit, no local changes)", VTM,
     "git describe --tags; git rev-parse HEAD; echo \"modified files: $(git status --short | wc -l)\"; ls", 0, 0),
    ("03_vtm_build", "Build: Ninja lists the compile and link steps a build performs (-n = list only), then the two programs and their fingerprints", VTM,
     "ninja -C build -n EncoderApp DecoderApp | tail -2; ls -la bin/ninja/clang-21.0/arm64/release/ | "
     "grep -E 'EncoderApp|DecoderApp'; shasum -a 256 bin/ninja/clang-21.0/arm64/release/EncoderApp "
     "bin/ninja/clang-21.0/arm64/release/DecoderApp", 0, 0),
    ("04_encoder_help", "The encoder's own help text (first lines)", VTM,
     "bin/ninja/clang-21.0/arm64/release/EncoderApp --help", 24, 0),
    ("05_dataset", "Prepared test videos and their properties", ROOT,
     "ls -la 02_Dataset/yuv/; echo; python3 -c \"import csv; [print(f\\\"{r['sequence']:16s} {r['width']:>5s}x{r['height']:<5s} {r['fps']:>3s} fps  {r['frames_available']:>4s} frames  SI {r['SI_max_P910']:>6s}  TI {r['TI_max_P910']:>5s}\\\") for r in csv.DictReader(open('02_Dataset/dataset_metadata.csv'))]\"", 0, 0),
    ("06_project_layout", "Project folders", ROOT,
     "ls; echo; ls scripts 06_Analysis/analysis_scripts", 0, 0),
    ("07_manifest", "The experiment list (one row per run; first 4 of 117 shown)", ROOT,
     "head -5 03_Configurations/experiment_manifest.csv | cut -d, -f1,2,6,7,8,9,15,16,22,23; "
     "echo; wc -l 03_Configurations/experiment_manifest.csv", 0, 0),
    ("08_demo_run", "Demo: run two short encodes through the real pipeline (encode, decode, check, measure)", ROOT,
     f"VVC_EXP_ROOT={DEMO} {PY} scripts/run_matrix.py {DEMO}/demo_manifest.csv --workers 2", 0, 0),
    ("09_demo_encoder_log", "Inside a run: the encoder log (settings, one line per picture, summary)", DEMO,
     "cat AI/demo_AI_qp37_f8/encoder.log", 18, 22),
    ("10_demo_decoder_log", "The decoder log: every picture's checksum reports OK", DEMO,
     "cat AI/demo_AI_qp37_f8/decoder.log", 0, 0),
    ("11_demo_run_folder", "Files produced for every run, and its result summary", DEMO,
     "ls -la RA_GOP32/demo_RA_GOP32_qp37_f9/; python3 -c \"import json;r=json.load(open("
     "'RA_GOP32/demo_RA_GOP32_qp37_f9/result.json'));[print(f'{k:24s}',r[k]) for k in ("
     "'validation_status','validation_checks','frame_count','actual_bitrate_kbps','psnr_y','encoding_cpu_time',"
     "'decoding_cpu_time','nal_counts')]\"", 0, 0),
    ("12_launch_matrix", "Starting the full matrix (runs in the background, resumable)", ROOT,
     "cat scripts/launch_matrix.sh; echo; tail -4 05_Results/matrix_run.log", 0, 0),
    ("13_collect", "After the runs: collect all results into the CSV tables", ROOT,
     f"{PY} 06_Analysis/analysis_scripts/collect_results.py; ls -la 05_Results/*.csv", 0, 0),
    ("14_plots", "Make every figure (each with a data file listing its runs)", ROOT,
     f"{PY} 06_Analysis/analysis_scripts/plots.py 2>/dev/null", 0, 0),
    ("15_validation", "Final validation checklist", ROOT, f"{PY} scripts/final_validation.py", 0, 0),
    ("16_documents", "Rebuild the report and the presentation from the results", ROOT,
     f"{PY} 07_Report/build_report.py 2>&1 | tail -1; {PY} 08_Presentation/build_presentation.py 2>&1 | tail -1", 0, 0),
]


def demo_manifest():
    """Two tiny runs (rows copied from the real manifest's format): All Intra 8 pictures, Random Access 9 pictures."""
    os.makedirs(DEMO, exist_ok=True)
    rows = list(csv.DictReader(open(os.path.join(ROOT, "03_Configurations", "experiment_manifest.csv"))))
    base = {r["configuration"]: r for r in rows if r["sequence"] == "ducks_take_off" and r["preset"] == "CTC"}
    out = []
    for cfg, n in (("AI", 8), ("RA_GOP32", 9)):
        r = dict(base[cfg])
        r.update(run_id=f"demo_{cfg}_qp37_f{n}", groups="DEMO", frame_count=str(n), start_frame="0",
                 duration_s=str(n / 50), rate_control_mode="fixed_QP", target_bitrate="", qp="37",
                 extra_args=("--TemporalSubsampleRatio=1 " if cfg == "AI" else "") + "-q 37", priority="1",
                 est_cpu_s="60")
        out.append(r)
    with open(os.path.join(DEMO, "demo_manifest.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(out)


def render(name, title, cwd, cmd, text, head, tail):
    lines = text.rstrip("\n").split("\n")
    if head and len(lines) > head + tail + 1:
        cut = len(lines) - head - tail
        lines = lines[:head] + [f"… ({cut} lines not shown) …"] + (lines[-tail:] if tail else [])
    short = lambda s: s.replace(HOME, "~")  # noqa: E731
    cwd_s = short(cwd)
    prompt = f"harshitha@mac {os.path.basename(cwd_s) or cwd_s} % "
    wrapped = textwrap.wrap(short(cmd), 118, subsequent_indent="  ")
    body = []
    for ln in lines:
        body += textwrap.wrap(short(ln), 128) or [""]
    font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 22)
    lh, pad, w = 30, 24, 1900
    h = pad * 2 + 46 + lh * (len(wrapped) + len(body))
    im = Image.new("RGB", (w, h), (30, 32, 38))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 40], fill=(52, 55, 63))
    for k, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        d.ellipse([18 + 30 * k, 12, 34 + 30 * k, 28], fill=c)
    d.text((130, 8), f"Terminal — {cwd_s}", fill=(200, 200, 200), font=font)
    y = 40 + pad
    for k, ln in enumerate(wrapped):
        if k == 0:
            d.text((pad, y), prompt, fill=(97, 214, 120), font=font)
            d.text((pad + d.textlength(prompt, font=font), y), ln, fill=(240, 240, 240), font=font)
        else:
            d.text((pad, y), ln, fill=(240, 240, 240), font=font)
        y += lh
    for ln in body:
        col = (255, 200, 120) if ln.startswith("…") else (205, 210, 215)
        d.text((pad, y), ln, fill=col, font=font)
        y += lh
    im.save(os.path.join(OUT, f"{name}.png"))


def main():
    os.makedirs(OUT, exist_ok=True)
    want = set(sys.argv[1:])
    for name, title, cwd, cmd, head, tail in STEPS:
        if want and name not in want:
            continue
        if name == "08_demo_run":
            demo_manifest()
        res = subprocess.run(["/bin/zsh", "-c", cmd], cwd=cwd, capture_output=True, text=True)
        text = res.stdout + (res.stderr if res.returncode else "")
        open(os.path.join(OUT, f"{name}.txt"), "w").write(f"$ cd {cwd}\n$ {cmd}\n{text}")
        render(name, title, cwd, cmd, text, head, tail)
        print(name, "rc", res.returncode, len(text.splitlines()), "lines")


if __name__ == "__main__":
    main()
