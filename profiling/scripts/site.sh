# Source from bash. Each variable can be supplied for a different installation.
STUDY=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
SHARED=${SHARED:-/inspire/hdd/global_user/guoruiyuan-253208540291}
ORFS=${ORFS:-$SHARED/ICLR2026/tools/OpenROAD-flow-scripts}
OR_SRC=${OR_SRC:-$ORFS/tools/OpenROAD}
OR_BIN=${OR_BIN:-$OR_SRC/build-cpu-20260909/bin/openroad}
LAYOUTS=${LAYOUTS:-$SHARED/ICLR2026/workspaces/test-v1/opensource_release/checks/sanitized-release/original-odb/sta}
VTR=${VTR:-$STUDY/../../FPGA_Acc/projects/tileplace/third_party/vtr-verilog-to-routing-8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07}
export STUDY SHARED ORFS OR_SRC OR_BIN LAYOUTS VTR QT_QPA_PLATFORM=offscreen OMP_NUM_THREADS=1
ulimit -c 0
