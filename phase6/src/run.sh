#!/usr/bin/env bash
set -eu
cd "$(git rev-parse --show-toplevel)"
source profiling/scripts/site.sh
export PHASE6="$PWD/phase6" PYTHONPATH="${P6_PY:-/tmp/phase5-py/pkg}" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export MODE="$1" DESIGN="$2" RUN="${P6_RUN:-/tmp/p6-runs}/$1-$2${3:-}"
bin="$OR_BIN"
if [[ "$MODE" != oracle && "$MODE" != native ]]; then
    bin="${P6_BUILD:-/tmp/p6-final}/openroad"
    export LD_PRELOAD="${P6_BUILD:-/tmp/p6-final}/bridge.so"
fi
mkdir -p "$RUN"
"$bin" -no_init -threads 1 -python -exit "$PHASE6/src/run.py" >"$RUN/log" 2>&1
