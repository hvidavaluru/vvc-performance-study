#!/usr/bin/env python3
"""EE 798 project report in IEEE format: single column, 15–20 pages, IEEE headings (I., A., 1)), 'Fig. n' captions,
'TABLE I' titles, numbered references. Every number is computed from the measured results (findings.py, CSV files);
the full 60-page technical supplement and handover guide is built separately by build_report.py."""
import csv
import os
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "08_Presentation")]
import findings  # noqa: E402
import ieee_figs  # noqa: E402
import report_text as T  # noqa: E402
from build_presentation import Data  # noqa: E402

PLOTS = os.path.join(ROOT, "06_Analysis", "plots")
DG = os.path.join(ROOT, "08_Presentation", "presentation_assets", "diagrams")
FONT, SIZE = "Times New Roman", 12


def roman(n):
    out = ""
    for v, s in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out, n = out + s, n - v
    return out


def credit(f):
    """Where an image comes from, IEEE style (see 08_Presentation/figure_sources.py)."""
    import figure_sources as FS
    return FS.source(f) + "."


def code_block(P, text, size=7.5):
    for line in text.splitlines():
        p = P.doc.add_paragraph()
        p.paragraph_format.space_after = p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Inches(0.15)
        r = p.add_run(line)
        r.font.name, r.font.size = "Courier New", Pt(size)
        r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Courier New")
    P._p(after=4)


def line_of(path, needle):
    for i, l in enumerate(open(os.path.join(ROOT, path)), 1):
        if needle in l:
            return i
    return None


def def_before(path, needle):
    """Name and line of the function that contains the first occurrence of needle."""
    lines = open(os.path.join(ROOT, path)).read().splitlines()
    k = next(i for i, l in enumerate(lines) if needle in l)
    for j in range(k, -1, -1):
        if lines[j].startswith("def "):
            return lines[j][4:lines[j].index("(")], j + 1
    return "?", 0


class Paper:
    def __init__(self):
        self.doc = Document()
        self.sec = self.sub = self.fig = self.tab = 0
        self.figs = []
        s = self.doc.sections[0]
        s.page_width, s.page_height = Inches(8.5), Inches(11)
        s.left_margin = s.right_margin = Inches(1)
        s.top_margin = s.bottom_margin = Inches(0.9)
        st = self.doc.styles["Normal"]
        st.font.name, st.font.size = FONT, Pt(SIZE)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        pf = st.paragraph_format
        pf.space_after, pf.space_before, pf.line_spacing = Pt(4), Pt(0), 1.1
        p = s.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._field(p.add_run(), "PAGE")

    @staticmethod
    def _field(run, code):
        for tag, txt in (("begin", None), ("instr", code), ("separate", None), ("text", "1"), ("end", None)):
            if tag == "instr":
                e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt
            elif tag == "text":
                e = OxmlElement("w:t"); e.text = txt
            else:
                e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tag)
            run._r.append(e)

    def _p(self, text="", size=SIZE, bold=False, italic=False, align=None, caps=False, before=0, after=3, indent=True):
        p = self.doc.add_paragraph()
        if text:
            r = p.add_run(text)
            r.font.size, r.bold, r.italic, r.font.small_caps = Pt(size), bold or None, italic or None, caps or None
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if align is None else align
        p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(before), Pt(after)
        if indent and align is None:
            p.paragraph_format.first_line_indent = Inches(0.2)
        return p

    # ---------------------------------------------------------------- IEEE structure
    def title(self, title, authors, affil, extra):
        self._p(title, 22, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
        self._p(authors, 11, align=WD_ALIGN_PARAGRAPH.CENTER, after=1)
        for line in affil:
            self._p(line, 9.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)
        self._p(extra, 9.5, align=WD_ALIGN_PARAGRAPH.CENTER, before=4, after=12)

    def abstract(self, text, terms):
        p = self._p(after=4, indent=False)
        r = p.add_run("Abstract—"); r.bold, r.italic, r.font.size = True, True, Pt(9.5)
        r = p.add_run(text); r.bold, r.font.size = True, Pt(9.5)
        p = self._p(after=10, indent=False)
        r = p.add_run("Index Terms—"); r.bold, r.italic, r.font.size = True, True, Pt(9.5)
        r = p.add_run(terms); r.bold, r.font.size = True, Pt(9.5)

    def section(self, title, numbered=True):
        self.sec += numbered
        self.sub = 0
        lead = f"{roman(self.sec)}. " if numbered else ""
        p = self._p(align=WD_ALIGN_PARAGRAPH.CENTER, before=10, after=4)
        r = p.add_run(lead + title); r.font.small_caps, r.font.size = True, Pt(SIZE)
        p.paragraph_format.keep_with_next = True

    def subsection(self, title):
        self.sub += 1
        p = self._p(align=WD_ALIGN_PARAGRAPH.LEFT, before=6, after=2)
        r = p.add_run(f"{chr(64 + self.sub)}. {title}"); r.italic, r.font.size = True, Pt(SIZE)
        p.paragraph_format.keep_with_next = True

    def para(self, text, lead=None):
        p = self._p()
        if lead:
            r = p.add_run(lead); r.italic = True
        p.add_run(text)
        return p

    def bullets(self, items):
        for lead, text in items:
            p = self._p(indent=False)
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Inches(0.35), Inches(-0.15)
            p.add_run("• ")
            if lead:
                r = p.add_run(lead); r.italic = True
            p.add_run(text)

    def figure(self, path, caption, width=6.0):
        self.fig += 1
        self.figs.append((self.fig, path))
        caption = caption.rstrip() + " " + credit(os.path.basename(path))
        p = self._p(align=WD_ALIGN_PARAGRAPH.CENTER, before=6, after=2)
        p.add_run().add_picture(path, width=Inches(width))
        p.paragraph_format.keep_with_next = True
        c = self._p(align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=8, indent=False)
        r = c.add_run(f"Fig. {self.fig}. "); r.font.size = Pt(9)
        r = c.add_run(caption); r.font.size = Pt(9)
        return self.fig

    def table(self, title, header, rows, widths, size=9):
        self.tab += 1
        p = self._p(f"TABLE {roman(self.tab)}", 9, align=WD_ALIGN_PARAGRAPH.CENTER, before=8, after=0)
        p.paragraph_format.keep_with_next = True
        p = self._p(title, 9, caps=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=3)
        p.paragraph_format.keep_with_next = True
        t = self.doc.add_table(rows=1, cols=len(header))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, h in enumerate(header):
            c = t.rows[0].cells[i]
            r = c.paragraphs[0].add_run(h); r.bold, r.font.size = True, Pt(size)
            sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), "E8E8E8")
            c._tc.get_or_add_tcPr().append(sh)
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
            for c in row.cells:
                c.paragraphs[0].paragraph_format.space_after = Pt(0)
        self._p(after=4)
        return self.tab

    def references(self, refs):
        self.section("References", numbered=False)
        for i, ref in enumerate(refs, 1):
            p = self._p(align=WD_ALIGN_PARAGRAPH.LEFT, after=2, indent=False)
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Inches(0.35), Inches(-0.35)
            r = p.add_run(f"[{i}]\t{ref}"); r.font.size = Pt(8.5)
            p.paragraph_format.tab_stops.add_tab_stop(Inches(0.35))

    def save(self, path):
        z = self.doc.settings.element.find(qn("w:zoom"))
        if z is not None and z.get(qn("w:percent")) is None:
            z.set(qn("w:percent"), "100")
        self.doc.save(path)


