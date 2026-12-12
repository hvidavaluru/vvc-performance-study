"""Transport-layer packetization analysis of measured VTM bitstreams (separate from encoding).

Model (stated assumptions, not VTM parameters):
  * Transport: RTP/UDP/IPv4 with fixed headers RTP 12 + UDP 8 + IPv4 20 = 40 bytes per packet
    (no RTP header extensions, no IP options, no SRTP, no link-layer framing counted).
  * "Packet size" S = maximum total IP packet size (MTU-style limit) in bytes.
    Maximum RTP payload = S - 40.  S in {512, 1000, 1200, 1400, 1500}.
  * Payload format: RFC 9328 (RTP payload format for VVC).
      - Single NAL unit packet: payload = the NAL unit (its 2-byte NAL header included).
      - Fragmentation Unit (FU): payload = 2-byte payload header + 1-byte FU header + fragment of the
        NAL unit payload; the original 2-byte NAL header is not repeated (it is conveyed by the headers).
      - Aggregation Packet (AP, strategy "AP"): 2-byte payload header, then per NAL a 2-byte size field
        + the NAL unit. Only NAL units of the same access unit are aggregated (same RTP timestamp).
  * Annex B start codes are not transmitted (RTP carries NAL units, not the byte stream).
  * Two strategies: "SNU+FU" (no aggregation) and "AP+FU" (greedy aggregation of consecutive small NALs).
Packet size has no influence on the coded video, its PSNR or the VTM bitstream; it changes only
transport overhead and packet counts.
"""
import csv
import glob
import json
import os
import sys

HDR = 40
SIZES = [512, 1000, 1200, 1400, 1500]


def packetize_snu(nals, S):
    """Single NAL unit packets, FU fragmentation for NAL units larger than the payload limit."""
    P = S - HDR
    pkts, frag = [], 0
    for n in nals:
        size = int(n["size"])
        if size <= P:
            pkts.append(size)
            continue
        frag += 1
        body = size - 2
        while body > 0:
            take = min(P - 3, body)
            pkts.append(take + 3)
            body -= take
    return pkts, frag


def packetize_ap(nals, S):
    """Exact AP accounting: an AP holding a single NAL is replaced by a single NAL unit packet."""
    P = S - HDR
    pkts, frag = [], 0
    group = []

    def flush():
        if not group:
            return
        if len(group) == 1:
            pkts.append(group[0])
        else:
            pkts.append(2 + sum(2 + g for g in group))
        group.clear()

    cur_au = None
    for n in nals:
        size, au = int(n["size"]), int(n["au"])
        if size > P:
            flush()
            frag += 1
            body = size - 2
            while body > 0:
                take = min(P - 3, body)
                pkts.append(take + 3)
                body -= take
            continue
        if group and (au != cur_au or 2 + sum(2 + g for g in group) + 2 + size > P):
            flush()
        group.append(size)
        cur_au = au
    flush()
    return pkts, frag


def analyse(run_dir):
    res = json.load(open(os.path.join(run_dir, "result.json")))
    nals = list(csv.DictReader(open(os.path.join(run_dir, "nal_units.csv"))))
    nal_bytes = sum(int(n["size"]) for n in nals)
    rows = []
    for S in SIZES:
        for strat in ("SNU+FU", "AP+FU"):
            pk, frag = packetize_snu(nals, S) if strat == "SNU+FU" else packetize_ap(nals, S)
            payload = sum(pk)
            total = payload + HDR * len(pk)
            rows.append({"run_id": res["run_id"], "configuration": res["configuration"], "qp": res["qp"],
                         "target_bitrate_kbps": float(res["target_bitrate"]) / 1000 if res.get("target_bitrate") not in ("", None) else "",
                         "sequence": res["sequence"], "width": res["width"], "height": res["height"],
                         "frame_count": res["frame_count"], "fps": res["fps"],
                         "packet_size_limit_bytes": S, "max_rtp_payload_bytes": S - HDR, "strategy": strat,
                         "nal_units": len(nals), "nal_bytes": nal_bytes,
                         "annexb_file_bytes": res["bitstream_size_bytes"], "packets": len(pk),
                         "fragmented_nal_units": frag, "max_packet_payload_bytes": max(pk),
                         "mean_packet_payload_bytes": payload / len(pk),
                         "mean_packet_utilization": (payload + HDR * len(pk)) / (len(pk) * S),
                         "rtp_payload_bytes": payload,
                         "payload_format_overhead_bytes": payload - nal_bytes,
                         "header_overhead_bytes": HDR * len(pk), "total_transmitted_bytes": total,
                         "overhead_pct_of_nal_bytes": 100.0 * (total - nal_bytes) / nal_bytes,
                         "transmitted_kbps": total * 8 / (int(res["frame_count"]) / float(res["fps"])) / 1000})
    return rows


if __name__ == "__main__":
    out, runs = sys.argv[1], sys.argv[2:]
    allrows = []
    for r in runs:
        allrows += analyse(r)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(allrows[0].keys()))
        w.writeheader()
        w.writerows(allrows)
    print(out, len(allrows))
