"""python-docx helpers: styles, numbered captions, CSV-driven tables, figures."""
import os

from docx import Document
from docx.enum.section import WD_ORIENT  # noqa: F401
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x55, 0x55, 0x55)
ACCENT = RGBColor(0x1F, 0x3A, 0x5F)


class Report:
    def __init__(self):
        self.doc = Document()
        self.fig_n = 0
        self.tab_n = 0
        self._styles()
        s = self.doc.sections[0]
        s.page_width, s.page_height = Inches(8.5), Inches(11)
        for side in ("left_margin", "right_margin"):
            setattr(s, side, Inches(1))
        s.top_margin = s.bottom_margin = Inches(0.9)
        self._page_numbers(s)

    def _styles(self):
        st = self.doc.styles
        n = st["Normal"]
        n.font.name, n.font.size, n.font.color.rgb = "Calibri", Pt(11), INK
        n.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        n.paragraph_format.space_after = Pt(6)
        n.paragraph_format.line_spacing = 1.12
        for lvl, size, before in ((1, 16, 18), (2, 13, 12), (3, 11.5, 10)):
            h = st[f"Heading {lvl}"]
            h.font.name, h.font.size, h.font.bold, h.font.color.rgb = "Cambria", Pt(size), True, ACCENT
            h.element.rPr.rFonts.set(qn("w:eastAsia"), "Cambria")
            h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(before), Pt(6)
            h.paragraph_format.keep_with_next = True
        c = st["Caption"]
        c.font.name, c.font.size, c.font.italic, c.font.color.rgb, c.font.bold = "Calibri", Pt(9.5), False, MUTED, False

    def _page_numbers(self, section):
        p = section.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._field(p.add_run(), "PAGE")

    @staticmethod
    def _field(run, code):
        for tag, txt in (("begin", None), (None, code), ("separate", None), (None, ""), ("end", None)):
            if tag:
                e = OxmlElement("w:fldChar")
                e.set(qn("w:fldCharType"), tag)
            else:
                e = OxmlElement("w:instrText") if txt == code else OxmlElement("w:t")
                e.set(qn("xml:space"), "preserve")
                e.text = txt
            run._r.append(e)

    # ------------------------------------------------------------- content
    def title_page(self, title, subtitle, author, advisor, date):
        for _ in range(5):
            self.doc.add_paragraph()
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(title)
        r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(24), True, "Cambria", ACCENT
        for t, size in ((subtitle, 13), ("", 11), (author, 14), (advisor, 12), (date, 12)):
            q = self.doc.add_paragraph()
            q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            rr = q.add_run(t)
            rr.font.size = Pt(size)
        self.page_break()

    def toc(self, headings):
        """Static contents list (section titles, no page numbers): renders identically in Word and in the PDF."""
        self.doc.add_heading("Contents", 1)
        for t in headings:
            p = self.doc.add_paragraph()
            p.paragraph_format.space_after = Pt(1)
            r = p.add_run(t)
            r.font.size = Pt(10.5)
        self.page_break()

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def h(self, text, level=1):
        self.doc.add_heading(text, level)

    def para(self, text, bold_lead=None, size=None, italic=False):
        if text.startswith("- "):
            p = self.doc.add_paragraph(style="List Bullet")
            text = text[2:]
        else:
            p = self.doc.add_paragraph()
        if bold_lead:
            r = p.add_run(bold_lead)
            r.bold = True
        r = p.add_run(text)
        r.italic = italic
        if size:
            r.font.size = Pt(size)
        return p

    def paras(self, items):
        for t in items:
            self.para(t)

    def figure(self, path, caption, width=6.3, source=None):
        if not os.path.exists(path):
            self.para(f"[Figure not available: {os.path.basename(path)} — data pending]", italic=True)
            return None
        self.fig_n += 1
        if "/terminal/" in path:
            caption = caption.rstrip() + " (Screenshot rendered from real terminal output on the project machine.)"
        elif "/presentation_assets/diagrams/" in path or "/06_Analysis/" in path:
            import sys as _sys
            _sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                             "08_Presentation"))
            import figure_sources as FS
            caption = caption.rstrip() + " " + FS.source(os.path.basename(path)) + "."
        self.doc.add_picture(path, width=Inches(width))
        self.doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.doc.paragraphs[-1].paragraph_format.keep_with_next = True
        p = self.doc.add_paragraph(style="Caption")
        r = p.add_run(f"Figure {self.fig_n}. ")
        r.bold = True
        p.add_run(caption + (f" Data: {source}." if source else ""))
        return self.fig_n

    def table(self, header, rows, caption, widths=None, size=8.5, source=None):
        self.tab_n += 1
        p = self.doc.add_paragraph(style="Caption")
        p.paragraph_format.keep_with_next = True
        r = p.add_run(f"Table {self.tab_n}. ")
        r.bold = True
        p.add_run(caption + (f" Data: {source}." if source else ""))
        t = self.doc.add_table(rows=1, cols=len(header))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, htxt in enumerate(header):
            c = t.rows[0].cells[i]
            c.text = ""
            rr = c.paragraphs[0].add_run(str(htxt))
            rr.bold, rr.font.size = True, Pt(size)
            self._shade(c, "DCE3EC")
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = ""
                rr = cells[i].paragraphs[0].add_run(str(v))
                rr.font.size = Pt(size)
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Inches(w)
        self.doc.add_paragraph()
        return self.tab_n

    @staticmethod
    def _shade(cell, hexcolor):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), hexcolor)
        tcPr.append(shd)

    def code(self, text, size=7.5):
        for line in text.splitlines():
            p = self.doc.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(line)
            r.font.name, r.font.size = "Courier New", Pt(size)

    def save(self, path):
        # python-docx's default settings.xml has <w:zoom> without the schema-required w:percent attribute
        z = self.doc.settings.element.find(qn("w:zoom"))
        if z is not None and z.get(qn("w:percent")) is None:
            z.set(qn("w:percent"), "100")
        self.doc.save(path)


