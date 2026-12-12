#!/usr/bin/env bash
# Regenerate every analysis product from the measured run folders. Safe to run while experiments are in
# progress: missing runs are skipped and listed as pending in 06_Analysis/plots/figure_index.csv.
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
A="$ROOT/06_Analysis/analysis_scripts"
E="$ROOT/04_Experiments"
PY=python3
cd "$ROOT"
# runs that failed only the picture-count check because of the negative-QP parser bug (fixed 2026-11-16)
$PY "$ROOT/scripts/revalidate.py" "$E"/*/*/ | grep -v "^.* skip" || true
$PY "$A/collect_results.py"

# packetization: E1 runs at 2 Mbps (AI, LDB, RA GOP32) and RA GOP32 at 0.5 / 8 Mbps
PK=()
for r in AI/ducks360p50_AI_tbr2000k_f500 LDB/ducks360p50_LDB_tbr2000k_f500 RA_GOP32/ducks360p50_RA_GOP32_tbr2000k_f500 \
         RA_GOP32/ducks360p50_RA_GOP32_tbr500k_f500 RA_GOP32/ducks360p50_RA_GOP32_tbr8000k_f500; do
  [ -f "$E/$r/result.json" ] && grep -q '"VALID"' "$E/$r/result.json" && PK+=("$E/$r")
done
[ ${#PK[@]} -gt 0 ] && $PY "$A/packetize.py" "$ROOT/06_Analysis/packetization_analysis/packetization_results.csv" "${PK[@]}"

$PY "$A/plots.py"
$PY "$A/nal_analysis.py" 2000
$PY "$A/duration_prefix.py"
$PY "$A/rc_vs_fixed.py"

# GOP diagrams from the 2 Mbps E1 runs (measured coding order and reference lists)
G=()
for c in AI LDP LDB RA_GOP16 RA_GOP32; do
  d="$E/$c/ducks360p50_${c}_tbr2000k_f500"
  [ -f "$d/frames.csv" ] && G+=("$c=$d")
done
[ ${#G[@]} -gt 0 ] && $PY "$A/gop_diagrams.py" "$ROOT/06_Analysis/plots/gop" "${G[@]}" --max-poc 16

# visual comparisons (need the E1 1 Mbps runs)
if [ -f "$E/RA_GOP32/ducks360p50_RA_GOP32_tbr1000k_f500/result.json" ]; then
  $PY "$A/visuals.py" frames 1000 124 200 20 200 140
  $PY "$A/visuals.py" frames 500 124 200 20 200 140
fi
$PY "$ROOT/scripts/make_commands_doc.py"
echo "analysis done"