def dataset_rows():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "02_Dataset", "dataset_metadata.csv"))))
    names = {"ducks_take_off": "Ducks Take Off", "crowd_run": "Crowd Run", "old_town_cross": "Old Town Cross",
             "sintel_trailer": "Sintel (trailer)"}
    out = []
    for r in rows:
        if r["width"] == "640" and r["sequence"] in names and not (r["sequence"] == "ducks_take_off" and r["fps"] != "50"):
            out.append([names[r["sequence"]], r["content_category"], r["fps"], r["frames_available"],
                        r["SI_max_P910"], r["TI_max_P910"]])
    return out


EXAMPLE = [("E1_config_bitrate", "ducks360p50_RA_GOP32_tbr2000k_f500"),
           ("E2_duration", "ducks360p50_RA_GOP32_tbr2000k_f64"),
           ("E3_gop_size", "ducks360p50_RA_GOP16_tbr2000k_f500"),
           ("E4_frame_rate", "ducks360p25_LDB_tbr500k_f125"),
           ("E5_resolution", "ducks1080p50_RA_GOP32_tbr8000k_f64"),
           ("E6_content", "sintel360p24_RA_GOP32_tbr1000k_f120_s120"),
           ("E7_preset", "ducks360p50_RA_GOP32_RR1_tbr2000k_f500"),
           ("X1_fixed_qp", "ducks360p50_RA_GOP32_qp37_f250")]
CHANGES = {
    "E1_config_bitrate": "-c <configuration file> (one per configuration); --TargetBitrate=500000 … 8000000 "
                         "(All Intra also 16000000); All Intra adds --TemporalSubsampleRatio=1",
    "E2_duration": "-f 64 / 128 / 250 / 500 with --TargetBitrate=2000000",
    "E3_gop_size": "-c encoder_randomaccess_vtm_gop16.cfg instead of encoder_randomaccess_vtm.cfg",
    "E4_frame_rate": "-i ducks_640x360_25fps_8bit_420.yuv -fr 25 -f 125 instead of the 50 fps file with -fr 50 -f 250",
    "E5_resolution": "-i / -wdt / -hgt: 640×360 and 1280×720 files in $DATA, or the original 1920×1080 Xiph "
                     "file in $SRC; -f 64",
    "E6_content": "-i <sequence file>; Ducks, Crowd Run, Old Town Cross: -f 250; Sintel: -fr 24 -fs 120 -f 120",
    "E7_preset": "second settings file: -c cfg/alternative-addon/reduced_runtime1.cfg (or reduced_runtime3.cfg)",
    "X1_fixed_qp": "no --RateControl / --TargetBitrate; -q 22 / 27 / 32 / 37 / 42",
}
FIGCMD = {   # how each figure image is (re)generated
    "plots.py": "python3 06_Analysis/analysis_scripts/plots.py",
    "diagrams.py": "python3 08_Presentation/diagrams.py",
    "gop_diagrams.py": "bash 06_Analysis/analysis_scripts/run_all_analysis.sh   (calls gop_diagrams.py)",
    "ieee_figs.py": "python3 07_Report/ieee_figs.py",
}
DIAG_ARG = {"tool_": " tools", "packet_bars": " packet2", "nal_simple": " nal", "cra_row": " row", "struct_": " struct"}


def short(cmd):
    import glob  # noqa: F401
    vtm = os.path.expanduser("~/VVC_Project/software/VVCSoftware_VTM")
    cmd = cmd.strip().replace(vtm + "/bin/ninja/clang-21.0/arm64/release/", "$BIN/").replace(vtm + "/cfg/", "$CFG/")
    cmd = cmd.replace(os.path.join(ROOT, "02_Dataset", "yuv") + "/", "$DATA/")
    cmd = cmd.replace(os.path.expanduser("~/VVC_Project/sequences") + "/", "$SRC/")
    import re
    cmd = re.sub(re.escape(os.path.join(ROOT, "04_Experiments")) + r"/[^/ ]+/[^/ ]+/", "$RUN/", cmd)
    return cmd.replace(ROOT, "$PROJ")


def wrap(cmd, width=96):
    out, line = [], ""
    for tok in cmd.split(" "):
        if line and len(line) + len(tok) + 1 > width:
            out.append(line + " \\")
            line = "    " + tok
        else:
            line = tok if not line else line + " " + tok
    out.append(line)
    return "\n".join(out)


