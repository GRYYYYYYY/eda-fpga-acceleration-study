#!/usr/bin/env bash
set -eu
export P6_BUILD="${P6_BUILD:-/tmp/p6-final}"
# Each lane replays both circuits on a disjoint CPU set on this 128-core host.
lane() {
    local cpus="$1" mode="$2" threads="$3" suffix="$4"
    shift 4
    for rep in "$@"; do
        for design in gcd aes; do
            SCAN_THREADS="$threads" taskset -c "$cpus" bash phase6/src/run.sh "$mode" "$design" "$suffix$rep" || return
        done
    done
}
lane 2 live 1 '' '' & a=$!
lane 4 indexed 1 '' 1 2 3 & b=$!
lane 6 stock 1 '' 1 2 3 & c=$!
lane 8 prepared 1 't1-' 1 2 3 & d=$!
lane 10-13 prepared 4 't4-' 1 2 3 & e=$!
lane 16 single 1 '' 1 & f=$!
lane 18 batch1 1 '' 1 & g=$!
lane 20 batch 1 '' 1 & h=$!
lane 22 native 1 '' 1 & i=$!
rc=0
for pid in "$a" "$b" "$c" "$d" "$e" "$f" "$g" "$h" "$i"; do wait "$pid" || rc=1; done
exit "$rc"
