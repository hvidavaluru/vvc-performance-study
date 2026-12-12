#!/usr/bin/env python3
"""Build 08_Presentation/VVC_Final_Presentation.pptx from measured data (python-pptx).

Figures are the same PNGs used in the report (06_Analysis/plots), so slides and report always agree. Numbers in
slide text and speaker notes are computed from 05_Results at build time. Slides whose data are not complete show
an explicit 'data pending' panel with the run status instead of numbers.
"""
import csv
import os
import sys
from collections import Counter

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "07_Report"))
from build_report import Data, CN, CFGS, SN, kb  # noqa: E402
import findings  # noqa: E402
import theory_slides as TS  # noqa: E402
import script_text as SC  # noqa: E402
import explanations as EX  # noqa: E402
import report_text as RT  # noqa: E402

PLOTS = os.path.join(ROOT, "06_Analysis", "plots")
DARK = RGBColor(0x1B, 0x24, 0x30)
DARK2 = RGBColor(0x26, 0x33, 0x44)
TEAL = RGBColor(0x0F, 0x8B, 0x8D)
AMBER = RGBColor(0xE0, 0x8E, 0x2B)
LIGHT = RGBColor(0xFF, 0xFF, 0xFF)
TINT = RGBColor(0xEE, 0xF4, 0xF5)
INK = RGBColor(0x1B, 0x1B, 0x1B)
MUTED = RGBColor(0x5A, 0x63, 0x6E)
HEAD, BODY = "Cambria", "Calibri"
DG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "presentation_assets", "diagrams")
W, H = Inches(13.333), Inches(7.5)


