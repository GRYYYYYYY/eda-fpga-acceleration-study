#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dst=$(realpath -m "$1");mkdir "$dst"
export PYTHONPATH="$STUDY/source_analysis/repos/klayout-python" PYTHONHASHSEED=0 RULE_SET=asap
sha256sum "$STUDY"/phase2/src/{engine,index,geometry}.py >"$dst/implementation.sha256"
(cd "$dst" && "$OR_BIN" -no_init -threads 1 -exit "$STUDY/phase2/src/asap.tcl" >export.log 2>&1)
python3 "$STUDY/phase2/src/asap.py" "$dst/input" "$dst/placements.txt"
for kind in window die; do
 (
  for arm in full certified delta; do
   taskset -c "$([[ $kind == die ]] && echo 31 || echo 30)" python3 "$STUDY/phase2/src/bench.py" "$dst/input/$kind.json" "$arm" 1 "$dst/$kind-$arm.jsonl" 2>"$dst/$kind-$arm.log"
  done
 ) &
done
wait
