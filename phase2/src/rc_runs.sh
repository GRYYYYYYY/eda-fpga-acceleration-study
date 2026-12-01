#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dst=$(realpath -m "$1"); mkdir "$dst"
for def in "${ROUTE_DIR:-$STUDY/phase2/inputs/route01}"/*.def; do
 export DESIGN=$def
 for rep in 1 2; do
  dir=$dst/$(basename "$def" .def)-$rep
  mkdir "$dir"
  (cd "$dir" && taskset -c 5 "$OR_BIN" -no_init -threads 1 -exit "$STUDY/phase2/src/extract.tcl" >stdout 2>&1)
 done
done
