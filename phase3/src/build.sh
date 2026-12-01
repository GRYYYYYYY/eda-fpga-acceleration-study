#!/usr/bin/env bash
set -eu
dst=$1
mkdir "$dst"
g++ -std=c++17 -O3 -DNDEBUG -fPIC -shared -I"$(python3 -c 'import sysconfig; print(sysconfig.get_path("include"))')" "$(dirname "$0")/scan.cpp" -o "$dst/p3scan.so"
g++ --version > "$dst/compiler.txt"
sha256sum "$dst/p3scan.so" > "$dst/build.sha256"