# ====================================================================== SDSU thesis/project template
class SDSUReport(Report):
    """Same content API as Report, but built on SDSU's official Word template (Link1_SDSU_Template.dotx):
    template styles, margins, page-number headers, the template's own title/approval/copyright/abstract pages,
    Word TOC / List of Tables / List of Figures fields, chapter labels, SEQ-numbered captions."""

    TEXT_W = 6.0   # 8.5 in − 1.25 in left − 1 in right margin, minus a little room

    def __init__(self, template):
        import copy
        import io
        import re
        import zipfile
        src = zipfile.ZipFile(template)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as out:
            for item in src.infolist():
                data = src.read(item.filename)
                if item.filename == "[Content_Types].xml":   # .dotx → .docx
                    data = data.replace(b"wordprocessingml.template.main+xml", b"wordprocessingml.document.main+xml")
                out.writestr(item, data)
        buf.seek(0)
        self.doc = Document(buf)
        self.fig_n = self.tab_n = 0
        self._bm = 1000
        body = self.doc.element.body
        self.tpl = [copy.deepcopy(e) for e in body if e.tag in (qn("w:p"), qn("w:tbl"))]
        self.final_sect = copy.deepcopy(body.find(qn("w:sectPr")))
        for e in list(body):
            body.remove(e)
        body.append(self.final_sect)
        self._re = re

    # ------------------------------------------------------------ low level
    def _append(self, el):
        self.doc.element.body.insert(len(self.doc.element.body) - 1, el)
        return el

    def _tpl_par(self, i, text=None):
        """Copy template paragraph i; optionally replace its text (form fields and other runs are removed, the
        paragraph and run formatting are kept)."""
        import copy
        from lxml import etree
        from docx.oxml import parse_xml
        p = parse_xml(etree.tostring(self.tpl[i]))
        if text is not None:
            r0 = next((r for r in p.iter(qn("w:r")) if r.find(qn("w:t")) is not None), None)
            rpr = copy.deepcopy(r0.find(qn("w:rPr"))) if r0 is not None and r0.find(qn("w:rPr")) is not None else None
            for child in list(p):
                if child.tag != qn("w:pPr"):
                    p.remove(child)
            r = OxmlElement("w:r")
            if rpr is not None:
                nm = rpr.find(qn("w:noProof"))
                if nm is not None:
                    rpr.remove(nm)
                r.append(rpr)
            t = OxmlElement("w:t")
            t.set(qn("xml:space"), "preserve")
            t.text = text
            r.append(t)
            p.append(r)
        return self._append(p)

    def _par(self, style=None, text="", bold=False, italic=False, size=None, align=None):
        p = self.doc.add_paragraph(style=style)
        if text:
            r = p.add_run(text)
            r.bold, r.italic = bold or None, italic or None
            if size:
                r.font.size = Pt(size)
        if align is not None:
            p.alignment = align
        return p

    def _field_par(self, style, instr, placeholder):
        p = self.doc.add_paragraph(style=style)
        for tag, txt in (("begin", None), ("instr", instr), ("separate", None), ("text", placeholder), ("end", None)):
            r = p.add_run()
            if tag == "instr":
                e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt
            elif tag == "text":
                e = OxmlElement("w:t"); e.set(qn("xml:space"), "preserve"); e.text = txt
            else:
                e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tag)
            r._r.append(e)
        return p

    def _seq(self, p, kind, n):
        """Append 'Figure n.' / 'Table n.' with a SEQ field (so Word's List of Figures/Tables can find it)."""
        r = p.add_run(f"{kind} ")
        for tag, txt in (("begin", None), ("instr", f" SEQ {kind} \\* ARABIC "), ("separate", None), ("text", str(n)),
                         ("end", None)):
            rr = p.add_run()
            if tag == "instr":
                e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt
            elif tag == "text":
                e = OxmlElement("w:t"); e.text = txt
            else:
                e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tag)
            rr._r.append(e)
        p.add_run(". ")
        return r

    def _bookmark(self, p, name):
        self._bm += 1
        s = OxmlElement("w:bookmarkStart"); s.set(qn("w:id"), str(self._bm)); s.set(qn("w:name"), name)
        e = OxmlElement("w:bookmarkEnd"); e.set(qn("w:id"), str(self._bm))
        p._p.insert(1 if p._p.pPr is not None else 0, s)
        p._p.append(e)

    def _split(self, caption):
        """Short title (first sentence) for the lists of figures/tables, and the remaining text as a note."""
        m = self._re.search(r"(?<!e\.g)(?<!i\.e)(?<!\bvs)(?<!et al)\.\s+(?=[A-Z(])", caption)
        if m and m.start() >= 15:
            return caption[:m.start() + 1], caption[m.end():]
        return caption, ""

    # ------------------------------------------------------------ front matter
    def front_matter(self, title, author, degree, term, year, chair, department, abstract_paras):
        T = self.tpl
        self._tpl_par(0, title.upper())
        self._tpl_par(1)
        self._tpl_par(2, "A Project Report")
        for i in range(3, 9):
            self._tpl_par(i)
        self._tpl_par(9, degree[0])
        self._tpl_par(10, degree[1])
        self._tpl_par(11, degree[2])
        self._tpl_par(12)
        self._tpl_par(13)
        self._tpl_par(14, author)
        self._tpl_par(15, term)
        self._tpl_par(16)                                   # section break: title page
        self._tpl_par(17)
        self._tpl_par(18)
        self._tpl_par(19, f"Project Report of {author}:")
        self._tpl_par(20, title)
        self._tpl_par(21)
        self._tpl_par(22, f"{chair}, Chair")
        self._tpl_par(23, department)
        self._tpl_par(33)
        self._tpl_par(34)                                   # section break: approval page
        self._tpl_par(35, f"Copyright © {year}")
        self._tpl_par(36)
        self._tpl_par(37, author)
        self._tpl_par(38)
        self._tpl_par(39)                                   # section break: copyright page
        self._tpl_par(45, "ABSTRACT OF THE PROJECT")
        self._tpl_par(46, title)
        self._tpl_par(47)
        self._tpl_par(48, author)
        self._tpl_par(49, " ".join(degree))
        self._tpl_par(50, f"San Diego State University, {year}")
        self._tpl_par(51)
        for para in abstract_paras:
            self._tpl_par(52, "\t" + para)
        self._bookmark_last_title(45, "_PrelimAbstract")

    def _bookmark_last_title(self, idx, name):
        # bookmark the most recent paragraph copied from template element idx (a prelim title)
        from docx.text.paragraph import Paragraph
        for el in reversed(list(self.doc.element.body)):
            if el.tag == qn("w:p") and "".join(t.text or "" for t in el.iter(qn("w:t"))).startswith("ABSTRACT OF"):
                self._bookmark(Paragraph(el, self.doc._body), name)
                return

    def prelim_title(self, text, bookmark=None):
        p = self._par("PRELIM TITLES", text)
        if bookmark:
            self._bookmark(p, bookmark)
        return p

    def contents(self, prelims):
        """Table of contents (Word field), List of Tables, List of Figures. prelims: [(title, bookmark)] listed with
        their (Roman) page numbers via PAGEREF fields."""
        self._tpl_par(53)
        self._tpl_par(54)
        for t, bm in prelims:
            p = self._tpl_par(55, t)
            r = OxmlElement("w:r"); tab = OxmlElement("w:tab"); r.append(tab); p.append(r)
            from docx.text.paragraph import Paragraph
            P = Paragraph(p, self.doc._body)
            for tag, txt in (("begin", None), ("instr", f" PAGEREF {bm} \\h "), ("separate", None), ("text", "i"),
                             ("end", None)):
                rr = P.add_run()
                if tag == "instr":
                    e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt
                elif tag == "text":
                    e = OxmlElement("w:t"); e.text = txt
                else:
                    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tag)
                rr._r.append(e)
        self._tpl_par(59)
        self._field_par("toc 2", ' TOC \\h \\z \\t "Heading 1,3,Heading 2,4,Chapter Title,2,SECTION TITLE,1,'
                                 'APPENDIX TITLE,9" ', "[Contents — updated automatically when the document is "
                                                       "opened in Word]")
        self.prelim_title("LIST OF TABLES", "_PrelimTables")
        self._tpl_par(69)
        self._field_par("table of figures", ' TOC \\h \\z \\c "Table" ', "[List of tables]")
        self.prelim_title("LIST OF FIGURES", "_PrelimFigures")
        self._tpl_par(73)
        self._field_par("table of figures", ' TOC \\h \\z \\c "Figure" ', "[List of figures]")

    def end_prelims(self):
        self._tpl_par(79)                                   # section break: Roman → Arabic page numbers

    # ------------------------------------------------------------ body
    def page_break(self):
        pass   # chapters, prelim titles and the reference/appendix titles start on a new page by style

    def toc(self, headings):
        pass

    def title_page(self, *a, **k):
        pass

    def h(self, text, level=1):
        m = self._re.match(r"^(\d+)\.\s+(.+)$", text)
        a = self._re.match(r"^Appendix ([A-Z])\.\s+(.+)$", text)
        if level == 1 and m:
            self._par("Chapter Label", f"CHAPTER {m.group(1)}")
            self._par("Chapter Title", m.group(2).upper())
        elif level == 1 and a:
            self._par("APPENDIX LABEL", f"APPENDIX {a.group(1)}")
            self._par("APPENDIX TITLE", a.group(2).upper())
        elif level == 1 and text == "References":
            self._par("SECTION TITLE", "REFERENCES")
        elif level == 1:
            self._par("heading 1", text)
        elif level == 2:
            self._par("heading 1", text)
        else:
            self._par("heading 2", text)

    def para(self, text, bold_lead=None, size=None, italic=False):
        if text.startswith("- "):
            p = self.doc.add_paragraph(style="List Bullet 2")
            text = text[2:]
        else:
            p = self.doc.add_paragraph()
        if bold_lead:
            r = p.add_run(bold_lead)
            r.bold = True
        r = p.add_run(text)
        r.italic = italic or None
        if size:
            r.font.size = Pt(size)
        return p

    def reference(self, text):
        return self._par("Hanging Indent Author/Number", text)

    def figure(self, path, caption, width=6.3, source=None):
        if not os.path.exists(path):
            self.para(f"[Figure not available: {os.path.basename(path)} — data pending]", italic=True)
            return None
        self.fig_n += 1
        p = self.doc.add_paragraph(style="Figure")
        p.add_run().add_picture(path, width=Inches(min(width, self.TEXT_W)))
        short, rest = self._split(caption)
        c = self.doc.add_paragraph(style="caption")
        self._seq(c, "Figure", self.fig_n)
        c.add_run(short)
        note = (rest + " " if rest else "") + (f"Data: {source}." if source else "")
        if note.strip():
            c.paragraph_format.space_after = Pt(2)
            n = self._par("Table Note", note.strip())
            n.paragraph_format.space_after = Pt(14)
        return self.fig_n

    def table(self, header, rows, caption, widths=None, size=8.5, source=None, numbered=True):
        if numbered:
            self.tab_n += 1
            short, rest = self._split(caption)
            p = self.doc.add_paragraph(style="Table Title")
            self._seq(p, "Table", self.tab_n)
            p.add_run(short)
        else:
            short, rest = "", caption
        t = self.doc.add_table(rows=1, cols=len(header))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        scale = min(1.0, self.TEXT_W / sum(widths)) if widths else 1.0
        for i, htxt in enumerate(header):
            c = t.rows[0].cells[i]
            c.paragraphs[0].style = self.doc.styles["Single-spaced Text"]
            rr = c.paragraphs[0].add_run(str(htxt))
            rr.bold, rr.font.size = True, Pt(size)
            self._shade(c, "E7E7E7")
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].paragraphs[0].style = self.doc.styles["Single-spaced Text"]
                rr = cells[i].paragraphs[0].add_run(str(v))
                rr.font.size = Pt(size)
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Inches(w * scale)
        note = (rest + " " if rest else "") + (f"Data: {source}." if source else "")
        self._par("Table Note", ("Note: " + note.strip()) if note.strip() else "")
        return self.tab_n if numbered else None

    def code(self, text, size=7.5):
        for line in text.splitlines():
            p = self.doc.add_paragraph(style="Single-spaced Text")
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(line)
            r.font.name, r.font.size = "Courier New", Pt(size)
