#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dst=$(realpath -m "$1");mkdir "$dst"
export PYTHONPATH="$STUDY/source_analysis/repos/klayout-python" PYTHONHASHSEED=0
i=0
for f in "$STUDY"/phase2/inputs/layout01/{aes-36000,ibex-36000,stress}.json "$STUDY"/phase2/inputs/real02/router-gcd.json; do
 (
   name=$(basename "$f" .json); export RULE_SET=tech
   if [[ "$name" == router* ]]; then export RULE_SET=nangate;fi
   for seed in 23 7 1;do
     for arm in delta shards full;do
       taskset -c "$((8+4*i))-$((11+4*i))" python3 "$STUDY/phase2/src/sequence.py" "$f" "$arm" "$seed" "$dst/$name-$arm-$seed.jsonl" 2>"$dst/$name-$arm-$seed.log" || echo "$name $arm $seed failed" >&2
     done
   done
 ) &
 i=$((i+1))
done
wait
