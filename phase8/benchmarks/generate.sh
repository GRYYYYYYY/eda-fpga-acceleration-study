#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
export P8_INPUT=${P8_INPUT:-/tmp/p8-input}
for DESIGN in ariane nvdla group;do
 export DESIGN
 "$OR_BIN" -no_init -exit phase8/benchmarks/generate.tcl >"phase8/logs/generate-$DESIGN.log" 2>&1 || true
done
