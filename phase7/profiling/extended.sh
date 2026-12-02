#!/usr/bin/env bash
set -eu
export P7_BUILD=${P7_BUILD:-/tmp/p7-extended}
run=phase7/profiling/run.sh
grid(){
 export P7_CPUS="$2"
 for t in 1 4;do
  for m in flat flatline;do DUMP=1 bash "$run" pdn "$1" "$m" "$t" oracle;done
 done
 for r in 1 2 3 4 5;do
  modes='native flat flatline'
  if ((r % 2 == 0));then modes='flatline flat native';fi
  for m in $modes;do for t in 1 4;do bash "$run" pdn "$1" "$m" "$t" "ext$r";done;done
 done
}
pids=()
for s in 'gcd 0-3' 'aes 4-7' 'sky-aes 8-11' 'sky-ibex 12-15';do grid $s & pids+=("$!");done
for s in 'gcd .85' 'aes .5';do
 read -r d a <<<"$s"
 P7_CPUS=16-19 P7_EVENTS=1 bash "$run" route "$d" native 1 events "$a"
done
status=0
for p in "${pids[@]}";do wait "$p" || status=1;done
exit "$status"
