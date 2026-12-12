#!/usr/bin/env python3
"""Build 08_Presentation/Presentation_Script.docx (and .pdf with --pdf) from script_text.py.

For each main-talk slide: a thumbnail (rendered from VVC_Final_Presentation.pdf), the spoken script with an estimated
duration, background for the presenter, and likely questions with answers. The script text is identical to the speaker
notes in the .pptx. Run after build_presentation.py and the PowerPoint PDF export.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "07_Report"))
sys.path.insert(0, HERE)
from build_report import Data  # noqa: E402
from docx_helpers import Report  # noqa: E402
from docx.shared import Pt, Inches  # noqa: E402
import findings  # noqa: E402
import script_text as SC  # noqa: E402

WPM = 135  # calm presentation pace
SKIP_20 = ["Random Access: groups of 16 vs 32 pictures", "Resolution", "Frame rate: 50 vs 25 fps",
           "Encoding complexity and presets"]
VIDEO_SLIDES = ("Watch", "Dataset", "Same bitrate, different configurations", "All Intra vs Random Access at 0.5 Mbps",
                "What the bitrate buys")


def slide_texts(n):
    """Visible text of the first n slides of the deck (titles, boxes, tables), so terms that only appear on a slide
    are explained too."""
    from pptx import Presentation
    out = []
    for sl in list(Presentation(os.path.join(HERE, "VVC_Final_Presentation.pptx")).slides)[:n]:
        t = [sh.text_frame.text for sh in sl.shapes if sh.has_text_frame and sh.name != "slide_number"]
        t += [c.text for sh in sl.shapes if sh.has_table for r in sh.table.rows for c in r.cells]
        out.append(" ".join(x for x in t if not x.startswith("Source:")))
    return out


def explain(term, d):
    """Glossary text plus what the term is used for."""
    import glossary as G
    u = G.USE.get(term)
    return d + (" Used for: " + u[0].upper() + u[1:] if u else "")


def term_plan(S, shown=()):
    """For each slide: terms first used there (explained), and terms explained on an earlier slide (referenced)."""
    import re
    import glossary as G
    first, plan = {}, []
    for i, (t, sp, ex, qa) in enumerate(S, 1):
        txt = " ".join([t, sp, ex] + [q + " " + a for q, a in qa] + ([shown[i - 1]] if i - 1 < len(shown) else []))
        used = [(term, explain(term, d)) for term, rx, d in G.TERMS if re.search(rx, txt)]
        new = [(term, d) for term, d in used if term not in first]
        for term, _ in new:
            first[term] = i
        old = [(term, first[term]) for term, _ in used if first[term] != i]
        plan.append((new, old))
    return plan


def duration_text(S, n_pages):
    words = sum(len(sp.split()) for _, sp, _, _ in S)
    nv = sum(1 for t, *_ in S if t.startswith(VIDEO_SLIDES))
    return (f"Main talk: slides 1–{len(S)}, {words:,} words. Read at a normal pace (about 145 words per minute) that is "
            f"about {round(words / 145)} minutes; at a slow, careful pace ({WPM} words per minute) about "
            f"{round(words / WPM)} minutes — plus about {nv * 8} s for the {nv} videos. Slides {len(S) + 1}–{n_pages} are "
            "backup slides for questions.")


def skip_text(S):
    idx = [i for i, (t, *_) in enumerate(S, 1) if t in SKIP_20]
    sec = sum(secs(sp) for t, sp, *_ in S if t in SKIP_20)
    return (f"For a 20-minute slot, skip slides {', '.join(map(str, idx[:-1]))} and {idx[-1]} "
            f"({', '.join(SKIP_20)}); that saves about {round(sec / 60)} minutes. The Recommendations slide still "
            "mentions GOP size, presets and frame rate.")
DECK_PDF = os.path.join(HERE, "VVC_Final_Presentation.pdf")
THUMBS = os.path.join(HERE, "presentation_assets", "script_thumbs")


def thumbs(n_main):
    import pymupdf
    os.makedirs(THUMBS, exist_ok=True)
    d = pymupdf.open(DECK_PDF)
    out = []
    for i in range(min(n_main, len(d))):
        p = os.path.join(THUMBS, f"slide{i + 1:02d}.png")
        d[i].get_pixmap(dpi=60).save(p)
        out.append(p)
    titles = []
    for i in range(len(d)):
        titles.append(d[i].get_text().strip().split("\n")[0] if d[i].get_text().strip() else "")
    return out, titles, len(d)


def secs(text):
    return round(len(text.split()) / WPM * 60)


def write_pdf(S, imgs, n_pages, total, path, plan):
    """Same content as the .docx, rendered directly to PDF with PyMuPDF's HTML engine (no Word needed)."""
    import html
    import pymupdf
    esc = html.escape
    parts = [f"<h1>Presentation Script — Performance Analysis of VVC / H.266</h1>"
             f"<p><i>Harshitha Vidavaluru · EE 798 Master's Project · Advisor: Dr. Sunil Kumar</i></p>"
             f"<p>{esc(duration_text(S, n_pages))}</p>"
             "<p><b>Say</b> = exact spoken text (also in the speaker notes). <b>Background</b> = for you, not to read "
             "out. <b>If asked</b> = likely questions. " + esc(skip_text(S)) + "</p>"
             "<table border='1' cellpadding='3' style='border-collapse:collapse;font-size:9pt'>"
             "<tr><th>Slide</th><th>Title</th><th>Time</th></tr>"]
    for i, (t, sp, _, _) in enumerate(S, 1):
        parts.append(f"<tr><td>{i}</td><td>{esc(t)}</td><td>{secs(sp)} s</td></tr>")
    parts.append("</table>")
    import glossary as G
    parts.append("\x00<h3>Abbreviations used in the talk</h3><p style='font-size:9.5pt'>Every short form on the slides "
                 "or in the spoken text, with its full form and what it is used for.</p>"
                 "<table border='1' cellpadding='3' style='border-collapse:collapse;font-size:8.5pt'>"
                 "<tr><th>Abbreviation</th><th>Full form</th><th>Used for</th></tr>"
                 + "".join(f"<tr><td><b>{esc(a)}</b></td><td>{esc(f)}</td><td>{esc(u)}</td></tr>" for a, f, u in G.ABBR)
                 + "</table>")
    for i, (t, sp, expl, qa) in enumerate(S, 1):
        parts.append("\x00")   # block boundary
        parts.append(f"<h3>Slide {i}: {esc(t)} (≈ {secs(sp)} s)</h3>")
        if i - 1 < len(imgs):
            parts.append(f"<img src='{os.path.basename(imgs[i - 1])}' width='300'/>")
        parts.append(f"<p><b>Say:</b> {esc(sp)}</p>")
        if expl:
            parts.append(f"<p style='font-size:9pt;color:#444'><b>Background (not to read out):</b> {esc(expl)}</p>")
        for q, a in qa:
            parts.append(f"<p style='font-size:9pt;color:#444'><b>If asked — {esc(q)}</b> {esc(a)}</p>")
        new_terms, old_terms = plan[i - 1]
        if new_terms:
            parts.append("<div style='background-color:#eef4f5;padding:4pt'><p style='font-size:9.5pt'><b>Words "
                         "explained (plain language):</b></p><ul style='font-size:9pt'>"
                         + "".join(f"<li><b>{esc(term)}:</b> {esc(d)}</li>" for term, d in new_terms) + "</ul></div>")
        if old_terms:
            parts.append("<p style='font-size:8.5pt;color:#555'><i><b>Explained earlier:</b> "
                         + esc(", ".join(f"{term} (slide {n})" for term, n in old_terms)) + "</i></p>")
    import glossary as G
    parts.append("\x00")
    parts.append("<h2 style='font-size:14pt;color:#1f3a5f'>Glossary (A–Z): every technical term in plain language</h2>")
    for term, _, d in sorted(G.TERMS, key=lambda x: x[0].lower()):
        parts.append(f"<p style='font-size:9.5pt'><b>{esc(term)}:</b> {esc(explain(term, d))}</p>")
    css = "body{font-family:sans-serif;font-size:10.5pt;line-height:1.35} h1{font-size:16pt;color:#1f3a5f} " \
          "h3{font-size:12pt;color:#1f3a5f;margin-top:14pt}"
    # One story per slide, so an image never straddles a page break (MuPDF can drop content when it does): a slide
    # starts on a new page when less than ~4 inches are left.
    writer = pymupdf.DocumentWriter(path)
    rect = pymupdf.paper_rect("letter")
    full = rect + (54, 54, -54, -54)
    arch = pymupdf.Archive(THUMBS)
    dev, y = None, full.y0
    for block in "".join(parts).split("\x00"):
        story = pymupdf.Story(html=block, user_css=css, archive=arch)
        if dev is None or full.y1 - y < 290:
            if dev is not None:
                writer.end_page()
            dev, y = writer.begin_page(rect), full.y0
        more = True
        while more:
            more, filled = story.place(pymupdf.Rect(full.x0, y, full.x1, full.y1))
            story.draw(dev)
            if more:
                writer.end_page()
                dev, y = writer.begin_page(rect), full.y0
            else:
                y = pymupdf.Rect(filled).y1 + 8
    writer.end_page()
    writer.close()
    d = pymupdf.open(path)
    d.save(path + ".tmp", garbage=4, deflate=True, deflate_images=True, clean=True)
    d.close()
    os.replace(path + ".tmp", path)


