"""Static (literature / design) text of the technical report. Results text is generated in build_report.py from
the measured CSV files. Reference numbers [n] refer to REFERENCES below."""

TITLE = "Performance Analysis of the Versatile Video Coding Standard (VVC/H.266) Using VTM 24.0"
SUBTITLE = "Performance Study of Recent Video Codecs — Master's Project (EE 798), San Diego State University"
AUTHOR = "Harshitha Vidavaluru"
ADVISOR = "Advisor: Dr. Sunil Kumar"
# SDSU template front matter
DEGREE = ("Master of Science", "in", "Electrical Engineering")
TERM = "Fall 2026"
YEAR = 2026
CHAIR = "Sunil Kumar"          # SDSU style: faculty names without 'Dr.'
DEPARTMENT = "Department of Electrical and Computer Engineering"

REFERENCES = [
    "ITU-T Rec. H.266 | ISO/IEC 23090-3, “Versatile video coding,” International Telecommunication Union, 2020 (and later editions).",
    "B. Bross, Y.-K. Wang, Y. Ye, S. Liu, J. Chen, G. J. Sullivan, and J.-R. Ohm, “Overview of the Versatile Video Coding (VVC) standard and its applications,” IEEE Trans. Circuits Syst. Video Technol., vol. 31, no. 10, pp. 3736–3764, Oct. 2021.",
    "Y.-K. Wang, R. Skupin, M. M. Hannuksela, S. Deshpande, Hendry, V. Drugeon, R. Sjöberg, B. Choi, V. Seregin, Y. Sanchez, J. M. Boyce, W. Wan, and G. J. Sullivan, “The high-level syntax of the Versatile Video Coding (VVC) standard,” IEEE Trans. Circuits Syst. Video Technol., vol. 31, no. 10, pp. 3779–3800, Oct. 2021.",
    "G. J. Sullivan, J.-R. Ohm, W.-J. Han, and T. Wiegand, “Overview of the High Efficiency Video Coding (HEVC) standard,” IEEE Trans. Circuits Syst. Video Technol., vol. 22, no. 12, pp. 1649–1668, Dec. 2012.",
    "Y. Chen et al., “An overview of coding tools in AV1: the first video codec from the Alliance for Open Media,” APSIPA Trans. Signal Inf. Process., vol. 9, e6, 2020.",
    "F. Bossen, K. Sühring, A. Wieckowski, and S. Liu, “VVC complexity and software implementation analysis,” IEEE Trans. Circuits Syst. Video Technol., vol. 31, no. 10, pp. 3765–3778, Oct. 2021.",
    "JVET, “VVCSoftware_VTM — VVC Test Model reference software,” official repository (Fraunhofer HHI GitLab; VTM is not hosted on GitHub): https://vcgit.hhi.fraunhofer.de/jvet/VVCSoftware_VTM; release used: tag VTM-24.0, https://vcgit.hhi.fraunhofer.de/jvet/VVCSoftware_VTM/-/tree/VTM-24.0; commit ca331de230f27e0489df9d2fa6c006e2dcd2ed89, https://vcgit.hhi.fraunhofer.de/jvet/VVCSoftware_VTM/-/commit/ca331de230f27e0489df9d2fa6c006e2dcd2ed89; including doc/software-manual.pdf.",
    "F. Bossen, J. Boyce, K. Sühring, X. Li, and V. Seregin, “VTM common test conditions and software reference configurations for SDR video,” Joint Video Experts Team (JVET) document JVET-T2010, Oct. 2020.",
    "G. Bjøntegaard, “Calculation of average PSNR differences between RD-curves,” ITU-T SG16/Q6 VCEG document VCEG-M33, Austin, TX, Apr. 2001.",
    "B. Li, H. Li, L. Li, and J. Zhang, “λ domain rate control algorithm for High Efficiency Video Coding,” IEEE Trans. Image Process., vol. 23, no. 9, pp. 3841–3854, Sep. 2014.",
    "S. Zhao, S. Wenger, Y. Sanchez, Y.-K. Wang, and M. M. Hannuksela, “RTP payload format for Versatile Video Coding (VVC),” IETF RFC 9328, Dec. 2022.",
    "ITU-T Rec. P.910, “Subjective video quality assessment methods for multimedia applications,” International Telecommunication Union (definitions of spatial information SI and temporal information TI).",
    "Xiph.org Foundation, “Xiph.org Video Test Media [derf's collection],” https://media.xiph.org/video/derf/ (SVT 1080p50 sequences; Sintel trailer © Blender Foundation, CC-BY).",
    "T. Wiegand, G. J. Sullivan, G. Bjøntegaard, and A. Luthra, “Overview of the H.264/AVC video coding standard,” IEEE Trans. Circuits Syst. Video Technol., vol. 13, no. 7, pp. 560–576, Jul. 2003.",
    "J. Postel, “User Datagram Protocol,” IETF RFC 768, 1980; H. Schulzrinne, S. Casner, R. Frederick, and V. Jacobson, “RTP: A transport protocol for real-time applications,” IETF RFC 3550, 2003; J. Postel, “Internet Protocol,” IETF RFC 791, 1981.",
]

