#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
for DESIGN in gcd i2c;do
 export DESIGN WINDOWS="${P7_RUN:-/tmp/p7-runs}/windows-$DESIGN";mkdir -p "$WINDOWS"
 /usr/bin/time -v -o "$WINDOWS/usage" "$OR_SRC/build-cpu-20260909/src/sta/sta" -no_init -exit phase7/profiling/windows.tcl >"$WINDOWS/stdout" 2>&1
done
