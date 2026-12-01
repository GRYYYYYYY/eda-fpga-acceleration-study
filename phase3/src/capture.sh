#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../../profiling/scripts/site.sh"
work=$(realpath -m "$1")
mkdir "$work"
cd "$work"
export DESIGN=$2
src=$STUDY/phase3/src
ys=$SHARED/ICLR2026/tools/yosys-install-20260909/bin/yosys
plat=$ORFS/flow/platforms/nangate45
lib=$plat/lib/NangateOpenCellLibrary_typical.lib
files=("$ORFS"/flow/designs/src/"$DESIGN"/*.v)
sha256sum "${files[@]}" "$lib" "$plat"/lef/{NangateOpenCellLibrary.tech.lef,NangateOpenCellLibrary.macro.mod.lef} "$OR_BIN" "$ys" > sources.sha256
git -C "$ORFS" rev-parse HEAD > orfs.commit
git -C "$OR_SRC" rev-parse HEAD > openroad.commit
"$ys" -Q -p "read_verilog ${files[*]}; synth -top $DESIGN -flatten; dfflibmap -liberty $lib; abc -liberty $lib; splitnets; clean; write_verilog -noattr -noexpr -nohex cells.v" > synth.log 2>&1
"$OR_BIN" -no_init -threads 1 -exit "$src/place.tcl" > place.log 2>&1
sed -e '/if(layer!="mcon"/d' -e "s/out<<layer/out<<net->getName()<<' '<<layer/" "$STUDY/phase2/src/export.cpp" > export.cpp
g++ -std=c++20 -O2 -fPIC -shared -DSPDLOG_COMPILED_LIB -DNDEBUG -D_GLIBCXX_ASSERTIONS -I"$SHARED/ICLR2026/tools/openroad-deps-20260908/include" -I"$OR_SRC/src/utl/include" -I/usr/include/tcl -I"$OR_SRC/src/odb/include" export.cpp -ltcl -o export.so
export PLUGIN=$work/export.so
for ITER in 0 4; do
 export ITER
 "$OR_BIN" -no_init -threads 1 -exit "$src/route.tcl" > "$ITER.log" 2>&1
done
sha256sum {0,4}.{def,shapes} > outputs.sha256
