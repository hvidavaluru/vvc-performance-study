"""Check that every acronym visible on a main slide is spelled out on that same slide."""
import re
import sys
from pptx import Presentation

FULL = {
    "VVC": "Versatile Video Coding", "HEVC": "High Efficiency Video Coding", "AVC": "Advanced Video Coding",
    "VTM": "VVC Test Model", "CABAC": "Context-Adaptive Binary Arithmetic Coding", "QP": "quantization parameter",
    "GOP": "group of pictures", "PSNR": "peak signal-to-noise ratio", "NAL": "network abstraction layer",
    "SPS": "sequence parameter set", "PPS": "picture parameter set", "APS": "adaptation parameter set",
    "VPS": "video parameter set", "SEI": "supplemental enhancement information", "VUI": "video usability information",
    "IDR": "instantaneous decoder refresh", "CRA": "clean random access", "RASL": "random access skipped leading",
    "DMVR": "decoder-side motion vector refinement", "BDOF": "bi-directional optical flow",
    "RDO": "rate-distortion optimisation", "SI": "spatial information", "TI": "temporal information",
    "MIP": "Matrix-based Intra Prediction", "LFNST": "Low-Frequency Non-Separable Transform",
    "ISP": "Intra Sub-Partitions", "MRL": "Multiple Reference Lines", "SMVD": "Symmetric Motion Vector Difference",
    "GPM": "Geometric Partitioning Mode", "BCW": "Bi-prediction with", "CIIP": "Combined Inter/Intra Prediction",
    "ALF": "Adaptive Loop Filter", "LMCS": "Luma Mapping with Chroma Scaling", "MTS": "Multiple Transform Selection",
    "CCLM": "Cross-Component Linear Model", "SAO": "Sample Adaptive Offset", "DCT": "Discrete Cosine Transform",
    "DST": "Discrete Sine Transform", "CTU": "coding tree unit", "AV1": "AOMedia Video 1",
    "VMAF": "Video Multimethod Assessment Fusion", "VVenC": "Versatile Video Encoder", "EE": "Electrical Engineering", "FIELD": "field", "JVET": "Joint Video Experts Team",
    "ITU-T": "International Telecommunication Union", "ISO": "International Organization for Standardization",
    "IEC": "International Electrotechnical Commission", "PH": "picture header", "VCL": "video coding layer",
    "RTP": "Real-time Transport Protocol", "UDP": "User Datagram Protocol", "MTU": "maximum transmission unit",
    "CPU": "processor", "HDR": "high dynamic range", "MD5": "checksum", "FPS": "pictures per second",
}
IGNORE = {"I", "P", "B", "TV", "HD", "MB", "OK", "H", "II", "III", "IV"}


def check(path, upto=None):
    p = Presentation(path)
    bad = {}
    for i, sl in enumerate(p.slides, 1):
        t = [sh.text_frame.text for sh in sl.shapes if sh.name == "title"]
        if t and t[0] == "Backup slides":
            break
        txt = " ".join(sh.text_frame.text for sh in sl.shapes if sh.has_text_frame and sh.name != "slide_number")
        txt += " " + " ".join(c.text for sh in sl.shapes if sh.has_table for r in sh.table.rows for c in r.cells)
        txt = re.sub(r"Source:.*", "", txt)
        low = txt.lower()
        miss = []
        for ac in sorted(set(re.findall(r"\b(?:[A-Z][A-Za-z0-9]*[A-Z0-9]|[A-Z]{2,})(?:-[A-Z0-9]+)?\b", txt))):
            key = re.sub(r"\d+$", "", ac) if ac not in FULL else ac
            if ac in IGNORE or key in IGNORE:
                continue
            full = FULL.get(ac) or FULL.get(key)
            if full is None:
                miss.append(ac + "(?)")
            elif full.lower() not in low:
                miss.append(ac)
        if miss:
            bad[i] = (t[0] if t else "", miss)
    return bad


if __name__ == "__main__":
    for k, (t, m) in check(sys.argv[1] if len(sys.argv) > 1 else "VVC_Final_Presentation.pptx").items():
        print(k, t[:45], m)
