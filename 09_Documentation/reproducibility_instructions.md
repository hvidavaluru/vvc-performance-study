# Reproducibility Instructions

All paths are relative to `VVC_Final_Project/` unless absolute. Tested on macOS 26.6.2 / Apple M1.

## 1. Build VTM 24.0 (only if not already built)

```bash
git clone https://vcgit.hhi.fraunhofer.de/jvet/VVCSoftware_VTM.git ~/VVC_Project/software/VVCSoftware_VTM
cd ~/VVC_Project/software/VVCSoftware_VTM
git checkout VTM-24.0            # commit ca331de230f27e0489df9d2fa6c006e2dcd2ed89
mkdir -p build && cd build
cmake .. -G Ninja -DCMAKE_BUILD_TYPE=Release
ninja EncoderApp DecoderApp      # -> bin/ninja/clang-21.0/arm64/release/
```
Binary paths are set in `scripts/vvc_lib.py` (`BIN`). Adjust if your compiler directory differs.

## 2. Python environment

```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install python-docx python-pptx pypdf   # numpy, scipy, matplotlib from the base install
```
Analysis scripts need only numpy/scipy/matplotlib; python-docx/python-pptx are used for the report and slides.

## 3. Dataset

```bash
# Ducks Take Off: master Y4M expected at ~/VVC_Project/sequences/ducks_take_off_1080p50.y4m
#   (https://media.xiph.org/video/derf/y4m/ducks_take_off_1080p50.y4m) and its raw extraction
#   ~/VVC_Project/sequences/ducks_take_off_1080p50_8bit_420.yuv
bash 02_Dataset/preprocessing_scripts/make_ducks_variants.sh          # 360p/720p, 50/25 fps
bash 02_Dataset/preprocessing_scripts/fetch_xiph_content.sh 500 240   # range downloads + 360p conversion
python3 02_Dataset/preprocessing_scripts/dataset_metadata.py          # verifies sizes, writes metadata + SI/TI
```

## 4. Experiments

```bash
python3 scripts/make_manifest.py                 # writes 03_Configurations/experiment_manifest.csv
bash scripts/launch_matrix.sh                    # runs all pending runs, 4 in parallel, resumable
#   subsets: bash scripts/launch_matrix.sh --groups E1_config_bitrate
#            bash scripts/launch_matrix.sh --only <run_id>,<run_id>
```
A run is complete when `04_Experiments/<CONFIG>/<run_id>/result.json` exists with `validation_status: VALID`.
Each run folder contains the exact encoder and decoder command lines (`cmd_encoder.txt`, `cmd_decoder.txt`).
Rerunning the launcher skips valid runs.

## 5. Analysis

```bash
A=06_Analysis/analysis_scripts
python3 $A/collect_results.py                    # 05_Results/*.csv
python3 $A/plots.py                              # 06_Analysis/plots/*.png|pdf + *_data.csv + figure_index.csv
python3 $A/nal_analysis.py 2000                  # 06_Analysis/nal_analysis/
python3 $A/packetize.py 06_Analysis/packetization_analysis/packetization_results.csv <run dirs...>
python3 $A/gop_diagrams.py 06_Analysis/plots/gop AI=<dir> LDP=<dir> LDB=<dir> RA_GOP16=<dir> RA_GOP32=<dir>
python3 $A/visuals.py frames 1000 124            # side-by-side frame comparison
python3 $A/visuals.py video 1000 AI LDB RA_GOP32 # 10 s preview video (viewing only)
```
`06_Analysis/analysis_scripts/run_all_analysis.sh` runs the whole chain in the right order.

## 6. Expected run time

About 286 CPU-hours (≈ 70 h wall-clock with 4 parallel jobs) on an Apple M1 for the 117-run matrix. 640×360 encoding
takes ~25–55 CPU-s per picture depending on configuration and bitrate; 1080p is roughly 9× slower per picture.
