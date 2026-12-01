#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dst=$(realpath -m "$1")
mkdir "$dst"
tool=$STUDY/phase2/src
g++ -std=c++20 -O2 -fPIC -shared -DSPDLOG_COMPILED_LIB -DNDEBUG -D_GLIBCXX_ASSERTIONS -I"$SHARED/ICLR2026/tools/openroad-deps-20260908/include" -I"$OR_SRC/src/utl/include" -I/usr/include/tcl -I"$OR_SRC/src/odb/include" "$tool/export.cpp" -ltcl -o "$dst/export.so"
export PLUGIN=$dst/export.so
for CASE in aes ibex; do
  export CASE OUT=$dst/$CASE
  mkdir "$OUT"
  "$OR_BIN" -no_init -no_splash -threads 1 -exit "$tool/export.tcl" >"$OUT/log" 2>&1
  gzip "$OUT/routing.txt"
done
