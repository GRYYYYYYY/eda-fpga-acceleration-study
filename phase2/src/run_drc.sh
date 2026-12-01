#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dst=$(realpath -m "$1")
mkdir "$dst"
export PYTHONPATH="$STUDY/source_analysis/repos/klayout-python"
export PYTHONHASHSEED=0
pids=()
i=0
for f in "$STUDY"/phase2/inputs/layout01/*.json; do
  (
    name=$(basename "$f" .json)
    for pair in full:1 grid:1 rtree:1 grid:4 local:1 tiled:4; do
      arm=${pair%:*}; n=${pair#*:}
      taskset -c "$((8+4*i))-$((11+4*i))" python3 "$STUDY/phase2/src/bench.py" "$f" "$arm" "$n" "$dst/$name-$arm-$n.jsonl" 2>"$dst/$name-$arm-$n.log" || echo "$name $pair failed" >&2
    done
  ) &
  pids+=($!)
  i=$((i+1))
done
for pid in "${pids[@]}"; do wait "$pid"; done
