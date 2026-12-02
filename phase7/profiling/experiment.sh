#!/usr/bin/env bash
set -eu
run=phase7/profiling/run.sh
pdn(){
 export P7_CPUS="$2"
 for m in stock reverse shared fused;do DUMP=1 bash "$run" pdn "$1" "$m" 1 oracle;done
 for rep in 1 2 3;do
  modes='stock native reverse shared fused'
  if [[ "$rep" == 2 ]];then modes='fused shared reverse native stock';fi
  for mode in $modes;do
   for t in 1 4;do bash "$run" pdn "$1" "$mode" "$t" "$rep";done
  done
 done
}
route(){
 export P7_CPUS="$2"
 for a in 0 .5 .85;do
  for m in native packed;do P7_HISTORY_DUMP=1 bash "$run" route "$1" "$m" 1 oracle "$a";done
  for r in 1 2 3;do for m in stock native packed;do for t in 1 4;do bash "$run" route "$1" "$m" "$t" "$r" "$a";done;done;done
 done
}
pids=()
for spec in 'pdn gcd 0-3' 'pdn aes 4-7' 'pdn sky-aes 8-11' 'pdn sky-ibex 12-15' 'route gcd 24-27' 'route aes 28-31';do
 $spec & pids+=("$!")
done
rc=0
for p in "${pids[@]}";do wait "$p" || rc=1;done
exit "$rc"