def appendix(P):
    import glob
    P.section("Appendix: Commands and Code for Each Experiment and Figure", numbered=False)
    P.para("This appendix lists the commands used for every experiment and figure, so that the study can be "
           "repeated. The VTM software was not modified; the experiments differ only in the options of the encoder "
           "command. The exact command of every run is also saved in that run's folder (cmd_encoder.txt, "
           "cmd_decoder.txt). Paths are shortened: $BIN = the VTM program folder (bin/ninja/clang-21.0/arm64/release), "
           "$CFG = VTM/cfg, $DATA = 02_Dataset/yuv, $SRC = ~/VVC_Project/sequences (original 1080p download), "
           "$RUN = the run's output folder.")
    P.subsection("Software and Build")
    code_block(P, "git clone https://vcgit.hhi.fraunhofer.de/jvet/VVCSoftware_VTM.git\n"
                  "cd VVCSoftware_VTM && git checkout VTM-24.0   # commit ca331de230f27e0489df9d2fa6c006e2dcd2ed89\n"
                  "cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release && ninja -C build EncoderApp DecoderApp\n"
                  "bash 02_Dataset/preprocessing_scripts/make_ducks_variants.sh    # Ducks 360p/720p, 50/25 fps\n"
                  "bash 02_Dataset/preprocessing_scripts/fetch_xiph_content.sh     # Crowd Run, Old Town Cross, Sintel\n"
                  "")
    P.subsection("The Command Common to All Runs")
    rd = glob.glob(os.path.join(ROOT, "04_Experiments", "*", "ducks360p50_RA_GOP32_tbr2000k_f500"))[0]
    P.para("Every run is an encode followed by an independent decode. The Random Access run of Experiment E1 at "
           "2 Mbps, exactly as executed:")
    code_block(P, wrap(short(open(os.path.join(rd, "cmd_encoder.txt")).read())) + "\n" +
               wrap(short(open(os.path.join(rd, "cmd_decoder.txt")).read())))
    P.para("-c selects the configuration (settings file), -i/-wdt/-hgt/-fr/-f/-fs the input video, its size, frame "
           "rate, number of pictures and first picture; --RateControl=1 --TargetBitrate sets the target bitrate (the "
           "-q value is then only the starting QP); --SEIDecodedPictureHash=1 adds the per-picture checksum checked by "
           "the decoder. (In this project the runs were started in batches by scripts/run_matrix.py, which issues "
           "exactly these commands and saves them in each run's folder.)")
    P.subsection("Commands for Each Experiment")
    P._p(align=WD_ALIGN_PARAGRAPH.LEFT).add_run("Every experiment uses the encoder command of Section B; only one or two options change. For each experiment "
           "below: which option changes and to which values, one complete command exactly as it was run, and the "
           "command that draws its figure. All figures are drawn by python3 06_Analysis/analysis_scripts/plots.py, "
           "after python3 06_Analysis/analysis_scripts/collect_results.py has gathered the results of all runs.")
    exps = [
        ("E1", "Configuration and bitrate", "Figs. 7–9, Table IV–V", "fig_rd_e1",
         "ducks360p50_RA_GOP32_tbr2000k_f500",
         "-c (the configuration): encoder_intra_vtm.cfg, encoder_lowdelay_P_vtm.cfg, encoder_lowdelay_vtm.cfg, "
         "encoder_randomaccess_vtm_gop16.cfg or encoder_randomaccess_vtm.cfg; and --TargetBitrate: 500000, 1000000, "
         "2000000, 4000000 or 8000000 (All Intra also 16000000). All Intra adds --TemporalSubsampleRatio=1."),
        ("E2", "Clip length", "Fig. 12", "fig_duration", "ducks360p50_RA_GOP32_tbr2000k_f64",
         "-f (number of pictures): 64, 128, 250 or 500, at --TargetBitrate=2000000, for all five configurations."),
        ("E3", "Random Access group size", "Fig. 11", "fig_gop", "ducks360p50_RA_GOP16_tbr2000k_f500",
         "-c: encoder_randomaccess_vtm_gop16.cfg (groups of 16) instead of encoder_randomaccess_vtm.cfg (groups of "
         "32), at the five E1 bitrates."),
        ("E4", "Frame rate", "Fig. 13", "fig_framerate", "ducks360p25_LDB_tbr500k_f125",
         "-i, -fr and -f: ducks_640x360_25fps_8bit_420.yuv with -fr 25 -f 125, against "
         "ducks_640x360_50fps_8bit_420.yuv with -fr 50 -f 250 (the same 5 s), for Low Delay B and Random Access at "
         "0.5–8 Mbps."),
        ("E5", "Resolution", "Fig. 14", "fig_resolution", "ducks1080p50_RA_GOP32_tbr8000k_f64",
         "-i, -wdt and -hgt: 640×360, 1280×720 or 1920×1080 versions of Ducks Take Off, with -f 64, Random Access, "
         "--TargetBitrate 2000000, 4000000 or 8000000."),
        ("E6", "Content", "Fig. 15", "fig_content", "sintel360p24_RA_GOP32_tbr1000k_f120_s120",
         "-i: crowd_run, ducks, old_town_cross (each -fr 50 -f 250) or sintel (-fr 24 -f 120 -fs 120, which skips "
         "the black opening), for Low Delay B and Random Access at 0.5–8 Mbps."),
        ("E7", "Encoder speed settings", "Fig. 16", "fig_complexity", "ducks360p50_RA_GOP32_RR1_tbr2000k_f500",
         "a second -c option is added: -c $CFG/alternative-addon/reduced_runtime1.cfg or reduced_runtime3.cfg "
         "(none for the standard setting), Random Access, 0.5–8 Mbps."),
        ("X1", "Fixed QP instead of a target bitrate", "Fig. 10", "fig_rc_vs_qp", "ducks360p50_RA_GOP32_qp37_f250",
         "--RateControl=1 --TargetBitrate are removed and -q is set to 22, 27, 32, 37 or 42, for Low Delay B and "
         "Random Access, -f 250."),
    ]
    import glob
    for tag, name, figs, fn, rid, what in exps:
        p = P._p(indent=False, before=5, after=1, align=WD_ALIGN_PARAGRAPH.LEFT)
        r = p.add_run(f"{tag} — {name} ({figs}). "); r.bold = True
        p.add_run("What changes: " + what)
        d = glob.glob(os.path.join(ROOT, "04_Experiments", "*", rid))
        cmd = wrap(short(open(os.path.join(d[0], "cmd_encoder.txt")).read())) if d else ""
        code_block(P, f"# example: {rid}\n" + cmd + "\n"
                      f"python3 06_Analysis/analysis_scripts/plots.py      # draws {figs} ({fn}, line "
                      f"{line_of('06_Analysis/analysis_scripts/plots.py', 'def ' + fn + '(')})", size=7)
    p = P._p(indent=False, before=5, after=1)
    r = p.add_run("Packet size (Fig. 17). "); r.bold = True
    p.add_run("No new encode: the finished 2 Mbps files are split into network packets of 512 to 1,500 bytes.")
    code_block(P, "python3 06_Analysis/analysis_scripts/packetize.py \\\n"
                  "    06_Analysis/packetization_analysis/packetization_results.csv <run folders>", size=7)
    P.subsection("How Each Figure and Table Was Produced")
    rows = []
    for n, path in P.figs:
        f = os.path.basename(path)
        if "06_Analysis/plots/gop" in path:
            script, func = "06_Analysis/analysis_scripts/gop_diagrams.py", "draw"
            fn, ln = func, line_of(script, "def draw(")
            cmd = FIGCMD["gop_diagrams.py"]
        elif "06_Analysis/plots" in path:
            script = "06_Analysis/analysis_scripts/plots.py"
            fn, ln = def_before(script, f'"{f[:-4]}"')
            cmd = FIGCMD["plots.py"]
        elif "ieee_figures" in path:
            script, fn, ln = "07_Report/ieee_figs.py", "build", line_of("07_Report/ieee_figs.py", "def build(")
            cmd = FIGCMD["ieee_figs.py"] + "   (panels: diagrams.py " + ("tools)" if "tools" in f else "struct)")
        else:
            script = "08_Presentation/diagrams.py"
            fn, ln = def_before(script, f'"{f}"')
            cmd = FIGCMD["diagrams.py"] + next((a for k, a in DIAG_ARG.items() if f.startswith(k)), "")
        rows.append([f"Fig. {n}", f"{os.path.basename(script)}: {fn}() (line {ln})", cmd])
    rows.append(["Table V", "plots.py: bd_table() (line " + str(line_of("06_Analysis/analysis_scripts/plots.py",
                                                                          "def bd_table(")) + ")",
                 "python3 06_Analysis/analysis_scripts/plots.py  → 05_Results/bd_rate_results.csv"])
    rows.append(["Fig. 17, Sec. VI-G", "packetize.py (RTP/RFC 9328 model)",
                 "python3 06_Analysis/analysis_scripts/packetize.py <out.csv> <run folders>"])
    rows.append(["Table VI", "nal_parser.py / nal_analysis.py", "python3 06_Analysis/analysis_scripts/nal_analysis.py 2000"])
    rows.append(["Other tables", "build_ieee_report.py", "python3 07_Report/build_ieee_report.py  (reads 05_Results)"])
    P.table("Script, Function and Command Behind Each Figure and Table", ["Item", "Code", "Command"], rows,
            [0.75, 2.45, 3.1], size=8)


