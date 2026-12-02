#!/usr/bin/env bash
set -eu
lib="${P6_SUITE:-/tmp/p6-suite}/usr/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$lib:$lib/blas:$lib/lapack:${LD_LIBRARY_PATH:-}"
export P6_BUILD="${P6_BUILD:-/tmp/p6-checked}"
lane(){
    local mode="$1" cpus="$2" threads="$3"
    for d in gcd aes; do
        for k in 1 4 16 32;do
          P6_COLD=1 P6_STEPS=2 P6_QCOUNT="$k" SCAN_THREADS="$threads" taskset -c "$cpus" bash phase6/src/run.sh "$mode" "$d" "cold$k" || return
        done
    done
}
lane stock 76 1 & a=$!
lane indexed 78 1 & b=$!
lane checked 80-83 4 & c=$!
lane chol 84-87 4 & d=$!
defer(){
 for design in gcd aes;do for k in 1 4;do
  P6_DEFER=1 P6_QCOUNT="$k" taskset -c 88 bash phase6/src/run.sh stock "$design" "defer$k" || return
 done;done
}
defer & e=$!
rc=0
for pid in "$a" "$b" "$c" "$d" "$e";do wait "$pid" || rc=1;done
exit "$rc"
