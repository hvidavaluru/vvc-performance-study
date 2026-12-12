#!/usr/bin/env python3
"""Read_Aloud_Script.docx: only the words to say, one section per main slide of the final deck (spoken_final.py)."""
import os
import re
import sys

from docx import Document
from docx.shared import Inches, Pt
from pptx import Presentation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spoken_final as S  # noqa: E402

titles = []
for sl in Presentation(os.path.join(HERE, "VVC_Final_Presentation.pptx")).slides:
    t = next((sh.text_frame.text for sh in sl.shapes if sh.name == "title"), "")
    if t == "Backup slides":
        break
    titles.append(t)
words = sum(len(re.sub(r"\[[^\]]*\]", "", S.SCRIPT[t]).split()) for t in titles)
d = Document()
st = d.styles["Normal"]
st.font.name, st.font.size = "Calibri", Pt(13)
d.sections[0].left_margin = d.sections[0].right_margin = Inches(1)
d.add_heading("Read-aloud script — Performance Analysis of VVC / H.266", 1)
q = d.add_paragraph()
r = q.add_run(f"Harshitha Vidavaluru · EE 798 · {words:,} words, about {round(words / 140)} minutes of speaking at a "
              f"relaxed pace, plus about a minute of video, so about {round(words / 140) + 1} minutes in total. Words in "
              "[brackets] are cues, "
              "not to be read out.")
r.italic, r.font.size = True, Pt(10.5)
for i, t in enumerate(titles, 1):
    d.add_heading(f"Slide {i} — {t or 'Title slide'}", 2)
    para = d.add_paragraph()
    for seg in re.split(r"(\[[^\]]*\])", S.SCRIPT[t]):
        if seg:
            rr = para.add_run(seg)
            if seg.startswith("["):
                rr.italic, rr.font.size = True, Pt(10.5)
    para.paragraph_format.space_after = Pt(10)
    para.paragraph_format.line_spacing = 1.25
d.save(os.path.join(HERE, "Read_Aloud_Script.docx"))
print(f"Read_Aloud_Script.docx: {len(titles)} slides, {words} words")
