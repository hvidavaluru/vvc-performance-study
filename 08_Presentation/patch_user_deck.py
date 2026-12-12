#!/usr/bin/env python3
"""Apply changes to the hand-edited deck (Final_Deliverables/VVC_Final_Presentation.pptx) without regenerating it,
so the user's own edits (text, layout, slide order) are kept.

1. American spelling: quantis* -> quantiz* in slide text, tables and speaker notes.
2. Replace the hybrid-coder diagram image with the redrawn one ('Quantization').
3. Footer reference on the coding-tools slide.
4. A source/credit line on every slide that shows a picture or a video.
usage: python3 08_Presentation/patch_user_deck.py IN.pptx OUT.pptx
"""
import copy
import os
import re
import sys

from pptx import Presentation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figure_sources as FS  # noqa: E402
import section_fixes as SF  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DG = os.path.join(HERE, "presentation_assets", "diagrams")


REF7 = None   # set in main() from report_text.REFERENCES


def respell(t):
    return t.replace("Quantis", "Quantiz").replace("quantis", "quantiz").replace("QUANTIS", "QUANTIZ")


def frames(sl):
    for sh in sl.shapes:
        if sh.has_text_frame:
            yield sh.text_frame
        if sh.has_table:
            for r in sh.table.rows:
                for c in r.cells:
                    yield c.text_frame
    if sl.has_notes_slide:
        yield sl.notes_slide.notes_text_frame


def credit_for(files):
    """One credit for all images on a slide (IEEE style, see figure_sources.py); identical credits are merged."""
    out = []
    for f in files:
        t = FS.source(f)
        if t not in out:
            out.append(t)
    return "; ".join(out)


