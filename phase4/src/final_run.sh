#!/usr/bin/env bash
set -eu
# Run both queue policies on the same physical core in alternating order.
dst=$1
suffix=$2
mkdir "$dst"
run_design(){
 local design=$1 cpu=$2
 for seed in 1 7 23; do
   local arms=(dependency frontier)
   if [[ $seed = 7 ]]; then arms=(frontier dependency); fi
   for arm in "${arms[@]}"; do
     local name=$design-$arm-$seed
     taskset -c "$cpu" python3 phase4/src/bench.py "phase4/inputs/$design$suffix.json" "$dst/$name.gz" "$arm" "$seed" --backend published >"$dst/$name.log" 2>&1 || return 1
   done
 done
}
default0=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
default1=$(python3 -c 'import os; print(max(os.sched_getaffinity(0)))')
run_design fifo1 "${FIFO_CPU:-$default0}" & a=$!
run_design eth_miim "${ETH_CPU:-$default1}" & b=$!
rc=0
wait "$a" || rc=1
wait "$b" || rc=1
exit "$rc"
