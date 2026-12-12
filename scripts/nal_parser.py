"""Minimal VVC (ITU-T H.266) Annex B byte-stream NAL unit parser.

NAL unit header (H.266 clause 7.3.1.2), 2 bytes:
  forbidden_zero_bit(1) nuh_reserved_zero_bit(1) nuh_layer_id(6) nal_unit_type(5) nuh_temporal_id_plus1(3)
nal_unit_type names follow H.266 Table 5. Types 0..11 are VCL, 12..31 are non-VCL.

The size reported for each NAL unit is the NAL unit itself (header + payload, including any
emulation-prevention bytes, excluding start code and trailing_zero_8bits), i.e. exactly the
bytes an RTP payloader (RFC 9328) would carry.
"""
import sys

NAL_NAMES = {0: "TRAIL_NUT", 1: "STSA_NUT", 2: "RADL_NUT", 3: "RASL_NUT", 4: "RSV_VCL_4", 5: "RSV_VCL_5",
             6: "RSV_VCL_6", 7: "IDR_W_RADL", 8: "IDR_N_LP", 9: "CRA_NUT", 10: "GDR_NUT", 11: "RSV_IRAP_11",
             12: "OPI_NUT", 13: "DCI_NUT", 14: "VPS_NUT", 15: "SPS_NUT", 16: "PPS_NUT", 17: "PREFIX_APS_NUT",
             18: "SUFFIX_APS_NUT", 19: "PH_NUT", 20: "AUD_NUT", 21: "EOS_NUT", 22: "EOB_NUT",
             23: "PREFIX_SEI_NUT", 24: "SUFFIX_SEI_NUT", 25: "FD_NUT", 26: "RSV_NVCL_26", 27: "RSV_NVCL_27",
             28: "UNSPEC_28", 29: "UNSPEC_29", 30: "UNSPEC_30", 31: "UNSPEC_31"}


def parse(path):
    data = open(path, "rb").read()
    n = len(data)
    starts = []  # (start_code_pos, nal_start)
    i = 0
    while i + 3 <= n:
        if data[i] == 0 and data[i + 1] == 0 and data[i + 2] == 1:
            sc = i - 1 if i > 0 and data[i - 1] == 0 else i
            starts.append((sc, i + 3))
            i += 3
        else:
            i += 1
    nals = []
    au = -1
    for k, (sc, s) in enumerate(starts):
        e = starts[k + 1][0] if k + 1 < len(starts) else n
        while e > s and data[e - 1] == 0:  # trailing_zero_8bits
            e -= 1
        h0, h1 = data[s], data[s + 1]
        t = h1 >> 3
        nals.append({"index": k, "offset": s, "size": e - s, "start_code_len": s - sc, "type": t,
                     "name": NAL_NAMES[t], "vcl": t <= 11, "layer_id": h0 & 0x3F, "tid": (h1 & 7) - 1,
                     "forbidden_zero": h0 >> 7})
    # access-unit grouping (VTM default configs code one slice per picture, so every VCL NAL starts a
    # new picture): prefix non-VCL units are attached to the next VCL, suffix units to the previous one.
    SUFFIX = {18, 21, 22, 24, 25}
    au, pending = -1, []
    for nal in nals:
        if nal["vcl"]:
            au += 1
            for p in pending:
                p["au"] = au
            pending = []
            nal["au"] = au
        elif nal["type"] in SUFFIX and au >= 0:
            nal["au"] = au
        else:
            pending.append(nal)
    for p in pending:
        p["au"] = max(au, 0)
    return nals, n


if __name__ == "__main__":
    nals, total = parse(sys.argv[1])
    from collections import Counter
    c = Counter(x["name"] for x in nals)
    print(f"{total} bytes, {len(nals)} NAL units, {nals[-1]['au'] + 1} access units")
    for k, v in sorted(c.items()):
        print(f"  {k:16s} {v}")
