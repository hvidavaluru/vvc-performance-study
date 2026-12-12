"""Corrected section numbers for citations of Bross et al. 2021 [2] and Wang et al. 2021 [3] (checked against the
paper texts in 08_Presentation/theory_sources/). Applied longest pattern first."""
FIXES = [
    (" Sec. III, IV-G, VI", " Sec. II-A, II-B.7 and III-D–III-G"),
    (" Sec. I–II and VIII", " Sec. I and III-B"),
    (" Sec. IV-B, IV-G", " Sec. II-B.2 and II-B.7"),
    (" Sec. IV-D, IV-E", " Sec. II-B.4 and II-B.5"),
    (" Sec. III-A, IV, V", " Sec. VI and VII"),
    (" Sec. II, VII (VUI", " Sec. XII (VUI"),
    (" Sec. II (interlace", " Sec. II-B (interlace"),
    (" Sec. III-B, IV", " Sec. II-C, II-I and V"),
    (" Sec. II–III", " Sec. II-A, II-B, II-E, II-F and IV-C"),
    (" Sec. III, VII", " Sec. II-B and III-A"),
    (" Sec. V–VI", " Sec. V, VII-C, IX and X"),
    ("(Sec. I, II, VIII)", "(Sec. I and III-B)"),
    (" Sec. VIII", " Sec. III-B"),
    (" Sec. IV-A", " Sec. II-B.1"),
    (" Sec. IV-B", " Sec. II-B.2"),
    (" Sec. IV-C", " Sec. II-B.3"),
    (" Sec. IV-D", " Sec. II-B.4"),
    (" Sec. IV-F", " Sec. II-B.6"),
    ("[2] Sec. IV;", "[2] Sec. II-B;"),
    ("Bross 2021 Sec. II:", "Bross 2021 Sec. II-B:"),
    ("(Sec. IV-B)", "(Sec. II-B.2)"),
    ("(Sec. IV-D)", "(Sec. II-B.4)"),
    ("(Sec. IV-F)", "(Sec. II-B.6)"),
]


def fix(text):
    for a, b in FIXES:
        text = text.replace(a, b)
    return text