# each section: (heading, [paragraphs]); a paragraph starting with "- " is a bullet
BACKGROUND = [
    ("1. Introduction", [
        "Video dominates network traffic and storage, and every generation of video coding standard has aimed to halve the bitrate needed for the same visual quality. Versatile Video Coding (VVC), standardised in 2020 as ITU-T H.266 and ISO/IEC 23090-3 [1], is the most recent standard of the ITU-T/ISO/IEC Joint Video Experts Team (JVET). Its developers report bit-rate reductions in the neighbourhood of 50% over HEVC for equal quality [2].",
        "This project is an experimental study of VVC using the official reference software, the VVC Test Model (VTM) version 24.0 [7]. Following the project proposal, it measures how the coding configuration (All Intra, Low Delay P, Low Delay B, Random Access), GOP size, target bitrate, sequence duration, resolution, frame rate, encoder preset and video content affect the achieved bitrate, file size, reconstructed quality (PSNR), and encoding and decoding time. Packet size, which is a transport-layer parameter rather than an encoder parameter, is studied separately by packetising the measured bitstreams.",
        "All experimental numbers in this report are measurements made for this report on one machine with one software build. Every run was independently decoded and validated, and every value can be traced to a run folder through its run identifier. Literature statements are marked with references and are kept separate from the measurements.",
    ]),
    ("2. Motivation for Video Compression", [
        "Uncompressed video is very large. One 1920×1080 picture in 8-bit 4:2:0 format occupies 1920 × 1080 × 1.5 = 3,110,400 bytes; at 50 frames per second this is about 1.24 Gbit/s. The 10-second Ducks Take Off source used in this study occupies 1.555 GB at 1080p. Even the 640×360 version used for the main study is 138 Mbit/s raw — far beyond typical streaming bandwidths of a few Mbit/s. Compression ratios of 100:1 to 1000:1 are therefore required, which is only possible with lossy coding that exploits redundancy and the limits of human perception.",
    ]),
    ("3. Fundamentals of Video Coding", [
        ("fig", "sampling_420.png", "4:2:0 colour sampling: for every 2×2 brightness (luma) samples there is one Cb and one Cr colour sample.", 5.5),
        ("fig", "hybrid_encoder.png", "The hybrid video coder used by VVC and its predecessors: each block is predicted, the prediction error is transformed, quantized and entropy-coded; the encoder also reconstructs the picture exactly as the decoder will and stores it for later prediction.", 6.4),
        "Modern video codecs, including AVC [14], HEVC [4] and VVC [2], share the block-based hybrid coding architecture. Each picture is split into blocks; each block is predicted from already decoded data, either from neighbouring samples of the same picture (intra prediction) or from previously decoded pictures (inter prediction with motion compensation); the prediction residual is transformed (DCT/DST-like integer transforms), quantized, and entropy coded with context-adaptive binary arithmetic coding (CABAC). The encoder contains a decoder model, so it reconstructs exactly what the decoder will reconstruct and uses that for later predictions; in-loop filters (deblocking, SAO, ALF in VVC) reduce coding artefacts before the picture is stored as a reference.",
        "The quantization parameter (QP) sets the quantizer step size (the step doubles every 6 QP steps) and is the main control of the rate–quality trade-off. A rate-control algorithm chooses QP (and the Lagrangian λ used in mode decisions) to meet a target bitrate. VTM uses the λ-domain R-λ rate control [10].",
        "Coding decisions are made by rate-distortion optimisation (RDO): for each candidate block size and mode the encoder evaluates J = D + λ·R and keeps the cheapest. The very large number of candidate partitions and modes in VVC makes the reference encoder slow, while the decoder only executes the chosen modes and is fast [6].",
        ("Frame, field or picture? ", "A frame is one complete still image. Old analogue television sent each frame as two "
         "fields — first the odd lines, then the even lines (interlaced video). In VVC a 'picture' is whatever is coded "
         "as one unit: for normal (progressive) video that is a full frame; for interlaced video each field is coded as "
         "its own picture, and VVC never merges two fields into one picture. VVC has no special interlace tools; it only "
         "labels the pictures — the display information in the file (VUI, video usability information) says the video is "
         "interlaced, and an optional frame-field SEI message says which field comes first, so the display can weave the "
         "fields back together [2], [3]. VTM can code fields with its field-coding option. All videos in this study are "
         "progressive, so every coded picture is one frame."),
        ("fig", "frame_field_simple.png", "Progressive video: one frame is coded as one picture. Interlaced video: the odd "
         "lines (field 1) and even lines (field 2) are coded as two separate pictures.", 4.2),
    ]),
    ("4. Spatial and Temporal Redundancy", [
        "Spatial redundancy is the correlation between neighbouring samples within a picture. Intra prediction extrapolates a block from its already decoded neighbours (planar, DC and 65 angular directions in VVC), and the transform compacts the remaining correlation into few coefficients. Highly textured content such as water ripples or foliage has little spatial redundancy and is expensive to code.",
        "Temporal redundancy is the similarity between consecutive pictures. Inter prediction finds, for each block, a displaced block in a reference picture (motion estimation) and codes only the motion vector and the residual. Static or smoothly moving content has high temporal redundancy; fast, complex motion and scene cuts have little. Raising the frame rate reduces the motion between pictures, so each additional picture is usually cheap, but it still costs bits. These properties explain the large differences between content types observed in Section 17.",
        "The objective content measures SI (spatial information) and TI (temporal information) of ITU-T P.910 [12] were computed for each test sequence (Table 2) to characterise them quantitatively.",
    ]),
    ("5. Overview of HEVC, AV1 and VVC", [
        "HEVC/H.265 (2013) [4] introduced coding tree units up to 64×64 with quadtree partitioning, 35 intra modes, merge mode and advanced motion vector prediction, and SAO. AV1 (2018), developed by the Alliance for Open Media [5], is a royalty-free codec with comparable architectural ideas (recursive partitioning, directional intra prediction with filter-intra and chroma-from-luma, compound and warped motion, constrained directional enhancement and loop-restoration filters). VVC/H.266 (2020) [1], [2] extends the hybrid design with 128×128 CTUs, quadtree plus nested multi-type tree (binary and ternary) partitioning, 67 intra modes, matrix-based intra prediction, affine motion, decoder-side motion refinement, adaptive loop filtering and many other tools, and adds versatility features: reference picture resampling, subpictures, gradual decoding refresh, scalability, screen-content tools and 360° video support [2], [3].",
        "Bross et al. report that VVC achieves bit-rate reductions around 50% over HEVC at equal quality, and around 75% over AVC [2]. This project did NOT run HEVC or AV1 encoders; any comparison with those codecs in this report is a literature statement, not a measurement.",
    ]),
    ("6. VVC Architecture and Coding Tools", [
        "VVC keeps the block-based hybrid structure of earlier standards — predict each block, code the prediction "
        "error, filter the result — but almost every stage offers the encoder more choices [2]. This chapter explains "
        "each tool group: what the tool is (with its full name), how it works, and why it saves bits. Section 6.8 "
        "summarises which tools were switched on in each of the configurations used in this study.",
        ("h2", "6.1 Block partitioning"),
        ("CTU — Coding Tree Unit. ", "Each picture is first divided into square CTUs of up to 128×128 luma samples "
         "(HEVC: 64×64) [3]. Larger units let large flat or slowly varying areas be described with very little "
         "side information, which matters most at high resolutions."),
        ("fig", "partition_qtmtt.png", "Block partitioning in VVC: quadtree, binary and ternary splits (left) and an example of one 128×128 CTU split into rectangular coding units (right; illustration).", 6.4),
        ("Quadtree plus multi-type tree (QT+MTT). ", "A CTU is split recursively: first by a quadtree into four "
         "squares, then each leaf may be split further by a binary split (into two halves) or a ternary split (into "
         "quarter, half, quarter), horizontally or vertically [2]. The resulting coding units (CUs) can therefore be "
         "rectangular and follow object edges closely. HEVC's separate prediction and transform partitions were "
         "removed: a CU is normally predicted and transformed as a whole, which simplifies signalling."),
        ("fig", "tool_blocks.png", "The same horizon split with squares only (HEVC, left) and with rectangles (VVC, right): the sky stays one large block and the split follows the edge, so fewer blocks and fewer bits are needed (illustration).", 4.6),
        ("Separate luma/chroma trees (dual tree). ", "In intra slices, brightness (luma) and colour (chroma) may be "
         "split differently. Chroma usually contains less fine detail, so it can use larger blocks and save bits."),
        ("Hardware constraint (VPDU). ", "Decoders process pictures in 64×64 pipeline units; to keep this possible, "
         "certain binary and ternary splits of very large blocks are not allowed [2]."),
        ("h2", "6.2 Intra prediction — predicting from the same picture"),
        ("Angular, planar and DC modes. ", "A block is predicted from the already-decoded pixels to its left and "
         "above. VVC offers 67 modes: planar (a smooth slope), DC (the average) and 65 directions along which the "
         "neighbouring pixels are continued (HEVC: 33 directions) [2]. Finer directions match edges at almost any "
         "angle, so the remaining error is smaller. The six most likely modes are signalled with very few bits."),
        ("fig", "intra_modes.png", "The 65 angular intra directions (2–66) plus planar and DC; dashed lines show wide-angle directions used for rectangular blocks.", 4.2),
        ("fig", "tool_directions.png", "33 prediction directions in HEVC (left) against 65 in VVC (right): with twice as many directions, an edge at almost any angle can be continued accurately (illustration).", 4.6),
        ("Wide-angle modes. ", "For rectangular blocks, 14 directions that would point at the short side are replaced "
         "by wider angles, so the longer, more useful edge is used [2]."),
        ("PDPC — Position-Dependent Prediction Combination. ", "After prediction, each pixel is blended with the "
         "neighbouring edge pixels, weighted by its distance, so the block joins its neighbours smoothly [2]."),
        ("MRL — Multiple Reference Lines. ", "Instead of the adjacent row/column, the prediction may come from a line "
         "two or three pixels away, useful when the nearest line is noisy or lies on an edge [2]."),
        ("ISP — Intra Sub-Partitions. ", "A luma block is split into two or four thin strips that are predicted and "
         "coded one after another, each from the previous one. This shortens the distance between the reference "
         "pixels and the pixels being predicted [2]."),
        ("MIP — Matrix-based Intra Prediction. ", "The edge pixels are multiplied by small matrices that were trained "
         "on real video — a simplified neural network [2]. This captures textures and gradients that a single "
         "direction cannot describe."),
        ("fig", "tool_mip.png", "MIP: the edge pixels of a block are multiplied by a small trained matrix to produce the predicted block (illustration).", 4.6),
        ("CCLM — Cross-Component Linear Model. ", "The colour (chroma) values are predicted from the already-decoded "
         "brightness (luma) of the same block with a straight-line model fitted to the neighbours [2]. It works "
         "because colour edges usually coincide with brightness edges."),
        ("fig", "tool_cclm.png", "CCLM: a straight-line relation between brightness and colour is learned from the neighbouring pixels and used to predict the colour of the block (illustration).", 4.6),
        ("Screen-content tools. ", "Intra block copy (copying a block from elsewhere in the same picture), palette "
         "mode (a small table of colours) and block-based DPCM serve screen recordings; they are switched off in the "
         "test configurations used here [2]."),
        ("h2", "6.3 Inter prediction — predicting from other pictures"),
        ("Motion compensation and bi-prediction. ", "A block is predicted by copying a displaced block from an "
         "already-decoded reference picture; the displacement is the motion vector. With bi-prediction, two copies "
         "from two reference lists (L0 and L1) are averaged, which reduces noise and handles uncovered areas "
         "better [2]. Motion vectors have up to 1/16-pixel precision."),
        ("Merge mode and its extensions. ", "Instead of sending a new motion vector, a block can reuse the motion of a "
         "neighbour, of the same area in another picture, or of a recently coded block (a five-entry history list), "
         "or the average of two candidates [2]. MMVD — Merge with Motion Vector Difference — reuses a candidate plus a "
         "small horizontal or vertical correction. AMVR — Adaptive Motion Vector Resolution — sends vectors at ¼, ½, "
         "1 or 4 pixel precision, whichever is cheaper. SMVD — Symmetric Motion Vector Difference — sends one "
         "correction and mirrors it for the second list."),
        ("Affine motion compensation. ", "Two or three motion vectors at the block corners describe zoom, rotation "
         "and shear; each 4×4 sub-block gets its own derived vector, and PROF — Prediction Refinement with Optical "
         "Flow — corrects the remaining per-pixel error [2]. Such motion would otherwise require many small blocks."),
        ("fig", "tool_affine.png", "Ordinary motion can only shift a block (left, one motion vector); affine motion uses vectors at the corners and can also zoom and rotate it (right) (illustration).", 4.6),
        ("SbTMVP — Subblock-based Temporal Motion Vector Prediction. ", "The motion of the corresponding area in a "
         "reference picture is copied in 8×8 pieces, giving detailed motion without sending it [2]."),
        ("DMVR and BDOF — decoder-side refinement. ", "DMVR — Decoder-side Motion Vector Refinement — lets the decoder "
         "search ±2 pixels around the two received vectors for the position where the two copies match best. BDOF — "
         "Bi-Directional Optical Flow — then estimates a small remaining movement per 4×4 patch from the brightness "
         "gradients and corrects the prediction. Both run identically in encoder and decoder, so they improve "
         "prediction without any extra bits. They are applied only when the two references lie at equal and opposite "
         "temporal distance — one before and one after the current picture — which is impossible in low-delay "
         "coding [2]. This is one reason why Random Access is more efficient in this study."),
        ("fig", "tool_dmvr.png", "DMVR and BDOF: with one reference picture before and one after at the same distance, the decoder itself adjusts both motion vectors until the two copies match — no bits are spent on the correction (illustration).", 4.6),
        ("Blended predictions. ", "GPM — Geometric Partitioning Mode — splits a block along a slanted straight line "
         "(64 possible lines) and predicts each part with different motion. CIIP — Combined Inter/Intra Prediction — "
         "averages an inter prediction with a planar intra prediction. BCW — Bi-prediction with CU-level Weights — "
         "blends the two copies with unequal weights such as 3/8 and 5/8 instead of half-and-half [2]."),
        ("h2", "6.4 Transforms — turning the prediction error into a few numbers"),
        ("Why a transform. ", "The prediction error (residual) of a block is rewritten as a sum of smooth two-"
         "dimensional wave patterns. For natural images most of the energy ends up in a few low-frequency "
         "coefficients, while the rest are close to zero and vanish after rounding — this is what makes the residual "
         "cheap to code."),
        ("fig", "tool_transform.png", "What a transform does: a block of 64 prediction-error values (left) becomes a few large numbers and many near-zero ones (right), which round to zero cheaply (illustration).", 4.6),
        ("DCT-II — Discrete Cosine Transform, type II. ", "The default transform, as in earlier standards. VVC supports "
         "block sides from 2 to 64 samples and rectangular blocks (HEVC: 4 to 32, square only); for 64-sample "
         "transforms only the low-frequency 32×32 part is kept, to limit complexity [2]."),
        ("MTS — Multiple Transform Selection. ", "For luma blocks from 4×4 to 32×32 the encoder may instead use "
         "combinations of DST-VII (Discrete Sine Transform, type VII) and DCT-VIII horizontally and vertically [2]. "
         "These shapes suit residuals that grow away from the predicted edge, which is typical after intra "
         "prediction; the encoder tries the options and signals the best."),
        ("LFNST — Low-Frequency Non-Separable Transform. ", "A second transform applied to the lowest-frequency "
         "coefficients of intra blocks after the first one. It is 'non-separable' (it does not treat rows and columns "
         "independently) and was trained on video, so it can compact diagonal and directional structures that the "
         "first transform leaves spread out [2]."),
        ("SBT — Sub-Block Transform. ", "For inter blocks, only one half or one quarter of the block may carry a coded "
         "residual; the rest is assumed to be predicted well enough [2]."),
        ("Transform skip and joint chroma coding. ", "Transform skip codes the residual directly, which suits sharp "
         "screen content. JCCR — Joint Coding of Chroma Residuals — sends one residual from which both colour "
         "components are derived [2]."),
        ("h2", "6.5 Quantization and the QP"),
        ("Quantization. ", "The transform coefficients are divided by a step size and rounded to integers; this is the "
         "only step that discards information. The step size is set by the QP (quantization parameter): it doubles "
         "every 6 QP, and VVC allows QP up to 63 for 8- and 10-bit video (HEVC: 51) [2]. In this study the QP was "
         "chosen by rate control from the target bitrate (Section 12)."),
        ("fig", "rate_control.png", "How rate control turns a target bitrate into a QP: the budget is split per group, picture and block, a model gives the 'price' of a bit (λ) and the QP, and the model is corrected with the bits actually used.", 6.4),
        ("Dependent quantization. ", "Two interleaved sets of rounding levels are available, and which set applies to "
         "a coefficient depends on the previous ones. The encoder searches for the best path through these choices "
         "(a trellis search), which effectively gives finer levels for the same number of bits [2]."),
        ("h2", "6.6 Entropy coding — CABAC"),
        ("CABAC — Context-Adaptive Binary Arithmetic Coding. ", "All syntax elements (modes, motion, coefficients) are "
         "turned into binary decisions and coded with an arithmetic coder that continually estimates how likely each "
         "decision is in its context; likely decisions cost much less than one bit. VVC keeps two probability "
         "estimates per context that adapt at different speeds and uses their average [2]."),
        ("h2", "6.7 In-loop filters"),
        ("fig", "filter_chain.png", "Order of the in-loop filters applied to each reconstructed picture before it is stored as a reference.", 6.4),
        ("Why 'in-loop'. ", "The filters are applied to every reconstructed picture before it is stored as a reference, "
         "so they improve not only what the viewer sees but also every later prediction from that picture."),
        ("fig", "tool_filters.png", "Effect of the in-loop filters: visible steps at block edges after decoding (left) are smoothed before the picture is shown and used as a reference (right) (illustration).", 4.6),
        ("LMCS — Luma Mapping with Chroma Scaling. ", "Remaps the brightness values so that the available code range "
         "is used more evenly, and scales the chroma residual accordingly; designed for high-dynamic-range video, it "
         "also helps standard video [2]."),
        ("Deblocking filter. ", "Smooths the visible steps along block edges; VVC adds longer filters for its larger "
         "blocks [2]."),
        ("SAO — Sample Adaptive Offset. ", "Adds small offsets to groups of pixels (by intensity band or edge shape) to "
         "remove systematic errors; unchanged from HEVC [2]."),
        ("ALF — Adaptive Loop Filter. ", "The encoder designs small diamond-shaped filters for each picture and sends "
         "their coefficients; each 4×4 patch is classified by its texture into one of 25 classes to pick a filter "
         "[2]. CC-ALF — Cross-Component ALF — additionally corrects colour using a high-pass filtered version of the "
         "brightness. ALF and LMCS parameters travel in APS (adaptation parameter set) NAL units [3]."),
        ("h2", "6.8 How the coded video is packaged"),
        "The coded video is stored as a sequence of NAL (network abstraction layer) units. Each starts with a two-byte "
        "header giving its type, layer and hierarchy level. Most carry coded picture data (slices); the others carry "
        "settings — the SPS (sequence parameter set: picture size, bit depth, enabled tools), the PPS (picture parameter "
        "set) and the APS (adaptation parameter set: loop-filter and LMCS parameters) — or extra information in SEI "
        "messages, such as the picture checksums used in this study [3].",
        ("fig", "nal_simple.png", "Top: the first nine NAL units of the Random Access file (Ducks Take Off, 2 Mbps) in "
         "stored order, with their measured sizes — settings (teal), coded pictures (blue) and the picture checksums "
         "(orange). Bottom: every NAL unit starts with the same 2-byte label; its 5-bit type says what the unit carries.", 6.4),
        "Read in plain words: the coded file is a chain of small packets. Each packet starts with a two-byte label whose "
        "most important part is the type — settings, a coded picture, or extra information. In the measured Random Access "
        "file the coded pictures make up 98.6 % of all bytes; the settings and checksums are tiny. How often the settings "
        "(SPS and PPS) are repeated depends on the configuration: before every picture in All Intra (500 times in 500 "
        "pictures), only once at the start in Low Delay, and 8 times in Random Access — once at every point where a player "
        "can start, because a player that joins in the middle needs the settings before it can decode anything. "
        "(Measured with the project's own NAL parser; 04_Experiments/*/nal_units.csv.)",
        ("h2", "6.9 Which tools were active in this study"),
        "Not every tool is active in every configuration. Table 4 lists the enable flags that VTM itself printed for "
        "each configuration; for example LFNST and MIP are disabled in the low-delay configurations, while BDOF, DMVR, "
        "SMVD and affine AMVR are enabled only in Random Access, where both a past and a future reference exist.",
    ]),
    ("7. VTM Software Architecture", [
        "VTM is the JVET reference implementation [7]. It is written in C++ and consists of libraries CommonLib (data structures, prediction, transform, loop filters), EncoderLib (mode decision, rate control, bitstream writing), DecoderLib (parsing and reconstruction) and Utilities, and of the applications EncoderApp and DecoderApp. Encoder behaviour is defined by configuration files (.cfg) plus command-line options; several -c files can be combined, which is how the official add-on files (e.g. reduced_runtime*.cfg) are applied. VTM is single-threaded and is designed for coding-efficiency evaluation, not speed; its encoding times are therefore much higher than those of practical encoders.",
        "A compile-time tracing facility exists in VTM 24.0 (ENABLE_TRACING in TypeDef.h, default 0, also exposed as a CMake option; documented in doc/DTrace for NextSoftware.pdf). The study used the standard Release build with tracing disabled; all structural information (coding order, slice types, QPs, reference lists, NAL units) was obtained from the encoder log and an independent bitstream parser instead, so no source modification was needed.",
    ]),
]

