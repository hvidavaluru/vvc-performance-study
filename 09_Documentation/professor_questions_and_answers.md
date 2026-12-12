# Likely Professor Questions and Answers

Labels: **[Measured]** = observed in this project's VTM 24.0 runs (file given); **[Source]** = VTM source/manual;
**[Literature]** = cited publication; numbered references are listed in the technical report.

---

## A. Pictures, frames and fields

**Q: What is a "picture" in VVC — a frame, or a combination of fields?**
A picture is the unit the codec codes and outputs: one array of luma samples plus (for 4:2:0) two chroma arrays of half
width and half height [Literature: H.266 terminology; Wang et al. 2021]. The coding tools do not distinguish frames from
fields — "Like HEVC, the VVC design does not include special coding tools for handling interlaced video" [Bross et
al. 2021, Sec. II]; it only signals whether pictures are frames or top/bottom fields.
* Progressive video: each picture is a frame. This is the case for every sequence in this project
  (Y4M headers `Ip` = progressive; VTM `FieldCoding=0`) **[Measured: dataset_metadata.csv]**.
* Interlaced video: each **field is coded as its own picture**; a frame is *not* a combined pair of fields inside the
  codec. Field structure is only signalled as metadata — the VUI says whether the source is interlaced or progressive, and the
  frame-field information SEI gives field parity / display information [Literature: Wang et al. 2021, Sec. on VUI/SEI].
  VTM implements this with `FieldCoding=1` (+ `TopFieldFirst`), which splits each input frame into two field pictures,
  and ships `cfg/field/*.cfg` examples [Source: software manual, `cfg/field/`].

**Q: Is a picture the same as a slice?**
No. A picture is divided into CTUs (128×128 in these configs), and CTUs are grouped into slices (and optionally tiles
and subpictures). The *slice* carries the I/P/B type. With VTM's default configs every picture is one slice, so each
picture is exactly one VCL NAL unit **[Measured: VCL NAL count = number of pictures in every run]**.

## B. I, P and B

**Q: What are I, P and B pictures in VVC?** Strictly, VVC defines slice types:
* **I slice** – intra prediction only (plus IBC/palette if enabled; both off here).
* **P slice** – inter prediction from **one** reference picture list (L0), one motion vector per block.
* **B slice** – inter prediction from two lists (L0, L1); a block can be uni-predicted or bi-predicted (average/weighted
  combination of two motion-compensated blocks).
"B" does not mean "from the future": in LDB the B slices reference only past pictures **[Measured: LDB frames.csv, L0 and L1 lists contain only lower POCs]**.

**Q: Coding order vs display order?** Display order is the Picture Order Count (POC). Coding order is the order of
access units in the bitstream. AI, LDP and LDB code in display order (coding index = POC). RA codes hierarchically: POC 0,
32, 16, 8, 4, 2, 1, 3, … **[Measured: coding_order_RA_GOP32.csv]**, so the decoder must buffer pictures and reorder them
for output (structural delay).

**Q: Why can RA use future pictures and LDB cannot?** RA is designed for storage/streaming where delay is acceptable:
the encoder codes a "future" anchor (e.g. POC 32) first, then the pictures between are bi-predicted from both a past and
a future, already-decoded picture. Low-delay configurations (video calls) must output every picture as soon as it is
decoded, so coding order = display order and only already-displayed pictures can be referenced. LDB still gets two lists
(bi-prediction from two past pictures, weighted prediction, GPM, BCW) but no future references.

**Q: Difference between LDP and LDB?** Same GOP size (8), same reference-picture pattern (4 past references), same
QP pattern. LDP uses P slices (one list, uni-prediction only); LDB uses B slices (two lists → bi-prediction, plus B-only
tools such as GPM and BCW) **[Measured: coding_tools_enabled.csv; Geo/Bcw = 1 only for LDB and RA]**.

## C. NAL units

**Q: What is a NAL unit?** The Network Abstraction Layer packages the coded data into NAL units, each with a 2-byte
header: forbidden_zero_bit, nuh_reserved_zero_bit, nuh_layer_id (6 bits), nal_unit_type (5 bits),
nuh_temporal_id_plus1 (3 bits). In a file (Annex B byte stream) each NAL unit is preceded by a start code 0x000001 /
0x00000001 [Literature: H.266; Wang et al. 2021].

