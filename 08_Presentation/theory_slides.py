"""Theory and video slides for the VVC presentation (called from build_presentation.build()).

Content rules: statements about the standard come from the cited papers (Bross et al. 2021 = [B], Wang et al. 2021
= [W]) or from VTM's own configuration files (verified in 08_Presentation/theory_sources/fact_sheet.md); numbers
about this project come from the measured results. Diagrams are schematic illustrations (diagrams.py).
"""
import os

from pptx.util import Inches

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DG = os.path.join(HERE, "presentation_assets", "diagrams")
VID = os.path.join(ROOT, "06_Analysis", "videos")


def dg(name):
    return os.path.join(DG, name)


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


def fundamentals(K, D, F):
    # digital video
    s = K.slide()
    K.title(s, "What a digital video is", "Pictures, samples, colour format, bit depth and frame rate")
    K.image(s, dg("sampling_420.png"), Inches(0.5), Inches(1.8), Inches(7.4), Inches(2.6))
    K.bullets(s, [("Picture:", "2-D arrays of samples — one luma (Y) and two chroma (Cb, Cr) arrays"),
                  ("4:2:0:", "chroma at half width and half height — the eye is less sensitive to colour detail"),
                  ("Bit depth:", "8 bits per sample here (0–255); all VVC version-1 profiles allow up to 10"),
                  ("Frame rate:", "50 pictures per second for the main test clip"),
                  ("Raw size:", "640×360×1.5 bytes = 345.6 kB per picture → 138 Mbit/s at 50 fps")],
              Inches(8.2), Inches(1.9), Inches(4.7), Inches(4.9), size=14)
    K.text(s, "1920×1080 at 50 fps, 8-bit 4:2:0 = 3.11 MB per picture = 1.24 Gbit/s uncompressed",
           Inches(0.6), Inches(4.8), Inches(7.3), Inches(0.8), 14, italic=True)
    notes(s, "Before talking about the codec, what is it compressing? A digital video is a sequence of pictures. Each "
             "picture is a set of sample arrays: one for brightness, called luma or Y, and two for colour difference, Cb "
             "and Cr. Almost all consumer video uses 4:2:0 sampling: the two colour arrays have half the width and half "
             "the height of the luma array, because our eyes resolve colour detail much less finely than brightness. So "
             "for every four luma samples there is one Cb and one Cr sample — 1.5 samples per pixel. With 8 bits per "
             "sample, one 640 by 360 picture is 345.6 kilobytes, and at 50 pictures per second that is 138 megabits per "
             "second; full HD would be 1.24 gigabits per second. My target bitrates are 0.5 to 8 megabits per second, so "
             "the codec has to remove between about 17 and 280 times the data — that is the job of everything that "
             "follows.")

    # hybrid coder
    s = K.slide()
    K.title(s, "The hybrid video coder", "VVC keeps the conventional block-based hybrid design (Bross 2021) and improves every stage")
    K.image(s, dg("hybrid_encoder.png"), Inches(0.3), Inches(1.6), Inches(9.0), Inches(4.2))
    K.bullets(s, [("Predict", "each block from the same picture (intra) or from earlier-coded pictures (inter)"),
                  ("Transform", "rewrite the prediction error (the residual) as a sum of smooth wave patterns — most of the "
                                "information ends up in a few numbers"),
                  ("Quantize", "round those values off — the only step that loses detail; how coarse the rounding is, is set "
                               "by the QP (quantization parameter)"),
                  ("Entropy-code", "pack everything into as few bits as possible. VVC uses CABAC (Context-Adaptive Binary "
                                   "Arithmetic Coding): it keeps learning which values are likely and gives them the "
                                   "shortest codes, so a very likely value can cost less than one bit"),
                  ("Reconstruct", "exactly as the decoder will, filter, and keep as reference")],
              Inches(9.2), Inches(1.8), Inches(3.8), Inches(5.2), size=13)
    K.text(s, "The encoder contains a complete decoder, so encoder and decoder predict from identical pictures — "
              "this is what the picture checksums in my experiments verify.",
           Inches(0.6), Inches(5.9), Inches(8.4), Inches(0.9), 13, italic=True)
    notes(s, "This is the structure of the mainstream video coding standards, and the VVC overview paper states that VVC "
             "still follows this conventional block-based hybrid scheme. It is called hybrid because it combines "
             "prediction with transform coding. For each block, the encoder forms a "
             "prediction — either from already-coded parts of the same picture, which is intra prediction, or from "
             "previously coded pictures using motion compensation, which is inter prediction. Only the difference, the "
             "residual, is coded. The residual is transformed into frequency coefficients, which concentrates its energy "
             "in a few values, and then quantized — divided by a step size and rounded. Quantization is the only step "
             "where information is thrown away, and the quantization parameter, QP, sets the step size. The quantized "
             "values, the prediction modes and the motion vectors are entropy coded into the bitstream. Crucially, the "
             "encoder then decodes its own output — inverse quantization, inverse transform, adding the prediction, "
             "in-loop filtering — and stores that reconstruction as a reference. The decoder does exactly the same, so "
             "both sides predict from bit-identical pictures. That is precisely what my decoded-picture hash check "
             "confirms in every run.")


def rate_control_and_metrics(K, D, F):
    s = K.slide()
    K.title(s, "How the encoder decides: RDO and rate control",
            "Two jobs: pick the best option for every block, and keep the file at the size I asked for")
    for x, head, steps in (
            (0.45, "1  Choosing the best way to code each block",
             ["For every block, the encoder tries many ways to code it: different block sizes, prediction directions "
              "and motion arrows.",
              "For each try it measures two things: how much error is left, and how many bits it would cost.",
              "It scores each try as error + λ × bits and keeps the one with the lowest score. This is called RDO "
              "(rate-distortion optimisation).",
              "λ (lambda) is the 'price' of one bit: when bits are expensive, the encoder accepts a little more error "
              "to save them.",
              "Trying so many options is why the reference encoder is slow."]),
            (6.75, "2  Hitting the target bitrate (rate control)",
             ["I give the encoder a target, for example 2 Mbps (2 million bits per second).",
              "It splits that budget: for each group of pictures, then each picture, then each block.",
              "From each budget it sets the price λ, and from λ the QP (quantization parameter), which sets how coarsely "
              "detail is rounded off.",
              "After every picture it counts the bits it really used and corrects the next budget."])):
        K.card(s, Inches(x), Inches(1.65), Inches(6.1), Inches(4.75))
        K.text(s, head, Inches(x + 0.25), Inches(1.75), Inches(5.7), Inches(0.45), 15, bold=True)
        K.bullets(s, [("", t) for t in steps], Inches(x + 0.2), Inches(2.3), Inches(5.75), Inches(4.0),
                  size=13.5, gap=6)
    K.image(s, dg("rate_control.png"), Inches(6.9), Inches(4.75), Inches(5.8), Inches(5.8 * 3.1 / 12.3))
    K.text(s, "In this project: I set the target bitrate; the QP was chosen by the encoder itself.",
           Inches(0.5), Inches(6.6), Inches(12.3), Inches(0.4), 14, bold=True, align=PP_ALIGN.CENTER)
    notes(s, "How does the encoder actually choose among the thousands of options VVC offers for each block? By "
             "rate-distortion optimisation. For each candidate — a partition, an intra mode, a motion vector — it "
             "estimates the distortion D and the number of bits R, and computes the cost D plus lambda times R. The "
             "candidate with the lowest cost wins. Lambda is the exchange rate between quality and bits and is tied to the "
             "QP: a high lambda means bits are expensive, which goes with a high QP. Trying all these candidates is why the "
             "reference encoder is so slow, as my complexity results will show. Rate control sits on top: given a target "
             "bitrate, VTM's R-lambda rate controller splits the budget into targets per group of pictures, per picture "
             "and per coding tree unit, converts each target into a lambda using a model lambda = alpha times bits-per-"
             "pixel to the beta, and from lambda a QP. After coding, it updates alpha and beta with the bits that were "
             "really spent. This is the mode I used for the main study, as my advisor recommended: I set the bitrate, and "
             "the QP is what the encoder chose.")

    s = K.slide()
    K.title(s, "How quality and efficiency are measured", "PSNR per picture, BD-rate between curves")
    K.card(s, Inches(0.6), Inches(1.8), Inches(5.9), Inches(4.9))
    K.text(s, "PSNR (peak signal-to-noise ratio)", Inches(0.85), Inches(2.0), Inches(5.4), Inches(0.5), 18, bold=True)
    K.text(s, ["MSE = mean of (original − decoded)² over a picture",
               "PSNR = 10 · log10(255² / MSE)   [dB, 8-bit]",
               "",
               "• computed per picture, then averaged (JVET convention)",
               "• +6 dB ≈ half the error amplitude",
               "• computed independently on the decoded 8-bit output",
               "• limitation: not a perceptual metric"],
           Inches(0.85), Inches(2.6), Inches(5.4), Inches(3.9), 14)
    K.card(s, Inches(6.8), Inches(1.8), Inches(5.9), Inches(4.9))
    K.text(s, "BD-rate (Bjøntegaard delta) [9]", Inches(7.05), Inches(2.0), Inches(5.4), Inches(0.5), 18, bold=True)
    K.text(s, ["Compare two RD curves (PSNR vs log bitrate):",
               "",
               "• BD-rate: average % bitrate difference for the same PSNR",
               "• BD-PSNR: average dB difference for the same bitrate",
               "• piecewise-cubic interpolation over the overlapping range",
               "• negative BD-rate = test needs fewer bits than anchor",
               "• here the anchor is RA GOP32 (CTC preset)"],
           Inches(7.05), Inches(2.6), Inches(5.4), Inches(3.9), 14)
    notes(s, "Two measures appear throughout the results. PSNR compares each decoded picture with the original: the "
             "mean squared error, put on a logarithmic decibel scale relative to the peak value 255. Higher is better; six "
             "decibels correspond to halving the error amplitude. I compute it myself from the decoder's output file, per "
             "picture, and average over the clip, which is the JVET convention. PSNR is objective and reproducible but "
             "not perceptual, which is a limitation I come back to. To compare whole curves rather than single points I "
             "use the Bjontegaard delta: fit both rate-distortion curves, and compute the average bitrate difference at "
             "equal quality — the BD-rate — or the average quality difference at equal bitrate — the BD-PSNR. A BD-rate "
             "of plus 42 percent means the test configuration needs 42 percent more bits than the anchor for the same "
             "PSNR. My anchor is Random Access with GOP 32, the default JVET configuration.")


def _bits(c, kbps):
    """Per-picture coded size (kbit) statistics of one Ducks 10 s run, from its frames.csv."""
    import csv
    import statistics as st
    p = os.path.join(ROOT, "04_Experiments", c, f"ducks360p50_{c}_tbr{kbps}k_f500", "frames.csv")
    fr = list(csv.DictReader(open(p)))
    b = [int(x["bits"]) / 1000 for x in fr]
    i = [int(x["bits"]) / 1000 for x in fr if x["slice_type"] == "I"]
    return {"mean": st.mean(b), "imax": max(i), "min": min(b)}


