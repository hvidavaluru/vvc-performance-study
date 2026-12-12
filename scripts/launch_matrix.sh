#!/usr/bin/env bash
# Launch (or resume) the full experiment matrix. Already-valid runs are skipped by run_matrix.py.
# caffeinate -i prevents idle sleep for the lifetime of the run.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOG="$ROOT/05_Results/matrix_run.log"
{ echo "=== launch $(date)"; sysctl -n vm.loadavg; ps -Ao pid,pcpu,comm -r | head -6 || true; } >> "$ROOT/05_Results/machine_state.log"
nohup caffeinate -i python3 "$ROOT/scripts/run_matrix.py" "$ROOT/03_Configurations/experiment_manifest.csv" --workers 4 "$@" >> "$LOG" 2>&1 &
echo "started pid $! -> $LOG"
