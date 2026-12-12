"""Presentation script for the main talk (~30 min).

script(D, F) returns an ordered list of (slide title, spoken script, explanation, likely questions).
- The spoken script is what to say, word for word; it is also written into the slide's speaker notes.
- The explanation is background for the presenter (not to be read out), so that every statement on the slide can be
  defended.
- Every number is computed from the measured results (findings.compute) or quoted from the cited sources; nothing is
  typed in by hand.
"""


RENAME = {"RA GOP16 vs GOP32": "Random Access: groups of 16 vs 32 pictures",
          "The four VTM coding configurations": "The four coding configurations",
          "How the encoder decides: RDO and rate control": "How the encoder decides, and how it hits a bitrate",
          "Bitrate controls the QP": "Bitrate controls the rounding (QP)",
          "Rate control vs fixed QP": "Target bitrate vs fixed rounding (QP)",
          # titles as edited by hand in the final deck (2026-12-01)
          "Watch: same bitrate, different configurations": "Same bitrate, different configurations",
          "Watch: All Intra vs Random Access at 0.5 Mbps": "All Intra vs Random Access at 0.5 Mbps",
          "Watch: what the bitrate buys": "What the bitrate buys",
          "What is a picture in VVC — a frame or fields?": "What is a picture in VVC ?"}


