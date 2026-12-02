#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
export P5=$STUDY/phase5
export PATH=$SHARED/Xilinx/Vivado/2022.2/bin:$PATH
out=${1:?fresh build directory}
mkdir -p "$out"
cd "$out"
for TOP in incidence_sweep rail_screen; do
    export TOP
    "$SHARED/Xilinx/Vitis_HLS/2022.2/bin/vitis_hls" -f "$P5/fpga/flow.tcl" >"$P5/logs/$TOP-hls.log" 2>&1
    mkdir -p "$P5/fpga/$TOP"
    cp "$TOP/solution/syn/report/${TOP}_csynth.rpt" "$TOP/solution/sim/report/${TOP}_cosim.rpt" "$P5/fpga/$TOP/"
done
