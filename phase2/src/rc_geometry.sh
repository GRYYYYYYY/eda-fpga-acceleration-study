#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
dst=$(realpath -m "$1"); mkdir "$dst"
code=$STUDY/phase2/src
# Retain all conductor and via subshapes with net ownership.
sed -e '/if(layer!="mcon"/d' -e "s/out<<layer/out<<net->getName()<<' '<<layer/" "$code/export.cpp" >"$dst/export.cpp"
g++ -std=c++20 -O2 -fPIC -shared -DSPDLOG_COMPILED_LIB -DNDEBUG -D_GLIBCXX_ASSERTIONS -I"$SHARED/ICLR2026/tools/openroad-deps-20260908/include" -I"$OR_SRC/src/utl/include" -I/usr/include/tcl -I"$OR_SRC/src/odb/include" "$dst/export.cpp" -ltcl -o "$dst/export.so"
export PLUGIN=$dst/export.so
for DESIGN in "${ROUTE_DIR:-$STUDY/phase2/inputs/route01}"/*.def; do
 export DESIGN OUTPUT=$dst/$(basename "$DESIGN" .def).txt
 "$OR_BIN" -no_init -no_splash -threads 1 -exit "$code/rc_geometry.tcl" >"$OUTPUT.log" 2>&1
done