def main(inp, out):
    global REF7
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "07_Report"))
    import report_text as T
    REF7 = T.REFERENCES[6]
    P = Presentation(inp)
    template_src = None
    for sl in P.slides:
        for sh in sl.shapes:
            if sh.has_text_frame and sh.text_frame.text.startswith("Source:") and template_src is None:
                template_src = sh
    n_sp = n_img = n_src = 0
    for sl in P.slides:
        # 1 spelling (run by run, formatting kept) + remove a doubled explanation left by the old spell-out step
        for tf in frames(sl):
            for para in tf.paragraphs:
                for r in para.runs:
                    if "uantis" in r.text or "UANTIS" in r.text:
                        r.text = respell(r.text)
                        n_sp += 1
                    t2 = re.sub(r"rounded off\) \(how coarsely detail is rounded(?: off)?\)", "rounded off)", r.text)
                    t2 = SF.fix(t2)
                    if "VVCSoftware_VTM — VVC Test Model reference software" in t2:
                        t2 = "[7] " + REF7
                    if t2 != r.text:
                        r.text = t2
                        n_sp += 1
        # 2 hybrid diagram
        for sh in sl.shapes:
            if sh.name == "hybrid_encoder.png" and sh.shape_type == 13:
                rid = sh._element.blipFill.blip.rEmbed
                sl.part.related_part(rid)._blob = open(os.path.join(DG, "hybrid_encoder.png"), "rb").read()
                n_img += 1
        title = next((sh.text_frame.text for sh in sl.shapes if sh.name == "title"), "")
        srcs = [sh for sh in sl.shapes if sh.has_text_frame and sh.text_frame.text.strip().startswith("Source")]
        # 3 footer on the tools slide
        text = None
        if title == "Which VVC tools are actually switched on?" and not srcs:
            text = ("Source: VTM 24.0 encoder logs ('TOOL CFG' lines of every run), summarised in "
                    "03_Configurations/coding_tools_enabled.csv; tool descriptions: Bross et al. 2021 [2] Sec. II-B")
        # 4 image credits
        files = [sh.name for sh in sl.shapes if re.search(r"\.(png|jpg|mp4)$", sh.name or "")]
        if files and text is None:
            cr = credit_for(files)
            if srcs:
                tf = srcs[0].text_frame
                runs = tf.paragraphs[0].runs
                for r in runs:   # give the VTM configuration files their reference numbers
                    r.text = r.text.replace("VTM cfg files", "VTM cfg files [7], [8]")
                    r.text = re.sub(r"(VTM settings files? [^;·]+?)(;|$)", r"\1 [7], [8]\2", r.text, count=1)
                low = tf.text.lower()
                if "illustrations are schematic" in low:          # literature-only line → the figure credit
                    runs[0].text = "Source: " + cr + " (schematic)"
                    for r in runs[1:]:
                        r.text = ""
                elif "drawn from my encoder log" not in low:
                    runs[-1].text = runs[-1].text.rstrip(". ") + " · Figure: " + cr
            else:
                text = "Source: " + cr
                # a caption already sitting on the source line (bottom left)? put the credit into it instead
                low = [sh for sh in sl.shapes if sh.has_text_frame and sh.text_frame.text.strip()
                       and sh.top is not None and sh.top > 6.75 * 914400 and sh.left < 6 * 914400
                       and sh.name != "slide_number"]
                if low:
                    r = low[0].text_frame.paragraphs[-1].runs[-1]
                    r.text = r.text.rstrip() + "  " + text
                    n_src += 1
                    text = None
        if text:
            el = copy.deepcopy(template_src._element)
            sl.shapes._spTree.append(el)
            new = sl.shapes[-1]
            runs = new.text_frame.paragraphs[0].runs
            runs[0].text = text
            for r in runs[1:]:
                r.text = ""
            n_src += 1
    # 6 transforms panel on "What is new in VVC (2/2)": what MTS and LFNST are, and how they differ
    from pptx.util import Pt
    import copy as _copy
    TRANSFORM_PANEL = [
        ("Transform: ", "rewrites the leftover error as a few big numbers; the rest round to zero."),
        ("MTS: ", "picks the main transform: the usual cosine patterns (DCT-II), or DST-VII / DCT-VIII for errors "
                  "that grow away from the block edge."),
        ("LFNST: ", "an optional second, trained transform for intra blocks that re-mixes only the few biggest "
                    "numbers."),
        ("Difference: ", "MTS chooses the first transform; LFNST adds a second one on top."),
    ]
    for sl in P.slides:
        title = next((sh.text_frame.text for sh in sl.shapes if sh.name == "title"), "")
        if not title.startswith("What is new in VVC (2/2)"):
            continue
        box = next((sh for sh in sl.shapes if sh.has_text_frame
                    and sh.text_frame.text.startswith("A transform rewrites the prediction error")), None)
        if box is None:
            break
        tf = box.text_frame
        tmpl = _copy.deepcopy(tf.paragraphs[0].runs[0]._r)
        for para in list(tf.paragraphs)[1:]:
            para._p.getparent().remove(para._p)
        first = tf.paragraphs[0]
        for r in list(first.runs):
            r._r.getparent().remove(r._r)
        for k, (lead, text) in enumerate(TRANSFORM_PANEL):
            para = first if k == 0 else tf.add_paragraph()
            para.space_after = Pt(3)
            for t, bold in ((lead, True), (text, False)):
                r_el = _copy.deepcopy(tmpl)
                para._p.append(r_el)
                run = para.runs[-1]
                run.text, run.font.bold, run.font.size = t, bold, Pt(9.5)
            para.space_after = Pt(2)
        box.height = int(1.75 * 914400)
        box.top = int(box.top - 0.08 * 914400)
        print("transforms panel rewritten")
        break

    # 7 slide numbers in the corner = the real position (they were stale after the Key-terms slide moved)
    n_num = 0
    for i, sl in enumerate(P.slides, 1):
        for sh in sl.shapes:
            if sh.name == "slide_number" and sh.has_text_frame and sh.text_frame.paragraphs[0].runs:
                runs = sh.text_frame.paragraphs[0].runs
                if runs[0].text != str(i):
                    runs[0].text = str(i)
                    for r in runs[1:]:
                        r.text = ""
                    n_num += 1
    print(f"slide numbers corrected on {n_num} slides")

    # 5 speaker notes = the read-aloud script (spoken_final.SCRIPT, keyed by slide title; "" = title slide)
    import spoken_final as SPK
    n_notes = 0
    for sl in P.slides:
        title = next((sh.text_frame.text for sh in sl.shapes if sh.name == "title"), "")
        if title == "Backup slides":
            break
        if title in SPK.SCRIPT:
            tf = sl.notes_slide.notes_text_frame
            tf.text = SPK.SCRIPT[title]
            n_notes += 1
    print(f"speaker notes replaced on {n_notes} slides")
    P.save(out)
    print(f"spelling runs {n_sp}, diagrams replaced {n_img}, source lines added/extended {n_src} -> {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
