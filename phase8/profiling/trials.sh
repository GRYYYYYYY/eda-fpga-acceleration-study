#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
export P8_RUN=${P8_RUN:-/tmp/p8-run} P8_INPUT=${P8_INPUT:-/tmp/p8-input}
mkdir -p "$P8_RUN"
cc -std=gnu11 -O2 -shared -fPIC -I/usr/include/tcl phase7/profiling/alloc_stage.c -o "$P8_RUN/alloc_stage.so" -ldl
python3 phase8/profiling/trials.py
