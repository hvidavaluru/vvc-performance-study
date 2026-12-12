#!/usr/bin/env python3
"""Execute VTM 24.0 encode/decode runs listed in an experiment manifest CSV.

Usage: run_matrix.py MANIFEST.csv [--workers N] [--only RUN_ID,...] [--groups G1,G2]

Each run writes into 04_Experiments/<config>/<run_id>/ :
  cmd_encoder.txt / cmd_decoder.txt  exact commands
  encoder.log(.time) / decoder.log(.time)  raw VTM logs + /usr/bin/time -l output
  bitstream.bin  enc_recon.yuv  dec_output.yuv
  frames.csv  per-picture VTM log data + independent PSNR
  nal_units.csv  every NAL unit of the bitstream
  result.json  everything measured for the run (written last; its presence marks the run complete)
Runs that already have a valid result.json are skipped, so the script is resumable.
"""
import argparse
import datetime
import filecmp
import os
import shlex
import sys
import traceback
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vvc_lib as V  # noqa: E402
import nal_parser  # noqa: E402

EXP_ROOT = os.environ.get("VVC_EXP_ROOT", os.path.join(V.ROOT, "04_Experiments"))


def run_dir(row):
    return os.path.join(EXP_ROOT, row["configuration"], row["run_id"])


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def execute(row):
    d = run_dir(row)
    os.makedirs(d, exist_ok=True)
    for stale in ("result.json", "runner_error.txt"):   # results of an earlier, interrupted attempt
        if os.path.exists(os.path.join(d, stale)):
            os.remove(os.path.join(d, stale))
    w, h, n, fps = int(row["width"]), int(row["height"]), int(row["frame_count"]), float(row["fps"])
    start = int(row.get("start_frame") or 0)
    binf, rec, dec = (os.path.join(d, x) for x in ("bitstream.bin", "enc_recon.yuv", "dec_output.yuv"))
    enc_cmd = [V.ENC, "-c", os.path.join(V.CFG_DIR, row["cfg_file"]), "-i", row["yuv_path"],
               "-wdt", str(w), "-hgt", str(h), "-fr", row["fps"], "-f", str(n), "-fs", str(start),
               "-q", row["qp"], "--InputBitDepth=8", "--OutputBitDepth=8", "--InputChromaFormat=420",
               "--SEIDecodedPictureHash=1", "-b", binf, "-o", rec] + shlex.split(row.get("extra_args") or "")
    dec_cmd = [V.DEC, "-b", binf, "-o", dec, "-d", "8", "--SEIDecodedPictureHash=1"]
    open(os.path.join(d, "cmd_encoder.txt"), "w").write(shlex.join(enc_cmd) + "\n")
    open(os.path.join(d, "cmd_decoder.txt"), "w").write(shlex.join(dec_cmd) + "\n")

    res = dict(row)
    res["encoder_start"] = now()
    te = V.timed(enc_cmd, os.path.join(d, "encoder.log"))
    res["encoder_end"] = now()
    res.update(encoder_rc=te["rc"], encoding_wall_time=te["wall"], encoding_cpu_time=te["user"] + te["sys"],
               encoding_user_time=te["user"], encoder_maxrss_bytes=te["maxrss_bytes"])
    if te["rc"] != 0 or not os.path.exists(binf):
        res["validation_status"] = "ENCODER_FAILED"
        V.dump_json(os.path.join(d, "result.json"), res)
        return res

    res["decoder_start"] = now()
    td = V.timed(dec_cmd, os.path.join(d, "decoder.log"))
    res["decoder_end"] = now()
    res.update(decoder_rc=td["rc"], decoding_wall_time=td["wall"], decoding_cpu_time=td["user"] + td["sys"],
               decoder_maxrss_bytes=td["maxrss_bytes"])

    enc = V.parse_encoder_log(os.path.join(d, "encoder.log"))
    dl = V.parse_decoder_log(os.path.join(d, "decoder.log"))
    size = os.path.getsize(binf)
    dur = n / fps
    fb = V.frame_bytes(w, h)
    res.update(bitstream_size_bytes=size, bitstream_size_mb=size / 1e6, duration_s=dur,
               actual_bitrate_kbps=size * 8 / dur / 1000.0, raw_size_bytes=fb * n,
               compression_ratio=fb * n / size, bits_per_pixel=size * 8 / (w * h * n),
               decoded_frame_count=dl["decoded_pictures"], hash_ok=dl["hash_ok"], hash_bad=dl["hash_bad"],
               encoded_frame_count=len(enc["frames"]),
               **{k: v for k, v in enc.items() if k != "frames"})
    res["decoder_hash_status"] = "PASS" if (dl["hash_ok"] == n and dl["hash_bad"] == 0) else \
        f"FAIL(ok={dl['hash_ok']},bad={dl['hash_bad']})"
    dec_ok = os.path.exists(dec) and os.path.getsize(dec) == fb * n
    res["recon_identical"] = bool(dec_ok and filecmp.cmp(rec, dec, shallow=False))
    res["enc_recon_sha256"] = V.sha256(rec) if os.path.exists(rec) else ""
    res["dec_output_sha256"] = V.sha256(dec) if os.path.exists(dec) else ""

    checks = [td["rc"] == 0, dec_ok, res["decoder_hash_status"] == "PASS", res["recon_identical"],
              len(enc["frames"]) == n, dl["decoded_pictures"] == n]
    if dec_ok:
        ps, per = V.compute_psnr(row["yuv_path"], start, dec, w, h, n)
        res.update(ps)
        res["psnr_y"], res["psnr_u"], res["psnr_v"] = ps["psnr_y_avg"], ps["psnr_u_avg"], ps["psnr_v_avg"]
        res["psnr_yuv"] = ps["psnr_yuv_agg"]
        # per-picture table: VTM log (coding order) joined with independent PSNR (display order)
        by_poc = {p["frame"]: p for p in per}
        rows = []
        for f in enc["frames"]:
            ind = by_poc.get(f["poc"], {})
            rows.append({**{k: f[k] for k in ("coding_index", "poc", "tid", "nal_type", "slice_type", "qp", "bits")},
                         "L0": " ".join(f["L0"]), "L1": " ".join(f["L1"]),
                         "vtm_psnr_y": f["psnr_y"], "vtm_psnr_u": f["psnr_u"], "vtm_psnr_v": f["psnr_v"],
                         "ind_psnr_y": ind.get("psnr_y"), "ind_psnr_u": ind.get("psnr_u"),
                         "ind_psnr_v": ind.get("psnr_v")})
        V.write_csv(os.path.join(d, "frames.csv"), rows)
        res["delta_psnr_y_vs_vtm"] = res["psnr_y"] - enc.get("vtm_psnr_y", float("nan"))
        res["bitrate_rel_diff_vs_vtm"] = res["actual_bitrate_kbps"] / enc.get("vtm_bitrate_kbps", float("nan")) - 1

    nals, _ = nal_parser.parse(binf)
    V.write_csv(os.path.join(d, "nal_units.csv"), nals)
    c = Counter(x["name"] for x in nals)
    res["nal_total"] = len(nals)
    res["nal_vcl"] = sum(1 for x in nals if x["vcl"])
    res["nal_nonvcl"] = len(nals) - res["nal_vcl"]
    res["nal_counts"] = dict(c)
    res["nal_bytes_vcl"] = sum(x["size"] for x in nals if x["vcl"])
    res["nal_bytes_nonvcl"] = sum(x["size"] for x in nals if not x["vcl"])
    res["slice_types"] = dict(Counter(f["slice_type"] for f in enc["frames"]))
    res["validation_status"] = "VALID" if all(checks) else "INVALID"
    res["validation_checks"] = dict(zip(["decoder_rc0", "dec_size", "hash", "rec_eq_dec", "enc_frames", "dec_frames"],
                                        checks))
    res["log_directory"] = d
    V.dump_json(os.path.join(d, "result.json"), res)
    return res