def video_specs(D, F):
    """(title, subtitle, video file, on-slide bullets, spoken script) for the three video slides."""
    run = {(r["configuration"], r["target_bitrate"]): r for r in D.g("E1_config_bitrate") if r["preset"] == "CTC"}
    ai1, ldb1, ra1 = _bits("AI", 1000), _bits("LDB", 1000), _bits("RA_GOP32", 1000)
    ai5, ra5 = _bits("AI", 500), _bits("RA_GOP32", 500)
    q = lambda c, t: run[(c, t)]["qp_mean"]  # noqa: E731
    pq = lambda c, t: run[(c, t)]["psnr_y"]  # noqa: E731
    specs = [
        ("Watch: same bitrate, different configurations",
         "Decoded 10 s videos at a 1 Mbps target — original, All Intra, Low Delay B, Random Access GOP32",
         "embed_configs_1000k.mp4",
         [("What to look at:", "the water and the ducks' wings in each of the four panels."),
          ("All Intra:", f"looks blocky and flickers ({pq('AI', 1e6):.1f} dB)."),
          ("Why:", f"every configuration spends about {ai1['mean']:.0f} kbit per picture on average, but All Intra has "
                   f"to rebuild each picture from scratch with that budget, so it must round coarsely (QP about "
                   f"{q('AI', 1e6):.0f})."),
          ("Low Delay B and Random Access:", f"they spend a lot on one full picture (up to {ra1['imax']:.0f} kbit) and "
                                             "then very little on pictures that are mostly copied — the saved bits "
                                             "keep the texture."),
          ("Random Access vs Low Delay B:", f"{pq('RA_GOP32', 1e6):.1f} against {pq('LDB', 1e6):.1f} dB, because "
                                            "Random Access can also copy from the future.")],
         "Here is what the rate-distortion difference looks like. [Click to play.] All four panels are the actual decoded "
         "output of ten-second encodes at the same one megabit per second, next to the original. Watch the water: All "
         f"Intra is blocky and flickers, at {pq('AI', 1e6):.1f} decibels. The reason is how the bits are spent. All "
         f"configurations spend about {ai1['mean']:.0f} kilobits per picture on average, but All Intra has to code every "
         "picture from scratch with that budget. Low Delay B and Random Access spend a lot on the first intra picture and "
         "then code most pictures in a fraction of a kilobit, because they mostly copy from pictures already decoded. Random "
         "Access looks best because it can predict from the future as well."),
        ("Watch: All Intra vs Random Access at 0.5 Mbps",
         "Same 10 s clip, same ~530 kbps — the largest gap in the study",
         "embed_ai_vs_ra_500k.mp4",
         [("The budget:", f"about {ai5['mean']:.0f} kbit per picture — each picture is squeezed roughly 270 times."),
          ("All Intra:", f"must fit every picture into that on its own, so the encoder rounds almost as coarsely as "
                         f"possible (QP about {q('AI', 5e5):.0f}). Detail disappears into large flat blocks that jump "
                         f"from picture to picture ({pq('AI', 5e5):.1f} dB)."),
          ("Random Access:", f"spends up to {ra5['imax']:.0f} kbit on its few full pictures and as little as "
                             f"{ra5['min'] * 1000:.0f} bits on pictures that are almost entirely copied, so the ripples "
                             f"survive ({pq('RA_GOP32', 5e5):.1f} dB)."),
          ("Not an error:", "both runs pass every check. All Intra simply needs about three times this bitrate to "
                            "look as good.")],
         "At the lowest target, half a megabit per second, the difference is easiest to see. [Click to play.] Both videos "
         f"use practically the same bitrate, about {ai5['mean']:.0f} kilobits per picture — every picture squeezed about "
         f"270 to 1. All Intra has to code each picture on its own with that budget, so rate control drives the QP to about "
         f"{q('AI', 5e5):.0f}, close to the coarsest possible; most detail is thrown away, the encoder falls back to large "
         "flat blocks, and because each picture is coded independently, the blocks jump from picture to picture. Random "
         f"Access spends up to {ra5['imax']:.0f} kilobits on its intra pictures and as little as "
         f"{ra5['min'] * 1000:.0f} bits on pictures that are almost entirely predicted, so it keeps the ripples. This is not "
         "an error: both runs pass every check. All Intra is simply far below the bitrate it needs."),
        ("Watch: what the bitrate buys",
         "Random Access GOP32 at 0.5, 2 and 8 Mbps next to the original",
         "embed_ra32_rates.mp4",
         [("What changes:", "only the target bitrate; the configuration is always Random Access."),
          ("At 0.5 Mbps:", f"the encoder rounds coarsely (QP {q('RA_GOP32', 5e5):.0f}); the water is smoothed out "
                           f"({pq('RA_GOP32', 5e5):.1f} dB)."),
          ("At 2 Mbps:", f"finer rounding (QP {q('RA_GOP32', 2e6):.0f}) brings most of the texture back "
                         f"({pq('RA_GOP32', 2e6):.1f} dB)."),
          ("At 8 Mbps:", f"QP {q('RA_GOP32', 8e6):.0f}; the result is close to the original "
                         f"({pq('RA_GOP32', 8e6):.1f} dB)."),
          ("Why:", "each four-fold increase in bitrate lowers the QP by about 9–10, making the rounding about three "
                   "times finer — but each step up is less visible than the one before.")],
         "Here only the bitrate changes; the configuration is always Random Access. [Click to play.] At half a megabit the "
         f"rate controller had to use QP {q('RA_GOP32', 5e5):.0f} and the water is smoothed out. At two megabits the QP is "
         f"{q('RA_GOP32', 2e6):.0f} and most texture is back; at eight megabits, QP {q('RA_GOP32', 8e6):.0f}, it is close to "
         "the original. Each fourfold increase in bitrate lowers the QP by about nine or ten, which makes the quantization "
         "step about three times finer. The visible improvement from 2 to 8 megabits is smaller than from 0.5 to 2 — "
         "diminishing returns, which is the visual counterpart of the rate-distortion curve."),
    ]
    return specs


def _plain_list(bl):
    """Write out codes; explain QP only at its first use on the slide."""
    from explanations import plain
    import re
    out, seen = [], False
    for a, b in bl:
        has = bool(re.search(r"\bQP\b", b))
        out.append((plain(a, False), plain(b, has and not seen)))
        seen = seen or has
    return out


def video_slides(K, D, F):
    """Three slides with embedded, playable side-by-side videos of the decoded 10 s clips, each explained."""
    out = []
    from explanations import plain
    for title, sub, f, bl, note in video_specs(D, F):
        bl = _plain_list(bl)
        p = os.path.join(VID, f)
        s = K.slide()
        K.title(s, title, sub)
        if os.path.exists(p):
            if "ai_vs_ra" in f:
                K.movie(s, p, Inches(0.5), Inches(1.65), Inches(12.3))
                half = (len(bl) + 1) // 2
                K.bullets(s, bl[:half], Inches(0.6), Inches(5.25), Inches(6.0), Inches(1.75), size=12, gap=4)
                K.bullets(s, bl[half:], Inches(6.9), Inches(5.25), Inches(5.9), Inches(1.75), size=12, gap=4)
            else:
                K.movie(s, p, Inches(0.5), Inches(1.7), Inches(7.3))
                K.bullets(s, bl, Inches(8.05), Inches(1.75), Inches(4.85), Inches(5.2), size=12.5, gap=6)
            K.text(s, "Click the video to play (10 s, 50 fps). Viewing copy (H.264); metrics are from the raw decoder "
                      "output.", Inches(0.6), Inches(7.02), Inches(11.5), Inches(0.3), 10, italic=True)
        notes(s, note)
        out.append((title, note))
    return out

def key_terms_slide(K, D, F):
    """Plain-language key terms used throughout the talk (shown once near the start)."""
    s = K.slide()
    K.title(s, "Key terms used in this talk", "Everything else is explained on the slide where it appears")
    rows = [["Term", "What it means"],
            ["VVC and VTM", "VVC = Versatile Video Coding, the standard studied here; VTM = its official reference "
             "software (encoder + decoder)"],
            ["Codec, encoder, decoder", "the method that compresses video; the encoder makes the compressed file, the "
             "decoder turns it back into pictures"],
            ["Picture / frame", "one still image of the video; 50 per second here"],
            ["Bitrate (kbps, Mbps)", "how much data per second the compressed video uses (1 Mbps = 1 million bits/s)"],
            ["PSNR (dB)", "quality score: how close the decoded video is to the original — higher is better"],
            ["Intra / inter prediction", "guessing a block from the same picture (intra) or copying it from another "
             "picture (inter)"],
            ["QP", "how coarsely details are rounded off — higher QP = fewer bits, lower quality"],
            ["GOP (group of pictures)", "a repeating group of pictures that share one reference pattern"],
            ["Coding configuration", "the rule for which pictures may copy from which: All Intra, Low Delay P, Low "
             "Delay B, Random Access"],
            ["Random access point", "a picture where playback can start (e.g. when you skip ahead)"]]
    table(s, rows, Inches(0.6), Inches(1.65), Inches(12.1), [3.1, 9.0], size=12.5, rowh=0.46)
    return s


def content_video_specs(D, F):
    """(title, subtitle, video, bullets, script) for the two content-study video slides (RA/LDB at 1 Mbps)."""
    m = {r["run_id"]: r for r in D.m}
    g = lambda rid: m[rid]  # noqa: E731
    du, cr, ot, si = (g("ducks360p50_RA_GOP32_tbr1000k_f250"), g("crowdrun360p50_RA_GOP32_tbr1000k_f250"),
                      g("oldtown360p50_RA_GOP32_tbr1000k_f250"), g("sintel360p24_RA_GOP32_tbr1000k_f120_s120"))
    cl, cr_ = g("crowdrun360p50_LDB_tbr1000k_f250"), cr
    dl, dr = g("ducks360p50_LDB_tbr1000k_f250"), du
    return [
        ("Watch: four contents at the same bitrate",
         "Random Access GOP32, 1 Mbps target, 5 s each — only the content differs",
         "content_ra32_1000k.mp4",
         [("Same settings:", "the same encoder, configuration and bitrate (about 1 Mbps) for all four videos."),
          ("Old Town and Sintel:", f"look sharp ({ot['psnr_y_agg']:.1f} and {si['psnr_y_agg']:.1f} dB). A slow, steady "
                                   "camera pan and smooth animated surfaces are easy to predict."),
          ("Ducks and Crowd Run:", f"look soft and smeared ({du['psnr_y_agg']:.1f} and {cr['psnr_y_agg']:.1f} dB). "
                                   "Rippling water and hundreds of people running in different directions are hard "
                                   "to predict."),
          ("Takeaway:", "how much data a video needs depends far more on what is in it than on the codec settings.")],
         "Here are all four clips coded in exactly the same way — Random Access, one megabit per second. [Click to play.] "
         f"The city pan and the animation look sharp, at about {ot['psnr_y_agg']:.0f} and {si['psnr_y_agg']:.0f} "
         "decibels. The camera moves slowly and smoothly over the city, and the animation has clean, smooth surfaces, so "
         "the encoder can predict almost everything and only needs a few bits for what's new. The ducks and the crowd look "
         f"soft and smeared, at about {du['psnr_y_agg']:.0f} and {cr['psnr_y_agg']:.0f} decibels. Ripples on water and "
         "hundreds of people running in different directions are almost random, so prediction keeps failing and the same "
         "bits have to cover far more new detail. Same codec, same settings, same bitrate — and a completely different "
         "result. That's why the right bitrate depends on the content."),
        ("Watch: Crowd Run — Low Delay B vs Random Access",
         "Fast, irregular motion at the same ≈1 Mbps — original | Low Delay B | Random Access GOP32",
         "crowdrun_ldb_ra_1000k.mp4",
         [("What to look at:", "the faces and start numbers of the runners in front."),
          ("Result:", f"Low Delay B {cl['psnr_y']:.1f} dB, Random Access {cr_['psnr_y']:.1f} dB, both at about "
                      f"{cl['actual_bitrate_kbps']:.0f} kbps."),
          ("Why Random Access wins:", "it can copy from a picture before and one after, and average the two."),
          ("Why the gap is small:", f"{cr_['psnr_y'] - cl['psnr_y']:.1f} dB here against "
                                    f"{dr['psnr_y'] - dl['psnr_y']:.1f} dB for Ducks — probably because the runners "
                                    "move fast and in different directions, so neither the past nor the future "
                                    "predicts them well.")],
         "And the same comparison on a different clip: Crowd Run, the high-motion one, at the same one megabit per second. "
         "[Click to play.] On the left is the original, then Low Delay B, then Random Access. Look at the faces and the "
         f"numbers on the runners at the front. Random Access is a bit cleaner — {cr_['psnr_y']:.1f} against "
         f"{cl['psnr_y']:.1f} decibels — because it can copy from a picture before and a picture after, and average them. "
         f"But the gap is smaller than for the ducks, {cr_['psnr_y'] - cl['psnr_y']:.1f} decibels instead of "
         f"{dr['psnr_y'] - dl['psnr_y']:.1f}: when hundreds of people all move in different directions, neither the past "
         "nor the future predicts them very well, so being able to look both ways helps less."),
    ]


