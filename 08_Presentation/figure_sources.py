"""Where every figure and diagram comes from — one table used by the slides, the IEEE report and the supplement.

IEEE-style credits: "Adapted from [n, Fig. x]" for a redrawn published figure, "Based on [n, Sec. y]" for a diagram
drawn from a publication's description, "This work" for the author's own measurements. All diagrams were drawn by
the author (08_Presentation/diagrams.py); section numbers were checked against the paper texts in
08_Presentation/theory_sources/. Reference numbers follow 07_Report/report_text.REFERENCES:
[2] Bross et al. 2021, [3] Wang et al. 2021, [7] VTM software, [8] JVET common test conditions,
[10] Li et al. 2014, [11] RFC 9328, [13] Xiph.org test media, [15] IP/UDP/RTP RFCs.
"""

DIAGRAMS = {
    "hybrid_encoder.png": "Adapted from [2, Fig. 4]",
    "sampling_420.png": "Based on [2, Sec. II-B]",
    "partition_qtmtt.png": "Based on [2, Sec. II-B.1]",
    "intra_modes.png": "Based on [2, Sec. II-B.2]",
    "filter_chain.png": "Based on [2, Sec. II-B.6]",
    "rate_control.png": "Based on [10]",
    "nal_structure.png": "Based on [3, Sec. II-B and Fig. 3]",
    "nal_simple.png": "Based on [3, Sec. II-B]; sizes measured in this work",
    "prediction_structures.png": "Based on [7], [8] and [2, Sec. III-B]",
    "struct_": "Based on [7], [8] and [2, Sec. III-B]",
    "structures.png": "Based on [7], [8] and [2, Sec. III-B]",
    "tool_": "Based on [2, Sec. II-B]",
    "tools.png": "Based on [2, Sec. II-B]",
    "cra_row.png": "Based on [3, Secs. II-C and V]",
    "cra_rasl.png": "Based on [3, Secs. II-C and V]",
    "random_access.png": "Based on [3, Secs. II-C, II-I and V]",
    "frame_field_simple.png": "Based on [2, Sec. II-B] and [3, Sec. XII]",
    "frame_field.png": "Based on [2, Sec. II-B] and [3, Sec. XII]; frame from [13]",
    "packet_anatomy.png": "Based on [11] and [15]",
    "packet_split.png": "Based on [11] and [15]",
}


def source(fname):
    """IEEE-style credit for an image file name (no trailing period)."""
    for key, txt in DIAGRAMS.items():
        if fname == key or (key.endswith("_") and fname.startswith(key)):
            return txt
    if fname.startswith("gop_"):
        return "From VTM encoder logs (this work)"
    if fname == "packet_bars.png":
        return "This work (measured; packetized per [11])"
    if fname.startswith("fig") and fname.endswith(".png"):
        return "This work (measured with VTM 24.0)"
    if fname.startswith("compare_"):
        return "This work (frame of Ducks Take Off [13], coded with VTM 24.0)"
    if fname == "dataset_originals.mp4":
        return "Xiph.org test sequences [13] (Sintel © Blender Foundation)"
    if fname.endswith(".mp4"):
        return "This work (VTM 24.0 encodes of Xiph.org sequences [13])"
    return "This work"
