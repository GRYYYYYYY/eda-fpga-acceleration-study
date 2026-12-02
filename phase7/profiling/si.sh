#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
export PYTHONPATH="${P7_PY:-/tmp/phase5-py/pkg}" OPENBLAS_NUM_THREADS=1
export SPICE="${SPICE:-/tmp/p7-spice/usr/bin/ngspice}" LD_LIBRARY_PATH="/tmp/p7-spice/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
/usr/bin/time -v taskset -c 16-19 python3 phase7/profiling/si.py