def content_video_slides(K, D, F):
    out = []
    from explanations import plain
    for title, sub, f, bl, note in content_video_specs(D, F):
        bl = _plain_list(bl)
        p = os.path.join(VID, f)
        s = K.slide()
        K.title(s, title, sub)
        if os.path.exists(p):
            if "crowdrun" in f:
                K.movie(s, p, Inches(0.5), Inches(1.75), Inches(12.3))
                half = (len(bl) + 1) // 2
                K.bullets(s, bl[:half], Inches(0.6), Inches(4.4), Inches(6.0), Inches(2.5), size=13, gap=5)
                K.bullets(s, bl[half:], Inches(6.9), Inches(4.4), Inches(5.9), Inches(2.5), size=13, gap=5)
            else:
                K.movie(s, p, Inches(0.5), Inches(1.7), Inches(7.3))
                K.bullets(s, bl, Inches(8.05), Inches(1.75), Inches(4.85), Inches(5.2), size=12.5, gap=6)
            K.text(s, "Click the video to play (5 s, 50 fps). Viewing copy (H.264); metrics are from the raw decoder "
                      "output.", Inches(0.6), Inches(7.02), Inches(11.5), Inches(0.3), 10, italic=True)
        notes(s, note)
        out.append(title)
    return out


# ====================================================================== shared table helper
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.util import Pt  # noqa: E402
from pptx.enum.text import PP_ALIGN  # noqa: E402

_DARK, _TINT, _LIGHT, _INK = RGBColor(0x1B, 0x24, 0x30), RGBColor(0xEE, 0xF4, 0xF5), RGBColor(0xFF, 0xFF, 0xFF), \
    RGBColor(0x1B, 0x1B, 0x1B)


def table(s, rows, x, y, w, colw, size=11, rowh=0.36):
    t = s.shapes.add_table(len(rows), len(rows[0]), x, y, w, Inches(rowh * len(rows))).table
    for j, cw in enumerate(colw):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(rowh)
        for j, v in enumerate(row):
            c = t.cell(i, j)
            c.text = v or " "
            c.margin_left = c.margin_right = Inches(0.06)
            c.margin_top = c.margin_bottom = Inches(0.03)
            for para in c.text_frame.paragraphs:
                para.alignment = PP_ALIGN.LEFT
                for r in para.runs:
                    r.font.size, r.font.name = Pt(size), "Calibri"
                    r.font.bold = i == 0
                    r.font.color.rgb = _LIGHT if i == 0 else _INK
            c.fill.solid()
            c.fill.fore_color.rgb = _DARK if i == 0 else (_TINT if i % 2 else _LIGHT)
    return t


SRC_B, SRC_W, SRC_C = "Bross et al. 2021 [2]", "Wang et al. 2021 [3]", "VTM cfg files"


def src(K, s, text):
    K.text(s, "Source: " + text, Inches(0.6), Inches(7.02), Inches(11.5), Inches(0.3), 10, italic=True,
           color=RGBColor(0x5A, 0x63, 0x6E))


