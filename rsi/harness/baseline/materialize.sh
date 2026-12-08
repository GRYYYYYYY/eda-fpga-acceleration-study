#!/usr/bin/env bash
set -eu -o pipefail
repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
dest=$1
mkdir "$dest"
git -C "$repo" archive 25a5da2c21f9351eabf6f0b3028c9716311360f9 autoresearch/eda_research_harness | tar -x --strip-components=2 -C "$dest"
