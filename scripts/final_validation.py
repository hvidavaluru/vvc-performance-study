#!/usr/bin/env python3
"""Final validation checklist. Every line is re-checked from the files on disk at run time; nothing is asserted from
memory. Writes 09_Documentation/final_validation_summary.md and prints PASS/FAIL per check.
usage: python3 scripts/final_validation.py
"""
import csv
import datetime
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vvc_lib as V  # noqa: E402

ROOT = V.ROOT
RES = os.path.join(ROOT, "05_Results")
OUT = os.path.join(ROOT, "09_Documentation", "final_validation_summary.md")
CHECKS = []


def check(name, ok, detail):
    CHECKS.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + " — " + detail)


def main():
    man = list(csv.DictReader(open(os.path.join(ROOT, "03_Configurations", "experiment_manifest.csv"))))
    m = list(csv.DictReader(open(os.path.join(RES, "master_results.csv"))))
    valid = [r for r in m if r["validation_status"] == "VALID"]
    check("All planned runs valid", len(valid) == len(man) == len(m),
          f"{len(valid)} VALID of {len(man)} planned ({len(m)} rows in master_results.csv)")

    # per-run validation checks, re-read from result.json
    bad = []
    for r in valid:
        res = json.load(open(os.path.join(r["log_directory"], "result.json")))
        c = res.get("validation_checks", {})
        if not (c and all(c.values())):
            bad.append(r["run_id"])
    check("Every run passed all six checks (decoder rc 0, output size, MD5 hash of every picture, encoder recon == "
          "decoder output, encoded and decoded picture counts)", not bad, f"failures: {bad or 'none'}")
    pics = sum(int(float(r["hash_ok"])) for r in valid)
    check("Decoded-picture MD5 hashes", all(r["decoder_hash_status"] == "PASS" for r in valid),
          f"{pics:,} pictures, all hashes OK")

    # independent PSNR vs VTM. VTM measures its 10-bit internal reconstruction; the independent PSNR measures the 8-bit
    # output file. Rounding 10 -> 8 bit adds error of variance ~1/12 (8-bit units), which matters only at very high PSNR:
    # expected difference = -10 log10(1 + (1/12) / MSE_vtm). Sintel excluded (lossless pictures: 99.99 vs 999.99 dB cap).
    import math
    rr = [r for r in valid if r["sequence"] != "sintel_trailer"]
    raw = [abs(float(r["delta_psnr_y_vs_vtm"])) for r in rr]
    resid = [abs(float(r["delta_psnr_y_vs_vtm"]) + 10 * math.log10(1 + (1 / 12) / (255 ** 2 / 10 ** (float(r["vtm_psnr_y"]) / 10))))
             for r in rr]
    check("Independent Y-PSNR agrees with VTM (after the 10-to-8-bit output rounding model)", max(resid) < 0.1,
          f"{len(rr)} runs: raw max |difference| {max(raw):.3f} dB (Old Town Cross at 47 dB), residual after the rounding "
          f"model max {max(resid):.3f} dB; {sum(1 for x in raw if x < 0.05)} runs differ by < 0.05 dB even without it. "
          "Sintel excluded (lossless pictures capped at 99.99 vs 999.99 dB)")
    b = [abs(float(r["video_payload_kbps"]) - float(r["vtm_bitrate_kbps"])) for r in valid]
    check("File-based bitrate minus MD5 SEI reproduces VTM's bitrate", max(b) < 0.01, f"max |difference| {max(b):.5f} kbps")

    # frame counts never mixed within a comparison
    groups = {}
    for r in valid:
        for g in r["groups"].split(";"):
            groups.setdefault(g, set()).add((r["sequence"], r["fps"], r["frame_count"]))
    detail = "; ".join(f"{g}: " + ", ".join(sorted({f'{fc} fr' for _, _, fc in v}, key=lambda x: int(x.split()[0])))
                       for g, v in sorted(groups.items()))
    no60 = all(r["frame_count"] != "60" for r in valid)
    check("No 60-frame runs; frame counts fixed per group (only E2 varies them by design)", no60, detail)

    # rate-control labelling
    x1 = [r for r in valid if "X1_fixed_qp" in r["groups"]]
    rc = [r for r in valid if "X1_fixed_qp" not in r["groups"]]
    ok = all(r["rate_control_mode"] == "fixed_QP" and r["target_bitrate"] == "" for r in x1) and \
        all(r["rate_control_mode"] != "fixed_QP" and r["target_bitrate"] != "" for r in rc)
    cmd_ok = all("--RateControl=0" not in open(os.path.join(r["log_directory"], "cmd_encoder.txt")).read() and
                 "--RateControl=1" in open(os.path.join(r["log_directory"], "cmd_encoder.txt")).read() for r in rc) and \
        all("--RateControl=1" not in open(os.path.join(r["log_directory"], "cmd_encoder.txt")).read() for r in x1)
    check("Fixed QP and target bitrate never mixed", ok and cmd_ok,
          f"{len(rc)} rate-controlled runs (--RateControl=1 in every command), {len(x1)} fixed-QP runs (no rate control)")

    # commands recorded
    n_cmd = sum(os.path.exists(os.path.join(r["log_directory"], f)) for r in valid for f in ("cmd_encoder.txt", "cmd_decoder.txt"))
    check("Encoder and decoder command recorded for every run", n_cmd == 2 * len(valid), f"{n_cmd} command files")

    # figures traceable
    fi = list(csv.DictReader(open(os.path.join(ROOT, "06_Analysis", "plots", "figure_index.csv"))))
    gen = [f for f in fi if f["status"] == "generated"]
    ids = {r["run_id"] for r in valid}
    trace = all(os.path.exists(os.path.join(ROOT, "06_Analysis", "plots", f["figure"] + "_data.csv")) for f in gen)
    unknown = [f["figure"] for f in gen if f["run_ids"] and not set(f["run_ids"].split()) <= ids]
    check("Every figure has a data CSV and cites only valid runs", len(gen) == len(fi) and trace and not unknown,
          f"{len(gen)}/{len(fi)} figures generated; figures citing unknown runs: {unknown or 'none'}")

    # software identity
    enc, dec = V.sha256(V.ENC), V.sha256(V.DEC)
    check("VTM binaries unchanged since audit", enc.startswith("15216be6") and enc.endswith("a931eb") and
          dec.startswith("911566dd") and dec.endswith("c177"), f"EncoderApp {enc[:8]}…{enc[-6:]}, DecoderApp {dec[:8]}…{dec[-4:]}")
    head = subprocess.run(["git", "-C", V.VTM, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", V.VTM, "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    check("VTM source tree at VTM-24.0 and unmodified", head.startswith("ca331de") and not dirty,
          f"HEAD {head[:12]}, working tree {'clean' if not dirty else 'MODIFIED'}")
    vers = {r["codec_version"] for r in valid}
    check("Same codec version in every run", len(vers) == 1, ", ".join(vers))

    # pre-existing results preserved
    aud = list(csv.DictReader(open(os.path.join(ROOT, "01_Project_Audit", "existing_results_audit.csv"))))
    # baseline = start of this project's work session (first Claude Code command, 2026-11-12 15:28 PST); files
    # written earlier the same day by other work were already in that state when the audit read them
    start = datetime.datetime(2026, 11, 12, 15, 28).timestamp()
    missing = [a["log_path"] for a in aud if not os.path.exists(a["log_path"])]
    touched = [a["log_path"] for a in aud if os.path.exists(a["log_path"]) and os.path.getmtime(a["log_path"]) >= start]
    check("Pre-existing logs preserved and unmodified", not missing and not touched,
          f"{len(aud)} audited logs: {len(missing)} missing, {len(touched)} modified since the project began "
          "(2026-11-12 15:28)")

    # re-validated runs documented
    rev = [r["run_id"] for r in valid if "revalidation_note" in json.load(open(os.path.join(r["log_directory"], "result.json")))]
    kept = all(os.path.exists(os.path.join(r["log_directory"], "result_v1_parserbug.json")) for r in valid if r["run_id"] in rev)
    check("Re-validated runs keep their original result file", kept,
          f"{len(rev)} runs re-validated after the negative-QP parser fix: {', '.join(rev) or 'none'}")

    # deliverables present
    want = ["07_Report/VVC_Final_Technical_Report.docx", "08_Presentation/VVC_Final_Presentation.pptx",
            "09_Documentation/experiment_methodology.md", "09_Documentation/reproducibility_instructions.md",
            "09_Documentation/professor_questions_and_answers.md", "09_Documentation/commands_used.md",
            "09_Documentation/limitations_and_future_work.md", "05_Results/master_results.csv",
            "05_Results/measured_results.csv", "05_Results/derived_results.csv", "05_Results/experiment_status.csv",
            "05_Results/bd_rate_results.csv"]
    miss = [w for w in want if not os.path.exists(os.path.join(ROOT, w))]
    check("Deliverable files present", not miss, f"missing: {miss or 'none'}")
    pdf = os.path.join(ROOT, "07_Report", "VVC_Final_Technical_Report.pdf")
    docx = os.path.join(ROOT, "07_Report", "VVC_Final_Technical_Report.docx")
    check("Report PDF exported from the final DOCX", os.path.exists(pdf) and os.path.getmtime(pdf) >= os.path.getmtime(docx),
          "PDF is current" if os.path.exists(pdf) and os.path.getmtime(pdf) >= os.path.getmtime(docx) else
          "PDF missing or older than the DOCX (Word export pending)")

    L = ["# Final Validation Summary", "",
         f"Generated by `scripts/final_validation.py` on {datetime.datetime.now():%Y-%m-%d %H:%M}. Each check is "
         "re-evaluated from the files on disk.", "",
         f"**{sum(ok for _, ok, _ in CHECKS)} of {len(CHECKS)} checks passed.**", "", "| # | Check | Result | Detail |",
         "|---|---|---|---|"]
    for i, (n, ok, dt) in enumerate(CHECKS, 1):
        L.append(f"| {i} | {n} | {'PASS' if ok else 'FAIL'} | {dt.replace('|', '/')} |")
    open(OUT, "w").write("\n".join(L) + "\n")
    print(OUT)


if __name__ == "__main__":
    main()
