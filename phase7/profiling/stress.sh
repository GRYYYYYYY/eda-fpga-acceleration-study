#!/usr/bin/env bash
set -eu
# One CPU group per repeat and worker count, with equivalent affinity for all modes.
pids=()
for rep in 1 2 3;do for t in 1 4;do
 c=$((40+8*(rep-1)+4*(t==4)))
 (
 export P7_CPUS="$c-$((c+3))"
 for m in stock native packed;do bash phase7/profiling/run.sh route aes "$m" "$t" "$rep" .85;done
 ) & pids+=("$!")
done;done
for p in "${pids[@]}";do wait "$p";done
