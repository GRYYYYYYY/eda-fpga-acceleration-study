#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dest=$(realpath -m "$1")
mkdir "$dest"
for ITER in 1 2 4 16; do
  export ITER
  mkdir "$dest/$ITER"
  (cd "$dest/$ITER" && taskset -c 5 "$OR_BIN" -no_init -threads 1 -exit "$STUDY/phase2/src/router.tcl" >stdout 2>&1)
done