# ====================================================================== Part 2: inside VVC
def inside_vvc(K, D, F):
    s = K.slide()
    K.title(s, "VVC / H.266 at a glance", "The newest international video coding standard")
    K.stat(s, Inches(0.6), Inches(1.8), Inches(3.9), "July 2020", "finished by the joint expert team of the two international standards bodies")
    K.stat(s, Inches(4.7), Inches(1.8), Inches(3.9), "≈ 50 %", "bitrate reduction vs HEVC at equal quality (≈75 % vs AVC)")
    K.stat(s, Inches(8.8), Inches(1.8), Inches(3.9), "H.266", "the standard's official ITU-T name")
    K.bullets(s, [("Who:", "the joint expert team of the two international standards bodies (ITU-T and ISO/IEC) — the same "
                           "groups behind H.264/AVC (2003) and HEVC (2013), the standards most video uses today"),
                  ("Design:", "the same basic recipe as earlier codecs (predict, then code the difference) — but almost "
                              "every step has more options"),
                  ("Reported savings vs HEVC (official tests):", "42 % for 4K video in Random Access mode, 25 % when every "
                   "picture is coded on its own; 35–38 % for video calls and gaming; over 50 % for screen content"),
                  ("Why “versatile”:", "one standard for 4K/8K TV, high dynamic range, streaming that switches resolution, "
                                       "screen sharing, low-delay video and 360° video")],
              Inches(0.6), Inches(3.6), Inches(12.1), Inches(3.4), size=14, gap=7)
    src(K, s, SRC_B + ", Sec. I and III-B; " + SRC_W)
    notes(s, "VVC, Versatile Video Coding, was finalized in July 2020 by the Joint Video Experts Team, JVET — a joint team "
             "of the ITU-T Video Coding Experts Group and ISO/IEC MPEG, the same two bodies that produced AVC and HEVC. It "
             "is published as ITU-T H.266 and as ISO/IEC 23090-3. The work began as an exploration in 2015; by 2017 the "
             "exploration model already beat HEVC by more than 30 percent, a call for proposals in October 2017 drew "
             "responses from 33 organizations, and the standard itself was developed from April 2018 together with the "
             "reference software VTM — the software I used. The headline claim is around 50 percent bitrate reduction "
             "versus HEVC at equal subjective quality. In the JVET common test conditions, measured with PSNR BD-rate, the "
             "overview paper reports 42 percent for random access on UHD content and 25 percent for all intra; subjective "
             "tests for low-delay applications gave 35 to 38 percent. 'Versatile' means one standard covering very "
             "different applications — 8K, HDR, adaptive streaming, screen content, 360-degree video and layered coding. "
             "Note that my own experiments compare VVC configurations with each other; I did not run HEVC, so these gains "
             "are literature values.")

    # partitioning
    s = K.slide()
    K.title(s, "Block partitioning: CTUs, quadtree + multi-type tree", "Larger blocks and flexible rectangular shapes")
    K.image(s, dg("partition_qtmtt.png"), Inches(0.4), Inches(1.7), Inches(8.3), Inches(3.6))
    K.bullets(s, [("CTU — Coding Tree Unit:", "the starting block, up to 128×128 pixels (HEVC: 64×64); bigger blocks "
                                               "make large flat areas cheap"),
                  ("Quadtree + multi-type tree:", "a block is first cut into 4 squares, then optionally into 2 halves "
                                                  "(binary) or 3 strips (ternary) — so blocks can follow object edges"),
                  ("CU — Coding Unit:", "the final block; it is predicted and transformed as a whole, which keeps the "
                                        "signalling simple"),
                  ("Separate brightness/colour trees:", "in intra pictures colour can use bigger blocks than brightness, "
                                                        "because colour has less fine detail"),
                  ("Hardware limit:", "decoders work in 64×64 chunks, so a few splits of very large blocks are not "
                                      "allowed")],
              Inches(8.9), Inches(1.75), Inches(4.1), Inches(5.2), size=12, gap=6)
    K.text(s, "All five test configurations use 128×128 starting blocks and separate brightness/colour trees.",
           Inches(0.6), Inches(5.6), Inches(8.2), Inches(0.4), 12, italic=True)
    src(K, s, SRC_B + " Sec. II-B.1; " + SRC_W + "; " + SRC_C)
    notes(s, "Each picture is divided into coding tree units, CTUs, of up to 128 by 128 luma samples — twice the HEVC "
             "maximum in each direction, which helps at high resolutions. A CTU is split recursively: first by a quadtree "
             "into four squares, and then each quadtree leaf can be split further by a multi-type tree with binary splits "
             "into two halves or ternary splits into quarter, half, quarter, horizontally or vertically. The result is "
             "rectangular blocks that follow object edges much better than HEVC's square blocks. HEVC's separate "
             "prediction units are gone: the leaf, the coding unit, is used directly for prediction and transform unless "
             "it is larger than the 64-sample maximum transform. In intra slices luma and chroma can have separate trees, "
             "because chroma is usually smoother. For hardware decoders the design keeps 64 by 64 pipeline units, so some "
             "splits of large blocks are not allowed. Searching all these partitions is a big part of why the encoder is so "
             "slow. All five VTM configurations use 128 CTUs and dual tree.")

    # intra
    s = K.slide()
    K.title(s, "Intra prediction: predicting from the same picture", "67 modes plus several new intra tools")
    K.image(s, dg("intra_modes.png"), Inches(0.4), Inches(1.65), Inches(5.6), Inches(5.3))
    K.bullets(s, [("67 modes:", "planar (a smooth slope), DC (a flat average) and 65 directions that continue the "
                                "neighbouring pixels; the 6 most likely modes are signalled with very few bits"),
                  ("Wide-angle modes:", "rectangular blocks swap 14 directions for wider ones, matching their shape"),
                  ("PDPC — Position-Dependent Prediction Combination:", "blends the prediction with the edge pixels so "
                                                                         "the block joins its neighbours smoothly"),
                  ("MRL — Multiple Reference Lines:", "predicts from a pixel row 2–3 rows away when the nearest row is "
                                                      "noisy"),
                  ("ISP — Intra Sub-Partitions:", "splits a block into 2 or 4 strips, each predicted from the one "
                                                  "before → shorter prediction distance"),
                  ("MIP — Matrix-based Intra Prediction:", "small trained matrices (a simplified neural network) "
                                                           "turn the edge pixels into a prediction"),
                  ("CCLM — Cross-Component Linear Model:", "predicts colour from the decoded brightness with a "
                                                           "straight-line fit"),
                  ("For screen content:", "copy a block from elsewhere in the same picture, or a small colour "
                                          "palette — switched off in these tests")],
              Inches(6.3), Inches(1.7), Inches(6.7), Inches(5.3), size=11.5, gap=4)
    src(K, s, SRC_B + " Sec. II-B.2 and II-B.7; " + SRC_C)
    notes(s, "Intra prediction predicts a block from the already decoded samples around it in the same picture. VVC has "
             "67 intra modes: planar, DC, and 65 angular directions — about twice as many directions as HEVC's 33. For "
             "rectangular blocks, 14 of the directions are replaced by wider angles, so that the long side's neighbours "
             "are used. The prediction is interpolated with 4-tap filters at 1/32-sample accuracy, and PDPC blends it with "
             "the boundary samples. New tools: multiple reference lines, so the predictor can come from two or three rows "
             "away; intra sub-partitions, which split a thin block into 2 or 4 parts predicted one after the other; matrix "
             "intra prediction, which multiplies the boundary samples with trained matrices — a simplified neural network; "
             "and cross-component linear model prediction, which predicts chroma from the luma that is already decoded. "
             "For screen content there are intra block copy and palette mode, which are disabled in the common test "
             "conditions. My All Intra results rely entirely on these tools.")

    # inter
    s = K.slide()
    K.title(s, "Inter prediction: predicting from other pictures", "Motion compensation with many new refinements")
    cols = [("Motion arrows (vectors)", [
                "Merge mode: reuse the motion of a neighbouring or recently used block instead of sending a new arrow",
                "MMVD — Merge with Motion Vector Difference: reuse an arrow plus a small correction",
                "AMVR — Adaptive Motion Vector Resolution: send arrows coarser or finer, whichever is cheaper",
                "Precision up to 1/16 pixel"]),
            ("Motion models", [
                "Affine motion: 2–3 arrows per block describe zoom and rotation; refined per pixel by PROF "
                "(Prediction Refinement with Optical Flow)",
                "SbTMVP — Subblock Temporal Motion Vector Prediction: copy the motion of the same area in another "
                "picture, per 8×8 piece",
                "Bi-prediction: average two copies from two reference lists"]),
            ("Decoder-side refinement", [
                "DMVR — Decoder-side Motion Vector Refinement: decoder searches ±2 pixels for a better match",
                "BDOF — Bi-Directional Optical Flow: decoder fine-corrects motion per 4×4 patch",
                "No bits needed — but only with one reference before and one after, at equal distance"]),
            ("Blending", [
                "GPM — Geometric Partitioning Mode: split a block along a slanted line, each part copied separately",
                "CIIP — Combined Inter/Intra Prediction: average a copied and an edge-continued prediction",
                "BCW — Bi-prediction with CU-level (block-level) Weights: blend two copies with unequal weights",
                "SMVD — Symmetric Motion Vector Difference: second correction mirrored from the first"])]
    for k, (h, items) in enumerate(cols):
        x = Inches(0.5 + k * 3.12)
        K.card(s, x, Inches(1.7), Inches(2.95), Inches(5.25))
        K.text(s, h, x + Inches(0.15), Inches(1.82), Inches(2.65), Inches(0.5), 14, bold=True)
        K.bullets(s, items, x + Inches(0.15), Inches(2.3), Inches(2.65), Inches(4.6), size=12, gap=7)
    src(K, s, SRC_B + " Sec. II-B.3; " + SRC_C)
    notes(s, "Inter prediction is where most of the compression comes from, as my results will show. The basic idea is "
             "unchanged: a block is predicted from a displaced block in a reference picture, the displacement being the "
             "motion vector; with bi-prediction, two predictions from two reference lists are averaged. VVC adds a lot on "
             "top. Motion vectors are predicted from a merge list that now also includes a history of recently used "
             "vectors and an average of the first two candidates; MMVD adds a small offset to a merge vector; vector "
             "precision can be switched and goes down to a sixteenth of a sample. Beyond pure translation, affine "
             "motion models handle zoom and rotation, and subblock temporal prediction copies motion from the collocated "
             "picture. Two tools refine motion at the decoder without extra bits: DMVR and BDOF. Both only work when the "
             "two reference pictures are at equal and opposite temporal distance — one in the past and one in the future "
             "— which is why the overview paper says they cannot operate in low-delay B. Finally, there are blended "
             "predictions: geometric partitioning splits a block along a straight line, CIIP mixes inter and intra, and "
             "BCW weights the two predictions unequally.")

    # transform / quantization / entropy
    s = K.slide()
    K.title(s, "Transform, quantization and entropy coding", "Turning the residual into as few bits as possible")
    K.bullets(s, [("Transform (why):", "rewrites the prediction error of a block as a sum of smooth wave patterns; "
                                       "most of the energy ends up in a few numbers, the rest round to zero"),
                  ("DCT / DST — Discrete Cosine / Sine Transform:", "the wave patterns used; sizes 2 to 64, square or "
                                                                    "rectangular (HEVC: 4–32, square only)"),
                  ("MTS — Multiple Transform Selection:", "the encoder may pick DST-VII or DCT-VIII instead of the usual "
                                                          "DCT-II — they fit errors that grow towards one edge"),
                  ("LFNST — Low-Frequency Non-Separable Transform:", "a trained second transform on the lowest "
                                                                     "frequencies of intra blocks; packs diagonal "
                                                                     "detail into fewer numbers"),
                  ("SBT — Sub-Block Transform:", "for copied blocks, code the error of only half or a quarter of the "
                                                 "block when the rest is already right"),
                  ("Dependent quantization:", "two interleaved sets of rounding levels; the encoder picks a path "
                                              "through them, giving finer levels for the same bits"),
                  ("CABAC — Context-Adaptive Binary Arithmetic Coding:", "packs the numbers into bits, constantly "
                                                                          "learning which values are likely")],
              Inches(0.6), Inches(1.7), Inches(7.7), Inches(5.3), size=11.5, gap=5)
    K.card(s, Inches(8.6), Inches(1.8), Inches(4.2), Inches(4.9))
    K.text(s, "QP — quantization parameter", Inches(8.85), Inches(1.95), Inches(3.8), Inches(0.5), 16, bold=True)
    K.text(s, ["Quantization step ≈ doubles every 6 QP",
               "(QP 51 → 63 = step ×4, as stated in [2])", "",
               "Higher QP → coarser levels → fewer bits, more error", "",
               "In this project QP is chosen by rate control:",
               "All Intra at 0.5 Mbps → mean QP " + (f"{F['ai_qp_lo_rate']:.1f}" if "ai_qp_lo_rate" in F else "n/a"),
               "All Intra at 16 Mbps → mean QP " + (f"{F['ai_qp_hi_rate']:.1f}" if "ai_qp_hi_rate" in F else "n/a")],
           Inches(8.85), Inches(2.5), Inches(3.8), Inches(4.0), 13)
    src(K, s, SRC_B + " Sec. II-B.4 and II-B.5; measured QPs from 05_Results")
    notes(s, "After prediction, the residual is transformed. VVC supports transform sizes from 2 to 64 samples, square or "
             "rectangular; for 64-point transforms only the low-frequency 32 by 32 part is kept, to save complexity. Besides "
             "the usual DCT-II, the encoder can pick combinations of DST-VII and DCT-VIII, which suit residuals that grow "
             "towards one edge. For intra blocks a trained secondary transform, LFNST, further compacts the low-frequency "
             "coefficients, and for inter blocks the encoder can code the residual of only part of the block. "
             "Quantization uses QP values up to 63, compared with 51 in HEVC; the paper notes that this makes the maximum "
             "step four times larger, which corresponds to the step size doubling every six QP. Dependent quantization "
             "switches between two interleaved quantizers depending on the previous coefficient, and the encoder uses a "
             "trellis search to choose the levels. Everything is finally entropy coded with CABAC, which now keeps two "
             "probability estimates per context that adapt at different speeds. In my experiments QP is not set by me but "
             "by rate control — for All Intra it ranged from about 51 at half a megabit to 27 at sixteen.")

    # in-loop filters
    s = K.slide()
    K.title(s, "In-loop filters", "Applied inside the loop, so they improve the references as well as the output")
    K.image(s, dg("filter_chain.png"), Inches(0.45), Inches(1.75), Inches(12.4), Inches(2.4))
    K.bullets(s, [("LMCS — Luma Mapping with Chroma Scaling (new):", "remaps brightness levels so the available range "
                                                                     "is used better, and scales colour to match; made "
                                                                     "for HDR video, helps normal video too"),
                  ("Deblocking:", "smooths the visible edges between blocks; longer filters for VVC's bigger blocks"),
                  ("SAO — Sample Adaptive Offset:", "adds small corrections to groups of similar pixels to remove "
                                                    "systematic errors"),
                  ("ALF — Adaptive Loop Filter (new):", "the encoder designs small filters for each picture and sends "
                                                        "them; each 4×4 patch picks one of 25 by its texture"),
                  ("CC-ALF — Cross-Component ALF (new):", "corrects colour using detail from the brightness picture")],
              Inches(0.6), Inches(4.3), Inches(12.1), Inches(2.7), size=12, gap=5)
    src(K, s, SRC_B + " Sec. II-B.6; " + SRC_W)
    notes(s, "After reconstruction, the picture passes through a chain of in-loop filters. They are called in-loop because "
             "the filtered picture is what is stored as a reference, so better filtering improves future predictions, not "
             "just what the viewer sees. LMCS is new: it remaps the luma values so the available code range is better used, "
             "and scales the chroma residual accordingly; it was designed for HDR but also helps normal video. The "
             "deblocking filter smooths the block edges created by block-wise coding; VVC adds longer filters for the "
             "larger blocks. SAO, from HEVC, adds small offsets to correct systematic errors. Then the adaptive loop filter, "
             "ALF — new compared with HEVC — applies Wiener-type filters whose coefficients the encoder computes and sends; "
             "each 4 by 4 block is classified into one of 25 classes to pick its filter. Cross-component ALF refines chroma "
             "using the luma. The ALF and LMCS parameters travel in adaptation parameter sets — and in my bitstreams I "
             "counted those APS NAL units in every configuration.")


