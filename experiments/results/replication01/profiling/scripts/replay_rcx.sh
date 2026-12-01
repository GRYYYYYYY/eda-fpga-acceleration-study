#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/site.sh"
dir=$(realpath -m "$1"); mkdir "$dir"
bin=$STUDY/profiling/raw_results/instrumented01/openroad
export PROBE=$STUDY/profiling/raw_results/native02/probe.so MODE=bench FAMILY=rcx
for CASE in gcd aes ibex; do
 export CASE
 for mode in trace control fast fast control control fast fast control; do
   out=$(mktemp -d "$dir/$CASE-$mode-XXXX")
   (cd "$out"
    if [[ $mode == trace ]]; then export RC_TRACE="$out/words.bin"; fi
    if [[ $mode == fast ]]; then export RC_FAST=1; fi
    /usr/bin/time -f '%e %U %S %P %M %I %O' -o usage taskset -c 4 "$bin" -no_init -no_splash -threads 1 -exit "$STUDY/profiling/scripts/native.tcl" >stdout 2>&1
    sed -E '/^\*(DATE|VERSION)/d' result.spef |sha256sum > digest
    sed -E '/^\*(DATE|VERSION)/d' "$STUDY/profiling/raw_results/native02/rcx-$CASE-bench-1/result.spef" |sha256sum | cmp digest -
   )
 done
done
