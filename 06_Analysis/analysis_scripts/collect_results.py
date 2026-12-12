#!/usr/bin/env python3
"""Collect per-run artefacts into the 05_Results CSV files.

Sources (all produced by scripts/run_matrix.py): result.json, frames.csv, nal_units.csv per run.
Outputs:
  master_results.csv   one row per completed run: measured + derived columns
  measured_results.csv only quantities read directly from files/logs/timers
  derived_results.csv  quantities calculated from measurements (formulas in column docs below)
  experiment_status.csv every manifest run with its status (VALID / INVALID / IN_PROGRESS / NOT_STARTED)
No value in these files is typed in by hand.
"""
import csv
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import vvc_lib as V  # noqa: E402

EXP = os.environ.get("VVC_EXP_ROOT", os.path.join(ROOT, "04_Experiments"))
RES = os.environ.get("VVC_RES_DIR", os.path.join(ROOT, "05_Results"))
MANIFEST = os.environ.get("VVC_MANIFEST", os.path.join(ROOT, "03_Configurations", "experiment_manifest.csv"))

ID_COLS = ["run_id", "groups", "sequence", "content_category", "width", "height", "fps", "frame_count", "duration_s",
           "bit_depth", "chroma_format", "codec_version", "configuration", "preset", "gop_size", "qp",
           "rate_control_mode", "target_bitrate"]
MEASURED = ["bitstream_size_bytes", "encoding_wall_time", "encoding_cpu_time", "decoding_wall_time",
            "decoding_cpu_time", "encoder_maxrss_bytes", "psnr_y", "psnr_u", "psnr_v", "psnr_yuv",
            "psnr_y_agg", "psnr_u_agg", "psnr_v_agg", "psnr_yuv_avg", "vtm_psnr_y", "vtm_psnr_u", "vtm_psnr_v",
            "vtm_psnr_yuv", "vtm_bitrate_kbps", "encoded_frame_count", "decoded_frame_count", "hash_ok",
            "decoder_hash_status", "recon_identical", "validation_status", "nal_total", "nal_vcl", "nal_nonvcl",
            "nal_bytes_vcl", "nal_bytes_nonvcl", "hash_sei_bytes", "qp_mean", "qp_min", "qp_max",
            "intra_pictures", "encoder_start", "encoder_end", "log_directory"]
DERIVED = ["actual_bitrate_kbps", "video_payload_kbps", "hash_sei_overhead_pct", "rc_error_pct", "bitstream_size_mb",
           "raw_size_bytes", "compression_ratio", "bits_per_pixel", "enc_cpu_s_per_frame", "enc_fps",
           "dec_fps", "enc_dec_cpu_ratio", "delta_psnr_y_vs_vtm", "bitrate_rel_diff_vs_vtm", "psnr_yuv_ctc611",
           "enc_cpu_wall_ratio", "timing_contended"]


def load_run(d):
    r = json.load(open(os.path.join(d, "result.json")))
    if r.get("validation_status") != "VALID":
        return r
    frames = list(csv.DictReader(open(os.path.join(d, "frames.csv"))))
    qps = [int(f["qp"]) for f in frames]
    r.update(qp_mean=statistics.mean(qps), qp_min=min(qps), qp_max=max(qps),
             intra_pictures=sum(1 for f in frames if f["slice_type"] == "I"))
    nals = list(csv.DictReader(open(os.path.join(d, "nal_units.csv"))))
    # decoded-picture-hash SEI (suffix SEI) incl. its Annex B start code: a verification aid, not video data
    sei = sum(int(n["size"]) + int(n["start_code_len"]) for n in nals if n["name"] == "SUFFIX_SEI_NUT")
    n, fps = int(r["frame_count"]), float(r["fps"])
    dur = n / fps
    r["hash_sei_bytes"] = sei
    r["video_payload_kbps"] = (r["bitstream_size_bytes"] - sei) * 8 / dur / 1000
    r["hash_sei_overhead_pct"] = 100.0 * sei / r["bitstream_size_bytes"]
    tb = r.get("target_bitrate")
    r["rc_error_pct"] = 100.0 * (r["actual_bitrate_kbps"] * 1000 / float(tb) - 1) if tb not in ("", None) else ""
    r["enc_cpu_s_per_frame"] = r["encoding_cpu_time"] / n
    r["enc_fps"] = n / r["encoding_wall_time"]
    r["dec_fps"] = n / r["decoding_wall_time"]
    r["enc_dec_cpu_ratio"] = r["encoding_cpu_time"] / max(r["decoding_cpu_time"], 1e-6)
    # single-threaded encoder: CPU/wall well below 1 means it waited for a core (other load on the machine), so its
    # wall time is not a clean complexity measure; CPU time is used for all complexity comparisons
    r["enc_cpu_wall_ratio"] = r["encoding_cpu_time"] / r["encoding_wall_time"]
    r["timing_contended"] = r["enc_cpu_wall_ratio"] < 0.85
    return r


def main():
    manifest = V.read_csv(MANIFEST)
    rows, status = [], []
    for m in manifest:
        d = os.path.join(EXP, m["configuration"], m["run_id"])
        st, note = "NOT_STARTED", ""
        rj, ce = os.path.join(d, "result.json"), os.path.join(d, "cmd_encoder.txt")
        stale = os.path.exists(rj) and os.path.exists(ce) and os.path.getmtime(rj) < os.path.getmtime(ce)
        if os.path.exists(rj) and not stale:
            r = load_run(d)
            st = r.get("validation_status", "UNKNOWN")
            if st == "ENCODER_FAILED" and isinstance(r.get("encoder_rc"), int) and r["encoder_rc"] < 0:
                st = "INTERRUPTED_PENDING_RERUN"   # killed by a signal (deliberate restart), queued again
            if st == "VALID":
                r["groups"] = m["groups"]  # manifest is authoritative for group membership
                rows.append(r)
            else:
                note = json.dumps(r.get("validation_checks", {}))
        elif os.path.exists(os.path.join(d, "runner_error.txt")):
            st = "RUNNER_ERROR"
        elif os.path.exists(os.path.join(d, "encoder.log")):
            st = "IN_PROGRESS_OR_INTERRUPTED"
        status.append({**{k: m[k] for k in ("run_id", "groups", "priority", "configuration", "sequence",
                                              "frame_count", "rate_control_mode", "target_bitrate", "qp")},
                       "status": st, "note": note, "run_directory": d})
    V.write_csv(os.path.join(RES, "experiment_status.csv"), status)
    if rows:
        V.write_csv(os.path.join(RES, "master_results.csv"), rows, ID_COLS + MEASURED + DERIVED)
        V.write_csv(os.path.join(RES, "measured_results.csv"), rows, ID_COLS + MEASURED)
        V.write_csv(os.path.join(RES, "derived_results.csv"), rows, ID_COLS + DERIVED)
    from collections import Counter
    print(f"{len(rows)} valid runs; status: {dict(Counter(s['status'] for s in status))}")


if __name__ == "__main__":
    main()