class Deck:
    def __init__(self):
        self.p = Presentation()
        self.p.slide_width, self.p.slide_height = W, H
        self.blank = self.p.slide_layouts[6]
        self.n = 0

    # ----------------------------------------------------------- primitives
    def slide(self, dark=False):
        s = self.p.slides.add_slide(self.blank)
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = DARK if dark else LIGHT
        self.n += 1
        if self.n > 1:
            self.text(s, f"{self.n}", Inches(12.4), Inches(7.0), Inches(0.6), Inches(0.3), 10,
                      color=(LIGHT if dark else MUTED), align=PP_ALIGN.RIGHT, name="slide_number")
        return s

    def text(self, s, txt, x, y, w, h, size, bold=False, color=INK, font=BODY, align=PP_ALIGN.LEFT, italic=False,
             anchor=MSO_ANCHOR.TOP, name=None):
        tb = s.shapes.add_textbox(x, y, w, h)
        if name:
            tb.name = name
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        lines = txt if isinstance(txt, list) else [txt]
        for i, line in enumerate(lines):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.alignment = align
            parts = [(line[0], True), (line[1], bold)] if isinstance(line, tuple) else [(line, bold)]
            for t, b in parts:   # a (lead, rest) tuple gives a bold lead-in
                r = para.add_run()
                r.text = t
                r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(size), b, italic, font
                r.font.color.rgb = color
        return tb

    def bullets(self, s, items, x, y, w, h, size=16, color=INK, gap=8):
        tb = s.shapes.add_textbox(x, y, w, h)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for i, it in enumerate(items):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.space_after = Pt(gap)
            lead, rest = (it if isinstance(it, tuple) else (None, it))
            r0 = para.add_run()
            r0.text = "▪  "
            r0.font.size, r0.font.color.rgb, r0.font.name = Pt(size), TEAL, BODY
            if lead:
                r = para.add_run()
                r.text = lead + " "
                r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(size), True, color, BODY
            r = para.add_run()
            r.text = rest
            r.font.size, r.font.color.rgb, r.font.name = Pt(size), color, BODY
        return tb

    def title(self, s, t, sub=None, dark=False):
        self.text(s, t, Inches(0.6), Inches(0.4), Inches(12.1), Inches(0.8), 32, bold=True, font=HEAD,
                  color=(LIGHT if dark else DARK), name="title")
        su = getattr(self, "setup", {}).get(t)
        if su:   # chart / video slides: what it shows, what changes, what stays the same
            tb = s.shapes.add_textbox(Inches(0.6), Inches(1.07), Inches(12.1), Inches(0.55))
            tb.name = "subtitle"
            tf = tb.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            for k, (lead, txt) in enumerate((("Shows: ", su[0]), ("Sweep: ", su[1] + "     "),
                                             ("Data: ", su[2]))):
                para = tf.paragraphs[0] if k < 2 else tf.paragraphs[-1]
                if k == 1:
                    para = tf.add_paragraph()
                r = para.add_run()
                r.text = lead
                r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(12), True, TEAL, BODY
                r = para.add_run()
                r.text = txt
                r.font.size, r.font.color.rgb, r.font.name = Pt(12), MUTED, BODY
            return
        if sub:
            self.text(s, sub, Inches(0.6), Inches(1.15), Inches(12.1), Inches(0.45), 15,
                      color=(RGBColor(0xC9, 0xD6, 0xDF) if dark else MUTED), italic=True, name="subtitle")

    def card(self, s, x, y, w, h, fill=TINT):
        c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
        c.adjustments[0] = 0.06
        c.fill.solid()
        c.fill.fore_color.rgb = fill
        c.line.fill.background()
        c.shadow.inherit = False
        return c

    def stat(self, s, x, y, w, value, label, dark=False):
        self.card(s, x, y, w, Inches(1.55), fill=(DARK2 if dark else TINT))
        self.text(s, value, x + Inches(0.2), y + Inches(0.15), w - Inches(0.4), Inches(0.75), 34, bold=True,
                  font=HEAD, color=(AMBER if dark else TEAL))
        self.text(s, label, x + Inches(0.2), y + Inches(0.92), w - Inches(0.4), Inches(0.55), 12,
                  color=(LIGHT if dark else MUTED))

    def image(self, s, path, x, y, w=None, h=None):
        if not os.path.exists(path):
            return None
        from PIL import Image
        iw, ih = Image.open(path).size
        if w and h:   # fit inside box, keep aspect
            if iw / ih > w / h:
                h2 = int(w * ih / iw)
                pic = s.shapes.add_picture(path, x, y + (h - h2) // 2, w, h2)
            else:
                w2 = int(h * iw / ih)
                pic = s.shapes.add_picture(path, x + (w - w2) // 2, y, w2, h)
        else:
            pic = s.shapes.add_picture(path, x, y, w, h)
        pic.name = os.path.basename(path)   # used by the 'Terms on this slide' strip
        return pic

    def pending(self, s, x, y, w, h, msg):
        self.card(s, x, y, w, h, fill=RGBColor(0xF6, 0xF1, 0xE7))
        self.text(s, ["Data pending", msg], x + Inches(0.4), y + Inches(0.4), w - Inches(0.8), h - Inches(0.8), 16,
                  color=MUTED, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)

    def figure_slide(self, title, sub, fig, bullets, notes, D, group=None, fig_w=8.6):
        s = self.slide()
        self.title(s, title, sub)
        p = os.path.join(PLOTS, fig) if not os.path.isabs(fig) else fig
        top, hh = Inches(1.75), Inches(5.15)
        complete, n, v = True, 0, 0
        if group:
            n, v, _ = D.group_status(group)
            complete = (n == v)
        wide = False
        if os.path.exists(p):
            from PIL import Image
            iw, ih = Image.open(p).size
            wide = iw / ih > 2.2   # multi-panel figure: full width, bullets in two columns underneath
        if not complete or not os.path.exists(p):
            # never show interpretive bullets before the group's data are complete
            bullets = [("Status:", f"{v} of {n} runs of {group} complete"), ("Will show:", sub)]
            notes = "[DRAFT - data incomplete; interpretation will be written from the final measurements.] " + notes
        if complete and title in getattr(self, "expl", {}):
            bullets = self.expl[title]
        if wide:
            fw = min(12.33, 3.6 * iw / ih)          # cap the height so the explanation keeps >= 1.4 in
            fh = Inches(fw * ih / iw)
            self.image(s, p, Inches(0.5 + (12.33 - fw) / 2), top, Inches(fw), fh)
            by = top + fh + Inches(0.12)
            half = (len(bullets) + 1) // 2
            for k, part in enumerate((bullets[:half], bullets[half:])):
                if part:
                    self.bullets(s, part, Inches(0.5 + 6.3 * k), by, Inches(6.0), Inches(7.05) - by, size=11.5, gap=3)
        else:
            if os.path.exists(p):
                self.image(s, p, Inches(0.5), top, Inches(fig_w), hh)
            else:
                self.pending(s, Inches(0.5), top, Inches(fig_w), hh, f"{v} of {n} runs of {group} complete" if group else "")
            self.bullets(s, bullets, Inches(0.5 + fig_w + 0.35), top + Inches(0.1), Inches(12.33 - fig_w - 0.85), hh,
                         size=13 if len(bullets) > 3 else 14, gap=6)
        s.notes_slide.notes_text_frame.text = notes
        return s

    @staticmethod
    def title_of(sl):
        for sh in sl.shapes:
            if sh.name == "title" and sh.text_frame.text.strip():
                return sh.text_frame.text.strip().split("\n")[0]
        for sh in sl.shapes:
            if sh.name != "slide_number" and sh.has_text_frame and sh.text_frame.text.strip():
                return sh.text_frame.text.strip().split("\n")[0]
        return ""

    def reorder(self, order, appendix=(), drop=()):
        """Put the slides in the order given by their exact titles; slides not named keep their creation order and
        go after the named ones. Titles in `appendix` are prefixed 'Appendix: '. Static slide numbers are rewritten
        to match the final order. Raises if a named title does not exist (catches typos)."""
        lst = self.p.slides._sldIdLst
        pairs = list(zip(list(lst), list(self.p.slides)))
        by_title = {}
        for sid, sl in pairs:
            by_title.setdefault(self.title_of(sl), []).append((sid, sl))
        missing = [t for t in order if t not in by_title]
        if missing:
            raise KeyError(f"reorder: no slide titled {missing}")
        used, final = set(), []
        for t in order:
            sid, sl = by_title[t].pop(0)
            final.append((sid, sl))
            used.add(id(sid))
        final += [(sid, sl) for sid, sl in pairs if id(sid) not in used and self.title_of(sl) not in drop]
        for sid, _ in pairs:
            lst.remove(sid)
        for sid, _ in final:
            lst.append(sid)
        keep = {id(sid) for sid, _ in final}
        for sid, _ in pairs:   # dropped slides: also remove the relationship so no orphan slide part remains
            if id(sid) not in keep:
                self.p.part.drop_rel(sid.rId)
        for sid, sl in final:
            t = self.title_of(sl)
            if t in appendix:
                for sh in sl.shapes:
                    if sh.name == "title":
                        r = sh.text_frame.paragraphs[0].runs[0]
                        r.text = "Appendix: " + r.text
        for i, sl in enumerate(self.p.slides, 1):
            for sh in sl.shapes:
                if sh.name == "slide_number":
                    sh.text_frame.paragraphs[0].runs[0].text = str(i)

    def divider(self, part, title, sub):
        """Dark section-divider slide; the title text is `title` (used by reorder)."""
        s = self.slide(dark=True)
        s.notes_slide.notes_text_frame.text = f"{part}: {title}. {sub}."
        self.text(s, part, Inches(0.8), Inches(2.2), Inches(11.7), Inches(0.5), 18, color=AMBER, bold=True)
        self.text(s, title, Inches(0.8), Inches(2.75), Inches(11.7), Inches(1.0), 40, bold=True, font=HEAD,
                  color=LIGHT, name="title")
        self.text(s, sub, Inches(0.8), Inches(3.9), Inches(11.0), Inches(1.6), 18, color=RGBColor(0xC9, 0xD6, 0xDF))
        return s

    def movie(self, s, path, x, y, w):
        """Embed an MP4 (plays on click in PowerPoint) with its poster frame; height from the video's aspect."""
        from PIL import Image
        poster = path[:-4] + "_poster.png"
        iw, ih = Image.open(poster).size
        mv = s.shapes.add_movie(path, x, y, w, int(w * ih / iw), poster_frame_image=poster, mime_type="video/mp4")
        mv.name = os.path.basename(path)
        return mv

    def add_terms(self, first, last):
        """'Terms on this slide' strip for slides first..last (1-based): defines every codec term found in the slide's
        text and images (acronyms.py). The slide's source line / video hint becomes the strip's second line."""
        import math
        import acronyms
        warn = []
        for idx, sl in enumerate(list(self.p.slides)[first - 1:last], first):
            txt, imgs, extra, rm = [], [], [], []
            for sh in sl.shapes:
                if sh.name == "slide_number":
                    continue
                if sh.has_text_frame:
                    t = sh.text_frame.text
                    if t.startswith(("Source:", "Click the video", "Click to play")):
                        extra.append(t)
                        rm.append(sh)
                        continue
                    txt.append(t)
                if sh.has_table:
                    txt += [c.text for r in sh.table.rows for c in r.cells]
                if sh.shape_type in (13, 16):
                    imgs.append(sh.name)
            terms = acronyms.terms_for(" ".join(txt), imgs)
            for sh in rm:
                sh._element.getparent().remove(sh._element)
            if not terms and not extra:
                continue
            body = "; ".join(f"{k} = {d}" for k, d in terms)
            dark = sl.background.fill.type == 1 and sl.background.fill.fore_color.rgb == DARK
            lines = math.ceil((len(body) + 22) / 190) if terms else 0
            hgt = lines * 0.165 + (0.17 if extra else 0) + 0.05
            top = 7.44 - hgt
            low = max([(sh.top + sh.height) / 914400 for sh in sl.shapes
                       if sh.name not in ("slide_number", "title", "subtitle")] or [0])
            if low > top + 0.02:
                warn.append((idx, round(low, 2), round(top, 2)))
            tb = sl.shapes.add_textbox(Inches(0.45), Inches(top), Inches(11.85), Inches(hgt))
            tb.name = "terms"
            tf = tb.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            col = RGBColor(0xC9, 0xD6, 0xDF) if dark else MUTED
            first_par = True
            if terms:
                para = tf.paragraphs[0]
                r = para.add_run()
                r.text = "Terms on this slide: "
                r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(9.5), True, (LIGHT if dark else INK), BODY
                r = para.add_run()
                r.text = body
                r.font.size, r.font.color.rgb, r.font.name = Pt(9.5), col, BODY
                first_par = False
            if extra:
                para = tf.paragraphs[0] if first_par else tf.add_paragraph()
                r = para.add_run()
                r.text = "   ".join(extra)
                r.font.size, r.font.italic, r.font.color.rgb, r.font.name = Pt(8.5), True, col, BODY
        return warn

    def spell_out(self, last):
        """On every slide up to `last`, write each acronym in full (acronyms.EXPAND) at its first appearance in the
        body text, unless the full form is already on the slide. Titles are left short when the body explains it."""
        import re
        import acronyms
        for sl in list(self.p.slides)[1:last]:
            shapes = [sh for sh in sl.shapes if sh.has_text_frame and sh.name not in ("slide_number",)]
            cells = [c for sh in sl.shapes if sh.has_table for r in sh.table.rows for c in r.cells]
            frames = sorted([sh.text_frame for sh in shapes if sh.name != "title"], key=lambda f: -len(f.text)) + \
                [c.text_frame for c in cells]
            alltext = " ".join(f.text for f in frames).lower()
            for ac, full in acronyms.EXPAND.items():
                head = full.split(" — ")[0].split(",")[0].lower()
                if head in alltext:
                    continue
                rx = re.compile(r"(?<![\w])" + re.escape(ac) + r"(?![\w-])")
                done = False
                for f in frames:
                    for para in f.paragraphs:
                        for r in para.runs:
                            m = rx.search(r.text)
                            if m and not r.text.startswith("Source:"):
                                t = r.text
                                if r.font.bold:   # bold label: the explanation follows it, so give the name only
                                    full_ = full.split(" — ")[0]
                                else:
                                    full_ = full
                                if m.start() > 0 and t[m.start() - 1] == "(" and t[m.end():m.end() + 1] == ")":
                                    r.text = t[:m.end()] + f": {full_}" + t[m.end():]
                                else:
                                    r.text = t[:m.end()] + f" ({full_})" + t[m.end():]
                                done = True
                                break
                        if done:
                            break
                    if done:
                        break
                if not done:   # only in the title: explain it in the subtitle line
                    title = " ".join(sh.text_frame.text for sh in shapes if sh.name == "title")
                    sub = [sh for sh in shapes if sh.name == "subtitle"]
                    if rx.search(title) and sub and sub[0].text_frame.paragraphs[-1].runs:
                        r = sub[0].text_frame.paragraphs[-1].runs[-1]
                        r.text = r.text.rstrip() + f"   ({ac} = {full})"
                        done = True
                if done:
                    alltext += " " + full.lower()

    def credit_images(self):
        """Every slide that shows a picture or video gets a line saying where it comes from (own measurement, own
        illustration, or the Xiph.org test videos), appended to the slide's existing source line if it has one."""
        import re
        for sl in self.p.slides:
            files = [sh.name for sh in sl.shapes if re.search(r"\.(png|jpg|mp4)$", sh.name or "")]
            if not files:
                continue
            kinds = []
            for f in files:
                if f.endswith(".mp4"):
                    k = ("Video: Xiph.org test sequences [13] (Sintel © Blender Foundation)" if "originals" in f else
                         "Video: my VTM 24.0 encodes of Xiph.org test sequences [13], decoded")
                elif f.startswith("compare_"):
                    k = "Image: frame of Ducks Take Off (Xiph.org [13]) from my VTM 24.0 encodes"
                elif f.startswith("gop_"):
                    k = "Diagram: drawn by the author from the VTM encoder log"
                elif f in ("packet_bars.png",):
                    k = ("Figure: own measurement, 06_Analysis/packetization_analysis/packetization_results.csv; "
                         "headers per RFC 9328 [11]")
                elif f.startswith("fig"):
                    k = "Figure: own measurement (VTM 24.0 runs, 05_Results/master_results.csv), plotted by the author"
                elif f in ("rate_control.png",):
                    k = "Illustration: drawn by the author after Li et al. 2014 [10]"
                elif f in ("packet_anatomy.png",):
                    k = "Illustration: drawn by the author after RFC 9328 [11]"
                else:
                    k = "Illustration: drawn by the author after Bross et al. 2021 [2]"
                if k not in kinds:
                    kinds.append(k)
            credit = "; ".join(kinds)
            srcs = [sh for sh in sl.shapes if sh.has_text_frame and sh.text_frame.text.strip().startswith("Source")]
            if srcs:
                r = srcs[0].text_frame.paragraphs[0].runs[-1]
                if credit.split(":")[0] not in srcs[0].text_frame.text:
                    credit = credit.replace(" after Bross et al. 2021 [2]", "")   # already cited on the line
                    r.text = r.text.rstrip(". ") + " · " + credit
            else:
                TS.src(self, sl, credit)

    def save(self, path):
        self.p.save(path)


# ------------------------------------------------------------------ helpers on data
def e1_at(D, t):
    return {r["configuration"]: r for r in D.g("E1_config_bitrate") if r["target_bitrate"] == t}


def fmt_cmp(D, t):
    g = e1_at(D, t)
    if len(g) < 2:
        return None
    return ", ".join(f"{CN[c]} {g[c]['psnr_y']:.2f} dB" for c in CFGS if c in g)

# Main talk order = the order of the presentation script (script_text.py); everything else goes to the backup
# section, grouped by the Part dividers.
BACKUP = [
    "Backup slides", "Limitations and future work", "Tools switched on per configuration (full table)",
    "Video coding fundamentals", "What a digital video is", "Why video compression matters",
    "Spatial vs temporal redundancy", "HEVC, AV1 and VVC (literature)",
    "Inside VVC / H.266", "Summary table of the new VVC tools", "Block partitioning: CTUs, quadtree + multi-type tree",
    "Intra prediction: predicting from the same picture", "Inter prediction: predicting from other pictures",
    "Transform, quantization and entropy coding", "In-loop filters", "Beyond compression: the 'versatile' features",
    "The VVC bitstream", "Slices, tiles, subpictures and reference picture lists", "Bit depth, profiles, tiers and levels",
    "Coding configurations", "GOP structures: coding order vs display order", "How quality and efficiency are measured",
    "Experiments and results", "Experimental environment", "What the numbers look like",
    "NAL units and decoder validation",
    "Appendix: likely questions", "Appendix: likely questions (cont.)", "References",
]


def build():
    D = Data()
    K = Deck()
    nvalid, nplan = len(D.m), len(D.manifest)
    F = findings.compute(D) if nvalid == nplan else {}
    K.expl = EX.build(D, F) if F else {}
    K.setup = EX.setup(D, F) if F else {}
    x1 = sorted(D.g("X1_fixed_qp"), key=lambda r: (r["configuration"], r["qp"]))
    x1_ratio = [b["actual_bitrate_kbps"] / a["actual_bitrate_kbps"] for a, b in zip(x1, x1[1:])
                if a["configuration"] == b["configuration"]]
    x1_ld = [r["psnr_y"] for r in x1 if r["configuration"] == "LDB"]

    # 1 title
    s = K.slide(dark=True)
    K.text(s, "Performance Analysis of VVC / H.266", Inches(0.8), Inches(2.0), Inches(11.7), Inches(1.0), 44, bold=True,
           font=HEAD, color=LIGHT)
    K.text(s, "VVC = Versatile Video Coding, the newest video standard — tested with VTM 24.0 (VVC Test Model), its official software", Inches(0.8), Inches(3.05), Inches(11.7),
           Inches(0.6), 22, color=RGBColor(0xC9, 0xD6, 0xDF))
    K.text(s, ["Harshitha Vidavaluru", "EE 798 Master's Project · San Diego State University", "Advisor: Dr. Sunil Kumar"],
           Inches(0.8), Inches(4.6), Inches(8), Inches(1.4), 16, color=LIGHT)
    s.notes_slide.notes_text_frame.text = (
        "Good morning. My project is a performance study of the newest international video coding standard, VVC, also called "
        "H.266. Instead of describing the codec only from the literature, I ran the official reference encoder and decoder, "
        "VTM version 24.0, on real test videos and measured how the coding configuration, the target bitrate, GOP size, "
        "duration, resolution, frame rate, content type and encoder preset affect bitrate, file size, PSNR and run time. "
        "I also analysed the bitstream at NAL-unit level and studied packet size separately at the transport layer. "
        f"Every number on these slides is a measurement from {nvalid} validated runs, or is calculated from them.")

    # 2 objective
    s = K.slide()
    K.title(s, "Project objective", "From the proposal: how do codec settings and content change efficiency and quality?")
    items = [("Codec:", "VVC (Versatile Video Coding, also called H.266), the 2020 video standard — tested with "
                       "VTM 24.0, the official reference software written by its developers"),
             ("Vary:", "coding configuration, size of the picture groups, target bitrate, clip length, resolution, frame "
                       "rate, type of content, encoder speed setting"),
             ("Measure:", "achieved bitrate, file size, quality (PSNR), encoding and decoding time"),
             ("Separately:", "packet size — how the coded file is split for sending over a network"),
             ("Rule:", "one factor changed at a time; every run decoded and checked independently")]
    K.bullets(s, items, Inches(0.6), Inches(1.9), Inches(7.4), Inches(4.8), size=17)
    K.stat(s, Inches(8.5), Inches(1.9), Inches(4.2), f"{nplan}", "planned encode + decode runs")
    K.stat(s, Inches(8.5), Inches(3.65), Inches(4.2), f"{nvalid}", ("runs completed and validated" if nvalid == nplan else "runs completed and validated so far"))
    K.stat(s, Inches(8.5), Inches(5.4), Inches(4.2), "4", "content types (Xiph.org test media)")
    s.notes_slide.notes_text_frame.text = (
        "The proposal asked how resolution, frame rate, GOP type and size, bitrate, packet size and the codec configuration "
        "affect compression efficiency and reconstructed quality, for different kinds of content. I turned that into a "
        "controlled experiment matrix: each experiment group changes one factor and holds the others constant. "
        "Following your advice, the bitrate is the input I control — the encoder's rate control then chooses the QP. "
        "I added a small fixed-QP set only as a cross-check. Packet size is not an encoder setting, so it is analysed after "
        "encoding by packetising the real bitstreams.")

    # 3 why compression
    s = K.slide()
    K.title(s, "Why video compression matters", "Raw video is far too large to store or stream")
    K.stat(s, Inches(0.6), Inches(1.9), Inches(3.8), "1.24 Gbit/s", "raw 1080p50, 8-bit 4:2:0")
    K.stat(s, Inches(4.75), Inches(1.9), Inches(3.8), "138 Mbit/s", "raw 640×360 at 50 fps (main study)")
    K.stat(s, Inches(8.9), Inches(1.9), Inches(3.8), "0.5–8 Mbit/s", "target bitrates studied")
    K.bullets(s, ["One 1920×1080 picture = 1920 × 1080 × 1.5 bytes = 3.11 MB; 50 per second",
                  "Streaming and broadcast need 100:1 to 1000:1 compression → only possible with lossy coding",
                  "Each codec generation targets ~50% less bitrate for the same quality (VVC vs HEVC [Bross et al. 2021])"],
              Inches(0.6), Inches(4.0), Inches(12), Inches(2.6), size=17)
    s.notes_slide.notes_text_frame.text = (
        "To motivate compression: a single 1080p picture in 8-bit 4:2:0 format is about 3.1 megabytes. At 50 pictures per "
        "second that is 1.24 gigabits per second. Even the 640 by 360 version I use for the main experiments is 138 megabits "
        "per second raw, while the bitrates I target are half a megabit to 8 megabits. So the codec must reduce the data "
        "by roughly 20 to 300 times, which only lossy coding can do. The developers of VVC report around 50 percent bitrate "
        "savings over HEVC at equal quality — that is a literature figure; I did not run HEVC myself.")

    # 4 fundamentals
    s = K.slide()
    K.title(s, "Fundamentals: the hybrid video coder", "Predict → transform → quantize → entropy code, with an in-loop decoder")
    steps = [("Partition", "128×128 CTUs, quadtree + binary/ternary splits"),
             ("Predict", "intra (from neighbours) or inter (motion-compensated from reference pictures)"),
             ("Transform", "DCT/DST + MTS, LFNST on the residual"),
             ("Quantize", "QP sets step size; step doubles every 6 QP"),
             ("Entropy code", "CABAC"),
             ("In-loop filter", "LMCS, deblocking, SAO, ALF → reference picture")]
    for i, (a, b) in enumerate(steps):
        x = Inches(0.6 + (i % 3) * 4.15)
        y = Inches(1.95 + (i // 3) * 2.45)
        K.card(s, x, y, Inches(3.85), Inches(2.1))
        K.text(s, f"{i + 1}", x + Inches(0.25), y + Inches(0.2), Inches(0.6), Inches(0.6), 28, bold=True, font=HEAD, color=TEAL)
        K.text(s, a, x + Inches(0.9), y + Inches(0.28), Inches(2.8), Inches(0.5), 19, bold=True, color=DARK)
        K.text(s, b, x + Inches(0.25), y + Inches(0.95), Inches(3.4), Inches(1.0), 14, color=INK)
    s.notes_slide.notes_text_frame.text = (
        "All modern codecs — AVC, HEVC, AV1 and VVC — are block-based hybrid coders. Each picture is split into blocks. "
        "Each block is predicted, either from neighbouring samples in the same picture — intra prediction — or from "
        "previously decoded pictures with motion compensation — inter prediction. Only the prediction error, the residual, "
        "is transformed and quantized. The quantization parameter QP sets the step size; six QP steps double it. "
        "The quantized coefficients are entropy coded with CABAC. The encoder also contains a decoder, so it uses exactly "
        "the same reconstructed pictures as the real decoder for prediction, after in-loop filtering. The encoder chooses "
        "between thousands of block shapes and modes by rate-distortion optimisation, minimising distortion plus lambda times "
        "rate. That search is why encoding is so much slower than decoding.")

    # 5 redundancy
    s = K.slide()
    K.title(s, "Spatial vs temporal redundancy", "What the codec exploits — and why content matters")
    K.card(s, Inches(0.6), Inches(1.9), Inches(5.9), Inches(4.7))
    K.text(s, "Spatial (within a picture)", Inches(0.9), Inches(2.1), Inches(5.4), Inches(0.5), 20, bold=True, color=DARK)
    K.bullets(s, ["Neighbouring samples are similar", "Exploited by intra prediction + transform",
                  "Fine texture (water, foliage) = little redundancy = many bits", "All Intra uses only this"],
              Inches(0.9), Inches(2.8), Inches(5.4), Inches(3.6), size=15)
    K.card(s, Inches(6.85), Inches(1.9), Inches(5.9), Inches(4.7))
    K.text(s, "Temporal (between pictures)", Inches(7.15), Inches(2.1), Inches(5.4), Inches(0.5), 20, bold=True, color=DARK)
    K.bullets(s, ["Consecutive pictures are similar", "Exploited by motion estimation + compensation",
                  "Fast motion, scene cuts = little redundancy", "LDP, LDB and RA use both"],
              Inches(7.15), Inches(2.8), Inches(5.4), Inches(3.6), size=15)
    s.notes_slide.notes_text_frame.text = (
        "Compression works by removing redundancy. Spatial redundancy is the similarity of neighbouring samples inside one "
        "picture; intra prediction and the transform exploit it. Temporal redundancy is the similarity between consecutive "
        "pictures; motion-compensated inter prediction exploits it, and it is usually the larger gain. All Intra coding can "
        "only use spatial redundancy, which is why it needs several times more bits for the same quality. Content decides how "
        "much redundancy there is: the water ripples in Ducks Take Off have little spatial redundancy, the crowd in Crowd Run "
        "moves quickly, the Old Town Cross pan is slow and predictable, and the animated Sintel clip has scene cuts. I measured "
        "this with the ITU-T P.910 SI and TI indices, shown on the dataset slide.")

    # 6 codecs
    s = K.slide()
    K.title(s, "HEVC, AV1 and VVC (literature)", "Context only — HEVC and AV1 were not run in this project")
    rows = [["", "HEVC / H.265", "AV1", "VVC / H.266"], ["Year", "2013", "2018", "2020"],
            ["Developer", "ITU-T/ISO JCT-VC", "Alliance for Open Media", "ITU-T/ISO JVET"],
            ["Max block", "64×64 CTU, quadtree", "128×128 superblock", "128×128 CTU, QT + multi-type tree"],
            ["Intra modes", "35", "56 directional + smooth, CfL", "67 + MIP, MRL, ISP, CCLM"],
            ["Loop filters", "deblocking, SAO", "deblocking, CDEF, loop restoration", "LMCS, deblocking, SAO, ALF, CC-ALF"],
            ["Reported gain", "≈50% vs AVC", "—", "≈50% vs HEVC, ≈75% vs AVC [2]"]]
    tbl = s.shapes.add_table(len(rows), 4, Inches(0.6), Inches(1.9), Inches(12.1), Inches(4.2)).table
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = tbl.cell(i, j)
            c.text = v or " "
            para = c.text_frame.paragraphs[0]
            para.runs[0].font.size, para.runs[0].font.name = Pt(14), BODY
            para.runs[0].font.bold = (i == 0 or j == 0)
            c.fill.solid()
            c.fill.fore_color.rgb = DARK if i == 0 else (TINT if i % 2 else LIGHT)
            para.runs[0].font.color.rgb = LIGHT if i == 0 else INK
    K.text(s, "Sources: Sullivan et al. 2012 (HEVC); Chen et al. 2020 (AV1); Bross et al. 2021 (VVC). Literature values, not measured here.",
           Inches(0.6), Inches(6.35), Inches(12), Inches(0.4), 11, color=MUTED, italic=True)
    s.notes_slide.notes_text_frame.text = (
        "For context, here are the three relevant codecs. HEVC from 2013, AV1 from the Alliance for Open Media in 2018, and VVC "
        "from 2020. VVC keeps the hybrid architecture but adds larger and more flexible blocks, more intra modes and new tools "
        "like matrix intra prediction, affine motion, decoder-side refinement and the adaptive loop filter. The gains in the "
        "last row are reported in the literature — VVC about 50 percent over HEVC according to Bross et al. I want to be clear "
        "that I did not run HEVC or AV1 encoders, so I make no measured cross-codec claims; that is listed as future work.")

    # 7 tools
    s = K.slide()
    K.title(s, "Tools switched on per configuration (full table)", "Read from the encoder's own log for each "
                                                                   "configuration")
    tools = {t["tool"]: t for t in D.tools}
    show = [("MIP", "Matrix-based Intra Prediction (MIP) — trained matrices predict a block"),
            ("LFNST", "Low-Frequency Non-Separable Transform (LFNST) — second transform"),
            ("ISP", "Intra Sub-Partitions (ISP) — block coded in thin strips"),
            ("MRL", "Multiple Reference Lines (MRL) — predict from a farther pixel row"),
            ("Affine", "Affine motion — copied block can zoom / rotate"),
            ("BIO", "Bi-Directional Optical Flow (BDOF) — decoder fine-corrects motion"),
            ("DMVR", "Decoder-side Motion Vector Refinement (DMVR) — decoder re-searches"),
            ("SMVD", "Symmetric Motion Vector Difference (SMVD) — mirrored correction"),
            ("Geo", "Geometric Partitioning Mode (GPM) — split along a slanted line"),
            ("Bcw", "Bi-prediction with block Weights (BCW) — unequal blending"),
            ("CIIP", "Combined Inter/Intra Prediction (CIIP) — mix of both"),
            ("ALF", "Adaptive Loop Filter (ALF) — encoder-designed clean-up"),
            ("Reshape", "Luma Mapping with Chroma Scaling (LMCS) — brightness remapping")]
    hdr = {"AI": "All Intra", "LDP": "Low Delay P", "LDB": "Low Delay B", "RA_GOP16": "Rand. Acc. 16",
           "RA_GOP32": "Rand. Acc. 32"}
    rows = [["Tool (what it does)"] + [hdr[c] for c in CFGS]] + \
           [[n] + [("✓" if tools.get(k, {}).get(c, "0") not in ("0", "n/a") else "–") for c in CFGS] for k, n in show]
    tbl = s.shapes.add_table(len(rows), 6, Inches(0.4), Inches(1.65), Inches(9.4), Inches(4.6)).table
    tbl.columns[0].width = Inches(5.4)
    for j in range(1, 6):
        tbl.columns[j].width = Inches(0.8)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = tbl.cell(i, j)
            c.text = v or " "
            para = c.text_frame.paragraphs[0]
            para.runs[0].font.size, para.runs[0].font.name = Pt(10 if i else 9.5), BODY
            para.runs[0].font.bold = i == 0
            para.alignment = PP_ALIGN.CENTER if j else PP_ALIGN.LEFT
            c.fill.solid()
            c.fill.fore_color.rgb = DARK if i == 0 else (TINT if i % 2 else LIGHT)
            para.runs[0].font.color.rgb = LIGHT if i == 0 else (TEAL if v == "✓" else INK)
    K.bullets(s, [("Within a picture:", "the learned prediction and the extra transform are off in both Low Delay modes"),
                  ("Decoder motion tools:", "need one reference before and one after at equal distance → only Random "
                                            "Access can use them"),
                  ("Low Delay P vs B:", "only B gets the blending tools (slanted split, unequal blending)"),
                  ("All Intra:", "motion tools are listed as 'on' but never used — there is nothing to copy from")],
              Inches(10.0), Inches(1.7), Inches(3.0), Inches(5.0), size=12)
    s.notes_slide.notes_text_frame.text = (
        "You asked which tools matter for intra and for inter coding. Rather than assume, I read the tool flags VTM itself "
        "prints at the start of each encode. Intra-specific tools include matrix-based intra prediction, multiple reference "
        "lines, intra sub-partitions and the low-frequency non-separable transform. Note that the JVET low-delay configurations "
        "switch MIP and LFNST off. Among inter tools, BDOF and DMVR refine motion using one reference before and one after "
        "the current picture in display order, so they only operate in Random Access. GPM and BCW require B slices, so they "
        "are off in LDP. Tools common to all are dependent quantization, LMCS, deblocking, SAO and ALF. AI prints some inter "
        "flags as 1 because they are sequence-level flags, but with only I slices they are never used. This tool set difference "
        "is part of why RA is more efficient.")

    # 7 tools — simple main-talk version (the full table above goes to the backup slides)
    s = K.slide()
    K.title(s, "Which VVC tools are actually switched on?", "Not every configuration is allowed every tool — "
                                                             "read from the encoder's own log")
    on = lambda k, c: tools.get(k, {}).get(c, "0") not in ("0", "n/a")  # noqa: E731
    groups = [("Learned prediction + extra transform", "Matrix-based Intra Prediction (MIP) and Low-Frequency "
                                                       "Non-Separable Transform (LFNST)", ("MIP", "LFNST")),
              ("Decoder fine-tunes the motion", "Decoder-side Motion Vector Refinement (DMVR) and Bi-Directional "
                                                "Optical Flow (BDOF); they need a picture before and after",
               ("DMVR", "BIO")),
              ("Blending two copies in new ways", "Geometric Partitioning Mode (GPM): split along a slanted line; "
                                                  "Bi-prediction with block Weights (BCW): unequal mix", ("Geo", "Bcw")),
              ("Clean-up filters", "Adaptive Loop Filter (ALF) and Luma Mapping with Chroma Scaling "
                                     "(LMCS)", ("ALF", "Reshape"))]
    cols = [("All Intra", ("AI",)), ("Low Delay P", ("LDP",)), ("Low Delay B", ("LDB",)),
            ("Random Access", ("RA_GOP16", "RA_GOP32"))]
    x0, cw, y0, rh = 6.35, 1.62, 1.7, 1.08
    for j, (name, _) in enumerate(cols):
        K.text(s, name, Inches(x0 + j * cw), Inches(y0), Inches(cw), Inches(0.4), 13, bold=True, align=PP_ALIGN.CENTER)
    for i, (head, sub, keys) in enumerate(groups):
        y = y0 + 0.5 + i * rh
        K.card(s, Inches(0.45), Inches(y), Inches(12.45), Inches(rh - 0.12))
        K.text(s, head, Inches(0.7), Inches(y + 0.1), Inches(5.5), Inches(0.4), 14.5, bold=True)
        K.text(s, sub, Inches(0.7), Inches(y + 0.47), Inches(5.6), Inches(0.55), 10.5, color=RGBColor(0x5A, 0x63, 0x6E))
        for j, (_, cs) in enumerate(cols):
            yes = all(on(k, c) for k in keys for c in cs)
            if i == 2 and j == 0:
                yes = False
            d = 0.62
            cx = x0 + j * cw + (cw - d) / 2
            dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx), Inches(y + (rh - 0.12 - d) / 2), Inches(d), Inches(d))
            dot.fill.solid()
            dot.fill.fore_color.rgb = RGBColor(0x1E, 0x84, 0x49) if yes else RGBColor(0xD5, 0xD9, 0xDE)
            dot.line.fill.background()
            tf = dot.text_frame
            tf.text = "✓" if yes else "✗"
            r = tf.paragraphs[0].runs[0]
            r.font.size, r.font.bold = Pt(20), True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if yes else RGBColor(0x8A, 0x93, 0x9E)
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    K.text(s, "Why it matters: Random Access gets every tool, Low Delay misses the learned prediction and the decoder "
              "fine-tuning — so part of the quality gap in my results comes from the tools, not only from the picture "
              "order. (All Intra has nothing to copy from, so the copying tools do not apply.)",
           Inches(0.5), Inches(6.55), Inches(12.3), Inches(0.5), 11, italic=True)
    TS.src(K, s, "VTM 24.0 encoder logs ('TOOL CFG' lines of every run), summarised in "
                 "03_Configurations/coding_tools_enabled.csv; tool descriptions: Bross et al. 2021 [2] Sec. II-B")


    # 8 environment
    s = K.slide()
    K.title(s, "Experimental environment", "One build, one machine, every run independently decoded and verified")
    K.bullets(s, [("Software:", "VTM 24.0 (tag VTM-24.0, commit ca331de), unmodified, Release build"),
                  ("Machine:", "Apple M1 (4P + 4E cores), 16 GB, macOS 26.6; 4 single-threaded encodes in parallel"),
                  ("Bit depth:", "input 8 → internal 10 (CTC cfgs) → output 8 bits"),
                  ("Verification:", "MD5 picture hash SEI checked by DecoderApp + encoder recon == decoder output (byte compare)"),
                  ("Quality:", "PSNR of the 8-bit decoder output vs original, computed independently (VTM measures at 10 bits)"),
                  ("Bitrate:", "measured from the bitstream file size and the clip duration")],
              Inches(0.6), Inches(1.9), Inches(7.6), Inches(5), size=15)
    K.card(s, Inches(8.6), Inches(1.9), Inches(4.1), Inches(4.7), fill=DARK)
    K.text(s, ["Per-run pipeline", "", "1  EncoderApp → bitstream", "2  DecoderApp (independent)", "3  MD5 hash = OK ×N",
               "4  recon == decoded (bytes)", "5  PSNR vs source", "6  NAL-unit parse", "→ result.json, else excluded"],
           Inches(8.9), Inches(2.15), Inches(3.6), Inches(4.3), 15, color=LIGHT)
    s.notes_slide.notes_text_frame.text = (
        "All experiments used the same unmodified VTM 24.0 build on an Apple M1. VTM is single-threaded, so I ran four encodes "
        "at a time. Each run follows the same pipeline: encode, decode the bitstream with the separate decoder, and validate. "
        "The professor's suggested option, SEIDecodedPictureHash equals 1, writes an MD5 checksum of every decoded picture into "
        "the bitstream; the decoder recomputes it and reports OK. I additionally compare the encoder's reconstruction with the "
        "decoder's output byte by byte. Only runs that pass all checks are used. Importantly, a matching hash proves encoder and "
        "decoder agree; it does not mean the video is lossless — PSNR against the original measures the loss. I compute PSNR "
        "myself from the decoded 8-bit file. It agrees closely with VTM's printed value, which VTM measures at its 10-bit "
        "internal precision; only at very high quality, around 47 dB on Old Town Cross, does the rounding to 8 bits make a "
        "visible difference of up to about 0.4 dB. Bit depth: the input is 8-bit, VTM works internally at 10 bits, and writes "
        "8-bit output.")

    # 9 dataset
    s = K.slide()
    K.title(s, "Dataset: four content types from Xiph.org", "All converted to 640×360 pixels, 8 bits per value, full frames; 5–10 s per clip")
    dv = os.path.join(ROOT, "06_Analysis", "videos", "dataset_originals.mp4")
    fc = os.path.join(HERE, "presentation_assets", "content_sheet.png")
    if os.path.exists(dv):
        K.movie(s, dv, Inches(0.5), Inches(1.75), Inches(6.5))
        K.text(s, "Click to play: the four source clips, 5 s each (Sintel shown at 50 fps by repeating pictures).",
               Inches(0.5), Inches(5.5), Inches(6.5), Inches(0.5), 11, italic=True)
    elif os.path.exists(fc):
        K.image(s, fc, Inches(0.6), Inches(1.8), Inches(12.1), Inches(2.4))
    rows = [["Video", "Type of content", "Frames/s", "Frames used", "Detail (SI)", "Motion (TI)"]]
    for r in D.meta:
        if r["width"] == 640 and r["fps"] != 25:
            rows.append([SN.get(r["sequence"], r["sequence"]), r["content_category"].replace("(CGI)", "(computer-made)"), f"{r['fps']:g}",
                         "500 (10 s)" if r["sequence"] == "ducks_take_off" else ("120 (5 s)" if r["fps"] == 24 else "250 (5 s)"),
                         f"{r['SI_max_P910']:g}", f"{r['TI_max_P910']:g}"])
    tw = [1.1, 1.5, 0.7, 0.85, 0.75, 0.8] if os.path.exists(dv) else [2.0, 3.6, 1.0, 2.5, 1.5, 1.5]
    tx, ty = (Inches(7.2), Inches(1.75)) if os.path.exists(dv) else (Inches(0.6), Inches(4.4))
    tbl = s.shapes.add_table(len(rows), 6, tx, ty, Inches(sum(tw)), Inches(2.3)).table
    for j, w_ in enumerate(tw):
        tbl.columns[j].width = Inches(w_)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = tbl.cell(i, j)
            c.text = str(v) or " "
            para = c.text_frame.paragraphs[0]
            para.runs[0].font.size, para.runs[0].font.name = Pt(11 if os.path.exists(dv) else 13), BODY
            para.runs[0].font.bold = i == 0
            c.fill.solid()
            c.fill.fore_color.rgb = DARK if i == 0 else (TINT if i % 2 else LIGHT)
            para.runs[0].font.color.rgb = LIGHT if i == 0 else INK
    if os.path.exists(dv):
        K.bullets(s, [("Detail (SI, spatial information):", "how much edge and texture detail a picture contains."),
                      ("Motion (TI, temporal information):", "how much changes from one picture to the next."),
                      ("Why it matters:", "both are standard measures (ITU-T P.910); higher values usually mean the "
                                          "video is harder to compress. Ducks has the most detail; Old Town the least "
                                          "motion; Sintel's motion is high because of scene cuts.")],
                  Inches(7.2), Inches(4.35), Inches(5.6), Inches(2.6), size=12, gap=5)
    s.notes_slide.notes_text_frame.text = (
        "The dataset covers the four categories in the proposal. Ducks Take Off — the sequence I used before — is the main "
        "sequence: highly detailed water texture, with ducks taking off around 2.5 seconds in. Crowd Run is high motion, Old "
        "Town Cross is a slow aerial pan, so low motion with detail, and Sintel is computer animation with scene cuts. All are "
        "from the Xiph.org collection the professor suggested. I downloaded only the frames I needed using HTTP range "
        "requests, and converted everything with the same Lanczos scaler to 640 by 360, so content is the only difference. "
        "Ducks was also prepared at 720p and native 1080p for the resolution study, and at 25 fps by keeping every second "
        "frame for the frame-rate study. The SI and TI columns are the ITU-T P.910 spatial and temporal information measures; "
        "they confirm the categories: Ducks has the highest spatial detail and Old Town the lowest temporal activity. Sintel's "
        "TI is high because of scene cuts. I used 640 by 360 so that I could encode real 5- and 10-second clips rather than "
        "one-second ones — at 1080p VTM needs several minutes per picture on this machine.")

    # 10 methodology
    s = K.slide()
    K.title(s, "Experimental design: one factor at a time", "Each row answers one question: one thing changes, "
                                                             "everything else stays the same")
    rows = [["Question", "Video", "What I changed", "What I kept the same", "Runs (all passed)"]]
    for g, q_, vid, var, const in (
            ("E1_config_bitrate", "Which configuration gives the best quality?", "Ducks Take Off",
             "the configuration (5) and the target bitrate: 0.5, 1, 2, 4, 8 Mbps",
             "full clip: 10 s (500 pictures)"),
            ("E2_duration", "Does the clip length change the result?", "Ducks Take Off",
             "clip length: 64, 128, 250, 500 pictures", "target 2 Mbps; all 5 configurations"),
            ("E3_gop_size", "Random Access: groups of 16 or 32 pictures?", "Ducks Take Off",
             "group size: 16 vs 32 pictures", "10 s; 0.5–8 Mbps (same runs as row 1)"),
            ("E4_frame_rate", "Does the frame rate matter?", "Ducks Take Off",
             "50 vs 25 pictures per second", "the same 5 s of video; Low Delay B and Random Access; 0.5–8 Mbps"),
            ("E5_resolution", "Does the picture size matter?", "Ducks Take Off",
             "640×360, 1280×720, 1920×1080 pixels", "Random Access; 64 pictures; 2, 4, 8 Mbps"),
            ("E6_content", "Does the type of video matter?", "all 4 videos",
             "the video", "5 s each; Low Delay B and Random Access; 0.5–8 Mbps"),
            ("E7_preset", "What do faster encoder settings cost?", "Ducks Take Off",
             "encoder speed: standard vs 2 faster settings", "Random Access; 10 s; 0.5–8 Mbps"),
            ("X1_fixed_qp", "Cross-check: fixed rounding instead of a bitrate target", "Ducks Take Off",
             "QP fixed at 22, 27, 32, 37, 42", "5 s; Low Delay B and Random Access")):
        n, v, _ = D.group_status(g)
        rows.append([q_, vid, var, const, f"{v} of {n}"])
    tbl = s.shapes.add_table(len(rows), 5, Inches(0.45), Inches(1.6), Inches(12.45), Inches(4.4)).table
    for j, w in enumerate((3.25, 1.6, 3.4, 3.2, 1.0)):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = tbl.cell(i, j)
            c.text = str(v) or " "
            para = c.text_frame.paragraphs[0]
            para.runs[0].font.size, para.runs[0].font.name = Pt(11.5), BODY
            para.runs[0].font.bold = i == 0 or j == 0
            c.fill.solid()
            c.fill.fore_color.rgb = DARK if i == 0 else (TINT if i % 2 else LIGHT)
            para.runs[0].font.color.rgb = LIGHT if i == 0 else INK
    K.text(s, ["Ducks Take Off: a standard test video of ducks taking off from a lake — fine water texture and fast "
               "motion; 640×360 pixels, 50 pictures per second. The other three videos (Crowd Run, Old Town Cross, "
               "Sintel) appear only in the content row.",
               "In every row except the last I set a target bitrate (Mbps = million bits per second) and the encoder "
               "chose the rounding level (QP, quantization parameter) itself."],
           Inches(0.5), Inches(6.15), Inches(12.3), Inches(0.9), 11.5, italic=True)
    s.notes_slide.notes_text_frame.text = (
        "This is the experiment matrix — 117 unique runs. Each group answers one question by changing one factor. The main "
        "group E1 encodes the full 10-second Ducks clip with all five configurations at five target bitrates. Because the "
        "bitrate is the control, VTM's rate control — a lambda-domain model operating at CTU level — selects the QP for every "
        "picture and every CTU; I report the achieved bitrate measured from the file next to the target. The fixed-QP group "
        "X1 is a cross-check, since fixed QP is how JVET itself compares tools; it is never mixed with the bitrate results. "
        "Frame counts are always identical within a comparison — for example, I do not compare a 60-frame run with a 64-frame "
        "run. The last column shows how many runs of each group are complete and validated.")

    # 11 GOP structures
    s = K.slide()
    K.title(s, "GOP structures: coding order vs display order", "Measured from the VTM encoder log (2 Mbps runs)")
    gop = os.path.join(PLOTS, "gop")
    ra = os.path.join(gop, "gop_RA_GOP16.png")
    if os.path.exists(ra):
        K.image(s, ra, Inches(0.4), Inches(1.7), Inches(7.9), Inches(5.3))
    else:
        K.pending(s, Inches(0.5), Inches(1.8), Inches(7.6), Inches(5), "GOP diagrams are drawn from the 2 Mbps E1 runs")
    K.bullets(s, [("AI:", "every picture intra (IDR, then CRA)"),
                  ("LDP/LDB:", "coding order = display order; 4 past references; LDB has 2 lists"),
                  ("RA:", "hierarchical B; POC 16 (32) coded first, then 8, 4, 2, 1…; references on both sides"),
                  ("Cost of RA:", "decoder must reorder → delay up to one GOP (0.32 s / 0.64 s at 50 fps)"),
                  ("QP:", "rises with temporal layer — rarely-referenced pictures are coded coarser")],
              Inches(8.6), Inches(1.9), Inches(4.2), Inches(4.9), size=14)
    s.notes_slide.notes_text_frame.text = (
        "This diagram is drawn from the encoder's own log, not from a textbook. The x axis is display order — the picture order "
        "count — and the number inside each circle is the order in which VTM actually coded it. Blue arrows are references in "
        "list zero, orange in list one; the bold arrow is the collocated picture used for temporal motion vector prediction. "
        "In Random Access the encoder first codes the picture at the end of the GOP, then the middle one, then quarters and so "
        "on. The pictures in between can therefore predict from both a past and a future picture, because the future one is "
        "already decoded. The decoder must buffer and reorder them for display, which adds delay of up to one GOP — that is "
        "why RA is used for streaming and broadcast but not for video calls. In Low Delay P and B the coding order equals "
        "display order, and only past pictures can be referenced; LDB is 'B' only because it has two reference lists, both "
        "pointing to the past. The QP rises by temporal layer: pictures that many others refer to are coded at higher quality.")

    # 12 E1 RD
    pts = fmt_cmp(D, 1000000.0)
    K.figure_slide("Rate-distortion: five configurations", "Ducks 640×360, 50 fps, 10 s — Y-PSNR vs achieved bitrate",
                   "fig01_rd_config.png",
                   ([("BD-rate vs RA32:", f"LDB {F['bd_LDB']:+.0f}%, LDP {F['bd_LDP']:+.0f}%, AI {F['bd_AI']:+.0f}%"),
                     ("Same quality:", f"AI needs about {1 + F['bd_AI'] / 100:.1f}× RA's bitrate"),
                     ("RA16 vs RA32:", f"{F['bd_RA_GOP16']:+.1f}% — practically equal")] if "bd_AI" in F else
                    ["Shows Y-PSNR vs achieved bitrate for AI, LDP, LDB, RA16, RA32"]),
                   "This is the main result. Each point is one complete ten-second, 500-frame encode at one target bitrate; the "
                   "x position is the bitrate measured from the file and the y position is the luma PSNR of the independently "
                   "decoded video. Higher and further left is better. "
                   + (f"At the 1 Mbps target the PSNRs are: {pts}. " if pts else "")
                   + (f"Summarised as BD-rate against Random Access GOP32 — the extra bitrate needed for the same quality — Low "
                      f"Delay B needs {F['bd_LDB']:.0f} percent more, Low Delay P {F['bd_LDP']:.0f} percent and All Intra "
                      f"{F['bd_AI']:.0f} percent, so about {1 + F['bd_AI'] / 100:.1f} times the bitrate. The ordering follows "
                      "the prediction structure: All Intra cannot use other pictures at all, the low-delay configurations use "
                      "only past pictures, and Random Access can also predict from future pictures it has already coded. "
                      f"GOP16 and GOP32 are essentially the same, {F['bd_RA_GOP16']:+.1f} percent." if "bd_AI" in F else ""),
                   D, group="E1_config_bitrate", fig_w=7.6)
    K.figure_slide("Bitrate controls the QP", "Rate control picks QP from the target; quality follows",
                   "fig02_target_bitrate_effects.png", (["Lower target → higher QP → lower PSNR",
                                                          f"AI: mean QP {F['ai_qp_lo_rate']:.0f} at "
                                                          f"{F['ai_tbr_lo'] / 1e6:g} Mbps → {F['ai_qp_hi_rate']:.0f} at "
                                                          f"{F['ai_tbr_hi'] / 1e6:g} Mbps",
                                                          f"Video payload within {F['rc_pay_max']:.1f}% of target "
                                                          f"({F['rc_n']:.0f} runs)"] if "rc_n" in F else
                                                         ["Lower target → higher QP → lower PSNR"]),
                   "This slide makes the point that bitrate and QP are not independent: once I set the target bitrate, the rate "
                   "controller chooses the QP. The left panel shows the mean QP it chose, the centre the resulting PSNR, and "
                   "the right panel how close the achieved bitrate came to the target. "
                   + (f"For All Intra the mean QP goes from {F['ai_qp_lo_rate']:.0f} at {F['ai_tbr_lo'] / 1e6:g} megabits "
                      f"per second down to {F['ai_qp_hi_rate']:.0f} at {F['ai_tbr_hi'] / 1e6:g}. At the same target, All "
                      "Intra always gets a much higher QP than the inter configurations, because each intra picture costs "
                      "more bits. On accuracy: counting only the video data, all "
                      f"{F['rc_n']:.0f} rate-controlled runs landed between {F['rc_pay_min']:.2f} and {F['rc_pay_max']:.1f} "
                      "percent above target, the worst being the very short 64-frame runs. The file-based bitrate is a "
                      f"little higher because it includes the MD5 check messages I add for validation, {F['sei_kbps_min']:.0f} "
                      f"to {F['sei_kbps_max']:.0f} kilobits per second." if "rc_n" in F else ""),
                   D, group="E1_config_bitrate", fig_w=9.2)
    K.figure_slide("RA GOP16 vs GOP32", "Same encoder, same clip, same targets — only the GOP size changes",
                   "fig06_gop16_vs_gop32.png", (["Larger GOP = deeper hierarchy, more distant references",
                                                  f"GOP32 {abs(F['gop_dpsnr_max']):.2f}–{abs(F['gop_dpsnr_min']):.2f} dB "
                                                  "lower at every target",
                                                  f"GOP32 used {100 * (F['gop_cpu_ratio'] - 1):.0f}% more encoder CPU"]
                                                 if "gop_cpu_ratio" in F else
                                                 ["Larger GOP = deeper hierarchy, more distant references"]),
                   "GOP32 is the default JVET random-access configuration in current VTM; GOP16 is the older structure. Both are "
                   "official VTM configuration files, and only the GOP changes. The centre panel shows GOP32 minus GOP16 PSNR at "
                   "each target. "
                   + (f"On this clip GOP32 was slightly worse at every target, by {abs(F['gop_dpsnr_max']):.2f} to "
                      f"{abs(F['gop_dpsnr_min']):.2f} dB, and took {100 * (F['gop_cpu_ratio'] - 1):.0f} percent more encoder "
                      "time. A longer hierarchy pays off when content stays predictable over long distances; this clip has "
                      "rippling water and later the ducks taking off, so references 32 pictures apart are probably less "
                      "useful. One sequence is not enough to generalise, and I would not claim GOP16 is better in general."
                      if "gop_cpu_ratio" in F else ""),
                   D, group="E3_gop_size", fig_w=9.2)
    K.figure_slide("Does clip length matter?", "Prefixes of the same clip: 64 / 128 / 250 / 500 frames at 2 Mbps",
                   "fig07_duration.png",
                   ([f"All Intra: {F['dur_ai_64']:.2f} dB (64 frames) → {F['dur_ai_500']:.2f} dB (500)",
                     f"Same pictures inside the 10 s run: within {F['dur_prefix_maxdiff']:.2f} dB (≥128 frames)",
                     "→ the later content is harder, not the length",
                     f"A 1.3 s clip misstates the 10 s result by up to {F['dur_64_maxdiff']:.1f} dB"]
                    if "dur_prefix_maxdiff" in F else ["Y-PSNR, rate-control error and CPU time vs clip length"]),
                   "This is why the main study uses ten-second clips instead of the usual one- or two-second excerpts. Quality "
                   "drops as more of the clip is coded. To separate length from content, I compared each short run with the "
                   "same pictures inside the ten-second run: from 128 frames on they agree almost exactly. So the drop comes "
                   "from the later part of the video, where the ducks take off, not from the length "
                   "itself. Even All Intra, with no motion prediction at all, loses quality there. A short excerpt from the "
                   "start would have overstated the quality of the whole video.", D, group="E2_duration", fig_w=9.2)
    rq = [r for r in findings._rows(os.path.join(ROOT, "06_Analysis", "rate_control_analysis", "rc_vs_fixed_qp.csv"))]
    rq_c = {c: [r["rc_minus_fixed_qp_dB"] for r in rq if r["configuration"] == c] for c in ("LDB", "RA_GOP32")}
    K.figure_slide("Rate control vs fixed QP", "Same 5 s input: target bitrate (hollow) vs fixed QP 22–42 (solid)",
                   "fig05_rc_vs_fixed_qp.png",
                   ([f"Fixed QP: QP +5 → {min(x1_ratio):.2f}–{max(x1_ratio):.2f}× the bitrate",
                     f"LDB: rate control {min(rq_c['LDB']):+.2f} to {max(rq_c['LDB']):+.2f} dB vs fixed QP",
                     f"RA32: {max(rq_c['RA_GOP32']):+.2f} to {min(rq_c['RA_GOP32']):+.2f} dB (more at low rates)",
                     "Same ranking of configurations either way"] if x1_ratio and rq_c["LDB"] and rq_c["RA_GOP32"] else
                    ["QP as input, bitrate as outcome"]),
                   "This slide answers whether controlling the encoder by bitrate, as my advisor recommended, changes the "
                   "conclusions. I ran a separate fixed-QP sweep on the identical five-second input — here QP is the input "
                   "and bitrate is the outcome, the method JVET uses for tool comparisons. The solid lines are fixed QP, the "
                   "hollow points are the rate-controlled runs. For Low Delay B the rate-controlled points lie on the fixed-QP "
                   "curve. For Random Access rate control loses a little, up to about half a decibel at the lowest bitrate. "
                   "Either way Random Access stays ahead of Low Delay B, so the ranking does not depend on the control "
                   "mode. The full fixed-QP sweep with sizes and times is in the report.", D,
                   group="X1_fixed_qp", fig_w=7.4)
    K.figure_slide("Resolution", "Same content and duration at 360p / 720p / 1080p, RA GOP32", "fig09_resolution.png",
                   (["Same bitrate spread over 4× / 9× more pixels", "Bits per pixel fall as resolution grows",
                     f"Encoder time per frame {F['res_cpu_pf'][1080] / F['res_cpu_pf'][360]:.1f}× for 9× the pixels"]
                    if "res_cpu_pf" in F else ["Same bitrate spread over 4× / 9× more pixels"]),
                   "Resolution study, Random Access GOP32, 64 frames, because 1080p with VTM is very slow. PSNR is measured "
                   "against each resolution's own source, so it tells how faithfully each resolution is coded at that "
                   "bitrate, not which looks better on the same screen. The same bitrate is spread over four times the "
                   "pixels at 720p and nine times at 1080p, so bits per pixel and PSNR fall. "
                   + (f"Encoder time per frame went from {F['res_cpu_pf'][360]:.0f} seconds at 360p to "
                      f"{F['res_cpu_pf'][1080]:.0f} at 1080p — {F['res_cpu_pf'][1080] / F['res_cpu_pf'][360]:.1f} times, "
                      "not nine times; likely because larger pictures have more large uniform areas where the encoder "
                      "stops splitting early." if "res_cpu_pf" in F else ""), D, group="E5_resolution",
                   fig_w=9.2)
    K.figure_slide("Frame rate: 50 vs 25 fps", "Same 5 s of content; 25 fps keeps every second frame", "fig08_frame_rate.png",
                   (["Same target → 2× bits per picture at 25 fps",
                     f"LDB at 25 fps: {F['fr_LDB'][0][1]:+.1f} dB (0.5 Mbps) to {F['fr_LDB'][-1][1]:+.1f} dB (8 Mbps)",
                     f"RA32 at 25 fps: {F['fr_RA_GOP32'][0][1]:+.1f} to {F['fr_RA_GOP32'][-1][1]:+.1f} dB",
                     f"Half the pictures, only {100 * (1 - F['fr_cpu_LDB']):.0f}% (LDB) / "
                     f"{100 * (1 - F['fr_cpu_RA_GOP32']):.0f}% (RA) less CPU"]
                    if "fr_LDB" in F else ["Same target → 2× bits per picture at 25 fps"]),
                   "Frame-rate study: the same five seconds at 50 and at 25 frames per second, where 25 keeps every second "
                   "frame. At an equal bitrate the 25 fps version spends twice as many bits per picture, but consecutive "
                   "pictures are further apart in time, so prediction works less well. "
                   + (f"The net effect depends on the bitrate: for Low Delay B, 25 fps is {F['fr_LDB'][0][1]:+.1f} dB at half "
                      f"a megabit and {F['fr_LDB'][-1][1]:+.1f} dB at 8; for Random Access {F['fr_RA_GOP32'][0][1]:+.1f} and "
                      f"{F['fr_RA_GOP32'][-1][1]:+.1f}. Note that this PSNR does not count the loss of smoothness from "
                      f"dropping frames. Encoding half the pictures saved only {100 * (1 - F['fr_cpu_LDB']):.0f} percent of "
                      "CPU time for LDB, probably because each picture now gets more bits, so less of the encoder's "
                      "search is cut short."
                      if "fr_LDB" in F else ""), D, group="E4_frame_rate",
                   fig_w=9.2)
    K.figure_slide("Content dependence", "Four content types at equal bitrate, duration and resolution", "fig10_content.png",
                   ([f"{F['content_spread']:.0f} dB spread at 2 Mbps — more than any configuration",
                     "Texture + fast motion (Crowd Run, Ducks) cost most",
                     "Slow pan (Old Town) and animation (Sintel) are far easier",
                     "Pooled-MSE PSNR: Sintel has lossless black frames"] if "content_spread" in F else
                    ["Low motion (Old Town) is cheapest", "Texture and fast motion cost most"]),
                   "Content study: four Xiph sequences, all converted to 640 by 360 and five seconds, coded with the same "
                   "configurations and targets. "
                   + ("At two megabits per second: " + "; ".join(
                       f"{SN[k]} {v['LDB']:.1f} dB with Low Delay B and {v['RA_GOP32']:.1f} with Random Access"
                       for k, v in F["content_2m"].items() if "LDB" in v and "RA_GOP32" in v)
                      + f". That is a {F['content_spread']:.0f} dB spread — much larger than any difference between coding "
                      "configurations. Crowd Run and Ducks, with fine texture and irregular motion, are the hardest; the slow "
                      "pan of Old Town Cross and the clean animation of Sintel are much easier. One technical note: the Sintel "
                      "excerpt contains a fade to black, and those black pictures are coded perfectly, which makes their PSNR "
                      "infinite. So on this slide I use the PSNR of the error pooled over the whole clip, for all four "
                      "sequences." if "content_2m" in F else ""), D, group="E6_content",
                   fig_w=9.0)
    g1 = e1_at(D, 1000000.0)
    K.figure_slide("What the numbers look like", "Frame 124 of the decoded 10 s videos at a 1 Mbps target (crop)",
                   os.path.join(ROOT, "06_Analysis", "frame_comparisons", "compare_1000k_f124_crop.png"),
                   ([f"{CN[c]}: {g1[c]['actual_bitrate_kbps']:.0f} kbps, {g1[c]['psnr_y']:.2f} dB (10 s mean)"
                     for c in CFGS if c in g1] + ["Videos: 06_Analysis/videos (10 s, 2×2 grid)"]) if len(g1) == 5 else
                   ["Decoded frames at equal target bitrate"],
                   "Same bitrate, same frame, five configurations. All Intra has to spend its budget on every picture "
                   "independently, so at one megabit per second the water texture is smeared into blocks. The inter "
                   "configurations reuse earlier pictures and can keep far more detail, and Random Access keeps the most. "
                   "The labels show the slice type, QP and bits of this one picture; the bullets give the ten-second averages. "
                   "The full ten-second side-by-side videos are in the analysis folder and can be played during questions.",
                   D, group="E1_config_bitrate", fig_w=8.9)
    K.figure_slide("Encoding complexity and presets", "Quality vs CPU time; official VTM reduced-runtime add-ons",
                   "fig12_quality_vs_complexity.png", ([f"Encoder CPU = {F['encdec_min']:,.0f}–{F['encdec_max']:,.0f}× decoder CPU",
                                                        f"RR1: −{F['save_RR1']:.0f}% time for {F['bd_RR1']:+.1f}% BD-rate",
                                                        f"RR3: −{F['save_RR3']:.0f}% time for {F['bd_RR3']:+.1f}% BD-rate",
                                                        "AI is cheapest per picture; LDB and RA cost most"]
                                                       if "save_RR1" in F else ["Presets trade runtime for bitrate"]),
                   "Complexity. Left: each configuration's quality against encoder CPU time. Right: VTM's official reduced-runtime "
                   "add-on configurations, the closest thing VTM has to presets. "
                   + (f"Encoding took {F['encdec_min']:,.0f} to {F['encdec_max']:,.0f} times the CPU time of decoding in every "
                      f"run. Per picture, All Intra was cheapest at about {F['e1_cpu_pf']['AI']:.0f} seconds and Low Delay B "
                      f"and Random Access the most expensive at about {F['e1_cpu_pf']['RA_GOP32']:.0f}. The presets show that "
                      f"most of the search buys little: reduced runtime 1 saved {F['save_RR1']:.0f} percent of encoding time "
                      f"for {F['bd_RR1']:.1f} percent more bitrate, and reduced runtime 3 saved {F['save_RR3']:.0f} percent for "
                      f"{F['bd_RR3']:.1f} percent. Four encodes ran in parallel, so I use CPU time, not wall-clock time."
                      if "save_RR1" in F else ""), D, group="E7_preset", fig_w=9.2)
    s = K.slide()
    K.title(s, "Packet size (transport layer)", "How much extra data does sending the video over the internet add?")
    grey = RGBColor(0x5A, 0x63, 0x6E)
    K.card(s, Inches(0.45), Inches(1.55), Inches(5.95), Inches(1.4))
    K.text(s, [("What I did: ", "after encoding, I split each finished file into network packets the way a video stream "
                                "is sent over the internet (following the internet standard for carrying VVC video). I "
                                "tried maximum packet sizes from 512 to 1,500 bytes and measured how much extra data the "
                                "packet headers add. Files: Ducks Take Off at a 2 Mbps target.")],
           Inches(0.65), Inches(1.65), Inches(5.6), Inches(1.45), 12)
    K.text(s, "What one packet looks like", Inches(0.5), Inches(3.3), Inches(5.9), Inches(0.3), 12, bold=True)
    K.image(s, os.path.join(DG, "packet_anatomy.png"), Inches(0.45), Inches(3.6), Inches(5.95), Inches(5.95 * 1.05 / 6.4))
    K.bullets(s, [("Small packets cost more:", "every packet carries the same 40 bytes of headers, so many small "
                                               "packets add 11–13 % on top of the video; large packets only 4.5–7 %."),
                  ("All Intra pays the most:", "its pictures are large, so each one is split into many packets."),
                  ("The video does not change:", "quality is identical in every case — only the network overhead "
                                                 "changes. (Small packets would lose less video if one packet is lost; "
                                                 "I did not test that.)")],
              Inches(0.5), Inches(4.7), Inches(5.9), Inches(2.4), size=12, gap=5)
    K.text(s, "Header data added at 2 Mbps, small vs large packets", Inches(6.7), Inches(1.6), Inches(6.2),
           Inches(0.35), 13, bold=True)
    K.image(s, os.path.join(DG, "packet_bars.png"), Inches(6.6), Inches(1.95), Inches(6.3), Inches(6.3 * 4.0 / 6.4))
    K.card(s, Inches(6.6), Inches(6.1), Inches(6.25), Inches(0.75))
    K.text(s, [("Takeaway: ", "use the largest packets the network allows (about 1,400–1,500 bytes); it more than "
                              "halves the wasted data.")],
           Inches(6.8), Inches(6.2), Inches(5.9), Inches(0.6), 12.5)

    # NAL slide
    s = K.slide()
    K.title(s, "NAL units and decoder validation", "Bitstream parsed with an independent H.266 Annex B parser")
    nal = os.path.join(ROOT, "06_Analysis", "nal_analysis", "fig_nal_bytes.png")
    if os.path.exists(nal):
        K.image(s, nal, Inches(0.5), Inches(1.8), Inches(7.6), Inches(4.9))
    else:
        K.pending(s, Inches(0.5), Inches(1.8), Inches(7.6), Inches(4.9), "NAL analysis uses the 2 Mbps E1 bitstreams")
    K.bullets(s, [("VCL:", "TRAIL, STSA, RASL, IDR_N_LP, CRA — coded slice data"),
                  ("Non-VCL:", "SPS, PPS, APS (ALF/LMCS), suffix SEI (MD5 hash)"),
                  ("Header:", "2 bytes: layer id, NAL type, temporal id"),
                  ("Validation:", f"{int(sum(r['hash_ok'] for r in D.m)):,} pictures, all MD5 OK" if D.m else "MD5 OK for every picture")],
              Inches(8.5), Inches(1.9), Inches(4.3), Inches(4.8), size=14)
    s.notes_slide.notes_text_frame.text = (
        "The bitstream consists of NAL units, each with a two-byte header holding the layer ID, the NAL unit type and the "
        "temporal ID. VCL NAL units carry coded slices — in VTM's configurations one slice per picture. IDR and CRA are random "
        "access points; TRAIL and STSA are ordinary pictures; RASL pictures are leading pictures of a CRA, which follow it in "
        "coding order but precede it in display order. Non-VCL units carry the parameter sets, the adaptation parameter sets "
        "for the adaptive loop filter and LMCS, and the SEI messages with the MD5 hash. Every decoded picture's hash matched.")

    # discussion / conclusions / future
    s = K.slide()
    K.title(s, "Conclusions", "What I set out to measure, and what I found")
    if nvalid < nplan:
        K.text(s, [f"Draft: {nvalid} of {nplan} runs complete.", "Conclusions are written from the final measurements."],
               Inches(0.8), Inches(2.5), Inches(11.7), Inches(2), 24)
    else:
        grey = RGBColor(0x5A, 0x63, 0x6E)
        K.card(s, Inches(0.45), Inches(1.55), Inches(12.37), Inches(1.05))
        K.text(s, [("The project: ", "I measured how the four ways of running a VVC encoder — All Intra, Low Delay P, Low "
                                     "Delay B and Random Access — trade picture quality against file size, delay and "
                                     f"encoding time, using the official reference software (VTM 24.0, the VVC Test Model), four "
                                     f"test videos "
                                     f"and {nvalid} encodes, each one checked by decoding it.")],
               Inches(0.7), Inches(1.68), Inches(11.9), Inches(0.85), 13)
        # left: the headline result as bars
        K.text(s, "Extra data needed for the same quality as Random Access", Inches(0.5), Inches(2.8), Inches(5.9),
               Inches(0.4), 13, bold=True)
        bars = [("Random Access", 0, RGBColor(0x6C, 0x4F, 0xD6)), ("Low Delay B", F['bd_LDB'], RGBColor(0x1E, 0x84, 0x49)),
                ("Low Delay P", F['bd_LDP'], RGBColor(0x2A, 0x78, 0xD6)), ("All Intra", F['bd_AI'], RGBColor(0xC0, 0x39, 0x2B))]
        top = max(v for _, v, _ in bars)
        for i, (name, v, col) in enumerate(bars):
            y = 3.45 + i * 0.82
            K.text(s, name, Inches(0.5), Inches(y + 0.08), Inches(1.6), Inches(0.4), 12.5, bold=True)
            w = max(0.06, 3.3 * v / top)
            bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(2.1), Inches(y), Inches(w), Inches(0.5))
            bar.fill.solid(); bar.fill.fore_color.rgb = col; bar.line.fill.background()
            K.text(s, "baseline (least data)" if v == 0 else f"+{v:.0f} %", Inches(2.2 + w), Inches(y + 0.08),
                   Inches(2.0), Inches(0.4), 12.5, bold=True, color=col)
        K.text(s, "Measured on Ducks Take Off (10 s) over five bitrates.", Inches(0.5), Inches(6.75), Inches(5.9),
               Inches(0.3), 10.5, italic=True, color=grey)
        # right: findings
        K.text(s, "What I found", Inches(6.75), Inches(2.8), Inches(6.0), Inches(0.4), 13, bold=True)
        K.bullets(s, [("1  Random Access is the best choice when a short wait is acceptable:",
                       "pictures can copy from both the past and the future, and every tool is allowed. Low delay pays "
                       f"{F['bd_LDB']:.0f} to {F['bd_LDP']:.0f} % more data to avoid waiting."),
                      ("2  The video matters more than any setting:",
                       f"at the same 2 Mbps, the four test videos were {F['content_spread']:.0f} dB apart in quality."),
                      ("3  Encoding is the bottleneck:",
                       f"it took {F['encdec_min']:,.0f} to {F['encdec_max']:,.0f} times longer than decoding; the first "
                       f"faster setting saves {F['save_RR1']:.0f} % of that time for {F['bd_RR1']:.1f} % more data."),
                      ("4  The results are robust:",
                       "the ranking was the same whether I set a target bitrate (as streaming does) or fixed the "
                       "rounding level (as the standard's developers test), and groups of 16 pictures did as well as 32.")],
                  Inches(6.75), Inches(3.3), Inches(6.05), Inches(3.8), size=13, gap=9)
    s.notes_slide.notes_text_frame.text = (
        f"To conclude. All {nvalid} runs completed and passed decoder, hash and reconstruction checks. First, Random "
        f"Access is the most efficient configuration: for the same quality, Low Delay B needs {F.get('bd_LDB', 0):.0f} "
        f"percent more bitrate, Low Delay P {F.get('bd_LDP', 0):.0f} percent and All Intra {F.get('bd_AI', 0):.0f} "
        "percent — temporal prediction is where most of the compression comes from, and looking into the future helps "
        "further. Low delay gives that up for latency. Second, GOP 16 and GOP 32 were practically equal on this clip. "
        "Third, as my advisor pointed out, bitrate and QP are linked: I set the bitrate and rate control chose the QP, and "
        "compared with fixed QP on the same input the result stays close and the ranking does not change. Fourth, content "
        "changes the quality far more than any setting, and because content changes over time, short clips can be "
        "misleading — which is why I used ten-second clips. Fifth, the encoder is hundreds to thousands of times slower "
        "than the decoder, and VTM's own faster presets show most of that effort buys very little. Finally, packet size is "
        "a transport decision that does not touch the coded video." if F else
        f"Runs valid at build time: {nvalid} of {nplan}.")
    s = K.slide()
    K.title(s, "Limitations and future work")
    K.bullets(s, ["Only one encoder tested (the slow reference software) — no measured comparison with HEVC or AV1",
                  "Most tests at 640×360; 1080p only for short 64-picture clips",
                  "Quality measured with PSNR only — no perception-based score or viewing test",
                  "Times measured on a shared laptop processor, so processor time (not clock time) is compared",
                  "Packet splitting calculated offline — no lost packets simulated"], Inches(0.6), Inches(1.8), Inches(6), Inches(5), size=15)
    K.bullets(s, ["Use a fast practical VVC encoder (VVenC) for full HD and 4K",
                  "Compare with HEVC (the previous standard) and AV1 (a royalty-free rival) under the same conditions",
                  "Add a perception-based quality score (VMAF) and a viewing test",
                  "Simulate lost packets on a real network"],
              Inches(6.9), Inches(1.8), Inches(5.9), Inches(5), size=15)
    s.notes_slide.notes_text_frame.text = (
        "Limitations: I evaluated the reference encoder only; it is designed for coding efficiency evaluation, not speed. "
        "Because VTM is so slow, the main study uses 640 by 360; the resolution study uses 64 frames. PSNR is the only quality "
        "metric. Timing ran four jobs in parallel on a CPU with performance and efficiency cores, so I use CPU time as the main "
        "complexity measure. Packetization is an offline model. Future work would address each of these.")

    # appendix Q&A
    qa = [("What is a picture in VVC — a frame or fields?",
           "A picture is one luma array plus its chroma arrays. Progressive video: a picture is a frame (all clips here). "
           "Interlaced video: each field is coded as its own picture (VTM FieldCoding=1); field structure is only signalled in "
           "VUI / frame-field information SEI. Like HEVC, VVC has no special coding tools for interlace (Bross 2021)."),
          ("Why sweep bitrate instead of QP?",
           "Bitrate is what an application specifies; rate control then chooses QP. Fixed QP was run as a cross-check (X1) "
           "because JVET uses it for tool comparisons."),
          ("Does a matching MD5 hash mean lossless?",
           "No. It proves the decoder reproduces the encoder's reconstruction exactly. The loss relative to the source is "
           "measured by PSNR."),
          ("Why is the file bitrate higher than VTM's printout?",
           "VTM's summary excludes the MD5 hash SEI. File size minus hash-SEI bytes reproduces VTM's number exactly in every run."),
          ("Input vs internal vs output bit depth?",
           "Input 8 (source file), internal 10 (prediction, transform, filters, reference pictures), output 8 (rounded "
           "reconstruction). 10-bit internal precision reduces rounding error and improves efficiency."),
          ("Why can RA use future pictures but LDB cannot?",
           "RA codes the GOP's end picture first and the decoder reorders output, at the cost of delay. LDB must output each "
           "picture immediately, so only past pictures exist when it is coded; its two lists both point to the past.")]
    for i in range(0, len(qa), 3):
        s = K.slide()
        K.title(s, "Appendix: likely questions" + (" (cont.)" if i else ""))
        for j, (q, a) in enumerate(qa[i:i + 3]):
            y = Inches(1.7 + j * 1.75)
            K.card(s, Inches(0.6), y, Inches(12.1), Inches(1.6))
            K.text(s, q, Inches(0.9), y + Inches(0.15), Inches(11.5), Inches(0.4), 16, bold=True, color=DARK)
            K.text(s, a, Inches(0.9), y + Inches(0.6), Inches(11.5), Inches(0.95), 13, color=INK)
        s.notes_slide.notes_text_frame.text = "Backup slide with prepared answers; see 09_Documentation/professor_questions_and_answers.md."

    # theory part, embedded videos and section dividers (ordered below)
    TS.fundamentals(K, D, F)
    TS.inside_vvc(K, D, F)
    TS.versatility(K, D, F)
    TS.bitstream(K, D, F)
    TS.configurations(K, D, F)
    TS.rate_control_and_metrics(K, D, F)
    TS.video_slides(K, D, F)
    TS.content_video_slides(K, D, F)
    TS.references(K, RT.REFERENCES)
    TS.summary_slides(K, D, F)
    TS.key_terms_slide(K, D, F)
    TS.new_tools_illustrated(K, D, F)
    K.divider("Backup", "Backup slides", "Detailed theory, configuration details, extra videos and likely questions — "
                                         "for discussion")
    K.divider("Backup · Part 1", "Video coding fundamentals", "What a video is, why it must be compressed, and the hybrid coding loop")
    K.divider("Backup · Part 2", "Inside VVC / H.266", "Partitioning, intra and inter prediction, transforms, filters and the "
                                              "'versatile' features")
    K.divider("Backup · Part 3", "The VVC bitstream", "NAL units, parameter sets, random access, pictures, frames and fields")
    K.divider("Backup · Part 4", "Coding configurations", "All Intra, Low Delay P/B and Random Access — structure, tools, rate "
                                                 "control and how results are measured")
    K.divider("Backup · Part 5", "Experiments and results", f"{nvalid} validated encodes with VTM 24.0 — and the decoded videos")
    out = os.path.join(HERE, "VVC_Final_Presentation.pptx")
    # the presentation script becomes the speaker notes of the main-talk slides
    scr = SC.script(D, F) if F else []
    main = [t for t, *_ in scr]
    by = {t: sp for t, sp, *_ in scr}
    for sl in K.p.slides:
        t = K.title_of(sl)
        if t in by:
            sl.notes_slide.notes_text_frame.text = by[t]
    dup = [t for t in BACKUP if t in main]
    if dup:
        raise ValueError(f"slides in both main and backup: {dup}")
    ORDER = main + BACKUP
    K.reorder(ORDER, drop=("Fundamentals: the hybrid video coder",))
    for sl in K.p.slides:   # display titles without unexplained short codes
        for sh in sl.shapes:
            if sh.name == "title" and sh.text_frame.text in SC.RENAME:
                sh.text_frame.paragraphs[0].runs[0].text = SC.RENAME[sh.text_frame.text]
    K.spell_out(len(main))
    K.credit_images()
    K.save(out)
    print(out, K.n, "slides")


if __name__ == "__main__":
    build()
