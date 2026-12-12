"""Read-only audit of pre-existing experiment artefacts (nothing outside 01_Project_Audit is written)."""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vvc_lib as V  # noqa: E402

H = os.path.expanduser("~")
LOG_GLOBS = [f"{H}/VVC_Project/experiments/**/*.log", f"{H}/vtm-capstone/results/**/*.log",
             f"{H}/VVC_Project/sequences/*.log"]


def param(txt, name):
    m = re.search(rf"^{name}\s*:\s*(.+)$", txt, re.M)
    return m.group(1).strip() if m else ""


rows = []
for g in LOG_GLOBS:
    for log in sorted(glob.glob(g, recursive=True)):
        txt = open(log, errors="replace").read()
        base = os.path.basename(log)
        is_dec = "Decoder Version" in txt or base.startswith("dec")
        r = {"log_path": log, "kind": "decoder" if is_dec else "encoder",
             "vtm_version": (re.search(r"VTM (?:Encoder|Decoder) Version ([\d.]+)", txt) or [None, ""])[1]}
        if is_dec:
            d = V.parse_decoder_log(log)
            r.update(frames=d["decoded_pictures"], hash_ok=d["hash_ok"], hash_bad=d["hash_bad"],
                     decode_time_s=d["vtm_dec_time"])
            r["verifiable"] = "hash PASS" if d["hash_ok"] == d["decoded_pictures"] > 0 and not d["hash_bad"] else \
                ("no hash SEI" if d["hash_ok"] == 0 else "hash FAIL")
        else:
            e = V.parse_encoder_log(log)
            r.update(input_file=param(txt, "Input          File"), bitstream_file=param(txt, "Bitstream      File"),
                     resolution=param(txt, "Real     Format"), frame_rate=param(txt, "Frame/Field rate") or "",
                     frames=e.get("vtm_frames", ""), gop_size=param(txt, "GOP size"),
                     intra_period=param(txt, "Intra period"), qp=param(txt, "QP"),
                     rate_control=param(txt, "RateControl"), target_bitrate=param(txt, "TargetBitrate"),
                     temporal_subsample=param(txt, "Temporal subsample ratio") or "",
                     vtm_bitrate_kbps=e.get("vtm_bitrate_kbps", ""), vtm_psnr_y=e.get("vtm_psnr_y", ""),
                     vtm_psnr_yuv=e.get("vtm_psnr_yuv", ""), enc_user_s=e.get("vtm_time_user", ""),
                     enc_elapsed_s=e.get("vtm_time_elapsed", ""), bytes_written_log=e.get("vtm_bytes_written", ""))
            stem = re.sub(r"^enc_", "", base[:-4]).replace(".enc", "")
            binp = os.path.join(os.path.dirname(log), stem + ".bin")
            if os.path.exists(binp):
                r["bin_on_disk_bytes"] = os.path.getsize(binp)
            elif r["bitstream_file"] and os.path.exists(r["bitstream_file"]):
                r["bin_on_disk_bytes"] = os.path.getsize(r["bitstream_file"])
            else:
                r["bin_on_disk_bytes"] = "MISSING"
            complete = "Total Time" in txt and e.get("vtm_frames")
            r["verifiable"] = "complete log" if complete else "INCOMPLETE/FAILED log"
            if isinstance(r["bin_on_disk_bytes"], int) and e.get("vtm_frames"):
                m = re.search(r"(\d+)Mbps", base)
                r["rate_control"] = "RC target %s Mbps (from filename)" % m.group(1) if m else "fixed QP (from filename)"
                fps = 30.0 if "vtm_study_cif" in log or "capstone" in log else 50.0
                r["frame_rate"] = fps
                r["bitrate_from_bin_kbps"] = r["bin_on_disk_bytes"] * 8 / (e["vtm_frames"] / fps) / 1000
                r["bitrate_check"] = "MATCH" if abs(r["bitrate_from_bin_kbps"] / e["vtm_bitrate_kbps"] - 1) < 0.002 else "DIFF"
        rows.append(r)

fields = ["log_path", "kind", "vtm_version", "input_file", "bitstream_file", "resolution", "frame_rate", "frames",
          "gop_size", "intra_period", "qp", "rate_control", "target_bitrate", "temporal_subsample",
          "vtm_bitrate_kbps", "vtm_psnr_y", "vtm_psnr_yuv", "enc_user_s", "enc_elapsed_s", "bytes_written_log",
          "bin_on_disk_bytes", "bitrate_from_bin_kbps", "bitrate_check", "hash_ok", "hash_bad", "decode_time_s", "verifiable"]
out = os.path.join(V.ROOT, "01_Project_Audit", "existing_results_audit.csv")
V.write_csv(out, rows, fields)
print(out, len(rows))
