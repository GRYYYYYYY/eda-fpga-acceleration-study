#!/usr/bin/env bash
set -eu
cd "$(git rev-parse --show-toplevel)"
source profiling/scripts/site.sh
export PHASE6="$PWD/phase6" PYTHONPATH="${P6_PY:-/tmp/phase5-py/pkg}" OPENBLAS_NUM_THREADS=1
export DESIGN="$1" RUN="${P6_RUN:-/tmp/p6-runs}/tool-$1"
if [[ "${P6_CONNECT:-0}" == 1 ]];then export RUN="$RUN-connected";fi
bin="$OR_BIN"
if [[ "${P6_TOOL_LIVE:-0}" == 1 ]]; then
    export RUN="$RUN-live" LD_PRELOAD="${P6_BUILD:-/tmp/p6-final}/bridge.so"
    bin="${P6_BUILD:-/tmp/p6-final}/openroad"
fi
mkdir -p "$RUN"
"$bin" -no_init -threads 1 -python -exit "$PHASE6/src/generated.py" >"$RUN/log" 2>&1