def versatility(K, D, F):
    s = K.slide()
    K.title(s, "Beyond compression: the 'versatile' features", "Tools for applications rather than for raw efficiency")
    items = [("Reference picture resampling (RPR)", "change resolution at an inter picture without an IRAP; scaling "
              "1/2 to 8; useful for adaptive streaming"),
             ("Subpictures", "rectangular regions that can be extracted or merged — VVC is the first standard with them; "
              "used for viewport-dependent 360° video"),
             ("Gradual decoding refresh (GDR)", "refresh the picture region by region instead of one large intra picture; "
              "end-to-end delay example 253 ms → 91 ms"),
             ("Screen content", "intra block copy, palette, adaptive colour transform, BDPCM: > 50 % gain over HEVC v1"),
             ("360° video", "horizontal wrap-around motion compensation for equirectangular pictures"),
             ("Multilayer", "spatial / quality / multiview scalability already in version 1 (multilayer profiles)")]
    for k, (h, t) in enumerate(items):
        x = Inches(0.6 + (k % 3) * 4.1)
        y = Inches(1.8 + (k // 3) * 2.6)
        K.card(s, x, y, Inches(3.9), Inches(2.4))
        K.text(s, h, x + Inches(0.18), y + Inches(0.15), Inches(3.55), Inches(0.6), 15, bold=True)
        K.text(s, t, x + Inches(0.18), y + Inches(0.8), Inches(3.55), Inches(1.5), 13)
    src(K, s, SRC_B + " Sec. II-A, II-B.7 and III-D–III-G; " + SRC_W + " Sec. V, VII-C, IX and X")
    notes(s, "The word versatile refers to features that serve applications rather than pure compression. Reference "
             "picture resampling lets the resolution change in the middle of a sequence without an expensive intra "
             "picture, which suits adaptive streaming. Subpictures divide a picture into independently decodable "
             "rectangles that can be extracted or merged — VVC is the first standard with this, and it enables "
             "viewport-dependent 360-degree streaming. Gradual decoding refresh replaces a large intra picture by a "
             "refresh that sweeps across several pictures, which keeps the bitrate smooth and cuts end-to-end delay — the "
             "paper gives an example from 253 to 91 milliseconds. Screen content tools give more than 50 percent over "
             "HEVC version 1 on such material, there is wrap-around motion compensation for 360-degree video, and "
             "scalable coding is part of version 1. None of these were used in my experiments, which follow the common "
             "test conditions, but they are part of what the standard offers.")


# ====================================================================== Part 3: bitstream / HLS
def bitstream(K, D, F):
    s = K.slide()
    K.title(s, "The bitstream: NAL units and parameter sets", "The coded file is a chain of small packets — NAL "
                                                               "(network abstraction layer) units")
    K.image(s, dg("nal_simple.png"), Inches(0.9), Inches(1.45), Inches(11.5), Inches(11.5 * 3.3 / 12.4))
    nal_ai, nal_ra = F.get("nal_AI", {}), F.get("nal_RA_GOP32", {})
    grey = RGBColor(0x5A, 0x63, 0x6E)
    cards = [(RGBColor(0x0F, 0x8B, 0x8D), "Settings (parameter sets)",
              [("SPS", "sequence parameter set: settings for the whole video — picture size, bits per sample, which "
                       "tools are on."),
               ("PPS", "picture parameter set: settings shared by the pictures."),
               ("APS", "adaptation parameter set (new in VVC): filter settings that change from picture to picture.")]),
             (RGBColor(0x2A, 0x78, 0xD6), "Coded pictures",
              [("", "One unit per picture in my files. Its type says what kind of picture it is — for example a "
                    "starting picture where playback can begin, or an ordinary one."),
               ("", "Almost all of the file: 98.6 % of the bytes in this Random Access file.")]),
             (RGBColor(0xE0, 0x8E, 0x2D), "Checksum (SEI)",
              [("", "SEI (supplemental enhancement information) carries optional extra messages."),
               ("", "I added a checksum of every decoded picture, so the decoder can prove it rebuilt each picture "
                    "exactly like the encoder.")])]
    for k, (col, head, items) in enumerate(cards):
        x = Inches(0.45 + k * 4.18)
        K.card(s, x, Inches(4.6), Inches(4.0), Inches(1.75))
        bar = s.shapes.add_shape(1, x, Inches(4.6), Inches(0.09), Inches(1.75))
        bar.fill.solid(); bar.fill.fore_color.rgb = col; bar.line.fill.background()
        K.text(s, head, x + Inches(0.22), Inches(4.67), Inches(3.7), Inches(0.35), 13, bold=True)
        K.text(s, [(a_ + ": ", b_) if a_ else b_ for a_, b_ in items], x + Inches(0.22), Inches(5.02), Inches(3.7),
               Inches(1.3), 10.5)
    K.text(s, [("Measured: ", "the settings (SPS + PPS) are repeated "
                + (f"{nal_ai.get('SPS_NUT', 0)}× in All Intra (before every picture), once in Low Delay (only at the "
                   f"start) and {nal_ra.get('SPS_NUT', 0)}× in Random Access (at every starting point) — a viewer can "
                   "only start where the settings are available." if nal_ai else ""))],
           Inches(0.5), Inches(6.42), Inches(12.3), Inches(0.5), 11.5)
    src(K, s, SRC_W + " Sec. II-A, II-B, II-E, II-F and IV-C; measured: 04_Experiments/*/nal_units.csv")
    notes(s, "Everything the encoder produces is packed into NAL units, network abstraction layer units. Each starts with "
             "a two-byte header that says which layer it belongs to, what type it is — five bits, so up to 32 types — and "
             "its temporal sublayer. In a stored file, each NAL unit is preceded by a start code so a parser can find it; "
             "that is the format my own parser reads. VCL NAL units carry the coded slices; non-VCL units carry everything "
             "needed to interpret them. The sequence parameter set holds what is constant for the whole sequence — "
             "profile and level, picture size, bit depth, which tools are enabled. The picture parameter set holds "
             "picture-level settings. The adaptation parameter set is new in VVC and carries the ALF and LMCS parameters, "
             "which can change from picture to picture. The video parameter set describes layers and is optional for a "
             "single-layer stream — and indeed my bitstreams contain none. Each picture also has a picture header; when a "
             "picture has only one slice, as in VTM's default, it is carried inside the slice header, so I found no "
             "separate picture-header NAL units either.")

    s = K.slide()
    K.title(s, "Random access, leading pictures and temporal layers",
            "Where a decoder can start, and which pictures it can drop")
    K.bullets(s, [("Starting points:", "a player can only start at a full intra picture — one that needs nothing "
                                       "earlier"),
                  ("IDR:", "a clean break — nothing after it ever looks back"),
                  ("CRA:", "more relaxed — a few pictures sent just after it, but shown before it, may still look back"),
                  ("RASL:", "those few pictures — skipped if playback starts at that CRA; this flexibility saves bits"),
                  ("Hierarchy levels:", "every picture has a level; no picture copies from a higher level, so the top "
                                        "level can be dropped to halve the frame rate")],
              Inches(0.5), Inches(1.65), Inches(7.3), Inches(3.0), size=12.5, gap=5)
    r = F.get("nal_RA_GOP32", {})
    rows = [["Counted in my files (500 pictures)", "All Intra", "Low Delay B", "Rand. Acc."],
            ["IDR pictures", str(F.get("nal_AI", {}).get("IDR_N_LP", "")), str(F.get("nal_LDB", {}).get("IDR_N_LP", "")),
             str(r.get("IDR_N_LP", ""))],
            ["CRA pictures", str(F.get("nal_AI", {}).get("CRA_NUT", "")), str(F.get("nal_LDB", {}).get("CRA_NUT", "")),
             str(r.get("CRA_NUT", ""))],
            ["RASL pictures", str(F.get("nal_AI", {}).get("RASL_NUT", "")), str(F.get("nal_LDB", {}).get("RASL_NUT", "")),
             str(r.get("RASL_NUT", ""))],
            ["Settings packets (SPS) sent", str(F.get("nal_AI", {}).get("SPS_NUT", "")),
             str(F.get("nal_LDB", {}).get("SPS_NUT", "")), str(r.get("SPS_NUT", ""))],
            ["Hierarchy levels", "1", "1", "6 (0–5)"]]
    table(s, rows, Inches(8.0), Inches(1.65), Inches(4.9), [1.95, 0.95, 1.05, 0.95], size=10, rowh=0.33)
    K.text(s, "Starting points: All Intra every picture, Low Delay only the first, Random Access every 64 pictures "
              "(≈1.3 s at 50 fps).",
           Inches(8.0), Inches(4.05), Inches(4.9), Inches(0.6), 10.5, italic=True)
    K.image(s, dg("cra_row.png"), Inches(0.45), Inches(4.7), Inches(12.4), Inches(2.3))
    src(K, s, SRC_W + " Sec. II-C, II-I and V; measured NAL types from my parser of the 2 Mbps E1 bitstreams")
    notes(s, "A decoder that joins a broadcast, or a viewer who seeks, must start at a random access point. In VVC these "
             "are IRAP pictures — intra pictures of type IDR or CRA — or a gradual decoding refresh picture. IDR is a "
             "closed GOP: nothing after it refers to anything before it. CRA is an open GOP: some pictures that come after "
             "the CRA in the bitstream but are displayed before it — leading pictures — may still reference pictures "
             "before the CRA. Those are called RASL pictures, and if decoding starts at that CRA they are simply skipped. "
             "This open-GOP structure is more efficient, which is why Random Access uses it. The table shows what I "
             "measured in my own bitstreams: All Intra makes every picture a random access point — one IDR, then CRA "
             "pictures. Low Delay B has a single IDR at the start, so you can only start decoding at the beginning. Random "
             "Access GOP 32 has one IDR and seven CRAs — one every 64 pictures, about every 1.3 seconds — and 217 RASL "
             "pictures, 31 after each CRA. Temporal IDs from 0 to 5 mark the hierarchy layers; because a picture never "
             "references a higher layer, a decoder can drop the top layers to reduce the frame rate.")

    s = K.slide()
    K.title(s, "Slices, tiles, subpictures and reference picture lists", "How a picture is divided and how references "
                                                                          "are managed")
    K.bullets(s, [("Slice types:", "I = intra only; P = intra + inter with one reference list; B = two lists"),
                  ("Slices:", "rectangular or raster-scan groups of tiles/CTUs (VTM default: one slice per picture)"),
                  ("Tiles:", "a grid of rectangles that break prediction dependencies → parallel processing"),
                  ("Subpictures:", "rectangles of slices, fixed per sequence, can be extracted or merged"),
                  ("Reference picture lists:", "two lists signalled directly for every slice (replacing HEVC's RPS); "
                                               "marking of reference pictures follows from the lists"),
                  ("POC:", "picture order count = display position; its low bits are sent for every picture"),
                  ("In my logs:", "each picture's L0/L1 lists are printed by VTM; the GOP diagrams are drawn from them")],
              Inches(0.6), Inches(1.8), Inches(12.0), Inches(5.1), size=15, gap=8)
    src(K, s, SRC_W + " Sec. VI and VII")
    notes(s, "A picture can be divided for parallelism and robustness. Slices are the basic NAL-unit-level pieces; VVC "
             "allows rectangular slices or raster-scan slices, and VTM's default is one slice per picture. Tiles form a "
             "grid of rectangles that break prediction dependencies, so they can be processed in parallel. Subpictures, "
             "new in VVC, are rectangles that stay fixed for the whole sequence and can be cut out or merged into other "
             "bitstreams. The slice type tells what prediction is allowed: I slices only intra, P slices one reference "
             "list, B slices two. The reference lists themselves are now signalled directly for each slice — in HEVC a "
             "separate reference picture set was signalled and the lists were derived from it. Each picture also carries "
             "its picture order count, its position in display order. In my experiments VTM printed every picture's two "
             "reference lists, and that is what I used to draw the measured GOP diagrams later.")

    s = K.slide()
    K.title(s, "What is a picture in VVC — a frame or fields?", "The question from the proposal review")
    K.bullets(s, [("What a picture is:", "one brightness image plus two colour images — the unit the decoder "
                                         "outputs. Each picture is coded as one or more slices."),
                  ("Progressive video:", "a picture is one complete frame. All clips in this project are progressive, "
                                         "so every picture I coded is one frame."),
                  ("Interlaced video:", "each field (every other line) is coded as its own picture; VVC never merges "
                                        "two fields into one picture."),
                  ("No special tools:", "like HEVC, VVC has no interlace-specific coding tools. It only labels the "
                                        "pictures: the display information in the file (VUI) says the video is "
                                        "interlaced, and an optional 'frame-field' SEI message says which field comes "
                                        "first, so the TV can weave the fields back together."),
                  ("In the software:", "the reference encoder (VTM) can code fields with its field-coding option.")],
              Inches(0.5), Inches(1.7), Inches(6.4), Inches(5.3), size=13, gap=8)
    K.image(s, dg("frame_field_simple.png"), Inches(7.1), Inches(1.6), Inches(5.9), Inches(5.3))
    src(K, s, SRC_B + " Sec. II-B (interlace); " + SRC_W + " Sec. XII (VUI, frame-field SEI); VTM EncAppCfg.cpp FieldCoding option, cfg/field/")
    notes(s, "This was a question raised about the proposal: is a picture in VVC a frame, or a combination of fields? A "
             "picture is the basic coded and output unit: one or three arrays of samples, luma plus optionally the two "
             "chroma arrays. Each picture unit in the bitstream contains exactly one coded picture. For progressive video "
             "a picture is a complete frame — and all the material in my study is progressive, so every picture I coded is "
             "one frame. For interlaced video, the two fields of a frame are not coded together as one picture; each field "
             "is coded as a separate picture. Like HEVC, VVC has no special coding tools for interlace; it only signals, in "
             "the video usability information and in the frame-field information SEI message, whether the pictures should "
             "be interpreted as frames or as top and bottom fields, plus display hints such as field parity. The VTM "
             "encoder supports this through its field-coding mode.")

    s = K.slide()
    K.title(s, "Bit depth, profiles, tiers and levels", "What a decoder must support")
    K.bullets(s, [("Input bit depth:", "8 bits in my source files"),
                  ("Internal bit depth:", "10 bits in all CTC configurations — prediction, transforms and reference "
                                          "pictures use the higher precision"),
                  ("Output bit depth:", "8 bits, rounded back for the decoded file (this is what I measure)"),
                  ("Profiles (v1, six):", "Main 10, Main 10 4:4:4, Multilayer Main 10 (and 4:4:4), Main 10 Still "
                                          "Picture (and 4:4:4) — all up to 10 bits"),
                  ("Tiers:", "Main and High (High tier up to 960 fps)"),
                  ("Levels:", "from 176×144 at 15 fps (level 1.0) to 8192×4320 at 120 fps (level 6.2)")],
              Inches(0.6), Inches(1.8), Inches(12.0), Inches(5.0), size=15, gap=9)
    src(K, s, SRC_B + " Sec. II-B and III-A; " + SRC_C + " (InternalBitDepth 10)")
    notes(s, "Three bit depths matter. My source files are 8-bit. Internally, all the common-test-condition configurations "
             "work at 10 bits: the encoder shifts the input up by two bits, and prediction, transforms and reference "
             "pictures keep the extra precision, which reduces rounding error and improves efficiency even for 8-bit "
             "content. The decoded output is rounded back to 8 bits, and that 8-bit output is what I compare with the "
             "original. A decoder's required capabilities are defined by profiles, tiers and levels. Version 1 has six "
             "profiles, all limited to 10 bits: Main 10 for 4:2:0, Main 10 4:4:4, their multilayer versions, and two still-"
             "picture profiles. Levels set limits on picture size and sample rate, from small QCIF-like pictures at "
             "level 1 up to 8K at 120 frames per second at level 6.2, and the High tier allows higher bitrates and frame "
             "rates.")


# ====================================================================== Part 4: configurations
def configurations(K, D, F):
    s = K.slide()
    K.title(s, "The four VTM coding configurations", "Standard test settings from the standard's developers; one "
                                                       "settings file each")
    cards = [("All Intra", RGBColor(0xC0, 0x39, 0x2B), "struct_AI.png",
              [("Copies from", "nothing — each picture alone"), ("Order", "same as display"),
               ("Start points", "every picture"), ("Delay", "none"), ("Used for", "editing, archiving")]),
             ("Low Delay P", RGBColor(0x2A, 0x78, 0xD6), "struct_LDP.png",
              [("Copies from", "past pictures (1 list)"), ("Order", "same as display"),
               ("Start points", "only the first"), ("Delay", "none"), ("Used for", "video calls")]),
             ("Low Delay B", RGBColor(0x1E, 0x84, 0x49), "struct_LDB.png",
              [("Copies from", "past pictures (2 lists, can blend)"), ("Order", "same as display"),
               ("Start points", "only the first"), ("Delay", "none"), ("Used for", "video calls, gaming")]),
             ("Random Access", RGBColor(0x6C, 0x4F, 0xD6), "struct_RA.png",
              [("Copies from", "past AND future pictures"), ("Order", "future pictures first"),
               ("Start points", "about every second"), ("Delay", "up to one group"),
               ("Used for", "streaming, broadcast, storage")])]
    for k, (name, colr, img, facts) in enumerate(cards):
        x = Inches(0.45 + k * 3.13)
        K.card(s, x, Inches(1.7), Inches(2.98), Inches(5.2))
        band = s.shapes.add_shape(1, x, Inches(1.7), Inches(2.98), Inches(0.55))
        band.fill.solid(); band.fill.fore_color.rgb = colr; band.line.fill.background()
        K.text(s, name, x + Inches(0.15), Inches(1.78), Inches(2.7), Inches(0.45), 16, bold=True,
               color=RGBColor(0xFF, 0xFF, 0xFF))
        K.image(s, dg(img), x + Inches(0.12), Inches(2.35), Inches(2.74), Inches(1.3))
        for j, (lab, val) in enumerate(facts):
            y = Inches(3.8 + j * 0.6)
            K.text(s, lab, x + Inches(0.18), y, Inches(2.6), Inches(0.25), 10, color=RGBColor(0x5A, 0x63, 0x6E))
            K.text(s, val, x + Inches(0.18), y + Inches(0.22), Inches(2.65), Inches(0.35), 12, bold=True)
    src(K, s, SRC_C + " (IntraPeriod, GOPSize, GOP tables); " + SRC_B + " Sec. III-B; measured temporal IDs")
    notes(s, "VTM comes with four standard configurations, and my study compares all of them plus two GOP sizes for random "
             "access. All Intra codes every picture as an intra picture — nothing is ever predicted from another picture, "
             "so it is the least efficient but every picture is independently decodable; it is used where pictures must be "
             "accessed individually, such as editing. Low Delay P and Low Delay B code pictures in display order and only "
             "reference the past, so a picture can be sent as soon as it is coded — that is what video conferencing needs. "
             "LDP uses one reference list, LDB two lists that both point to past pictures. Random Access codes pictures out "
             "of order in a hierarchy: it codes the end of the group first and then fills in the middle, so most pictures "
             "can predict from both a past and a future picture. The price is delay — the decoder must wait and reorder — "
             "which is fine for streaming and broadcast. It also inserts a random access point roughly every second: with "
             "IntraPeriod minus 32, VTM uses a multiple of 32 close to one second, which at 50 frames per second is 64 "
             "pictures, as I measured.")

    s = K.slide()
    K.title(s, "Prediction structures", "Each circle is a picture; arrows point from a picture to the pictures that "
                                        "copy from it")
    panels = [("All Intra", "struct_AI.png", "Every picture stands alone."),
              ("Low Delay P", "struct_LDP.png", "Each picture copies from earlier pictures (one list)."),
              ("Low Delay B", "struct_LDB.png", "Two lists of earlier pictures — copies can be blended."),
              ("Random Access", "struct_RA.png", "Future pictures are coded first, so most pictures copy from both "
                                                 "sides.")]
    for k, (name, img, line) in enumerate(panels):
        x = Inches(0.45 + (k % 2) * 6.25)
        y = Inches(1.65 + (k // 2) * 2.7)
        K.card(s, x, y, Inches(6.05), Inches(2.55))
        K.text(s, name, x + Inches(0.2), y + Inches(0.1), Inches(5.7), Inches(0.4), 15, bold=True)
        K.text(s, line, x + Inches(0.2), y + Inches(0.48), Inches(5.7), Inches(0.35), 11.5,
               color=RGBColor(0x5A, 0x63, 0x6E))
        K.image(s, dg(img), x + Inches(0.15), y + Inches(0.85), Inches(5.75), Inches(1.62))
    notes(s, "Here are the four structures side by side. In All Intra there are no arrows at all. In Low Delay P every "
             "picture predicts from earlier pictures — the drawing shows the nearest one or two, the configuration allows "
             "four. Low Delay B looks the same, but uses two lists, shown in blue and orange; both point backwards in time. "
             "Random Access is the interesting one: the number in each node is the coding order. Picture 16 is coded second, "
             "then 8, then 4 and so on — a hierarchy of temporal layers. Every picture in the middle has a reference on "
             "each side, which allows bi-prediction from past and future, and decoder-side tools like BDOF and DMVR that "
             "need exactly that. The lower layers are referenced by many pictures, so they are coded with higher quality — "
             "a lower QP — and the top layer, which nobody references, gets the highest QP.")

    s = K.slide()
    K.title(s, "All Intra in detail", "Every picture coded on its own")
    left = [("How it works:", "every picture is predicted only from its own pixels; nothing is copied from other "
                              "pictures."),
            ("Tools used:", "only the within-picture tools: 65 prediction directions, the learned matrix predictor, "
                            "and colour predicted from brightness."),
            ("Test detail:", "the standard test settings code only every 8th picture in this mode; I coded all 500 so "
                             "the comparison is fair.")]
    right = [("In my file:", "one IDR picture followed by 499 CRA pictures, so playback can start at any picture. "
                             "The settings (SPS and PPS) are repeated before every one."),
             ("Strength:", "a damaged picture never affects the next one, and the video can be cut anywhere. It was "
                           "also the fastest to encode per picture"
                           + (f" (about {F['e1_cpu_pf']['AI']:.0f} s against {F['e1_cpu_pf']['RA_GOP32']:.0f} s for "
                              "Random Access)." if "e1_cpu_pf" in F else ".")),
             ("Cost:", "it needs by far the most data for the same quality.")]
    K.bullets(s, left, Inches(0.5), Inches(1.65), Inches(6.0), Inches(2.0), size=12, gap=5)
    K.bullets(s, right, Inches(6.8), Inches(1.65), Inches(6.0), Inches(2.0), size=12, gap=5)
    K.image(s, os.path.join(ROOT, "06_Analysis", "plots", "gop", "gop_AI_slide.png"), Inches(1.0), Inches(3.5), Inches(11.3), Inches(3.0))
    K.text(s, "How to read the diagram: each circle is one picture; the number inside is the order in which it was coded, "
              "the letter below its type (I = coded on its own, P/B = copies from other pictures). Arrows point from a "
              "picture to the pictures that copy from it.",
           Inches(0.5), Inches(6.55), Inches(12.3), Inches(0.45), 10, italic=True)
    src(K, s, "VTM settings file encoder_intra_vtm.cfg; counts from my own reading of the coded files")
    notes(s, "All Intra. The configuration file sets the intra period to 1 and the GOP size to 1, so every picture is "
             "intra coded; refresh type 1 means every picture after the first is a CRA picture. One detail matters for a "
             "fair study: the common test conditions code only every eighth picture in all-intra mode, through a temporal "
             "subsample ratio of 8. I overrode that to 1 so that all 500 pictures of the ten-second clip were coded, like in "
             "the other configurations. In the bitstream I found one IDR picture followed by 499 CRA pictures, and the "
             "sequence and picture parameter sets repeated in front of every picture. All Intra uses only the intra tools — "
             "matrix intra prediction, sub-partitions, multiple reference lines, the secondary transform, chroma-from-luma. "
             "Because no picture can borrow from another, it needs by far the most bits for a given quality; on the other "
             "hand every picture is a random access point and errors cannot propagate, and per picture it was the cheapest "
             "configuration to encode in my runs.")

    s = K.slide()
    K.title(s, "Low Delay P and Low Delay B in detail", "Coded in display order, copying only from the past")
    rows = [["Picture in group of 8", "1", "2", "3", "4", "5", "6", "7", "8"],
            ["QP added — Low Delay P", "+5", "+4", "+5", "+4", "+5", "+4", "+5", "+1"],
            ["QP added — Low Delay B", "+6", "+4", "+6", "+4", "+6", "+4", "+6", "+1"]]
    table(s, rows, Inches(0.5), Inches(1.7), Inches(6.0), [2.0] + [0.5] * 8, size=11, rowh=0.36)
    K.bullets(s, [("How it works:", "only the first picture is coded on its own. Every later picture gets a list of 4 "
                                    "earlier pictures it may copy from (the one just before it and earlier anchor "
                                    "pictures); each block picks from that list."),
                  ("QP pattern:", "every 8th picture is rounded more finely (a smaller QP increase), so it has "
                                  "better quality and serves as a solid anchor for the next group."),
                  ("P versus B:", "in P each block copies from one picture on that list; in B a block may also take "
                                  "two and blend them. Both use only the past, so 'B' does not mean looking into the "
                                  "future."),
                  ("Consequence:", "the decoder's motion fine-tuning tools (DMVR and BDOF) need a picture after the "
                                   "current one, so they never work here. B gets extra blending tools that P lacks.")],
              Inches(0.5), Inches(3.0), Inches(6.0), Inches(3.5), size=12, gap=6)
    K.image(s, os.path.join(ROOT, "06_Analysis", "plots", "gop", "gop_LDB_slide.png"), Inches(6.7), Inches(1.6), Inches(6.3), Inches(2.45))
    K.image(s, os.path.join(ROOT, "06_Analysis", "plots", "gop", "gop_LDP_slide.png"), Inches(6.7), Inches(4.05), Inches(6.3), Inches(2.45))
    K.text(s, "How to read the diagram: each circle is one picture; the number inside is the order in which it was coded, "
              "the letter below its type (I = coded on its own, P/B = copies from other pictures). Arrows point from a "
              "picture to the pictures that copy from it.",
           Inches(0.5), Inches(6.55), Inches(12.3), Inches(0.45), 10, italic=True)
    src(K, s, "VTM settings files encoder_lowdelay_P_vtm.cfg / encoder_lowdelay_vtm.cfg; " + SRC_B + "; diagrams "
              "drawn from my encoder logs")
    notes(s, "The two low-delay configurations share one structure. Only the first picture is intra; after that, pictures "
             "are coded strictly in display order in groups of eight, and each picture uses four past pictures as "
             "references — for example the first picture of a group uses the previous picture and the pictures 8, 16 and "
             "24 positions earlier. The QP offsets in the table repeat every eight pictures: most pictures get plus 4 to "
             "plus 6, and the eighth gets only plus 1, so it is coded with clearly higher quality and serves as a good "
             "reference for the next group. That pattern is exactly the periodic spikes you will see in my per-picture "
             "results. The difference between P and B is the second reference list. In Low Delay B, list 1 also contains "
             "only past pictures; B here means bi-prediction from two past pictures, not from the future. That has a "
             "concrete consequence: BDOF and DMVR need references at equal and opposite distances, so they can never be "
             "used, and they are switched off in both low-delay files. GPM, BCW and MMVD are enabled in the LDB file but "
             "not in the LDP file. Both configurations also pre-filter the input with a motion-compensated temporal filter "
             "that looks four pictures into the past.")

    s = K.slide()
    K.title(s, "Random Access in detail", "Pictures coded out of order in a hierarchy — groups of 16 or 32 "
                                          "(QP = quantization parameter, the rounding level)")
    rows = [["Hierarchy level", "0", "1", "2", "3", "4", "5"],
            ["Group of 32: QP added", "−1", "0", "+1", "+3", "+5", "+6"],
            ["Pictures at this level", "1", "1", "2", "4", "8", "16"],
            ["Group of 16: QP added", "+1", "+1", "+4", "+5", "+6", "—"]]
    table(s, rows, Inches(0.5), Inches(1.7), Inches(5.9), [2.0] + [0.65] * 6, size=11, rowh=0.36)
    K.bullets(s, [("Order:", "the last picture of the group is coded first, then the middle one, then the quarters, "
                             "and so on."),
                  ("Quality:", "pictures high in the hierarchy are copied by many others, so they get the finest "
                               "rounding. The lowest level — half of all pictures, copied by nobody — gets the fewest "
                               "bits."),
                  ("Tools:", "because pictures have a reference on each side, the decoder's motion fine-tuning tools "
                             "are switched on (DMVR, decoder-side motion vector refinement; BDOF, bi-directional "
                             "optical flow)."),
                  ("In my file:", "a starting picture about once a second (every 64): 1 IDR (instantaneous decoder "
                                  "refresh) and 7 CRA (clean random access), plus 217 skippable RASL (random access "
                                  "skipped leading) pictures."),
                  ("Cost:", "the player must put the pictures back in order, which adds up to one group of delay "
                            "(0.64 s for groups of 32 at 50 pictures per second).")],
              Inches(0.5), Inches(3.25), Inches(5.9), Inches(3.25), size=11, gap=4)
    K.image(s, os.path.join(ROOT, "06_Analysis", "plots", "gop", "gop_RA_GOP16_slide.png"), Inches(6.6), Inches(1.6), Inches(6.4), Inches(4.9))
    K.text(s, "How to read the diagram: each circle is one picture; the number inside is the order in which it was coded, "
              "the letter below its type (I = coded on its own, P/B = copies from other pictures). Arrows point from a "
              "picture to the pictures that copy from it.",
           Inches(0.5), Inches(6.55), Inches(12.3), Inches(0.45), 10, italic=True)
    src(K, s, "VTM settings file encoder_randomaccess_vtm.cfg; " + SRC_W + "; diagram drawn from my encoder log "
              "(group of 16)")
    notes(s, "Random Access is the configuration JVET uses to measure peak efficiency. The GOP of 32 pictures is coded "
             "as a hierarchy: the last picture of the group first, from the previous group's anchor; then the middle "
             "picture; then the quarter points, and so on down to temporal layer 5, the pictures nothing else references. "
             "The QP offset grows with the layer — minus 1 for the anchors up to plus 6 for the top layer — so bits are spent "
             "where they are reused most. Because the middle pictures have references on both sides, all the bi-"
             "directional tools are available, and the configuration enables them. The intra period of minus 32 means "
             "'a multiple of 32 close to one second', which at 50 frames per second is 64 — I measured exactly one IDR and "
             "seven CRA pictures in 500, and 217 RASL leading pictures. The GOP16 variant has one layer less. The cost is "
             "delay: since the decoder cannot output a picture until the pictures it depends on are decoded, the structure "
             "adds up to one GOP of delay, about 0.64 seconds for GOP 32 at 50 frames per second. The diagram on the right "
             "is not a textbook figure; it is drawn from VTM's own log for my GOP16 run, with the coding order in each node.")


def references(K, refs):
    s = K.slide()
    K.title(s, "References")
    K.text(s, [f"[{i}] {r}" for i, r in enumerate(refs, 1)], Inches(0.6), Inches(1.4), Inches(12.1), Inches(5.6), 10)
    notes(s, "Numbered as in the technical report. Theory slides cite [2] Bross et al. and [3] Wang et al.; VTM "
             "configuration values are quoted from the cfg files of VTM 24.0; every measured number comes from the "
             "project's result files.")


# ====================================================================== presentation-only summary slides
def summary_slides(K, D, F):
    """Proposal-vs-delivered, VVC tools in one slide, and data-driven recommendations."""
    n = len(D.m)
    s = K.slide()
    K.title(s, "Proposal goals and what was delivered", "Performance Study of Recent Video Codecs — EE 798 proposal")
    rows = [["Proposal goal", "Delivered", "Where"],
            ["Study video compression principles", "Fundamentals, prediction, transform, quantization, entropy coding",
             "Part 1, backup"],
            ["Review a recent codec's architecture and features", "VVC (H.266): its tools, file structure and "
             "configurations — from the standard's overview papers and the encoder's settings files", "Codec part"],
            ["Select and configure a codec", "VVC reference software (VTM 24.0), 5 official configurations, 2 faster "
             "presets", "Setup"],
            ["Different content types", "High motion, low motion, detailed texture, animation (4 Xiph clips)", "Content"],
            ["Resolution, frame rate, GOP type/size, packet size", "360p/720p/1080p; 50 vs 25 fps; the four "
             "configurations; groups of 16 vs 32 pictures; network packets of 512–1500 bytes", "Results"],
            ["Bitrate, preset, configuration", "Bitrate sweep 0.5–16 Mbps (rate control), fixed-QP cross-check, "
             "reduced-runtime presets", "Results"],
            ["Measure bitrate, size, time, PSNR", f"All measured for {n} runs; every run independently decoded and "
             "checked picture by picture", "All results"],
            ["Best configuration for each use", "Recommendations from the measured data", "Recommendations"]]
    table(s, rows, Inches(0.6), Inches(1.75), Inches(12.1), [3.6, 6.7, 1.8], size=12, rowh=0.55)
    notes(s, "Before the results, a quick check against my proposal. The title was a performance study of recent video "
             "codecs, with goals to study compression principles, review a recent codec, configure it, and measure how "
             "content, resolution, frame rate, GOP type and size, packet size, bitrate and presets affect bitrate, file "
             f"size, time and PSNR. All of these were done: I chose VVC with its official reference software, ran {n} "
             "encodes, every one decoded and verified independently, and the last row — which configuration suits which "
             "application — is answered on the recommendations slide at the end. Packet size is handled separately, "
             "because it is a transport-layer setting rather than an encoder parameter; I will explain that when we get "
             "there.")

    s = K.slide()
    K.title(s, "Summary table of the new VVC tools", "Same hybrid structure as HEVC, almost every stage extended "
                                                      "(Bross et al. 2021 [2])")
    rows = [["Tool (full name)", "How it works", "Why it saves bits"],
            ["Bigger, flexible blocks (quadtree + multi-type tree)", "blocks up to 128×128 pixels, cut into 4 squares, "
             "2 halves or 3 strips", "flat areas stay one big block; detail gets small blocks that follow edges"],
            ["65 intra directions", "continue the neighbouring pixels in one of 65 directions (HEVC: 33)",
             "edges at almost any angle are predicted well → smaller error to send"],
            ["CCLM — Cross-Component Linear Model", "predicts the colour values from the already-decoded brightness "
             "with a straight-line fit", "colour edges usually follow brightness edges"],
            ["MIP — Matrix-based Intra Prediction", "multiplies the edge pixels by small trained matrices",
             "captures texture patterns that simple directions miss"],
            ["Affine motion compensation", "2–3 motion arrows per block, so the copied block can zoom or rotate",
             "zooming or rotating objects need no extra splitting"],
            ["DMVR — Decoder-side Motion Vector Refinement; BDOF — Bi-Directional Optical Flow",
             "the decoder itself nudges the motion using the picture before and after",
             "better copies with no extra bits (needs references on both sides)"],
            ["MTS — Multiple Transform Selection; LFNST — Low-Frequency Non-Separable Transform",
             "choose the best of several transforms (DCT/DST: rewrite the error as smooth wave patterns), then a "
             "trained second transform for intra blocks", "the error is packed into fewer numbers, so most round to "
             "zero"],
            ["In-loop filters: deblocking, SAO — Sample Adaptive Offset, ALF — Adaptive Loop Filter",
             "smooth block edges; add small corrections to groups of pixels; an encoder-designed clean-up filter", "better picture for the viewer and a better picture to copy from"]]
    table(s, rows, Inches(0.5), Inches(1.65), Inches(12.3), [3.6, 4.6, 4.1], size=10.5, rowh=0.5)
    notes(s, "VVC keeps the same hybrid structure as its predecessors — predict, transform, quantize, entropy code, filter "
             "— but extends almost every stage. Blocks can be twice as large, 128 by 128, and split into rectangles with "
             "binary and ternary splits, so they follow object shapes. Intra prediction has 67 modes instead of 35, plus "
             "new tools such as matrix-based prediction and predicting chroma from luma. Inter prediction adds affine "
             "motion for zoom and rotation, finer motion vectors, and decoder-side refinement tools — DMVR and BDOF — "
             "which only work when there is a reference in the past and one in the future; that matters for my "
             "results, because it is one reason random access beats low delay. Transforms go up to 64 samples with "
             "several transform types, and a new adaptive loop filter cleans up the reconstruction. The overview paper "
             "reports about 50 percent bitrate savings over HEVC at equal subjective quality. Each of these tools has a "
             "detailed slide in the backup section if there are questions.")

    s = K.slide()
    K.title(s, "Recommendations: which configuration for which use", "Each recommendation, why it works, and what I "
                                                                     "measured (Ducks Take Off, 10 s, unless stated)")
    c2 = F.get("content_2m", {})
    e6 = D.g("E6_content")
    ot = next((r for r in e6 if r["sequence"] == "old_town_cross" and r["configuration"] == "LDB"
               and r["target_bitrate"] == 5e5), None)
    du = next((r for r in e6 if r["sequence"] == "ducks_take_off" and r["configuration"] == "LDB"
               and r["target_bitrate"] == 8e6), None)
    fl, fr = F.get("fr_LDB", []), F.get("fr_RA_GOP32", [])
    pk = F.get("pk", {})
    W = RGBColor(0xFF, 0xFF, 0xFF)
    grey = RGBColor(0x5A, 0x63, 0x6E)
    cards = [("Streaming, broadcast, storage", "Random Access", RGBColor(0x6C, 0x4F, 0xD6),
              "Pictures can copy from both the past and the future, the most-copied pictures get the finest rounding, "
              "and every tool is allowed. The price is a short wait (one group of pictures, about 0.3 s), which nobody "
              "notices when watching a stream.",
              f"Least data for the same quality: Low Delay B needed {F.get('bd_LDB', 0):.0f} % more, All Intra "
              f"{F.get('bd_AI', 0):.0f} % more."),
             ("Live video: calls, gaming", "Low Delay B", RGBColor(0x1E, 0x84, 0x49),
              "Each picture copies only from the past, so it can be sent the moment it is coded — no waiting. Choose B "
              "over P: B can blend two copies and is allowed extra blending tools.",
              f"{F.get('bd_LDB', 0):.0f} % more data than Random Access, but less than Low Delay P "
              f"({F.get('bd_LDP', 0):.0f} % more)."),
             ("Editing: cutting at any picture", "All Intra", RGBColor(0xC0, 0x39, 0x2B),
              "Every picture is coded on its own, so any picture can be cut, edited or decoded alone, and an error never "
              "spreads to the next picture. Only worth it when that is really needed.",
              f"About {1 + F.get('bd_AI', 0) / 100:.1f} times the data of Random Access for the same quality.")]
    for k, (use, name, colr, why, meas) in enumerate(cards):
        x = Inches(0.45 + k * 4.18)
        K.card(s, x, Inches(1.6), Inches(4.0), Inches(3.45))
        band = s.shapes.add_shape(1, x, Inches(1.6), Inches(4.0), Inches(0.45))
        band.fill.solid(); band.fill.fore_color.rgb = colr; band.line.fill.background()
        K.text(s, use, x + Inches(0.18), Inches(1.65), Inches(3.7), Inches(0.38), 12.5, bold=True, color=W)
        K.text(s, "Use: " + name, x + Inches(0.18), Inches(2.12), Inches(3.7), Inches(0.45), 18, bold=True)
        K.text(s, [("Why: ", why)], x + Inches(0.18), Inches(2.6), Inches(3.7), Inches(1.65), 12.5)
        K.text(s, [("Measured: ", meas)], x + Inches(0.18), Inches(4.3), Inches(3.7), Inches(0.7), 11.5, color=grey)
    K.text(s, "Settings that also matter", Inches(0.5), Inches(5.15), Inches(6), Inches(0.35), 14, bold=True)
    tips = [("Groups of 16 pictures are enough",
             f"Groups of 32 gave no gain here ({F.get('bd_RA_GOP16', 0):+.1f} %) and took "
             f"{100 * (F.get('gop_cpu_ratio', 1) - 1):.0f} % longer to encode."),
            ("Use the first faster encoder setting",
             f"It cut encoding time by {F.get('save_RR1', 0):.0f} % for only {F.get('bd_RR1', 0):.1f} % more data."),
            ("Choose the bitrate per video",
             (f"The slow city pan at 0.5 Mbps ({ot['psnr_y_agg']:.1f} dB) scored higher than the ducks at 8 Mbps "
              f"({du['psnr_y_agg']:.1f} dB)." if ot and du else "")),
            ("Keep 50 pictures per second",
             (f"Halving the frame rate at 0.5 Mbps changed quality by only {fl[0][1]:+.1f} / {fr[0][1]:+.1f} dB."
              if fl and fr else "")),
            ("Use the largest network packets allowed",
             (f"Header overhead fell from {pk[(512, 'SNU+FU')]:.1f} % with 512-byte packets to "
              f"{pk[(1500, 'SNU+FU')]:.1f} % with 1,500-byte packets." if pk else "")),
            ("Test with clips of several seconds",
             f"A 1.3-second clip was off from the 10-second result by up to {F.get('dur_64_maxdiff', 0):.1f} dB.")]
    for k, (head, line) in enumerate(tips):
        x = Inches(0.45 + (k % 3) * 4.18)
        y = Inches(5.55 + (k // 3) * 0.8)
        K.text(s, [("▪ " + head + ": ", line)], x, y, Inches(4.0), Inches(0.75), 11.5)
    notes(s, "This slide answers the question in my proposal: which configuration is best for which situation. For "
             "streaming, broadcast and storage, where some delay is acceptable, use Random Access — it needs the fewest "
             "bits; on this clip GOP16 was as good as GOP32 and slightly faster. For live and interactive video, where "
             "pictures must be sent immediately, use Low Delay B rather than P — it is clearly more efficient. All Intra "
             "costs about three times the bitrate of Random Access, so it is only worth it when every picture must be "
             "independently decodable, as in editing. If encoding time is a constraint, VTM's first reduced-runtime "
             "preset cuts the time by about 40 percent for less than one percent more bitrate. The bitrate itself should "
             "follow the content: the slow pan of Old Town Cross at half a megabit looked better by PSNR than the ducks at "
             "eight megabits. At low bitrates, halving the frame rate brought almost no gain, so it only makes sense when "
             "bits are plentiful. For transmission, use the largest packets the network allows; small packets multiply "
             "the header overhead. And for anyone evaluating codecs: short clips can give a misleading answer, which is "
             "why I used ten-second clips. These are measurements on one reference encoder and mostly one main clip, so "
             "they show tendencies, not universal rules.")


def new_tools_illustrated(K, D, F):
    """Two slides: four new VVC tools each, every one with an illustration, full name, how it works and why."""
    pages = [
        ("What is new in VVC (1/2): inside a picture",
         "Each panel: what the tool does, how it works, and why it saves bits",
         [("tool_blocks.png", "Flexible block shapes",
           "Blocks up to 128×128 pixels can be cut into rectangles, not only squares (HEVC: squares up to 64×64). Flat "
           "areas like sky stay one big block; the split follows edges like the horizon, so fewer blocks are needed."),
          ("tool_directions.png", "65 prediction directions",
           "A block is predicted by continuing the pixels around it along one direction. With 65 directions instead of "
           "33, edges at almost any angle are matched, so less error is left to send."),
          ("tool_cclm.png", "CCLM — Cross-Component Linear Model",
           "Colour is predicted from the brightness of the same block, using a straight-line fit learned from the "
           "neighbouring pixels. It works because colour edges usually follow brightness edges."),
          ("tool_mip.png", "MIP — Matrix-based Intra Prediction",
           "The edge pixels are multiplied by a small matrix that was trained on real video — a tiny neural network. "
           "It predicts textures and gradients that a single direction cannot describe.")]),
        ("What is new in VVC (2/2): between pictures",
         "Each panel: what the tool does, how it works, and why it saves bits",
         [("tool_affine.png", "Affine motion",
           "Instead of one arrow that only shifts a block, two or three corner arrows describe zoom and rotation. "
           "Turning or zooming objects are copied in one piece instead of many small blocks."),
          ("tool_dmvr.png", "DMVR and BDOF — decoder-side motion refinement",
           "DMVR (decoder-side motion vector refinement) and BDOF (bi-directional optical flow) let the decoder nudge "
           "the copy arrows itself until the copies from before and after match. Better copies, zero extra bits — "
           "but only when there is a picture before and after (Random Access)."),
          ("tool_transform.png", "Better transforms — MTS and LFNST",
           "A transform rewrites the prediction error as a few large numbers. VVC can choose between several transform "
           "types (MTS, Multiple Transform Selection) and add a trained second transform (LFNST, Low-Frequency "
           "Non-Separable Transform), so more numbers round to zero."),
          ("tool_filters.png", "Clean-up (in-loop) filters",
           "After decoding, filters smooth block edges (deblocking), correct small errors (SAO, Sample Adaptive "
           "Offset) and apply encoder-designed corrections (ALF, Adaptive Loop Filter). Later pictures copy from the "
           "cleaner result.")]),
    ]
    from pptx.util import Pt
    for title, sub, panels in pages:
        s = K.slide()
        K.title(s, title, sub)
        for k, (img, head, text) in enumerate(panels):
            x = Inches(0.45 + (k % 2) * 6.25)
            y = Inches(1.7 + (k // 2) * 2.72)
            K.card(s, x, y, Inches(6.05), Inches(2.55))
            K.image(s, dg(img), x + Inches(0.1), y + Inches(0.15), Inches(2.95), Inches(2.25))
            K.text(s, head, x + Inches(3.2), y + Inches(0.15), Inches(2.75), Inches(0.5), 13.5, bold=True)
            K.text(s, text, x + Inches(3.2), y + Inches(0.72), Inches(2.75), Inches(1.75), 11)
        src(K, s, SRC_B + " Sec. II-B; illustrations are schematic")
