#!/usr/bin/env bash
set -eu
ulimit -c 0
server=$1
model=$2
test "$(sha256sum "$model" | cut -d' ' -f1)" = 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e
children=()
trap 'kill "${children[@]}" 2>/dev/null || true' EXIT
for i in {0..6}; do
  port=$((18750+i))
  core=$((i*6))
  taskset -c "$core-$((core+3))" "$server" -m "$model" --host 127.0.0.1 --port "$port" -t 4 -tb 4 -c 4096 -np 1 >"/tmp/eda-rsi-$port.log" 2>&1 &
  children+=("$!")
done
wait
