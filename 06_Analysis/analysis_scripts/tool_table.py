"""Coding-tool enable flags per configuration, read from the 'TOOL CFG' lines VTM prints in each encoder log.
usage: tool_table.py OUT.csv CONFIG=encoder.log ..."""
import csv, re, sys
KEYS = ["MTS", "LFNST", "ISP", "MRL", "MIP", "LMChroma", "SBT", "DQ", "TransformSkip", "BDPCM", "IBC", "PLT", "JointCbCr",
        "Reshape", "SAO", "ALF", "CCALF", "Affine", "PROF", "SbTMVP", "MMVD", "SMVD", "IMV", "AffineAmvr", "BIO", "DMVR",
        "CIIP", "Geo", "Bcw", "TMVPMode", "DualITree", "HashME", "RPR", "TemporalFilter"]
out, cfgs, tools = sys.argv[1], [], {}
for a in sys.argv[2:]:
    c, log = a.split("=", 1)
    cfgs.append(c)
    txt = " ".join(l.split(":", 1)[1] for l in open(log, errors="replace") if l.startswith(("TOOL CFG", "FAST TOOL CFG")))
    d = {}
    for m in re.finditer(r"(?<!\S)([A-Za-z][A-Za-z0-9_]*):\s*([^\s(]+(?:\([^)]*\))?)", txt):
        d.setdefault(m.group(1), m.group(2))
    tools[c] = d
rows = [{"tool": k, **{c: tools[c].get(k, "n/a") for c in cfgs}} for k in KEYS]
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["tool"] + cfgs)
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['tool']:14s}", " ".join(f"{r[c]:>18s}" for c in cfgs))
