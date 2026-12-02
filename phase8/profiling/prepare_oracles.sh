#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
export P8_RUN=${P8_RUN:-/tmp/p8-run} P8_INPUT=${P8_INPUT:-/tmp/p8-input} P8_SHUTTLE=${P8_SHUTTLE:-/tmp/p8-shuttle}
mkdir -p "$P8_RUN/preparation"
for design in ariane nvdla group tt02 tt03;do
 (
  export DESIGN=$design
  if [[ $design == tt* ]];then
    wd="$P8_RUN/preparation/$design";mkdir -p "$wd"
    (cd "$wd";"$OR_BIN" -no_init -threads 4 -exit "$STUDY/phase8/benchmarks/shuttle.tcl" >stdout 2>&1)
    export P8_NET=vccd1 P8_ODB="$P8_SHUTTLE/$design/wrapper.odb"
  fi
  for edit in base parallel delete repair stray;do
    P8_EDIT=$edit "$OR_BIN" -no_init -threads 1 -exit -python phase8/benchmarks/physical.py >"$P8_RUN/preparation/$design-$edit.log" 2>&1
  done
 )
done
for suite in primary P8_SHUTTLES P8_LEGACY;do
 (
  if [[ $suite != primary ]];then export "$suite=1";fi
  python3 phase8/profiling/oracle.py
  P8_CERT_SERIES=1 python3 phase8/profiling/oracle.py
 )
done
python3 phase8/profiling/validate_electrical.py
python3 phase8/profiling/resistance.py
