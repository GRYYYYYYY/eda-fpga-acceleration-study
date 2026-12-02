#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
export PHASE6="$PWD/phase6" PYTHONPATH="${P6_PY:-/tmp/phase5-py/pkg}" OPENBLAS_NUM_THREADS=1
for design in gcd aes;do
 export DESIGN="$design" RUN="${P6_RUN:-/tmp/p6-runs}/route-$design"
 mkdir -p "$RUN"
 "$OR_BIN" -no_init -threads 1 -python -exit "$PHASE6/src/routing.py" >"$RUN/log" 2>&1
done
