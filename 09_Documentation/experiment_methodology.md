# Experiment Methodology

## 1. Principle

Every comparison changes **one** factor and keeps everything else identical (software build, source content,
frame span, frame count, resolution, frame rate, configuration file, rate-control settings, machine).
When a comparison cannot be fully controlled (e.g. Sintel is 24 fps), the difference is stated next to the result.

## 2. Software and settings common to all runs

* VTM 24.0 (tag `VTM-24.0`, commit `ca331de`), Release build, unmodified official cfg files from `cfg/`.
* Input: raw 8-bit 4:2:0 planar YUV, `--InputBitDepth=8 --InputChromaFormat=420`. Internal bit depth is 10 (set by every
  CTC cfg, `InternalBitDepth : 10`); output/reconstruction written as 8-bit (`--OutputBitDepth=8`, decoder `-d 8`).
* `--SEIDecodedPictureHash=1`: an MD5 hash of every decoded picture is written in a suffix SEI NAL unit; DecoderApp
  (`--SEIDecodedPictureHash=1`) recomputes and compares it.
* AI only: `--TemporalSubsampleRatio=1` (the AI cfg contains `TemporalSubsampleRatio : 8`, which would code only every
  8th frame; it is overridden so all configurations code every frame of the clip).
* IntraPeriod: RA cfgs use `IntraPeriod : -32`, which VTM maps to 64 pictures at 50 fps, 32 at 24/25 fps
  (`EncAppCfg.cpp` lines 2442-2455), i.e. ~1.3 s between random-access points. LDP/LDB: one intra picture at the start.

## 3. Rate modes

* **Target-bitrate mode (primary, as requested by the advisor):** `--RateControl=1 --TargetBitrate=<bps>`.
  VTM rate control is the λ-domain (R-λ) model with CTU-level control (`LCULevelRateControl=1`,
  `RCLCUSeparateModel=1`; RA/LD cfgs also `KeepHierarchicalBit=2`). The encoder chooses picture and CTU QPs; the `-q 32`
  passed on the command line is identical for all RC runs. The *achieved* bitrate is measured from the file and reported
  next to the target; it is never assumed equal to the target.
* **Fixed-QP mode (cross-check X1):** `--RateControl=0 -q QP`. Here QP is the controlled input and the bitrate is the
  measured outcome. Fixed-QP results are never described as fixed-bitrate results.

## 4. Experiment groups

| Group | Question | Varied | Held constant |
|---|---|---|---|
| E1 | Which configuration is most efficient? | AI, LDP, LDB, RA GOP16, RA GOP32 × targets 0.5/1/2/4/8 Mbps (+16 Mbps AI) | Ducks 640×360 50 fps, 500 frames (10 s) |
| E2 | Does clip duration change results? | 64 / 128 / 250 / 500 frames (prefixes of the same clip) | 2 Mbps target, each configuration |
| E3 | GOP16 vs GOP32 | RA GOP size (official cfgs) | = RA rows of E1 |
| E4 | Frame rate | 50 fps (250 frames) vs 25 fps (125 frames = every 2nd frame) — same 5 s of content | LDB and RA GOP32, same targets |
| E5 | Resolution | 640×360, 1280×720, 1920×1080 (same source, lanczos) | RA GOP32, 64 frames, targets 2/4/8 Mbps |
| E6 | Content | Ducks, Crowd Run, Old Town Cross (50 fps, 250 frames), Sintel (24 fps, 120 frames) — all 5 s, 640×360 | LDB and RA GOP32, same targets |
| E7 | Encoder presets | CTC vs `+reduced_runtime1.cfg` vs `+reduced_runtime3.cfg` (official VTM add-ons) | RA GOP32, Ducks 10 s, same targets |
| X1 | Fixed-QP cross-check | QP 22/27/32/37/42 | LDB and RA GOP32, Ducks 5 s; compared with RC runs on the identical 5 s input |

Runs used by several groups are executed once (`groups` column of the manifest).

## 5. Per-run procedure (scripts/run_matrix.py)

1. Encode with EncoderApp under `/usr/bin/time -l` → bitstream, encoder reconstruction, log, wall/user/sys/max-RSS.
2. Decode the bitstream independently with DecoderApp under `/usr/bin/time -l` → decoded YUV, log.
3. Validation (all must hold, else the run is INVALID and excluded):
   decoder exit code 0; decoded file size = frames × frame size; every picture's MD5 SEI hash reported `(OK)`;
   encoder reconstruction byte-identical to decoder output (`filecmp`); encoder and decoder picture counts = frames requested.
4. Independent PSNR: original source vs **decoder output** (never the encoder reconstruction), 8-bit, all three planes at
   their native 4:2:0 sizes.
5. NAL-unit parse of the bitstream (own Annex B parser, H.266 Table 5 types).
6. Everything is written to `result.json`; only then is the run counted.

A matching MD5 hash proves the decoder reproduces the encoder's reconstruction exactly. It does **not** mean the coding
is lossless: the reconstruction differs from the source, which is exactly what PSNR measures.

## 6. Metric definitions

| Metric | Definition |
|---|---|
| Actual bitrate (kbps) | bitstream file bytes × 8 / (frames / fps) / 1000. Includes parameter sets and the MD5 hash SEI. |
| Video-payload bitrate (kbps) | as above but excluding the suffix-SEI (hash) NAL units and their start codes. Equals VTM's printed bitrate (verified). |
| Rate-control error (%) | 100 × (actual / target − 1) |
| Bitstream size | bytes and MB (10^6 bytes) of `bitstream.bin` |
| Y/U/V-PSNR (dB) | per frame 10·log10(255² / MSE) on 8-bit planes; sequence value = **mean of per-frame PSNR** (same convention as VTM and JVET CTC). The aggregate-MSE variant (PSNR of the MSE pooled over all frames) is also stored (`psnr_*_agg`). |
| YUV-PSNR (dB) | PSNR of the 4:1:1 sample-weighted MSE (Y counts 4×, U and V 1× each for 4:2:0), pooled over the sequence — identical weighting to VTM `calculateCombinedValues`. The JVET (6·Y+U+V)/8 weighted average is stored as `psnr_yuv_ctc611`. |
| Compression ratio | raw 8-bit 4:2:0 size (W·H·1.5·frames bytes) / bitstream bytes |
| Bits per pixel | bitstream bits / (W·H·frames) |
| Encoding / decoding time | wall-clock and CPU (user+sys) of the process from `/usr/bin/time -l` |
| BD-rate / BD-PSNR | Bjøntegaard delta, PCHIP interpolation over the overlapping range (derived, `bd_rate_results.csv`) |

Independent PSNR differs from VTM's printed PSNR because VTM measures at the 10-bit internal depth before the output
is rounded to 8 bits; the independent 8-bit value is the reported one. Measured over the 107 non-Sintel runs: at most
0.072 dB where VTM's PSNR is below 40 dB, up to 0.38 dB for Old Town Cross at 47 dB, where the rounding error (variance
≈1/12 in 8-bit units) is comparable to the coding error; this rounding model explains the difference to within 0.06 dB
in every run (scripts/final_validation.py).

## 7. Timing conditions

Four runs execute concurrently (VTM is single-threaded) on an Apple M1 (4 performance + 4 efficiency cores) with
`caffeinate -i` preventing sleep. macOS cannot pin processes to core types, and an unrelated background process
used ~2 cores during the study, so CPU time (user+sys) is the primary complexity metric; wall-clock time is reported
but is subject to scheduling noise. Times are compared only between runs of the same batch.
