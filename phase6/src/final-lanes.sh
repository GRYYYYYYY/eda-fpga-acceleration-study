#!/usr/bin/env bash
set -eu
export P6_BUILD="${P6_BUILD:-/tmp/p6-final}"
lib="${P6_SUITE:-/tmp/p6-suite}/usr/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$lib:$lib/blas:$lib/lapack:${LD_LIBRARY_PATH:-}"
lane() {
    local cpus="$1" mode="$2" threads="$3" suffix="$4" count="$5"
    for ((r=1;r<=count;r++)); do
        for design in gcd aes; do
            SCAN_THREADS="$threads" taskset -c "$cpus" bash phase6/src/run.sh "$mode" "$design" "final$suffix-$r" || return
        done
    done
}
jobs=()
for config in '40 indexed 1 a 3' '42 stock 1 a 3' '44 prepared 1 t1 3' '46-49 prepared 4 t4 3' '50-53 chol 4 a 3' '54 single 1 a 1' '56 batch1 1 a 1' '58 batch 1 a 1'; do
    lane $config & jobs+=("$!")
done
rc=0
for pid in "${jobs[@]}";do wait "$pid" || rc=1;done
exit "$rc"
