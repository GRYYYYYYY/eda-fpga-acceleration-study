#!/usr/bin/env bash
set -eu
model="${P7_PDK:-/tmp/p7-pdk}"
cell="${P7_INV:-/tmp/p7-device/inv.spice}"
if [[ ! -d "$model/.git" ]]; then git clone --filter=blob:none --sparse https://github.com/google/skywater-pdk-libs-sky130_fd_pr.git "$model";fi
git -C "$model" sparse-checkout set cells/nfet_01v8 cells/pfet_01v8_hvt
git -C "$model" checkout --detach f62031a1be9aefe902d6d54cddd6f59b57627436
mkdir -p "$(dirname "$cell")"
curl -fsSL 'https://raw.githubusercontent.com/google/skywater-pdk-libs-sky130_fd_sc_hd/ac7fb61f06e6470b94e8afdf7c25268f62fbd7b1/cells/inv/sky130_fd_sc_hd__inv_1.spice' -o "$cell"