GOP_TEXT = [
    "All Intra (encoder_intra_vtm.cfg): IntraPeriod 1, GOPSize 1. Every picture is an intra picture; the first is an IDR picture and, because DecodingRefreshType = 1, every later picture is a CRA picture. No temporal prediction is possible, so AI measures spatial coding only. The official cfg sets TemporalSubsampleRatio 8 (the JVET test conditions code only every 8th frame in AI to save time); it was overridden to 1 so that AI codes the same pictures as the other configurations.",
    "Low Delay P (encoder_lowdelay_P_vtm.cfg) and Low Delay B (encoder_lowdelay_vtm.cfg): one IDR picture followed by inter pictures in display order (GOPSize 8, IntraPeriod −1). Each picture is given a list of 4 previously decoded pictures it may copy from — the picture just before it and earlier anchor pictures (the GOP table lists reference deltas such as 1, 9, 17, 25) — and each block chooses from that list; it does not mix all four. Every 8th picture is coded with a lower QP offset so it serves as a higher-quality reference. LDP uses P slices: each block copies from one picture of the list. LDB uses B slices with two lists, both containing only past pictures (generalised P/B): a block may copy from one picture, or take two and blend (average) them, whichever the encoder finds cheaper; it may also be intra-coded. Blending averages out small errors of the two copies, which is the main reason LDB needs less data than LDP.",
    "Random Access GOP16 / GOP32 (encoder_randomaccess_vtm_gop16.cfg, encoder_randomaccess_vtm.cfg): hierarchical B pictures. In each GOP the picture at the end of the GOP is coded first, then the middle picture, then the quarter pictures, and so on, building 5 (GOP16) or 6 (GOP32) temporal layers. QP increases with the temporal layer, because low-layer pictures are referenced by many others while top-layer pictures are referenced by none. An intra (CRA) picture is inserted every 64 pictures at 50 fps (IntraPeriod −32 is mapped to the nearest multiple of 32 to about one second). Pictures after a CRA in coding order but before it in display order are leading (RASL) pictures. RA can use future pictures because the encoder deliberately codes them first and the decoder reorders output; this costs structural delay of up to a GOP, which is acceptable for broadcast and streaming but not for conversation.",
    "Besides the GOP structure, the official cfgs differ in other settings that are part of each configuration: the RA cfgs use a motion search range of 384 versus 64 for LD, enable BDOF/DMVR/SMVD and LFNST/MIP, and RA/LD enable a motion-compensated temporal pre-filter (TemporalFilter) on selected pictures. These differences are inherent to the configurations as defined by JVET and are therefore part of what a configuration comparison measures.",
]
