#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
export PHASE6="$PWD/phase6" PYTHONPATH="${P6_PY:-/tmp/phase5-py/pkg}" OPENBLAS_NUM_THREADS=1
for design in gcd aes;do for mode in oracle live;do
 export DESIGN="$design" TOPO_MODE="$mode" RUN="${P6_RUN:-/tmp/p6-runs}/topo-$design-$mode"
 mkdir -p "$RUN"
 if [[ "$mode" == live ]];then
  build="${P6_BUILD:-/tmp/p6-final}"
  LD_PRELOAD="$build/bridge.so" "$build/openroad" -no_init -threads 1 -python -exit "$PHASE6/src/topology.py" >"$RUN/log" 2>&1
 else
  "$OR_BIN" -no_init -threads 1 -python -exit "$PHASE6/src/topology.py" >"$RUN/log" 2>&1
 fi
done;done
