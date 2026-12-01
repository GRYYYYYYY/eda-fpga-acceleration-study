#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/site.sh"
out=$(realpath -m "$1")
mkdir "$out"
export PYTHONPATH="$STUDY/source_analysis/repos/klayout-python"
for CASE in aes ibex; do
    export CASE
    mkdir "$out/$CASE"
    (cd "$out/$CASE"
     taskset -c 10 "$OR_BIN" -no_init -threads 1 -exit "$STUDY/profiling/scripts/instances.tcl" >export.log
     /usr/bin/time -f '%e %U %S %P %M' -o usage taskset -c 10 python3 "$STUDY/profiling/scripts/hierarchy.py" "$ORFS/flow/platforms/sky130hs/gds/sky130_fd_sc_hs.gds" "$STUDY/profiling/raw_results/native02/rcx-$CASE-export-0/boxes.tsv" instances.tsv >observations.jsonl)
done