def main():
    D = Data()
    F = findings.compute(D)
    S = [(SC.RENAME.get(t, t), sp, ex, qa) for t, sp, ex, qa in SC.script(D, F)]
    import spoken_final as SPK   # the final read-aloud text, keyed by the titles in the final deck
    S = [(t, SPK.SCRIPT.get("" if i == 0 else t, sp), ex, qa) for i, (t, sp, ex, qa) in enumerate(S)]
    plan = term_plan(S, slide_texts(len(S)))
    imgs, _, n_pages = thumbs(len(S))
    R = Report()
    total = sum(secs(sp) for _, sp, _, _ in S)
    R.h("Presentation Script — Performance Analysis of VVC / H.266", 1)
    R.para("Harshitha Vidavaluru · EE 798 Master's Project · Advisor: Dr. Sunil Kumar", italic=True)
    R.para(duration_text(S, n_pages))
    R.h("How to use this script", 2)
    R.paras([
        "- 'Say' is the exact spoken text. It is also in the speaker notes of each slide (Presenter View).",
        "- 'Background' is for you, not to read out: it gives the source or calculation behind each statement, so you can "
        "defend it if asked.",
        "- 'If asked' lists likely questions with short answers. The backup slides go deeper into each topic.",
        "- Every number comes from the measured results or from the cited sources (Bross et al. 2021 [2], Wang et al. "
        "2021 [3], VTM 24.0 configuration files).",
        "- " + skip_text(S),
        "- 'Words explained' (under each slide) defines, in plain language, every technical term the first time it "
        "appears — on the slide or in the spoken text — and says what it is used for; later slides point back to "
        "where a term was explained. The abbreviations table below and the A–Z glossary at the end list them all.",
    ])
    rows = [[str(i), t, f"{secs(sp)} s"] for i, (t, sp, _, _) in enumerate(S, 1)]
    R.table(["Slide", "Title", "Time"], rows, "Running order and estimated speaking time per slide.", widths=[0.6, 5.0, 0.8],
            size=9)
    import glossary as G
    R.h("Abbreviations used in the talk", 2)
    R.para("Every short form on the slides or in the spoken text, with its full form and what it is used for. Each one "
           "is also explained in plain language under the slide where it first appears.", size=10)
    R.table(["Abbreviation", "Full form", "Used for"], [list(a) for a in G.ABBR], "Abbreviations, full forms and use.",
            widths=[1.1, 2.6, 2.8], size=8.5)
    R.page_break()
    for i, (t, sp, expl, qa) in enumerate(S, 1):
        R.h(f"Slide {i}: {t}  (≈ {secs(sp)} s)", 2)
        if i - 1 < len(imgs):
            R.doc.add_picture(imgs[i - 1], width=Inches(3.2))
        p = R.para(sp, bold_lead="Say: ")
        for r in p.runs:
            r.font.size = Pt(11.5)
        if expl:
            R.para(expl, bold_lead="Background (not to read out): ", size=9.5)
        for q, a in qa:
            R.para(a, bold_lead=f"If asked — {q} ", size=9.5)
        new_terms, old_terms = plan[i - 1]
        if new_terms:
            lab = R.para("Words explained (plain language):", size=10)
            for r in lab.runs:
                r.bold = True
            for term, d in new_terms:
                R.para("- " + d, bold_lead=term + ": ", size=9.5)
        if old_terms:
            R.para(", ".join(f"{term} (slide {n})" for term, n in old_terms), bold_lead="Explained earlier: ",
                   size=9, italic=True)
    R.h("Backup slides — when to use them", 2)
    R.paras([
        "- Partitioning, intra, inter, transform, filters, versatile features: if asked about a specific VVC tool.",
        "- Slices/tiles/subpictures, bit depth and profiles: if asked about the high-level syntax beyond NAL units.",
        "- GOP structures (RA GOP32 measured), quality metrics: if asked how the diagrams or BD-rate were made.",
        "- Experimental environment, NAL units and decoder validation: if asked how runs were verified.",
        "- Two more videos (AI vs RA at 0.5 Mbps; RA at 0.5/2/8 Mbps) and the still-frame comparison.",
        "- Likely questions (two slides) and references.",
    ])
    import glossary as G
    R.page_break()
    R.h("Glossary (A–Z): every technical term in plain language", 2)
    for term, _, d in sorted(G.TERMS, key=lambda x: x[0].lower()):
        R.para(explain(term, d), bold_lead=term + ": ", size=10)
    out = os.path.join(HERE, "Presentation_Script.docx")
    R.save(out)
    print(out, f"{len(S)} slides, ~{total // 60} min {total % 60} s spoken")
    if "--pdf" in sys.argv:
        pdf = out[:-5] + ".pdf"
        write_pdf(S, imgs, n_pages, total, pdf, plan)
        print(pdf)


if __name__ == "__main__":
    main()
