#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/site.sh"
export PYTHONPATH="$STUDY/source_analysis/repos/klayout-python"
out=$(realpath -m "$1")
mkdir "$out"
for design in aes ibex; do
    digest=$(python3 -c 'import json,sys; print(json.loads(open(sys.argv[1]).read().splitlines()[-1])["sha256"])' "$STUDY/profiling/raw_results/edit01/$design.jsonl")
    for workers in 0 1 4 16; do
        last=$((31+workers))
        if [[ $workers == 0 ]]; then last=32; fi
        for r in 0 1 2 3; do
            /usr/bin/time -f '%e %U %S %P %M' -o "$out/$design-$workers-$r.usage" taskset -c "32-$last" python3 "$STUDY/profiling/scripts/parallel_spacing.py" "$STUDY/profiling/raw_results/layout03/$design.gds" 500 "$workers" "$digest" >"$out/$design-$workers-$r.json"
        done
    done
done
