#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
run=${P7_RUN:-/tmp/p7-runs}
for DESIGN in macro asap7;do
 for rep in oracle 1 2 3;do
  if [[ $DESIGN == macro && $rep != oracle ]];then continue;fi
  for P7_MODE in stock native flatline;do for P7_WORKERS in 1 4;do
   (export DESIGN P7_MODE P7_WORKERS
    if [[ $rep == oracle ]];then export DUMP=1;fi
    dir="$run/holdout-$DESIGN-$P7_MODE-$P7_WORKERS-$rep";mkdir -p "$dir";cd "$dir"
    bin="$OR_BIN";if [[ "$P7_MODE" != stock ]];then bin="${P7_BUILD:-/tmp/p7-extended}/openroad";fi
    /usr/bin/time -f '%e %U %S %P %M' -o usage taskset -c 80-83 "$bin" -no_init -threads "$P7_WORKERS" -exit "$STUDY/phase7/profiling/holdout.tcl" >stdout 2>&1)
  done;done
 done
done
