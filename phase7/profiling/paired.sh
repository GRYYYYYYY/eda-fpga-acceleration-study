#!/usr/bin/env bash
set -eu
export P7_BUILD=${P7_BUILD:-/tmp/p7-extended} P7_QUIET=1
pairs(){
 export P7_CPUS="$2"
 for k in 1 2 3 4 5 6 7 8;do
  modes='stock flatline'
  if ((k%2==0));then modes='flatline stock';fi
  for m in $modes;do bash phase7/profiling/run.sh pdn "$1" "$m" 4 "pair$k";done
 done
}
pids=()
for spec in 'gcd 0-3' 'aes 4-7' 'sky-aes 8-11' 'sky-ibex 12-15';do pairs $spec & pids+=("$!");done
for p in "${pids[@]}";do wait "$p";done
