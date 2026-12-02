#!/usr/bin/env bash
set -eu
export P6_COLD=1 P6_QCOUNT=1 P6_STEPS=3 P6_BUILD="${P6_BUILD:-/tmp/p6-checked}" SCAN_THREADS=4
lib="${P6_SUITE:-/tmp/p6-suite}/usr/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$lib:$lib/blas:$lib/lapack:${LD_LIBRARY_PATH:-}"
for d in gcd aes;do for m in stock indexed checked;do
 taskset -c 72-75 bash phase6/src/run.sh "$m" "$d" payback
done;done
