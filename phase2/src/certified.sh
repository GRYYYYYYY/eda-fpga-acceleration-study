#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dest=$(realpath -m "$1"); mkdir "$dest"
export PYTHONPATH="$STUDY/source_analysis/repos/klayout-python" PYTHONHASHSEED=0
i=0
for f in "$STUDY"/phase2/inputs/layout01/{stress,aes-36000,ibex-36000}.json "$STUDY"/phase2/inputs/real02/router-gcd.json; do
 (
   name=$(basename "$f" .json); export RULE_SET=tech
   if [[ "$name" == router* ]]; then export RULE_SET=nangate;fi
   for seed in 1 7 23; do
     taskset -c "$((54+i))" python3 "$STUDY/phase2/src/sequence.py" "$f" certified "$seed" "$dest/$name-certified-$seed.jsonl" 2>"$dest/$name-certified-$seed.log"
   done
 ) &
 i=$((i+1))
done
wait
