#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/site.sh"
build=$(realpath -m "$1")
result=$(realpath -m "$2")
mkdir "$result"
python3 "$STUDY/profiling/scripts/rc_stages.py" "$build" >"$result/build.log" 2>&1
export OR_BIN="$build/openroad"
bash "$STUDY/profiling/scripts/run_native.sh" "$result/runs" rcx:gcd:bench rcx:aes:bench rcx:ibex:bench
for CASE in gcd aes ibex; do
    for r in 0 1 2 3; do
        dir="$result/runs/rcx-$CASE-bench-$r"
        sed -E '/^\*(DATE|VERSION)/d' "$dir/result.spef" | sha256sum >"$dir/digest"
        sed -E '/^\*(DATE|VERSION)/d' "$STUDY/profiling/raw_results/native02/rcx-$CASE-bench-1/result.spef" | sha256sum | cmp "$dir/digest" -
    done
done
