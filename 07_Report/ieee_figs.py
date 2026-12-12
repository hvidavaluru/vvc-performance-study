"""Composite figures for the IEEE-format report (built from the presentation illustrations)."""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DG = os.path.join(os.path.dirname(HERE), "08_Presentation", "presentation_assets", "diagrams")
OUT = os.path.join(HERE, "ieee_figures")
FONT = "/System/Library/Fonts/Supplemental/Times New Roman.ttf"


def grid(files, labels, cols, name, cell_w=900, pad=24):
    ims = [Image.open(os.path.join(DG, f)).convert("RGB") for f in files]
    ims = [im.resize((cell_w, int(im.height * cell_w / im.width))) for im in ims]
    font = ImageFont.truetype(FONT, 40)
    rows = (len(ims) + cols - 1) // cols
    row_h = [max(im.height for im in ims[r * cols:(r + 1) * cols]) + 60 for r in range(rows)]
    W = cols * cell_w + (cols + 1) * pad
    H = sum(row_h) + (rows + 1) * pad
    out = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(out)
    y = pad
    for r in range(rows):
        for c in range(cols):
            k = r * cols + c
            if k >= len(ims):
                continue
            x = pad + c * (cell_w + pad)
            d.text((x, y), labels[k], fill=(20, 20, 20), font=font)
            out.paste(ims[k], (x, y + 56))
        y += row_h[r] + pad
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    out.save(p)
    return p


def build():
    tools = grid(["tool_blocks.png", "tool_directions.png", "tool_mip.png", "tool_cclm.png", "tool_affine.png",
                  "tool_dmvr.png", "tool_transform.png", "tool_filters.png"],
                 ["(a) Rectangular block splits", "(b) 65 intra directions", "(c) MIP", "(d) CCLM",
                  "(e) Affine motion", "(f) DMVR / BDOF", "(g) Transform", "(h) In-loop filters"], 4, "tools.png")
    struct = grid(["struct_AI.png", "struct_LDP.png", "struct_LDB.png", "struct_RA.png"],
                  ["(a) All Intra", "(b) Low Delay P", "(c) Low Delay B", "(d) Random Access (group of 8)"], 2,
                  "structures.png", cell_w=1100)
    return tools, struct


if __name__ == "__main__":
    print(build())
