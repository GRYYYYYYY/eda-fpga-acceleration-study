#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../../profiling/scripts/site.sh"
out=$(realpath -m "${1:?output directory}")
iv=${IV_PREFIX:-/usr}
ivlib=$iv/lib/x86_64-linux-gnu/ivl
examples=$OR_SRC/src/sta/examples
mkdir -p "$out"
cd "$out"
"$iv/bin/iverilog" -B "$ivlib" -I "$examples" -o gcd.vvp "$examples/gcd_tb.v"
for i in 1 2 3; do
    /usr/bin/time -f '%e %U %S %P %M' -o "vvp-$i.usage" "$iv/bin/vvp" -M "$ivlib" -v gcd.vvp >"vvp-$i.log" 2>&1
done
sha256sum gcd_sky130hd.vcd >vcd.sha256
gzip -c gcd_sky130hd.vcd >gcd.vcd.gz