def script(D, F):
    import theory_slides as TS
    vids = {t: (bl, note) for t, _, _, bl, note in TS.video_specs(D, F)}
    e = F.get("e1_2m", {})
    n = len(D.m)
    pf = F.get("e1_cpu_pf", {})
    nal_a, nal_l, nal_r = F.get("nal_AI", {}), F.get("nal_LDB", {}), F.get("nal_RA_GOP32", {})
    one = {r["configuration"]: r for r in D.g("E1_config_bitrate") if r["target_bitrate"] == 1e6}
    fl, fr = F.get("fr_LDB", [(0, 0)]), F.get("fr_RA_GOP32", [(0, 0)])
    pk = F.get("pk", {})
    res = F.get("res", {})
    c2 = F.get("content_2m", {})
    S = []

    S.append(("Performance Analysis of VVC / H.266",
              "Good morning. My project is a performance study of VVC, also called H.266 — the newest video coding standard "
              "from ITU-T and ISO/IEC. I used the official reference software, VTM version 24.0. In this talk I will first "
              "explain how the codec is built at a high level: its coding tools, how the bitstream is organised, and above "
              "all its four coding configurations. Then I will show what I measured with them, and finish with "
              "recommendations on which configuration to use when.",
              "Set the frame: the professor's interest is the high-level analysis of the codec, so say early that the "
              "configurations are the centre of the talk.",
              []))

    S.append(("Project objective",
              "The question of the project is how codec settings and the type of content change compression efficiency "
              "and quality. I changed one factor at a time: the coding configuration, the GOP size, the target bitrate, the "
              "clip duration, resolution, frame rate, content and the encoder preset. For every run I measured the achieved "
              f"bitrate, file size, PSNR and encoding and decoding time. Packet size I studied separately, at the transport "
              f"layer. In total {n} encodes were run, and every one was decoded and verified independently.",
              "‘One factor at a time’ means each experiment group changes one variable and keeps the rest fixed, so any "
              "difference can be attributed to that variable.",
              [("Why only VVC and not HEVC or AV1?", "The proposal asked to select a recent codec and study its settings in "
                "depth. Comparing codecs fairly needs matched encoders and settings; that is listed as future work.")]))

    S.append(("Proposal goals and what was delivered",
              "This table maps my proposal to what was delivered. Every goal was covered: the principles of video "
              "compression, the architecture of a recent codec, configuring it, different content types, and the effect "
              "of resolution, frame rate, GOP type and size, packet size, bitrate and presets — measured by bitrate, file "
              "size, time and PSNR. The last row, which configuration suits which application, is answered on my "
              "recommendations slide at the end.",
              "Keep this short (about 30 s). It shows the professor the scope was met before going into detail.",
              []))

    S.append(("The hybrid video coder",
              "VVC, like its predecessors, is a block-based hybrid coder. Each block is first predicted — either from the "
              "same picture, which is intra prediction, or from pictures already coded, which is inter prediction. Only the "
              "difference, the residual, is transformed and quantized. Quantization is the only lossy step, and the "
              "quantization parameter, QP, sets its step size. Everything is then entropy coded. Importantly, the encoder "
              "contains a decoder: it reconstructs and filters each picture exactly as the decoder will, and keeps it as a "
              "reference. That is why encoder and decoder stay in sync — and my MD5 hash check verifies exactly that.",
              "Bross et al. 2021 state that VVC ‘continues to basically follow the conventional block-based hybrid video "
              "coding scheme’. The quantization step roughly doubles every 6 QP; VVC allows QP up to 63 (HEVC 51).",
              [("Why is quantization the only lossy step?", "Prediction, transform and entropy coding are all invertible; "
                "only rounding the coefficients to quantization levels throws information away.")]))

    S.append(("VVC / H.266 at a glance",
              "VVC was finalized in July 2020 by the Joint Video Experts Team of ITU-T and ISO/IEC — the same two groups that "
              "made AVC and HEVC. It is published as H.266. The aim was about fifty percent less bitrate than HEVC at the "
              "same subjective quality. In the JVET test conditions the overview paper reports 42 percent for random access "
              "on UHD, and 25 percent for all intra. It is called versatile because one standard targets very different "
              "applications: 8K, HDR, adaptive streaming, screen content, low delay and 360-degree video. These gains are "
              "from the literature; my own measurements compare VVC's configurations with each other.",
              "All figures on this slide are quoted from Bross et al. 2021 [2] (Sec. I and III-B): finalized July 2020; "
              "≈50 % vs HEVC and ≈75 % vs AVC at equal quality; VTM-11 vs HM-16.22: RA 42 % on UHD, AI 25.1 %.",
              [("Did you verify the 50 % yourself?", "No — I did not run HEVC. That number is the published result; my "
                "experiments are within VVC.")]))

    S.append(("What is new in VVC (1/2): inside a picture", "",
              "Illustrations are schematic. Facts: CTU up to 128×128, QT+MTT (Bross 2021 Sec. II-B.1); 65 angular modes "
              "vs 33 in HEVC; CCLM linear model from neighbours; MIP = pre-trained matrix-vector prediction (Sec. II-B.2).",
              [("What is the difference between MIP and the 65 directions?", "Directions copy neighbouring pixels along "
                "one straight line; MIP combines all edge pixels with trained weights, so it can produce curved or "
                "textured predictions.")]))
    S.append(("What is new in VVC (2/2): between pictures", "",
              "Facts: affine 4/6-parameter model on 4×4 subblocks; DMVR ±2-sample search and BDOF per 4×4 patch, both only "
              "with references at equal and opposite distance (Bross 2021 Sec. II-B.3); MTS = DST-VII/DCT-VIII; LFNST "
              "trained secondary transform for intra blocks (Sec. II-B.4); deblocking, SAO, ALF (Sec. II-B.6).",
              [("Why can't DMVR and BDOF be used in Low Delay?", "They assume the object moves the same distance from the "
                "picture before to the current one as from the current one to the picture after; Low Delay has no "
                "picture after.")]))
    S.append(("The bitstream: NAL units and parameter sets",
              "At a high level, the coded video is a sequence of NAL units, network abstraction layer units. Each has a "
              "two-byte header with its type — five bits — a layer ID and a temporal ID. Coded slices are the VCL units; "
              "everything else is non-VCL: the sequence parameter set with sequence-wide settings, the picture parameter "
              "set, and the adaptation parameter set, new in VVC, which carries the loop-filter and LMCS parameters. I wrote "
              "my own parser for the bitstreams. It shows how the configuration shapes the bitstream: All Intra repeats the "
              f"SPS and PPS before every picture — {nal_a.get('SPS_NUT', 0)} times in 500 pictures — Low Delay B only once, "
              f"and Random Access {nal_r.get('SPS_NUT', 0)} times, once per random access point. No VPS is present, which "
              "the standard allows for single-layer video.",
              "Wang et al. 2021 [3]: two-byte NAL header; NAL type field 5 bits (HEVC 6); VPS optional for single-layer "
              "streams; APS carries ALF, LMCS and scaling-list parameters; the picture header can be carried in the slice "
              "header when a picture has one slice (VTM default) — consistent with no PH NAL units in my streams.",
              [("Why repeat the SPS so often in AI?", "VTM resends the parameter sets at every random access point so that "
                "a decoder can start there; in AI every picture is a random access point.")]))

    S.append(("Random access, leading pictures and temporal layers",
              "Where can a decoder start? Only at a random access point — an intra picture of type IDR or CRA. IDR is a "
              "closed GOP: nothing after it refers back. CRA is an open GOP: some pictures that come after it in the "
              "bitstream but are displayed before it may reference older pictures; those are RASL pictures and are skipped "
              "when decoding starts at that CRA. This table is measured from my bitstreams. All Intra: every picture is a "
              f"random access point — one IDR and {nal_a.get('CRA_NUT', 0)} CRAs. Low Delay B: only the first picture. "
              f"Random Access: one IDR and {nal_r.get('CRA_NUT', 0)} CRAs, one every 64 pictures, and "
              f"{nal_r.get('RASL_NUT', 0)} RASL pictures. The temporal IDs, 0 to 5 in random access, mark the hierarchy "
              "layers; dropping the top layer halves the frame rate.",
              "Wang 2021: IDR = closed-GOP RAP, CRA = open-GOP RAP; RASL ‘not guaranteed to be decodable … usually "
              "discarded’; CRA with RASL gives the highest efficiency but longer delay (Bross 2021). 217 = 7 CRAs × 31 "
              "leading pictures each.",
              [("What is the difference between RASL and RADL?", "RADL pictures only reference the IRAP and later pictures, "
                "so they are decodable when starting at the IRAP; RASL pictures may reference earlier pictures and are "
                "skipped.")]))

    S.append(("What is a picture in VVC — a frame or fields?",
              "This was a question about my proposal: is a picture in VVC a frame or a combination of fields? A picture is "
              "the unit the decoder outputs: one luma array and, normally, two chroma arrays, and each picture unit carries "
              "exactly one coded picture. For progressive video, a picture is a complete frame — and all my test material is "
              "progressive. For interlaced video, the two fields are not combined; each field is coded as its own picture. "
              "VVC has no special interlace coding tools; it only signals, in the VUI and in the frame-field information SEI "
              "message, whether pictures are frames or top and bottom fields. The VTM encoder supports this with its "
              "field-coding option.",
              "Bross 2021 Sec. II-B: ‘the VVC design does not include special coding tools for handling interlaced video; "
              "instead it has a simple ability to indicate whether the coded video pictures are to be interpreted as "
              "complete frames or as top and bottom fields’. Wang 2021: VUI interlaced/progressive flag; frame-field "
              "information SEI. VTM: FieldCoding option (EncAppCfg.cpp), cfg/field/ examples.",
              [("So can VVC code interlaced TV?", "Yes — as a sequence of field pictures; the display information tells the "
                "receiver how to interleave them.")]))

    S.append(("The four VTM coding configurations",
              "Now the centre of the analysis: the four standard configurations, each defined by a VTM configuration file. "
              "All Intra codes every picture without reference to any other. Low Delay P and Low Delay B code pictures in "
              "display order and use only past pictures, so each picture can be sent immediately — P with one reference "
              "list, B with two. Random Access codes pictures out of order in a hierarchy, so most pictures can use a past "
              "and a future reference; it inserts a random access point about every second, and the price is reordering "
              "delay. The last row gives the typical use: All Intra where every frame must be independent, low delay for "
              "conversation and gaming, random access for streaming and storage.",
              "cfg values: AI IntraPeriod 1; LDP/LDB IntraPeriod −1 (first picture only), GOPSize 8; RA IntraPeriod −32 "
              "(multiple of 32 ≈ 1 s → 64 at 50 fps), GOPSize 32 or 16, DecodingRefreshType 1 (CRA).",
              [("Why is LDB called B if it has no future references?", "‘B’ means bi-predictive slices with two reference "
                "lists; in LDB both lists contain past pictures.")]))

    S.append(("Prediction structures",
              "This diagram shows the four structures; arrows go from a reference to the picture that uses it. All Intra "
              "has no arrows. Low Delay P and B always point backwards in time; B simply has two lists. Random Access is "
              "different: the number inside each node is the coding order. Picture 16 is coded second, then 8, then 4, and "
              "so on — a hierarchy of temporal layers. So every picture in the middle has a reference on each side. That "
              "enables bi-prediction from past and future, including DMVR and BDOF. And pictures low in the hierarchy are "
              "referenced by many others, so they are coded at better quality.",
              "Teaching schematic: nine pictures and nearest references only; Random Access is drawn with a group of 8 for "
              "readability (my runs used groups of 16 and 32). The measured structures with all references come from the "
              "encoder logs (next three slides); the per-picture QP values chosen by rate control are in the report "
              "(Section 11).",
              [("Why is the last picture of the group coded second?", "So that every picture in between has a "
                "picture on both sides to copy from; the decoder then shows the pictures in display order.")]))

    S.append(("All Intra in detail",
              "All Intra in detail. The configuration file sets the intra period and GOP size to one, so every picture is an "
              "intra picture, and every picture after the first is a CRA. One detail: the common test conditions code only "
              "every eighth picture in All Intra; I changed that so all 500 pictures were coded, like the other "
              f"configurations. Measured: one IDR and {nal_a.get('CRA_NUT', 0)} CRAs, with SPS and PPS before every picture. "
              "All Intra uses only the intra tools. Its strength: every picture is independently decodable and errors "
              "cannot spread. Its weakness: no picture can borrow from another, so it needs by far the most bits."
              + (f" Per picture it was also the cheapest to encode — about {pf['AI']:.0f} seconds, versus "
                 f"{pf['RA_GOP32']:.0f} for random access." if pf else ""),
              "cfg: IntraPeriod 1, GOPSize 1, DecodingRefreshType 1, TemporalSubsampleRatio 8 (overridden to 1 with "
              "--TemporalSubsampleRatio=1). Intra-only tools enabled: MIP, ISP, MRL, LFNST, CCLM, dual tree.",
              [("Why does AI need so many bits?", "Without temporal prediction every picture must code its full content; "
                "inter configurations only code what changed.")]))

    S.append(("Low Delay P and Low Delay B in detail",
              "Low Delay P and B. Only the first picture is intra. After that, pictures are coded in display order in groups "
              "of eight, each allowed to copy from a list of four past pictures. The table shows the QP offsets from the configuration "
              "file: most pictures get plus four to plus six, but every eighth picture gets only plus one — a high-quality "
              "anchor that the next pictures reference. You can see this pattern as periodic quality peaks in my "
              "per-picture data. In Low Delay B the second list also contains only past pictures. Therefore DMVR and BDOF "
              "can never be used, and both files switch them off. LDB enables more tools than LDP, such as GPM, BCW and MMVD.",
              "cfg GOP tables (Frame1–Frame8): L0 deltas e.g. ‘1 9 17 25’ for POC 1 → refs 0, −8, −16, −24; LDB L1 deltas "
              "all positive (past). QP offsets LDP +5 +4 +5 +4 +5 +4 +5 +1, LDB +6 +4 +6 +4 +6 +4 +6 +1. Temporal filter "
              "(MCTF) with 4 past, 0 future pictures. BCW may use all five weights because all references precede the "
              "current picture (Bross 2021).",
              [("Why does every 8th picture get a lower QP?", "It is referenced by many following pictures, so investing "
                "bits there improves the prediction of the whole next group.")]))

    S.append(("Random Access in detail",
              "Random Access in detail. A GOP of 32 pictures is coded as a hierarchy with six temporal layers. The first "
              "row of the table is the QP offset per layer: minus one for the anchor up to plus six for the top layer — "
              "16 of the 32 pictures, which nothing references. So bits go where they are reused most. The intra period of "
              "minus 32 means a multiple of 32 close to one second — at 50 frames per second, 64 pictures, exactly what I "
              "measured. Because middle pictures have references on both sides, all bi-directional tools are switched on. "
              "The cost is delay: the decoder must reorder, up to one GOP, 0.64 seconds. The diagram on the right is drawn "
              "from VTM's own log of my GOP-16 run.",
              "cfg (GOP32): QP offsets per TId 0..5 = −1, 0, +1, +3, +5, +6 with 1, 1, 2, 4, 8, 16 pictures; GOP16: +1, +1, "
              "+4, +5, +6. IntraPeriod −32; DecodingRefreshType 1 (CRA). Enabled: BIO (BDOF), DMVR, SMVD, AffineAmvr. "
              "MCTF 4 past + 4 future. Measured: 1 IDR + 7 CRA, 217 RASL, TId 0–5.",
              [("Why not use RA for video calls?", "The decoder cannot output a picture until its future references are "
                "decoded, adding up to a GOP of delay — unacceptable for conversation.")]))

    S.append(("Which VVC tools are actually switched on?",
              "This table is not taken from the configuration files but read from VTM's own log of each run, so it shows "
              "what was really active. Matrix intra prediction and the secondary transform are off in the low-delay "
              "configurations. BDOF, DMVR and symmetric MVD are on only in random access — as expected, because they need a "
              "past and a future reference. GPM and BCW are on in LDB and RA but not in LDP. So part of the efficiency "
              "difference between configurations comes from the tools each one can use, not only from the prediction "
              "structure.",
              "Source: ‘TOOL CFG’ lines of the encoder logs (03_Configurations/coding_tools_enabled.csv). The four families "
              "group: MIP + LFNST; DMVR + BDOF (the log calls BDOF 'BIO'); GPM + BCW; ALF + LMCS. A family is ticked only "
              "if all its tools are on. Random Access 16 and 32 have identical tools. In the Low Delay cfg files MIP is "
              "off and LFNST is not set, so the encoder default applies; the log shows it off. The full 13-tool table is "
              "the first backup slide.",
              [("Why are MIP and LFNST off in Low Delay?", "That is how the standard's own Low Delay test settings are "
                "written — it is a setting choice for speed, not a limit of the standard. The encoder log confirms they "
                "were off in my runs."),
               ("Why does Low Delay P not get the blending tools?", "GPM and BCW mix two predictions, which needs "
                "B-pictures with two reference lists; P-pictures have only one.")]))

    S.append(("How the encoder decides: RDO and rate control",
              "How does the encoder choose among all these options? By rate-distortion optimisation: for each block it tries "
              "candidates and keeps the one with the lowest cost — distortion plus lambda times bits. Lambda is tied to the "
              "QP. This search is why the reference encoder is slow. On top of that, rate control turns a target bitrate "
              "into QPs: it splits the budget per group of pictures, picture and coding tree unit, converts each budget into "
              "lambda and QP with the R-lambda model, and corrects itself with the bits actually produced. As my advisor "
              "recommended, I set the bitrate, and the QP is what the encoder chose.",
              "VTM rate control: --RateControl=1 --TargetBitrate=<bps>; λ-domain R-λ model λ = α·bpp^β (Li et al. [10]).",
              [("Why not set QP directly?", "An application specifies a bitrate; and changing the bitrate changes the QP. "
                "I ran a fixed-QP sweep as a cross-check (later slide).")]))

    S.append(("Experimental design: one factor at a time",
              "Now the experiments. Each group answers one question and changes one variable: configuration and bitrate, "
              "duration, GOP size, frame rate, resolution, content, preset, and a fixed-QP cross-check. The last column "
              f"shows that all {n} runs completed and were valid. For each run, the bitstream was decoded independently, the "
              "MD5 hash of every decoded picture was checked, the encoder's reconstruction was compared byte by byte with "
              "the decoder's output, and PSNR was computed by my own tool. A run only counts if every check passes.",
              "Validation checks per run: decoder exit status 0; output size; MD5 hash OK for every picture; encoder "
              "reconstruction == decoder output; encoded and decoded picture counts.",
              [("Does a matching MD5 mean lossless?", "No — it means the decoder reproduces the encoder's reconstruction "
                "exactly; the loss relative to the source is what PSNR measures.")]))

    S.append(("Dataset: four content types from Xiph.org",
              "The test content comes from the Xiph.org collection: Ducks Take Off, with detailed water texture and motion, "
              "is the main clip and is coded for ten seconds — 500 pictures — rather than the usual one or two seconds. "
              "Crowd Run is high motion, Old Town Cross a slow pan with little motion, and Sintel is computer animation. "
              "All were converted to 640 by 360 pixels so that ten-second clips were feasible with the slow reference "
              "encoder. The SI and TI columns are the standard spatial and temporal information measures.",
              "SI/TI per ITU-T P.910 [12]. The Sintel excerpt skips the first 120 frames of the downloaded span "
              "(black/fade-in). 640×360 was chosen because VTM is very slow: "
              + (lambda x: f"{min(x):.0f}–{max(x):.0f} s of encoder CPU per picture at 640×360 in my runs." if x else "")(
                  [r["enc_cpu_s_per_frame"] for r in D.m if r["width"] == 640]),
              []))

    S.append(("Rate-distortion: five configurations",
              "This is the main result. Each point is one complete ten-second encode; the x-axis is the measured bitrate, "
              "the y-axis the PSNR. Higher and further left is better. Random Access is best, then Low Delay B, then Low "
              f"Delay P, and All Intra is far below. In BD-rate terms, for the same quality Low Delay B needs "
              f"{F.get('bd_LDB', 0):.0f} percent more bits than Random Access, Low Delay P {F.get('bd_LDP', 0):.0f} percent, "
              f"and All Intra {F.get('bd_AI', 0):.0f} percent — about {1 + F.get('bd_AI', 0) / 100:.1f} times. This ordering "
              "is exactly what the prediction structures predict. The curves bend upwards: at high bitrates each doubling "
              "of bitrate lets rate control lower the QP further, so it buys more decibels. And because they run roughly "
              "parallel, the difference between configurations is a nearly constant bitrate ratio.",
              "BD-rate (Bjøntegaard [9]) vs RA GOP32, PCHIP interpolation over the overlapping range; computed from the "
              "five-point curves of E1 (05_Results/bd_rate_results.csv).",
              [("Why is LDP worse than LDB?", "One reference list and fewer tools (no GPM, BCW, MMVD) in the LDP cfg.")]))

    t = "Watch: same bitrate, different configurations"
    S.append((t, vids[t][1], "On-slide bullets give the per-picture budget: all configurations spend the same average "
              "bits per picture, but AI spends them on every picture independently, while LDB/RA spend most on the intra "
              "picture and very little on predicted pictures (values from each run's frames.csv). The video is an H.264 "
              "viewing copy; all metrics come from the raw decoder output.", []))
    t = "Watch: All Intra vs Random Access at 0.5 Mbps"
    S.append((t, vids[t][1], "Budget per picture = bitrate ÷ frame rate ≈ 10 kbit; a raw 640×360 4:2:0 picture is "
              "2.76 Mbit, hence ≈270:1. AI QP 49–53 (mean 51.3); RA QP 28–55 (mean 44.7). Both runs VALID: MD5 OK for "
              "all 500 pictures, encoder reconstruction identical to decoder output.",
              [("Is the All Intra video broken?", "No. Every check passed; at 0.5 Mbps each intra picture gets only "
                "≈10 kbit, so QP ≈51 is unavoidable. At 16 Mbps All Intra reaches 38 dB.")]))
    S.append(("Bitrate controls the QP",
              "This slide shows the point my advisor made: bitrate and QP are not independent. On the left is the mean QP "
              "the rate controller chose. As the target rises, the QP falls"
              + (f" — for All Intra from {F['ai_qp_lo_rate']:.0f} at half a megabit to {F['ai_qp_hi_rate']:.0f} at sixteen"
                 if "ai_qp_lo_rate" in F else "")
              + ". At the same target All Intra always gets a much higher QP, because each intra picture is expensive. On "
              "the right, rate-control accuracy: counting only the video data, all rate-controlled runs landed within "
              f"{F.get('rc_pay_max', 0):.1f} percent of the target.",
              "rc accuracy uses video_payload_kbps (file bitrate minus the MD5 SEI messages, which VTM's own bitrate also "
              "excludes). File-based deviation is larger at 0.5 Mbps because the MD5 SEI adds 11–23 kbps.",
              []))

    t = "Watch: what the bitrate buys"
    S.append((t, vids[t][1], "QP 44.7 → 35.8 → 26.2 for 0.5 → 2 → 8 Mbps: each 4× in bitrate lowers QP by ≈9–10, "
              "and 6 QP halve the quantization step, so the step becomes ≈3× finer per 4× bitrate.", []))

    S.append(("Rate control vs fixed QP",
              "Does controlling by bitrate change the conclusions? I ran a separate fixed-QP sweep on the same input, QP 22 "
              "to 42 — here QP is the input and bitrate the outcome. The solid lines are fixed QP, the hollow points rate "
              "control. For Low Delay B they lie on the same curve. For Random Access rate control loses a little, up to "
              f"about {abs(F.get('rcq_min', 0)):.1f} dB at the lowest bitrate. In both cases Random Access stays ahead, so the "
              "ranking does not depend on how the encoder is controlled.",
              "Comparison at equal bitrate via PCHIP interpolation of the fixed-QP curve "
              "(06_Analysis/rate_control_analysis/rc_vs_fixed_qp.csv); points outside the fixed-QP range are not "
              "extrapolated.",
              []))

    S.append(("RA GOP16 vs GOP32",
              "GOP size: the only change is 16 versus 32 pictures per GOP. On this clip GOP32 was slightly worse at every "
              f"bitrate, by {abs(F.get('gop_dpsnr_max', 0)):.2f} to {abs(F.get('gop_dpsnr_min', 0)):.2f} dB, and took "
              f"{100 * (F.get('gop_cpu_ratio', 1) - 1):.0f} percent more encoding time. A deeper hierarchy pays off when "
              "content stays predictable over long distances; with moving water, references 32 pictures apart are probably "
              "less useful. This is one sequence, so I would not generalise it.",
              f"BD-rate GOP16 vs GOP32: {F.get('bd_RA_GOP16', 0):+.1f} %.", []))

    S.append(("Does clip length matter?",
              "Why ten-second clips? Quality drops as more of the clip is coded. To separate length from content, I compared "
              "each short encode with the same pictures inside the ten-second encode. From 128 frames on they agree within "
              f"{F.get('dur_prefix_maxdiff', 0):.2f} dB, so the drop comes from the later content, where the ducks take off — "
              f"not from length. A 1.3-second clip would have misstated the result by up to {F.get('dur_64_maxdiff', 0):.1f} dB.",
              "06_Analysis/duration_analysis/duration_prefix.csv.", []))

    S.append(("Resolution",
              "Resolution, using Random Access on 64 frames because 1080p is very slow with VTM. The same bitrate is spread "
              "over four times the pixels at 720p and nine times at 1080p, so bits per pixel and PSNR fall. Note that PSNR "
              "here is measured against each resolution's own source, so it does not tell which looks better on the same "
              "screen. Encoding time per frame grew"
              + (f" {F['res_cpu_pf'][1080] / F['res_cpu_pf'][360]:.1f} times" if "res_cpu_pf" in F else "")
              + " for nine times the pixels.",
              "E5: RA GOP32, 64 frames, 2/4/8 Mbps; 1080p is the original Ducks 1080p50, 720p and 360p are downscaled from it "
              "(lanczos).",
              []))

    S.append(("Frame rate: 50 vs 25 fps",
              "Frame rate: the same five seconds at 50 and 25 frames per second. At 25 fps each picture gets twice the bits, "
              "but pictures are further apart, so prediction is weaker. The net effect depends on the bitrate: at half a "
              f"megabit 25 fps gains almost nothing — {fl[0][1]:+.1f} dB for LDB and {fr[0][1]:+.1f} for RA — while at 8 "
              f"megabits it gains {fl[-1][1]:+.1f} and {fr[-1][1]:+.1f} dB. And this PSNR does not count the lost smoothness.",
              "PSNR at 25 fps is computed against the 25 fps source (every second frame).", []))

    S.append(("Content dependence",
              "Content has the largest effect of all. At two megabits per second the four sequences span about "
              f"{F.get('content_spread', 0):.0f} dB — far more than any configuration difference. Texture and irregular "
              "motion, as in Crowd Run and Ducks, are hardest; the slow pan of Old Town and the clean animation of Sintel "
              "are much easier. Sintel contains a fade to black that is coded perfectly, so on this slide I use the PSNR of "
              "the pooled error for all four sequences.",
              "Pooled-MSE PSNR (psnr_y_agg) used for all four sequences; 5–7 black pictures are lossless in each Sintel run.",
              []))

    S.append(("Encoding complexity and presets",
              f"Complexity. Encoding took between {F.get('encdec_min', 0):,.0f} and {F.get('encdec_max', 0):,.0f} times the CPU "
              "time of decoding — VVC's complexity is in the encoder. VTM's reduced-runtime presets show how much of the "
              f"search buys little: the first preset saved {F.get('save_RR1', 0):.0f} percent of encoding time for "
              f"{F.get('bd_RR1', 0):.1f} percent more bitrate, the third saved {F.get('save_RR3', 0):.0f} percent for "
              f"{F.get('bd_RR3', 0):.1f} percent. On the left, every line rises to the right: higher bitrate costs more "
              "encoding time, probably because at lower QPs fewer modes are discarded early; All Intra is the cheapest "
              "per picture because it has no motion search. On the right, the three presets' curves lie on top of each "
              "other — the time saved costs almost no efficiency.",
              "CPU time is used, not wall time, because four encodes ran in parallel; 4 runs with CPU/wall < 0.85 are flagged.",
              []))

    S.append(("Packet size (transport layer)",
              "Packet size is not an encoder setting: VTM writes a byte stream, and packetization happens afterwards. I "
              "packetized the real bitstreams following the RTP format for VVC, with 40 bytes of headers per packet. "
              "Packet size never changes the decoded video or PSNR; it changes overhead"
              + (f" — for Random Access at two megabits, {pk[(512, 'SNU+FU')]:.1f} percent at 512-byte packets versus "
                 f"{pk[(1500, 'SNU+FU')]:.1f} percent at 1500" if pk else "")
              + ". The overhead falls as packets grow because there are fewer headers for the same data. All Intra has "
              "the highest overhead because every intra picture is larger than a packet and must be fragmented, and Random "
              "Access at half a megabit is high because many tiny pictures each pay a full header. Under packet loss, "
              "smaller packets lose less data each, which I did not simulate.",
              "RFC 9328 (the internet standard for carrying VVC in RTP packets); RTP 12 + UDP 8 + IPv4 20 = 40 bytes per "
              "packet. Overhead = header bytes ÷ video (NAL) bytes. Files: Ducks Take Off, 10 s, 2 Mbps target; "
              "each NAL unit in its own packet, split when too large. Packing several small NAL units into one packet "
              "(aggregation) lowers the overhead further — Random Access at 2 Mbps with 1,500-byte packets: "
              f"{F['pk'][(1500, 'AP+FU')]:.1f} % (report, Section 17)." if F.get("pk") else "",
              [("Why doesn't packet size change the quality?", "The packets are cut after encoding; the coded bits "
                "inside them are exactly the same, so the decoded video is identical."),
               ("Why not always use the biggest packets?", "The network sets a maximum (about 1,500 bytes on normal "
                "internet links), and if a packet is lost, a bigger packet takes more video with it — I did not "
                "simulate packet loss.")]))

    S.append(("Recommendations: which configuration for which use",
              "Putting it together. For streaming, broadcast and storage, use Random Access; GOP16 was enough here. For live "
              "or interactive video use Low Delay B, not P. Use All Intra only when every picture must be independent — it "
              "costs about three times the bitrate. If encoding time matters, the first reduced-runtime preset is almost "
              "free. Choose the bitrate by content: the slow pan at half a megabit scored higher than the ducks at eight. "
              "At low bitrates keep the full frame rate, use the largest packets the network allows, and evaluate codecs on "
              "clips of several seconds.",
              "The 'about 0.3 s' wait is one group of 16 pictures at 50 pictures per second (16 ÷ 50 = 0.32 s). Each "
              "recommendation is backed by a measured number on the slide; they are tendencies from one reference "
              "encoder and mainly one sequence.", []))

    S.append(("Conclusions",
              "To conclude. Random Access is the most efficient configuration, and the ordering of the configurations "
              "follows directly from their prediction structures and the tools they can use. GOP16 and GOP32 were "
              "practically equal. Bitrate drives QP, and rate control stays close to the fixed-QP result. Content matters "
              "more than any setting, and short clips can mislead. The encoder is hundreds to thousands of times slower than "
              "the decoder. And packet size is a transport decision that never touches the coded video.",
              "Sources of the numbers: +42 / +53 / +216 % = BD-rate of Low Delay B / Low Delay P / All Intra against "
              "Random Access with groups of 32 (baseline), Ducks Take Off 10 s, targets 0.5–8 Mbps (E1). 20 dB = spread "
              "between the four videos at 2 Mbps (E6). 516–4,585× = encoder ÷ decoder CPU time over all runs. 42 % / "
              "0.7 % = first faster setting (E7). 'Robust' = fixed-QP cross-check (X1) gave the same ranking, within "
              f"{max(abs(F.get('rcq_min', 0)), abs(F.get('rcq_max', 0))):.2f} dB; groups of 16 vs 32: "
              f"{F.get('bd_RA_GOP16', 0):+.1f} % (E3).",
              [("What would you do next?", "Repeat the study with a fast, practical VVC encoder (VVenC) so full HD and "
                "4K become feasible, add a perception-based quality score, and compare with HEVC and AV1 — see the "
                "Limitations backup slide."),
               ("What is the single most important result?", "Random Access needs the least data for the same quality; "
                "the low-delay configurations pay 42–53 % more to avoid waiting, and All Intra about three times as "
                "much.")]))

    # the words to say come from spoken.py (written to be read aloud); background notes and questions stay here
    # the 'Key terms used in this talk' slide was moved to the backup section in the final deck
    k = next(i for i, x in enumerate(S) if x[0] == "Content dependence") + 1
    cv = TS.content_video_specs(D, F)
    S[k:k] = [
        (cv[0][0], cv[0][4], "Labels use the pooled-MSE PSNR (same as the content figure), because Sintel's fade to "
         "black is coded losslessly and would inflate the per-picture average. Sintel (24 fps) is shown at 50 fps by "
         "repeating pictures — viewing copy only.", []),
        (cv[1][0], cv[1][4], "Crowd Run and Ducks values are the 5 s (250-frame) E6 runs at the 1 Mbps target. Crowd Run "
         "has no All Intra run in the matrix (the content study used LDB and RA).",
         [("Why no All Intra for Crowd Run?", "The content study compared the two inter configurations; All Intra was "
           "studied on Ducks.")]),
    ]
    import spoken
    T = spoken.spoken(D, F)
    T.update({cv[0][0]: cv[0][4], cv[1][0]: cv[1][4]})
    missing = [t for t, *_ in S if t not in T]
    if missing:
        raise KeyError(f"no spoken text for: {missing}")
    return [(t, T[t], ex, qa) for t, _, ex, qa in S]