def build():
    D = Data()
    F = findings.compute(D)
    tools_png, struct_png = ieee_figs.build()
    n = len(D.m)
    valid = sum(1 for r in D.m if r.get("validation_status") == "VALID")
    rt_miss = sum(1 for r in D.m if r.get("dec_fps") and float(r["dec_fps"]) < float(r["fps"]))
    e = F["e1_2m"]
    P = Paper()
    P.title("Performance Analysis of the Versatile Video Coding Standard (VVC/H.266) Using the VTM 24.0 Reference "
            "Software", "Harshitha Vidavaluru",
            ["Department of Electrical and Computer Engineering, San Diego State University, San Diego, CA, USA",
             "hvidavaluru4363@sdsu.edu"],
            "EE 798 Master's Project Report — Advisor: Dr. Sunil Kumar — Fall 2026")
    P.abstract(
        "Versatile Video Coding (VVC/H.266) can be run in four standard ways — All Intra, Low Delay P, Low Delay B and "
        "Random Access — and the main difference between them is which pictures are allowed to copy from which. In "
        "this project I measured how these configurations trade picture quality against bitrate, delay and encoding "
        f"time, using the official VTM 24.0 reference software. I ran {n} encodes of four test videos, changing one "
        "thing at a time: the configuration and target bitrate, the clip length, the group-of-pictures size, the frame "
        "rate, the resolution, the content and the encoder speed setting, plus a fixed-QP cross-check. Every encode was "
        "decoded again and checked picture by picture. Random Access came out as the most efficient: for the same luma "
        f"PSNR, Low Delay B needed {F['bd_LDB']:.0f}% more bitrate, Low Delay P {F['bd_LDP']:.0f}% and All Intra "
        f"{F['bd_AI']:.0f}%. Groups of 16 and 32 pictures performed about the same ({F['bd_RA_GOP16']:+.1f}%), the type "
        f"of video changed the quality by up to {F['content_spread']:.0f} dB at the same bitrate, and encoding took "
        f"{F['encdec_min']:,.0f}–{F['encdec_max']:,.0f} times as much processor time as decoding. The encoder's first "
        f"faster setting saved {F['save_RR1']:.0f}% of the encoding time for only {F['bd_RR1']:.1f}% more bitrate. I also "
        "looked at how the coded files are structured and how they split into network packets, and I finish with "
        "recommendations on which configuration to use when.",
        "VVC, H.266, VTM, video coding, coding configuration, random access, low delay, rate control, rate-distortion, "
        "BD-rate, encoder complexity, NAL unit, RTP packetization.")

    # ------------------------------------------------------------------ I
    P.section("Introduction")
    P.para("Most of the data on today's networks is video, so every new video coding standard tries to cut the "
           "bitrate roughly in half for the same quality. Versatile Video Coding (VVC), published in 2020 as ITU-T "
           "H.266 and ISO/IEC 23090-3 [1], is the newest of these standards, and its developers report savings of "
           "around 50% compared with its predecessor, HEVC [2], [4]. But how much of that you actually get depends on "
           "how the encoder is set up. The official reference software, the VVC Test Model (VTM) [7], comes with four "
           "standard coding configurations, and each one makes a different trade-off between compression, delay, "
           "robustness and encoding effort.")
    P.para("In this project I wanted to measure those trade-offs myself. My goals were to (i) explain how VVC codes "
           "video and how the four configurations differ; (ii) measure the quality, bitrate and encoding and decoding "
           "time of each configuration over a range of target bitrates; (iii) see how much the clip length, the "
           "group-of-pictures (GOP) size, the frame rate, the resolution, the content and the encoder speed setting "
           "matter; (iv) look at how the coded files are built and how they are packed for a network; and (v) turn "
           "all of this into practical recommendations. Every number in this report comes from my own measurements on "
           "one machine with one software build. Anything I say about other codecs comes from the literature.")
    P.para("Section II reviews related work, Section III explains the parts of VVC you need to follow the results, "
           "Section IV describes the coding configurations, Section V the way I ran the experiments, Section VI the "
           "results, Section VII the discussion and recommendations, and Section VIII concludes. A separate technical "
           "supplement has every table, longer descriptions of all the coding tools and a step-by-step handover guide "
           "with terminal screenshots, so that someone else can repeat the study.")

    # ------------------------------------------------------------------ related work
    P.section("Related Work")
    P.para("H.264/AVC [14] set up the block-based hybrid design that every later standard builds on. HEVC/H.265 [4] "
           "added larger coding tree units of up to 64×64 samples split by a quadtree, 35 intra prediction modes, merge "
           "mode, better motion vector prediction and tools for parallel processing, and it roughly halved the bitrate "
           "of AVC at the same subjective quality. AV1 [5], released by the Alliance for Open Media in 2018, is a "
           "royalty-free alternative. It uses a similar hybrid design, with its own partitioning, prediction and "
           "filtering tools.")
    P.para("VVC [1] was developed by the Joint Video Experts Team of ITU-T and ISO/IEC. Bross et al. [2] give an "
           "overview of its coding tools and report about 50% lower bitrate than HEVC at the same subjective quality "
           "for high-resolution video, and they also describe its 'versatile' features for screen content, adaptive "
           "streaming and 360° video. Wang et al. [3] explain its high-level syntax — the NAL units, parameter sets, "
           "random access and layered coding — which I look at in Section VI-G. Bossen et al. [6] analyse how complex "
           "the VTM software is and point out that its encoder is built to evaluate coding efficiency, not to be fast. "
           "The JVET common test conditions [8] define the configurations and the fixed-QP test method used while the "
           "standard was being developed, Bjøntegaard [9] defines the BD-rate measure for comparing rate-distortion "
           "curves, Li et al. [10] introduced the λ-domain rate control that VTM uses, and RFC 9328 [11] describes "
           "how VVC video is carried in RTP packets.")
    P.para("Most published evaluations follow the common test conditions: fixed QPs, short clips, and only every "
           "eighth picture coded in All Intra. I did things a little differently. I controlled the encoder with a "
           "target bitrate, the way a real application would, coded every picture of ten-second clips in every "
           "configuration, and looked at processor time, file structure and packetization next to quality. I kept a "
           "fixed-QP sweep as a cross-check.")

    # ------------------------------------------------------------------ II
    P.section("Background: How VVC Codes Video")
    P.subsection("The Hybrid Coding Loop")
    P.para("Like AVC and HEVC, VVC is a block-based hybrid coder (Fig. 1). The idea is simple: guess, then only send "
           "the correction. Each picture is split into blocks, and for each block the encoder first makes a guess, "
           "either from pixels it has already coded in the same picture (intra prediction) or by copying a matching "
           "block from an earlier picture (inter prediction, described by a motion vector). Only the difference "
           "between the guess and the real block, the residual, is coded. It is transformed into a few frequency "
           "coefficients, rounded off (quantized) with a step size set by the quantization parameter (QP), and packed "
           "into bits by context-adaptive binary arithmetic coding (CABAC). The rounding is the only step where "
           "information is actually lost: a higher QP means rougher rounding, fewer bits and lower quality. The "
           "encoder also contains a copy of the decoder, so both sides always predict from exactly the same pictures, "
           "and in-loop filters clean up each picture before it is stored for later copying.")
    P.figure(os.path.join(DG, "hybrid_encoder.png"), "The hybrid coding loop used by VVC: predict, transform, "
             "quantize and entropy-code the residual, and reconstruct exactly as the decoder will.", 5.0)
    P.para("For every block the encoder has many options to choose from — block sizes, prediction modes, motion "
           "vectors — and it picks one by rate-distortion optimization (RDO). It scores each option as J = D + λR, "
           "where D is the error left over, R the bits needed and λ the 'price' of a bit, and keeps the cheapest one "
           "[2]. Trying so many options is exactly why the reference encoder is so slow. When I give it a target "
           "bitrate, a rate controller splits that budget over groups of pictures, single pictures and blocks, works "
           "out λ and the QP from a λ-domain model, and keeps correcting itself using the bits it actually spent [10].")
    P.subsection("What Is New in VVC")
    P.para("VVC keeps this basic recipe but gives almost every step more options [2]. Fig. 2 shows eight of the new "
           "tools. Blocks start as coding tree units of up to 128×128 pixels and can be split into rectangles, in "
           "halves or thirds, not only into squares (a). For guessing inside a picture there are now 65 directions "
           "instead of 33 (b), a matrix-based intra prediction (MIP) that mixes the edge pixels with small trained "
           "weight sets (c), and a cross-component linear model (CCLM) that predicts colour from brightness (d). For "
           "copying between pictures there is affine motion, which can describe zoom and rotation using motion "
           "vectors at the corners of a block (e), and two tools that let the decoder itself refine the motion when "
           "there is one reference picture before and one after the current picture: decoder-side motion vector "
           "refinement (DMVR) and bi-directional optical flow (BDOF) (f). Multiple transform selection (MTS) and a "
           "trained low-frequency non-separable secondary transform (LFNST) squeeze the residual into even fewer "
           "numbers (g), and the in-loop filters (deblocking, sample adaptive offset and the adaptive loop filter) "
           "smooth out block edges and remaining errors (h).")
    P.figure(tools_png, "Eight new VVC coding tools (schematic illustrations).", 6.5)
    P.para("A bit more detail on the transform step. By default the residual is transformed with an integer version "
           "of the discrete cosine transform (DCT-II). With MTS, the encoder can instead use a DST-VII or DCT-VIII "
           "combination for luma blocks up to 32×32, which fits errors that grow away from the edge of an intra "
           "block. Transforms go up to 64×64, and for the largest blocks only the low-frequency coefficients are kept. "
           "The coefficients are then divided by a step size that doubles every 6 QP steps. VVC extends the QP range "
           "to 63 and adds dependent quantization, where two interleaved sets of rounding levels let the encoder pick "
           "a cheaper rounding path. Finally CABAC codes everything losslessly. It learns how likely each yes/no "
           "decision is from its context, so a very likely decision can cost well under one bit [2].")
    P.subsection("Bitstream Structure: NAL Units and Parameter Sets")
    P.para("The coded file is a chain of small packets called network abstraction layer (NAL) units (Fig. 3). Each "
           "one starts with a two-byte header, and its 5-bit type says what is inside [3]. In my files there are three "
           "kinds. First, settings: the sequence parameter set (SPS) holds settings for the whole video, such as the "
           "picture size and which tools are on, the picture parameter set (PPS) holds settings for the pictures, and "
           "the adaptation parameter set (APS), new in VVC, holds loop-filter settings that change from picture to "
           "picture. Second, the coded pictures themselves, one slice per picture in my runs. And third, supplemental "
           "enhancement information (SEI), which in my case is a checksum of every decoded picture that I used for "
           "checking. In the Random Access file I measured, the coded pictures make up 98.6% of all the bytes.")
    P.figure(os.path.join(DG, "nal_simple.png"), "The first nine NAL units of a measured Random Access file in "
             "stored order with their sizes (top), and the two-byte NAL unit header (bottom).", 6.2)
    P.subsection("Random Access Points and Leading Pictures")
    P.para("When a viewer joins a stream halfway or skips ahead, the decoder can only start at a picture that was "
           "coded entirely on its own, called an intra random access point. An instantaneous decoder refresh (IDR) "
           "picture is a clean break: nothing after it ever refers back to anything before it. A clean random access "
           "(CRA) picture is more relaxed. Because Random Access codes pictures out of order, a few pictures that are "
           "shown just before the CRA are actually sent just after it, and they are allowed to copy from older "
           "pictures. Someone who starts watching at that CRA never received those older pictures, so these random "
           "access skipped leading (RASL) pictures are simply skipped (Fig. 4). Someone who has been watching from the "
           "start sees all of them. Letting these leading pictures look back saves bits [3].")
    P.figure(os.path.join(DG, "cra_row.png"), "Joining a stream at a CRA picture (display order): RASL pictures depend "
             "on pictures the player never received and are skipped; from the CRA on, everything is decoded.", 6.2)
    P.para("One last point, since it came up in my proposal review: in VVC a picture is simply whatever is coded as "
           "one unit. For progressive video, which is all I used, that is a complete frame. Interlaced video is coded "
           "as separate field pictures, and VVC only labels the field structure in its video usability information "
           "and an optional frame-field SEI message [2], [3].")

    # ------------------------------------------------------------------ III
    P.section("Coding Configurations")
    P.para("The four configurations come from VTM's standard configuration files [7], [8]. The main thing that "
           "separates them is which pictures a picture is allowed to copy from (Fig. 5).")
    P.figure(struct_png, "Prediction structures. Each circle is a picture; arrows point from a picture to the pictures "
             "that copy from it. In (d) the number is the coding order.", 6.0)
    P.subsection("All Intra")
    P.para("Here every picture is coded on its own, using intra prediction only. That means any picture can be "
           "decoded, cut or edited by itself, and an error never spreads to the next picture. The downside is that "
           "nothing is copied between pictures, so it needs the most bits. In my files the first picture is an IDR "
           "picture and every other one is a CRA picture. The standard test conditions only code every eighth picture "
           "in this mode, but I coded all of them so that every configuration works on exactly the same content.")
    P.subsection("Low Delay P and Low Delay B")
    P.para("These two code the pictures in the order they are shown and only copy from the past, so every picture can "
           "be sent the moment it is coded. That is exactly what video calls and cloud gaming need. Each picture gets "
           "a short list of four earlier pictures it may copy from: the one just before it and some earlier 'anchor' "
           "pictures. Every eighth picture is such an anchor and gets finer rounding (a smaller QP offset), because "
           "many of the following pictures copy from it. The two versions differ in how a block can copy. In Low "
           "Delay P, a block copies from one picture on the list. In Low Delay B, a block can also take two pictures "
           "and blend (average) them, which cancels out some of the noise in each copy. It can still copy from just "
           "one picture, or be intra coded, if that turns out cheaper. Both of B's reference lists contain only past "
           "pictures, so here 'B' means blending two copies, not looking into the future.")
    P.subsection("Random Access")
    P.para("Random Access codes the pictures out of order, in a hierarchy. In each group of 16 or 32 pictures, the "
           "last picture is coded first, then the middle one, then the quarters, and so on. That way most pictures "
           "have an already-coded picture on each side and can blend a past and a future copy. The pictures low in "
           "the hierarchy are copied by many others, so they get the finest rounding. The ones at the top are not "
           "copied by anything, so they get the fewest bits. The decoder has to put the pictures back in display "
           "order, which adds a delay of up to one group: 0.32 s for groups of 16 and 0.64 s for groups of 32 at 50 "
           "pictures per second. That is fine for streaming and broadcast, but not for a conversation. A CRA picture "
           "is inserted every 64 pictures, so about every 1.3 s.")
    P.para("Fig. 6 shows the coding order I measured from the encoder log of one Random Access run, and Fig. 7 shows "
           "what that means for the size and quality of each picture. In Random Access, the pictures low in the "
           "hierarchy get lots of bits and high quality and the ones in between get very few. In Low Delay, every "
           "eighth (anchor) picture stands out, and All Intra spends a similar, large number of bits on every picture.")
    P.figure(os.path.join(PLOTS, "gop", "gop_RA_GOP16_slide.png"), "Measured coding order of Random Access with "
             "groups of 16 (2 Mbps run). The number in each circle is the coding order, the y position the hierarchy "
             "level; arrows point from a reference to the pictures that use it.", 4.6)
    P.figure(os.path.join(PLOTS, "fig16_per_picture_bits_psnr.png"), "Coded size (top, log scale) and Y-PSNR "
             "(bottom) of each picture in display order, first 130 pictures of the 2 Mbps runs.", 5.8)
    P.subsection("Tools Enabled per Configuration")
    tl = {r["tool"]: r for r in csv.DictReader(open(os.path.join(ROOT, "03_Configurations", "coding_tools_enabled.csv")))}
    yn = lambda ks, c: "on" if all(tl[k][c].startswith("1") for k in ks) else "off"  # noqa: E731
    fam = [("MIP + LFNST (learned prediction, secondary transform)", ("MIP", "LFNST")),
           ("DMVR + BDOF (decoder-side motion refinement)", ("DMVR", "BIO")),
           ("GPM + BCW (geometric split, weighted bi-prediction)", ("Geo", "Bcw")),
           ("ALF + LMCS (adaptive loop filter, luma mapping)", ("ALF", "Reshape"))]
    P.para("Something I did not expect: the standard configuration files do not switch on the same tools "
           "everywhere. Table I shows the tool families exactly as VTM printed them in each encoder log. The Low Delay "
           "files switch off MIP and LFNST. DMVR and BDOF need a reference before and after the picture, so they only "
           "work in Random Access. And the geometric-partition and weighted bi-prediction tools need two reference "
           "lists, so Low Delay P cannot use them. So part of each configuration's efficiency comes simply from the "
           "tools it is allowed to use.")
    P.table("Coding-Tool Families Enabled per Configuration (VTM Log)", ["Tool family", "AI", "LDP", "LDB", "RA"],
            [[f] + [yn(ks, c) for c in ("AI", "LDP", "LDB", "RA_GOP32")] for f, ks in fam],
            [3.4, 0.6, 0.6, 0.6, 0.6])

    # ------------------------------------------------------------------ IV
    P.section("Experimental Methodology")
    P.subsection("Software, Platform and Validation")
    P.para("I used VTM 24.0 [7] from the official JVET repository "
           "(https://vcgit.hhi.fraunhofer.de/jvet/VVCSoftware_VTM, tag VTM-24.0, commit "
           "ca331de230f27e0489df9d2fa6c006e2dcd2ed89), without any changes, built in release mode on an Apple M1 "
           "laptop running macOS. The encoder and decoder each use a single processor core, and I ran four encodes at "
           "a time, so I report processor (CPU) time rather than stopwatch time, which would depend on what else was "
           "running. I checked every run in four ways: the file was decoded by the separate VTM decoder, the decoder "
           "confirmed the MD5 checksum of every picture, the decoded video was compared byte for byte with the "
           f"encoder's own copy, and the number of pictures was checked. All {valid} of the {n} runs passed every check.")
    P.subsection("Test Sequences")
    P.para("I used four 8-bit 4:2:0 progressive test videos from the Xiph.org collection [13] (Table II), scaled "
           "down to 640×360 so that ten-second encodes were still possible with the very slow reference encoder. For "
           "the resolution study I also used 720p and 1080p versions of Ducks Take Off. The spatial information (SI) "
           "and temporal information (TI) values from ITU-T P.910 [12] describe how detailed and how fast-changing "
           "each clip is.")
    P.table("Test Sequences (640×360, 8-bit 4:2:0)", ["Sequence", "Content", "fps", "Frames", "SI", "TI"],
            dataset_rows(), [1.3, 2.4, 0.45, 0.6, 0.5, 0.5])
    P.subsection("Experiment Design and Rate Control")
    P.para("Each group of runs changes one thing and keeps everything else the same (Table III). As my advisor "
           "suggested, and as a streaming service would do, I set a target bitrate as the main input, and VTM's rate "
           "control (the λ-domain R–λ model [10]) then chose the QP of every picture and block. As a cross-check I "
           "also ran a fixed-QP sweep, which is how the standard's developers usually compare tools.")
    rows = [["E1", "Configuration (5) × target 0.5–8 Mbps (AI also 16)", "Ducks, 10 s (500 pictures)", "26"],
            ["E2", "Clip length 64 / 128 / 250 / 500 pictures", "2 Mbps, all configurations", "20"],
            ["E3", "Random Access group of 16 vs 32", "Ducks, 10 s, 0.5–8 Mbps", "10"],
            ["E4", "Frame rate 50 vs 25 pictures/s", "Same 5 s; LDB and RA; 0.5–8 Mbps", "20"],
            ["E5", "Resolution 640×360 / 1280×720 / 1920×1080", "RA, 64 pictures, 2–8 Mbps", "9"],
            ["E6", "Content: 4 sequences", "5 s each; LDB and RA; 0.5–8 Mbps", "40"],
            ["E7", "Encoder speed: standard vs reduced runtime 1, 3", "RA, Ducks 10 s, 0.5–8 Mbps", "15"],
            ["X1", "Fixed QP 22 / 27 / 32 / 37 / 42", "5 s; LDB and RA", "10"]]
    P.table("Experiment Groups (Runs Shared Between Groups Counted Once in the Total)",
            ["Group", "Varied", "Fixed", "Runs"], rows, [0.5, 2.8, 2.3, 0.5])
    P.subsection("Analysis Pipeline and Reproducibility")
    P.para("All the runs are listed in one run list, with one row per run giving the video, configuration, number "
           "of pictures, target bitrate or QP and any extra encoder options. A small runner script works through that "
           "list and, for every run, saves the exact encoder and decoder commands, the logs, the timing, the coded "
           "file and a result file. If it is stopped, it simply picks up where it left off. I wrote my own scripts to "
           "read the encoder logs (picture type, QP, bits and references for every picture), to go through the coded "
           "file NAL unit by NAL unit, and to compute PSNR independently from the decoded video. One collection script "
           "gathers everything into a single results table, every figure and table in this report is generated from "
           "it, and a validation script checks the whole set. The technical supplement walks through each step with "
           "terminal output, so the study can be repeated or extended.")
    P.subsection("Metrics")
    P.para("For quality I use the luma peak signal-to-noise ratio (Y-PSNR) of the decoded video compared with the "
           "original, in dB. Higher is better, and +6 dB means the error is half as large. The bitrate is calculated "
           "from the file size. To compare two rate-distortion curves I use the Bjøntegaard delta rate (BD-rate) [9], "
           "which is the average extra bitrate a configuration needs to reach the same PSNR as a reference "
           "configuration. My reference is Random Access with groups of 32. For complexity I use the CPU time of the "
           "encoder and decoder.")

    # ------------------------------------------------------------------ V
    P.section("Results")
    P.subsection("Coding Configurations and Bitrate")
    P.para(f"Table IV shows the results at the 2 Mbps target, Fig. 8 shows how the target affects the QP and the "
           f"quality, Fig. 9 shows the rate-distortion curves, and Table V gives the BD-rates. The ranking is very "
           f"clear. Random Access is the most efficient. To reach the same quality, Low Delay B needs "
           f"{F['bd_LDB']:.0f}% more bitrate, Low Delay P {F['bd_LDP']:.0f}% more, and All Intra {F['bd_AI']:.0f}% "
           f"more, which is about {1 + F['bd_AI'] / 100:.1f} times as much. At the 2 Mbps target the configurations "
           f"reached {e['AI'][0]:.1f} dB (All Intra), {e['LDP'][0]:.1f} dB (LDP), {e['LDB'][0]:.1f} dB (LDB) and "
           f"{e['RA_GOP32'][0]:.1f} dB (RA), with average QPs of {e['AI'][1]:.1f}, {e['LDP'][1]:.1f}, "
           f"{e['LDB'][1]:.1f} and {e['RA_GOP32'][1]:.1f}. You can also see rate control turning the target into a "
           f"QP: for All Intra, the average QP went from {F['ai_qp_lo_rate']:.1f} at 0.5 Mbps down to "
           f"{F['ai_qp_hi_rate']:.1f} at 16 Mbps. And it hit the targets well. Counting only the video data, all "
           f"{F['rc_n']} rate-controlled runs ended between {F['rc_pay_min']:.2f}% and {F['rc_pay_max']:.1f}% above "
           f"their target.")
    byid = {r["run_id"]: r for r in D.m}
    nm = {"AI": "All Intra", "LDP": "Low Delay P", "LDB": "Low Delay B", "RA_GOP16": "Random Access, 16",
          "RA_GOP32": "Random Access, 32"}
    t2 = []
    for c in nm:
        q = byid.get(f"ducks360p50_{c}_tbr2000k_f500")
        if q:
            t2.append([nm[c], f"{float(q['actual_bitrate_kbps']):.0f}", f"{float(q['psnr_y']):.2f}",
                       f"{float(q['qp_mean']):.1f}", f"{float(q['compression_ratio']):.0f}:1",
                       f"{float(q['enc_cpu_s_per_frame']):.1f}"])
    P.table("Results at the 2 Mbps Target (Ducks Take Off, 10 s, 500 Pictures)",
            ["Configuration", "Bitrate (kbps)", "Y-PSNR (dB)", "Mean QP", "Compression", "Enc. CPU s/picture"], t2,
            [1.6, 0.95, 0.95, 0.8, 0.95, 1.1])
    P.figure(os.path.join(PLOTS, "fig02_target_bitrate_effects.png"), "Effect of the target bitrate: mean QP "
             "chosen by rate control (left), quality (centre) and deviation of the achieved from the target bitrate "
             "(right).", 6.4)
    P.figure(os.path.join(PLOTS, "fig01_rd_config.png"), "Rate-distortion curves of the five configurations (Ducks "
             "Take Off, 10 s, targets 0.5–8 Mbps; All Intra also 16 Mbps).", 4.6)
    P.table("BD-Rate Against Random Access (Group of 32), Ducks Take Off, 10 s",
            ["Configuration", "BD-rate (%)", "BD-PSNR (dB)"],
            [["All Intra", f"{F['bd_AI']:+.1f}", f"{F['bdp_AI']:+.2f}"],
             ["Low Delay P", f"{F['bd_LDP']:+.1f}", f"{F['bdp_LDP']:+.2f}"],
             ["Low Delay B", f"{F['bd_LDB']:+.1f}", f"{F['bdp_LDB']:+.2f}"],
             ["Random Access, group of 16", f"{F['bd_RA_GOP16']:+.1f}", f"{F['bdp_RA_GOP16']:+.2f}"]],
            [2.4, 1.2, 1.2])
    P.subsection("Target Bitrate Versus Fixed QP")
    P.para(f"I wanted to be sure that using rate control did not skew my results. On the same input, the "
           f"rate-controlled points land between {F['rcq_min']:+.2f} and {F['rcq_max']:+.2f} dB of the fixed-QP "
           "curves, and the ranking of the configurations stays the same (Fig. 10). So controlling the encoder by "
           "bitrate, the way an application would, leads to the same conclusions as the fixed-QP method used during "
           "standardization.")
    P.figure(os.path.join(PLOTS, "fig05_rc_vs_fixed_qp.png"), "Rate-controlled runs (target bitrate) and fixed-QP "
             "runs on the same 5 s input for Low Delay B and Random Access.", 5.6)
    P.subsection("Group Size, Clip Length and Frame Rate")
    P.para(f"Random Access with groups of 16 pictures did just as well as with 32 ({F['bd_RA_GOP16']:+.1f}% BD-rate). "
           f"In fact groups of 32 were {abs(F['gop_dpsnr_max']):.2f}–{abs(F['gop_dpsnr_min']):.2f} dB lower at every "
           f"target and took {100 * (F['gop_cpu_ratio'] - 1):.0f}% longer to encode. My explanation is that once the "
           "ducks take off the motion gets large, so a picture 32 frames away is no longer a useful reference "
           "(Fig. 11).", "1) Group size: ")
    P.figure(os.path.join(PLOTS, "fig06_gop16_vs_gop32.png"), "Random Access with groups of 16 and 32 pictures: "
             "rate-distortion curves, PSNR difference and encoding time.", 6.4)
    P.para(f"The quality depends on which part of the clip you code. All Intra reached {F['dur_ai_64']:.2f} dB on "
           f"the first 64 pictures but {F['dur_ai_500']:.2f} dB on all 500. A short run and the same pictures inside "
           f"the long run agreed within {F['dur_prefix_maxdiff']:.2f} dB, so the difference comes from the content, "
           "not from the length itself: the later part, where the ducks take off, is simply harder. Still, a 1.3 s "
           f"excerpt would have misjudged the 10 s result by up to {F['dur_64_maxdiff']:.1f} dB, which is why I used "
           "ten-second clips (Fig. 12).", "2) Clip length: ")
    P.figure(os.path.join(PLOTS, "fig07_duration.png"), "Quality, rate-control accuracy and encoding time per "
             "picture against the number of coded pictures (2 Mbps target).", 6.4)
    fl, fr = F["fr_LDB"], F["fr_RA_GOP32"]
    P.para(f"Halving the frame rate gives each picture twice the bits, but the pictures are further apart in time, so "
           f"copying works less well. At 0.5 Mbps the two effects almost cancel out ({fl[0][1]:+.1f} dB for LDB, "
           f"{fr[0][1]:+.1f} dB for RA). At 8 Mbps, 25 pictures per second scores {fl[-1][1]:+.1f} and "
           f"{fr[-1][1]:+.1f} dB higher, but that ignores the smoother motion you lose, which PSNR does not measure "
           "(Fig. 13).", "3) Frame rate: ")
    P.figure(os.path.join(PLOTS, "fig08_frame_rate.png"), "The same 5 s at 50 and 25 pictures per second: "
             "rate-distortion curves, bits per picture and encoding time (Low Delay B and Random Access).", 6.4)
    P.subsection("Resolution")
    r = {k: v["psnr_y"] for k, v in F["res"].items()}
    P.para(f"At the same 8 Mbps target, Random Access reached {r[(360, 8e6)]:.1f}, {r[(720, 8e6)]:.1f} and "
           f"{r[(1080, 8e6)]:.1f} dB at 360p, 720p and 1080p (Fig. 14). That makes sense: the same bits are shared by "
           "four and nine times as many pixels. Each PSNR is measured against its own original, though, so these "
           "numbers do not tell you which version looks better on a particular screen. Encoding time per picture went "
           f"from {F['res_cpu_pf'][360]:.0f} s to {F['res_cpu_pf'][720]:.0f} s and {F['res_cpu_pf'][1080]:.0f} s, only "
           f"{F['res_cpu_pf'][1080] / F['res_cpu_pf'][360]:.1f}× more for 9× the pixels.")
    P.figure(os.path.join(PLOTS, "fig09_resolution.png"), "Quality and encoding time against resolution (Random "
             "Access, 64 pictures, 2/4/8 Mbps).", 5.6)
    P.subsection("Content")
    c2 = F["content_2m"]
    P.para(f"The type of video had the biggest effect of anything I tested (Fig. 15). At 2 Mbps with Random Access "
           f"the four clips reached {c2['ducks_take_off']['RA_GOP32']:.1f} dB (Ducks Take Off), "
           f"{c2['crowd_run']['RA_GOP32']:.1f} dB (Crowd Run), {c2['old_town_cross']['RA_GOP32']:.1f} dB (Old Town "
           f"Cross) and {c2['sintel_trailer']['RA_GOP32']:.1f} dB (Sintel), a spread of {F['content_spread']:.0f} dB. "
           "That is far bigger than the difference between any two configurations. Fine texture and irregular motion, "
           "like water and crowds, are the hardest to predict, while a slow camera pan and clean animation are easy. "
           "Random Access gains about 1 dB over Low Delay B on the natural clips, but almost nothing on Sintel.")
    P.figure(os.path.join(PLOTS, "fig10_content.png"), "Rate-distortion curves of the four sequences for Low Delay B "
             "and Random Access (5 s each).", 5.8)
    P.subsection("Encoding and Decoding Complexity")
    P.para(f"In every run, encoding took {F['encdec_min']:,.0f} to {F['encdec_max']:,.0f} times as much CPU time as "
           f"decoding. The encoder does all the searching, and the decoder just follows its decisions. Per picture, "
           f"All Intra was the cheapest ({F['e1_cpu_pf']['AI']:.0f} s), because it never searches for motion, and Low "
           f"Delay B and Random Access were the most expensive ({F['e1_cpu_pf']['LDB']:.0f} and "
           f"{F['e1_cpu_pf']['RA_GOP32']:.0f} s). VTM's faster settings show that most of that search buys very "
           f"little: the first one saved {F['save_RR1']:.0f}% of the encoding time for {F['bd_RR1']:.1f}% more "
           f"bitrate, and the third saved {F['save_RR3']:.0f}% for {F['bd_RR3']:.1f}% (Fig. 16). Even the "
           f"single-threaded reference decoder was slower than real time in {rt_miss} of the {n} runs, all of them at "
           "high bitrates or high resolution.")
    P.figure(os.path.join(PLOTS, "fig12_quality_vs_complexity.png"), "Quality against encoding CPU time for the "
             "configurations and the encoder speed settings.", 5.8)
    P.subsection("Bitstream Structure and Packetization")
    na, nl, nr = F["nal_AI"], F["nal_LDB"], F["nal_RA_GOP32"]
    P.para(f"The configuration also changes how the file is built. All Intra repeats the SPS and PPS before every "
           f"picture ({na['SPS_NUT']} times in 500 pictures), Low Delay sends them only once, and Random Access sends "
           f"them {nr['SPS_NUT']} times, once at each of its 1 IDR and {nr['CRA_NUT']} CRA pictures, which are the "
           f"only places where playback can start. Random Access also has {nr['RASL_NUT']} skippable RASL pictures "
           f"({nr['CRA_NUT']} × 31) (Table VI).")
    P.table("NAL Units in the 2 Mbps Files (500 Pictures)", ["Count", "All Intra", "Low Delay B", "Random Access"],
            [["SPS / PPS", f"{na['SPS_NUT']} / {na['PPS_NUT']}", f"{nl['SPS_NUT']} / {nl['PPS_NUT']}",
              f"{nr['SPS_NUT']} / {nr['PPS_NUT']}"],
             ["IDR pictures", na["IDR_N_LP"], nl["IDR_N_LP"], nr["IDR_N_LP"]],
             ["CRA pictures", na["CRA_NUT"], nl["CRA_NUT"], nr["CRA_NUT"]],
             ["RASL pictures", na["RASL_NUT"], nl["RASL_NUT"], nr["RASL_NUT"]]], [1.8, 1.2, 1.2, 1.4])
    pk = F["pk"]
    P.para("Packet size is not something you set in the encoder. It only comes into play when the finished file is "
           "sent over a network. So I packetized my coded files afterwards, following the RTP payload format for VVC "
           "[11], with 40 bytes of RTP, UDP and IPv4 headers on every packet [15]. Packet size does not change the "
           f"video or its quality at all, only the overhead. For Random Access at 2 Mbps the headers add "
           f"{pk[(512, 'SNU+FU')]:.1f}% with 512-byte packets and {pk[(1500, 'SNU+FU')]:.1f}% with 1,500-byte "
           f"packets, and {pk[(1500, 'AP+FU')]:.1f}% if small NAL units are grouped together (Fig. 17). All Intra pays "
           "the most because its large pictures get split into many packets. Smaller packets would lose less video "
           "when a packet goes missing, but I did not simulate packet loss.")
    P.figure(os.path.join(DG, "packet_bars.png"), "Header overhead at a 2 Mbps target with 512- and 1,500-byte "
             "packets (each NAL unit in its own packet, large units fragmented).", 4.3)

    # ------------------------------------------------------------------ VI
    P.section("Discussion and Recommendations")
    P.para("The ranking All Intra < Low Delay P < Low Delay B < Random Access comes straight from the prediction "
           "structures. Copying between pictures gives most of the compression. Blending two copies, which B can do, "
           "improves the guess further. And Random Access adds references on both sides, the decoder-side refinement "
           "tools, and a hierarchy that puts the bits into the pictures that get reused the most. Low Delay pays for "
           "having no waiting time, and All Intra pays for making every picture independent. Table VII turns these "
           "measurements into recommendations. They are trends from one reference encoder and mostly one video, so "
           "they should be read that way.")
    P.table("Recommendations Derived From the Measurements", ["Situation", "Use", "Reason (measured)"],
            [["Streaming, broadcast, storage", "Random Access",
              f"Least bitrate for the same quality; short wait (≈0.3 s) acceptable"],
             ["Video calls, gaming", "Low Delay B",
              f"No reordering delay; B needs less than P (+{F['bd_LDB']:.0f}% vs +{F['bd_LDP']:.0f}%)"],
             ["Editing, cutting at any picture", "All Intra",
              f"Every picture independent; costs ≈{1 + F['bd_AI'] / 100:.1f}× the bitrate"],
             ["Random Access group size", "16 pictures", f"32 gave no gain ({F['bd_RA_GOP16']:+.1f}%), +"
              f"{100 * (F['gop_cpu_ratio'] - 1):.0f}% time"],
             ["Encoding time matters", "Reduced runtime 1", f"−{F['save_RR1']:.0f}% time for +{F['bd_RR1']:.1f}% bitrate"],
             ["Choosing the bitrate", "Per content", f"{F['content_spread']:.0f} dB spread at the same bitrate"],
             ["Network packets", "1,400–1,500 bytes", f"Overhead {pk[(512, 'SNU+FU')]:.1f}% → {pk[(1500, 'SNU+FU')]:.1f}%"],
             ["Evaluating a codec", "Clips of several seconds",
              f"A 1.3 s clip was off by up to {F['dur_64_maxdiff']:.1f} dB"]],
            [1.9, 1.4, 3.0])
    P.para("This study has some limits worth stating. I only tested one encoder, the slow reference software, and "
           "not an optimized one such as VVenC. I did not run HEVC or AV1 encoders, so any comparison with them comes "
           "from the literature. Most tests use 640×360, PSNR is my only quality measure, and I modelled packetization "
           "offline, without packet loss.")

    # ------------------------------------------------------------------ VII
    P.section("Conclusion")
    P.para(f"In this project I measured how VVC's four standard configurations trade quality against bitrate, delay "
           f"and encoding time, using VTM 24.0, four test videos and {n} encodes that were all checked independently. "
           f"Random Access was the most efficient. The two Low Delay configurations pay {F['bd_LDB']:.0f}–"
           f"{F['bd_LDP']:.0f}% more bitrate to avoid any waiting, and All Intra pays about three times as much so "
           f"that every picture stands on its own. Groups of 16 pictures were as good as 32. The content of the video "
           f"mattered more than any setting, and short test clips can give a misleading picture of a longer video. "
           f"Encoding is the bottleneck, at {F['encdec_min']:,.0f} to {F['encdec_max']:,.0f} times slower than "
           f"decoding, although the first faster setting removes {F['save_RR1']:.0f}% of that effort almost for "
           "free. And the results were the same whether I controlled the encoder by a target bitrate or by a fixed "
           "QP. The natural next steps would be an optimized encoder so that full-HD and 4K content becomes practical, "
           "a quality measure closer to what people actually see, and a like-for-like comparison with HEVC and AV1.")
    appendix(P)
    P.section("Acknowledgment", numbered=False)
    P.para("The author thanks the project advisor, Dr. Sunil Kumar, for guidance throughout the project, in particular the suggestion to "
           "drive the experiments by target bitrate.")
    P.references(T.REFERENCES)
    out = os.path.join(HERE, "VVC_EE798_Project_Report.docx")
    P.save(out)
    print(out, f"figures={P.fig} tables={P.tab}")


if __name__ == "__main__":
    build()