def done(row):
    p = os.path.join(run_dir(row), "result.json")
    if not os.path.exists(p):
        return False
    import json
    return json.load(open(p)).get("validation_status") == "VALID"


def safe_execute(row):
    try:
        return execute(row)
    except Exception:
        tb = traceback.format_exc()
        os.makedirs(run_dir(row), exist_ok=True)
        open(os.path.join(run_dir(row), "runner_error.txt"), "w").write(tb)
        return {"run_id": row["run_id"], "validation_status": "RUNNER_ERROR", "error": tb}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", default="")
    ap.add_argument("--groups", default="")
    a = ap.parse_args()
    rows = V.read_csv(a.manifest)
    if a.only:
        keep = set(a.only.split(","))
        rows = [r for r in rows if r["run_id"] in keep]
    if a.groups:
        g = set(a.groups.split(","))
        rows = [r for r in rows if g & set(r["groups"].split(";"))]
    todo = [r for r in rows if not done(r)]
    # highest-priority group first; within a priority, longest jobs first so the pool drains evenly
    todo.sort(key=lambda r: (int(r.get("priority") or 9), -float(r.get("est_cpu_s") or 0)))
    print(f"{now()} {len(rows)} selected, {len(rows) - len(todo)} already valid, {len(todo)} to run", flush=True)
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(safe_execute, r): r for r in todo}
        for f in as_completed(futs):
            r = f.result()
            print(f"{now()} {r['run_id']:40s} {r.get('validation_status')} "
                  f"enc={r.get('encoding_wall_time', float('nan')):.1f}s "
                  f"kbps={r.get('actual_bitrate_kbps', float('nan')):.2f} Y={r.get('psnr_y', float('nan')):.3f}",
                  flush=True)


if __name__ == "__main__":
    main()
