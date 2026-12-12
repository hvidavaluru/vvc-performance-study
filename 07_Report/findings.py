"""Key findings computed from the measured results — the single source of every number quoted in the Discussion and
Conclusion of the report and on the conclusion slides. Nothing here is typed in by hand: each value is derived from
05_Results/master_results.csv, bd_rate_results.csv and the 06_Analysis CSVs at build time.
"""
import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AN = os.path.join(ROOT, "06_Analysis")


def _rows(path):
    if not os.path.exists(path):
        return []
    out = []
    for r in csv.DictReader(open(path)):
        for k, v in list(r.items()):
            try:
                r[k] = float(v)
            except (TypeError, ValueError):
                pass
        out.append(r)
    return out


def compute(D):
    """D: build_report.Data (numeric master rows in D.m, BD rows in D.bd). Returns a dict; keys missing when the
    underlying data are missing."""
    F = {}
    bd = {(b["group"], b["test"]): b for b in D.bd if b["rate_definition"] == "actual_bitrate_kbps"}
    for t in ("AI", "LDP", "LDB", "RA_GOP16"):
        if ("E1_config_bitrate", t) in bd:
            F[f"bd_{t}"] = bd[("E1_config_bitrate", t)]["bd_rate_pct_Y"]
            F[f"bdp_{t}"] = bd[("E1_config_bitrate", t)]["bd_psnr_dB_Y"]
    for t in ("RR1", "RR3"):
        if ("E7_preset", t) in bd:
            F[f"bd_{t}"] = bd[("E7_preset", t)]["bd_rate_pct_Y"]
            F[f"bdp_{t}"] = bd[("E7_preset", t)]["bd_psnr_dB_Y"]
    # rate-control accuracy on the video payload (excludes the MD5 verification SEI) and on the whole file
    rc = [r for r in D.m if isinstance(r.get("target_bitrate"), float)]
    if rc:
        pay = [100 * (r["video_payload_kbps"] * 1000 / r["target_bitrate"] - 1) for r in rc]
        F["rc_n"], F["rc_pay_min"], F["rc_pay_max"] = len(rc), min(pay), max(pay)
        F["rc_file_max"] = max(r["rc_error_pct"] for r in rc)
        F["sei_kbps_min"] = min((r["actual_bitrate_kbps"] - r["video_payload_kbps"]) for r in rc)
        F["sei_kbps_max"] = max((r["actual_bitrate_kbps"] - r["video_payload_kbps"]) for r in rc)
    # E1 spread at equal target; QP chosen by rate control
    e1 = D.g("E1_config_bitrate")
    if e1:
        t2 = [r for r in e1 if r["target_bitrate"] == 2e6]
        if t2:
            F["e1_2m"] = {r["configuration"]: (r["psnr_y"], r["qp_mean"]) for r in t2}
        ai = sorted(D.g("E1_config_bitrate", configuration="AI"), key=lambda r: r["target_bitrate"])
        if ai:
            F["ai_qp_lo_rate"], F["ai_qp_hi_rate"] = ai[0]["qp_mean"], ai[-1]["qp_mean"]
            F["ai_tbr_lo"], F["ai_tbr_hi"] = ai[0]["target_bitrate"], ai[-1]["target_bitrate"]
        F["e1_cpu_pf"] = {c: sum(r["encoding_cpu_time"] for r in D.g("E1_config_bitrate", configuration=c))
                          / sum(r["frame_count"] for r in D.g("E1_config_bitrate", configuration=c))
                          for c in ("AI", "LDP", "LDB", "RA_GOP16", "RA_GOP32") if D.g("E1_config_bitrate", configuration=c)}
    # E3 GOP16 vs GOP32
    g16 = {r["target_bitrate"]: r for r in D.g("E3_gop_size", configuration="RA_GOP16")}
    g32 = {r["target_bitrate"]: r for r in D.g("E3_gop_size", configuration="RA_GOP32")}
    common = sorted(set(g16) & set(g32))
    if common:
        d = [g32[t]["psnr_y"] - g16[t]["psnr_y"] for t in common]
        F["gop_dpsnr_min"], F["gop_dpsnr_max"] = min(d), max(d)
        F["gop_cpu_ratio"] = sum(g32[t]["encoding_cpu_time"] for t in common) / sum(g16[t]["encoding_cpu_time"] for t in common)
    # E2 duration: prefix comparison
    dp = _rows(os.path.join(AN, "duration_analysis", "duration_prefix.csv"))
    if dp:
        big = [r for r in dp if r["frames"] >= 128]
        F["dur_prefix_maxdiff"] = max(abs(r["own_minus_prefix_psnr_y"]) for r in big)
        F["dur_64_maxdiff"] = max(abs(r["own_minus_prefix_psnr_y"]) for r in dp if r["frames"] == 64)
        ai = {r["frames"]: r for r in dp if r["configuration"] == "AI"}
        if 64 in ai and 500 in ai:
            F["dur_ai_64"], F["dur_ai_500"] = ai[64]["own_run_psnr_y"], ai[500]["own_run_psnr_y"]
    # rate control vs fixed QP
    rq = _rows(os.path.join(AN, "rate_control_analysis", "rc_vs_fixed_qp.csv"))
    if rq:
        F["rcq_n"] = len(rq)
        F["rcq_min"] = min(r["rc_minus_fixed_qp_dB"] for r in rq)
        F["rcq_max"] = max(r["rc_minus_fixed_qp_dB"] for r in rq)
    # E4 frame rate: 25 fps minus 50 fps Y-PSNR at equal target, and CPU ratio
    for c in ("LDB", "RA_GOP32"):
        e4 = D.g("E4_frame_rate", configuration=c)
        by = {}
        for r in e4:
            by.setdefault(r["target_bitrate"], {})[int(r["fps"])] = r
        pairs = sorted((t, v) for t, v in by.items() if 25 in v and 50 in v)
        if pairs:
            F[f"fr_{c}"] = [(t, v[25]["psnr_y"] - v[50]["psnr_y"]) for t, v in pairs]
            F[f"fr_cpu_{c}"] = sum(v[25]["encoding_cpu_time"] for _, v in pairs) / sum(v[50]["encoding_cpu_time"] for _, v in pairs)
    # E5 resolution
    e5 = D.g("E5_resolution")
    if e5:
        F["res"] = {(int(r["height"]), r["target_bitrate"]): r for r in e5}
        pf = {h: sum(r["encoding_cpu_time"] for r in e5 if int(r["height"]) == h)
              / sum(r["frame_count"] for r in e5 if int(r["height"]) == h) for h in (360, 720, 1080)}
        F["res_cpu_pf"] = pf
    # E6 content at 2 Mbps (pooled-MSE PSNR) and RA-vs-LDB gain per content
    e6 = D.g("E6_content")
    if e6:
        at = {(r["sequence"], r["configuration"]): r for r in e6 if r["target_bitrate"] == 2e6}
        F["content_2m"] = {s: {c: at[(s, c)]["psnr_y_agg"] for c in ("LDB", "RA_GOP32") if (s, c) in at}
                           for s in ("ducks_take_off", "crowd_run", "old_town_cross", "sintel_trailer")}
        vals = [v for s in F["content_2m"].values() for v in s.values()]
        F["content_spread"] = max(vals) - min(vals) if vals else None
    # E7 CPU saving (sum over the five targets)
    tot = {}
    for r in D.g("E7_preset"):
        tot[r["preset"]] = tot.get(r["preset"], 0) + r["encoding_cpu_time"]
    if "CTC" in tot:
        for p in ("RR1", "RR3"):
            if p in tot:
                F[f"save_{p}"] = 100 * (1 - tot[p] / tot["CTC"])
    # complexity: encoder/decoder CPU ratio over all runs
    q = [r["enc_dec_cpu_ratio"] for r in D.m if isinstance(r.get("enc_dec_cpu_ratio"), float)]
    if q:
        F["encdec_min"], F["encdec_max"] = min(q), max(q)
    # packetization (RA GOP32, 2 Mbps)
    pk = _rows(os.path.join(AN, "packetization_analysis", "packetization_results.csv"))
    sel = [r for r in pk if r["configuration"] == "RA_GOP32" and r["target_bitrate_kbps"] == 2000]
    if sel:
        F["pk"] = {(int(r["packet_size_limit_bytes"]), r["strategy"]): r["overhead_pct_of_nal_bytes"] for r in sel}
    # NAL structure (parameter-set repetition)
    for c in ("AI", "LDB", "RA_GOP32"):
        rr = [r for r in D.g("E1_config_bitrate", configuration=c) if r["target_bitrate"] == 2e6]
        if rr:
            p = os.path.join(rr[0]["log_directory"], "nal_units.csv")
            if os.path.exists(p):
                names = [n["name"] for n in csv.DictReader(open(p))]
                F[f"nal_{c}"] = {k: names.count(k) for k in ("SPS_NUT", "PPS_NUT", "IDR_N_LP", "CRA_NUT", "RASL_NUT")}
    return F