**Q: VCL vs non-VCL?** VCL NAL units (types 0–11) carry coded slice data: TRAIL, STSA, RADL, RASL, IDR_W_RADL,
IDR_N_LP, CRA, GDR. Non-VCL NAL units (12–31) carry everything else: parameter sets (VPS, SPS, PPS), adaptation
parameter sets (APS: ALF, LMCS and scaling-list parameters), picture header (PH), access-unit delimiter, SEI, end of
sequence/bitstream, filler data.

**Q: Which NAL unit types appear in each configuration?** **[Measured: 06_Analysis/nal_analysis/nal_type_counts.csv]**
* AI: IDR_N_LP for the first picture, CRA for every later picture (`DecodingRefreshType=1`), SPS/PPS repeated before each IRAP, prefix APS (ALF/LMCS), suffix SEI (MD5).
* LDP/LDB: one IDR_N_LP, then TRAIL pictures only; SPS/PPS once. Measured (LDB, 8 Mbps, 500 pictures):
  1 SPS, 1 PPS, 1 IDR_N_LP, 499 TRAIL, 312 prefix APS, 500 suffix SEI.
* RA: IDR_N_LP, CRA every IntraPeriod (64 pictures at 50 fps), TRAIL/STSA pictures, and RASL leading pictures
  (pictures that follow a CRA in decoding order but precede it in display order). Measured (8 Mbps, 500 pictures):
  - RA GOP16: 1 IDR_N_LP + 7 CRA (decoding-order AUs 0, 49, 113, …, 433), 105 RASL (= 7 CRAs × 15 leading
    pictures), 347 STSA, 40 TRAIL; SPS/PPS 8 times each, exactly at the 8 IRAP access units; TId 0–4.
  - RA GOP32: 1 IDR_N_LP + 7 CRA, 217 RASL (= 7 × 31), 181 STSA, 94 TRAIL; SPS/PPS at the 8 IRAPs; TId 0–5.
  - The first IRAP is IDR_N_LP ("no leading pictures"): POC 0 is displayed first, so every later picture of the
    first GOP is a trailing picture (TRAIL/STSA). Only the CRAs at POC 64, 128, … have leading (RASL) pictures.
* No PH_NUT is present: VTM puts the picture header inside the slice header when a picture has one slice.
(See nal_type_counts.csv for exact counts.)

**Q: IDR vs CRA?** Both are IRAP pictures (intra-only, decoding can start there). IDR resets the reference structure
("closed GOP"); CRA allows leading pictures to reference pictures from before the CRA ("open GOP") — more efficient,
but those RASL pictures are dropped if decoding starts at the CRA [Literature: Wang et al. 2021].

## D. Bit depth

**Q: Input vs internal vs output bit depth?**
* **Input bit depth** – precision of the source file (8 bits here, `--InputBitDepth=8`).
* **Internal bit depth** – precision of prediction, transform, in-loop filtering and the decoded picture buffer
  (`InternalBitDepth : 10` in all CTC cfgs). VTM left-shifts 8-bit input by 2 bits; the higher precision reduces
  rounding error in prediction and filtering and usually *improves* compression of 8-bit content. The bitstream is
  Main 10 profile.
* **Output bit depth** – precision of the reconstruction/decoded file (`--OutputBitDepth=8`, decoder `-d 8`), rounded
  back from 10 bits.
PSNR in this project is computed on the 8-bit output against the 8-bit source; VTM's own PSNR is computed at 10 bits,
which is why the two differ: by at most 0.07 dB at normal quality (below 40 dB), but by up to 0.38 dB for Old Town
Cross at 47 dB, where rounding 10-bit samples to 8 bits (error variance ≈1/12) is comparable to the coding error
**[Measured: delta_psnr_y_vs_vtm column; rounding model checked in scripts/final_validation.py]**.

## E. Coding tools

