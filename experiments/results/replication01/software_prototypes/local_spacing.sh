#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../profiling/scripts/site.sh"
out=$(realpath -m "$1")
mkdir "$out"
export PYTHONPATH="$STUDY/source_analysis/repos/klayout-python"
for design in gcd aes ibex; do
    gap=500
    if [[ $design = gcd ]]; then gap=1000; fi
    /usr/bin/time -f '%e %U %S %P %M' -o "$out/$design.usage" taskset -c 11 python3 "$STUDY/software_prototypes/source/local_spacing.py" "$STUDY/profiling/raw_results/native02/rcx-$design-export-0/boxes.tsv" "$gap" >"$out/$design.jsonl"
done
