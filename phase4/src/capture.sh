#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
out=$(realpath -m "$1")
mkdir "$out"
cd "$out"
export DESIGN=$2
plat=$ORFS/flow/platforms/nangate45
lib=$plat/lib/NangateOpenCellLibrary_typical.lib
rtl=$ORFS/flow/designs/src
ys=$SHARED/ICLR2026/tools/yosys-install-20260909/bin/yosys
case "$DESIGN" in
  fifo1) files=("$rtl"/fifo/{fifo1,fifomem,rptr_empty,sync_r2w,sync_w2r,wptr_full}.v);inc=$rtl/fifo;;
  eth_miim) files=("$rtl"/ethmac/{eth_miim,eth_shiftreg,eth_clockgen,eth_outputcontrol}.v);inc=$rtl/ethmac;;
  *) exit 2;;
esac
sha256sum "${files[@]}" "$lib" "$plat"/lef/{NangateOpenCellLibrary.tech.lef,NangateOpenCellLibrary.macro.mod.lef} "$OR_BIN" "$ys" >sources.sha256
if [ -f "$inc/timescale.v" ]; then sha256sum "$inc/timescale.v" >>sources.sha256; fi
git -C "$ORFS" rev-parse HEAD >orfs.commit
git -C "$OR_SRC" rev-parse HEAD >openroad.commit
"$ys" -Q -p "read_verilog -I$inc ${files[*]}; synth -top $DESIGN -flatten; dfflibmap -liberty $lib; abc -liberty $lib; splitnets; clean; write_verilog -noattr -noexpr -nohex cells.v" >synth.log 2>&1
"$OR_BIN" -no_init -threads 1 -exit "$STUDY/phase3/src/place.tcl" >place.log 2>&1
g++ -std=c++20 -O2 -fPIC -shared -DSPDLOG_COMPILED_LIB -DNDEBUG -D_GLIBCXX_ASSERTIONS -I"$SHARED/ICLR2026/tools/openroad-deps-20260908/include" -I"$OR_SRC/src/utl/include" -I/usr/include/tcl -I"$OR_SRC/src/odb/include" "$STUDY/phase3/fixtures/uart-route01/export.cpp" -ltcl -o export.so
export PLUGIN=$out/export.so
for ITER in 0 4; do
 export ITER
 "$OR_BIN" -no_init -threads 1 -exit "$STUDY/phase3/src/route.tcl" > "$ITER.log" 2>&1
done
sha256sum {0,4}.{def,shapes} >outputs.sha256
