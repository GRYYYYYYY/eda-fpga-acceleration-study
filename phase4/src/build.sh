#!/usr/bin/env bash
set -eu
# Arguments are an extracted matching KLayout source, extracted pybind11 wheel, and a NEW output.
src=$(realpath "$1")/src
binding=$(realpath "$2")/pybind11/include
dst=$(realpath -m "$3")
mkdir "$dst"
lib=$(realpath "${KLAYOUT_LIB:-source_analysis/repos/klayout-python/klayout}")
python3 - "$src/db/db/dbRegionCheckUtils.cc" "$dst/shield.inc" <<'PY'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
Path(sys.argv[2]).write_text(s[s.index('static inline bool shields ('):s.index('\nvoid\nEdge2EdgeCheckBase::finish')])
PY
g++ -std=c++17 -O3 -DNDEBUG -fPIC -shared -I"$binding" -I"$(python3 -c 'import sysconfig; print(sysconfig.get_path("include"))')" -I"$src/db/db" -I"$src/tl/tl" -I"$src/gsi/gsi" -I"$dst" phase4/src/ledger.cpp "$lib"/lib_db.*.so "$lib"/lib_tl.*.so -Wl,-rpath,"$lib" -o "$dst/ledger.so"
sha256sum "$dst"/{shield.inc,ledger.so} > "$dst/hashes"
