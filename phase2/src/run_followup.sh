#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dest=$(realpath -m "$1"); mkdir "$dest"
export PYTHONPATH="$STUDY/source_analysis/repos/klayout-python" PYTHONHASHSEED=0
i=0
for f in "$STUDY"/phase2/inputs/layout01/*.json "$STUDY"/phase2/inputs/real01/*.json; do
 (
   name=$(basename "$f" .json)
   RULE_SET=tech
   if [[ "$name" == router* ]]; then RULE_SET=nangate; fi
   export RULE_SET
   for pair in full:1 delta:1 delta:4 grid:1 rtree:1; do
     arm=${pair%:*}; n=${pair#*:}
     taskset -c "$((32+4*i))-$((35+4*i))" python3 "$STUDY/phase2/src/bench.py" "$f" "$arm" "$n" "$dest/$name-$arm-$n.jsonl" 2>"$dest/$name-$arm-$n.log" || echo "$name $pair failed" >&2
   done
 ) &
 i=$((i+1))
done
wait