**Q: Which tools are intra-specific and which inter-specific, and are they on?**
Table `03_Configurations/coding_tools_enabled.csv` is read from VTM's own "TOOL CFG" printout for each configuration
**[Measured]**. Key points:
* Intra: 67 intra modes + MRL (multiple reference lines), MIP (matrix intra), ISP (intra sub-partitions), CCLM (LMChroma),
  explicit MTS, LFNST. MIP and LFNST are **off in LDP/LDB** cfgs and on in AI/RA.
* Inter: merge with MMVD, SbTMVP, affine + PROF, AMVR (IMV), SMVD, BDOF (BIO), DMVR, CIIP, GPM (Geo), BCW. BDOF, DMVR,
  SMVD and affine AMVR are enabled **only in RA**, because they need a reference on each side in display order (BDOF/DMVR) or
  are tuned for RA. GPM and BCW are B-slice tools, so they are inactive in LDP.
* Common: QT+MTT partitioning, dependent quantization, transform skip, joint Cb-Cr residual coding, LMCS (Reshape),
  deblocking, SAO, ALF, CC-ALF.
* AI prints Affine/MMVD/SbTMVP = 1 because they are SPS-level flags, but with only I slices no inter tool is ever used.

## F. Rate control vs QP

**Q: Why did you sweep bitrate rather than QP?** As advised, the target bitrate is the input. VTM's rate control
(λ-domain R-λ model, CTU level) then chooses QP per picture and per CTU **[Measured: qp_mean/qp_min/qp_max per run;
fig02]**. A fixed-QP sweep (X1) is included only as a cross-check, because fixed QP is the JVET common-test-condition
method; it is reported separately and never described as a fixed-bitrate result.

**Q: Does changing the bitrate change the QP?** Yes, measured directly: for All Intra (Ducks, 10 s) the mean QP chosen
by rate control falls from 51.3 at 0.5 Mbps to 27.2 at 16 Mbps, and for LDB from 43.6 at 0.5 Mbps to 26.8 at 8 Mbps
**[Measured: qp_mean, E1; fig02]**. At equal target the configurations get different QPs (2 Mbps: AI 43.6, LDB 35.7,
RA GOP32 35.8), because each configuration needs a different number of bits per picture at a given QP.

**Q: Does using rate control instead of a fixed QP change the results?** Only slightly. On the identical 5 s input,
each rate-controlled run was compared with the fixed-QP RD curve at the same bitrate: LDB −0.08 to +0.14 dB; RA GOP32
−0.12 dB (4 Mbps) to −0.47 dB (0.5 Mbps), i.e. rate control costs RA a little efficiency, more at low rates. The
ranking of configurations is the same under both control modes **[Measured: 06_Analysis/rate_control_analysis/
rc_vs_fixed_qp.csv; fig05]**.

**Q: Does the encoder hit the target exactly?** No; achieved and target are reported separately (rc_error_pct). Counting
only the video payload (excluding the MD5 verification SEI), the 107 rate-controlled runs are 0.01–3.9 % above target;
the largest deviations are the 64-frame runs, where rate control has little time to converge. Including the MD5 SEI
(11–23 kbps), the file-based bitrate is up to 6.1 % above target at 0.5 Mbps **[Measured: master_results.csv]**.

## G. Validation

**Q: What does the decoded-picture-hash check prove?** That DecoderApp's output is bit-exact to the encoder's
reconstruction for every picture (encoder/decoder consistency, no bitstream corruption). It does not mean the video is
lossless relative to the source — PSNR measures that loss. We additionally compared the encoder reconstruction and
decoder output files byte-by-byte **[Measured: recon_identical = True for every valid run]**.

**Q: Why does the file size give a higher bitrate than VTM prints?** VTM's printed bitrate excludes the decoded-picture-hash
SEI NAL units. File size − hash SEI bytes reproduces VTM's figure exactly **[Measured: video_payload_kbps = vtm_bitrate_kbps]**.

## H. Packet size

**Q: Does packet size change PSNR?** No. Packetization happens after encoding; the bitstream and decoded pictures are
unchanged. Packet size changes only the number of packets, fragmentation and header overhead (and, under losses, how
much data a single loss destroys — not simulated here). See packetization analysis.
