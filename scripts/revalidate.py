#!/usr/bin/env python3
"""Re-validate finished runs that failed ONLY the encoder-picture-count check because of the log-parser bug
fixed on 2026-11-16 (POC_RE did not accept negative QPs, so pictures coded with QP < 0 were not counted).

Nothing is re-encoded or re-decoded. For each run directory given:
  * the run must have failed exactly one check, 'enc_frames' (decoder exit 0, decoded size, MD5 hash of every
    picture and encoder-recon == decoder-output must already have passed), else it is skipped;
  * the original result.json and frames.csv are kept as result_v1_parserbug.json / frames_v1_parserbug.csv;
  * encoder.log is re-parsed with the fixed parser, frames.csv is rebuilt (independent per-picture PSNR is
    recomputed from the stored decoder output) and the picture-count check is re-evaluated.

usage: python3 scripts/revalidate.py <run_dir> [<run_dir> ...]
"""
import json
import os
import shutil
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vvc_lib as V  # noqa: E402


def revalidate(d):
    p = os.path.join(d, "result.json")
    if not os.path.exists(p):
        return "skip (no result.json: not finished)"
    res = json.load(open(p))
    chk = res.get("validation_checks", {})
    failed = [k for k, v in chk.items() if not v]
    if res.get("validation_status") != "INVALID" or failed != ["enc_frames"]:
        return f"skip ({res.get('validation_status')}, failed={failed})"
    n = int(res["frame_count"])
    w, h, start = int(res["width"]), int(res["height"]), int(res.get("start_frame") or 0)
    enc = V.parse_encoder_log(os.path.join(d, "encoder.log"))
    if len(enc["frames"]) != n:
        return f"still {len(enc['frames'])}/{n} pictures parsed - left INVALID"
    shutil.copy2(p, os.path.join(d, "result_v1_parserbug.json"))
    if os.path.exists(os.path.join(d, "frames.csv")):
        shutil.copy2(os.path.join(d, "frames.csv"), os.path.join(d, "frames_v1_parserbug.csv"))
    _, per = V.compute_psnr(res["yuv_path"], start, os.path.join(d, "dec_output.yuv"), w, h, n)
    by_poc = {q["frame"]: q for q in per}
    rows = []
    for f in enc["frames"]:
        ind = by_poc.get(f["poc"], {})
        rows.append({**{k: f[k] for k in ("coding_index", "poc", "tid", "nal_type", "slice_type", "qp", "bits")},
                     "L0": " ".join(f["L0"]), "L1": " ".join(f["L1"]),
                     "vtm_psnr_y": f["psnr_y"], "vtm_psnr_u": f["psnr_u"], "vtm_psnr_v": f["psnr_v"],
                     "ind_psnr_y": ind.get("psnr_y"), "ind_psnr_u": ind.get("psnr_u"), "ind_psnr_v": ind.get("psnr_v")})
    V.write_csv(os.path.join(d, "frames.csv"), rows)
    res["encoded_frame_count"] = len(enc["frames"])
    res["slice_types"] = dict(Counter(f["slice_type"] for f in enc["frames"]))
    chk["enc_frames"] = True
    res["validation_checks"] = chk
    res["validation_status"] = "VALID" if all(chk.values()) else "INVALID"
    res["revalidation_note"] = ("2026-11-16: encoder.log re-parsed with negative-QP-aware parser; no re-encode. "
                                "Original: result_v1_parserbug.json")
    V.dump_json(p, res)
    return res["validation_status"]


if __name__ == "__main__":
    for d in sys.argv[1:]:
        print(os.path.basename(d.rstrip("/")), revalidate(d))
