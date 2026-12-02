#!/usr/bin/env bash
set -eu
# Extract Ubuntu's valgrind package under the supplied user-owned directory first.
val=$(realpath "$1")
dst=$(realpath -m "$2");mkdir "$dst"
export VALGRIND_LIB="$val/usr/libexec/valgrind"
export PYTHONPATH=phase4/build01:phase3/results/build03:source_analysis/repos/klayout-python
cat >"$dst/control.c" <<'C'
#include <valgrind/callgrind.h>
void start(void) { CALLGRIND_START_INSTRUMENTATION; }
void stop(void) { CALLGRIND_STOP_INSTRUMENTATION; }
C
gcc -fPIC -shared -I"$val/usr/include" "$dst/control.c" -o "$dst/control.so"
for arm in dependency frontier; do
 "$val/usr/bin/valgrind" --tool=callgrind --instr-atstart=no --cache-sim=yes --callgrind-out-file="$dst/$arm.callgrind" python3 phase4/src/profile.py phase3/fixtures/spi.json "$dst/$arm.gz" "$arm" grid 512 "$dst/control.so" >"$dst/$arm.log" 2>&1 &
done
wait
