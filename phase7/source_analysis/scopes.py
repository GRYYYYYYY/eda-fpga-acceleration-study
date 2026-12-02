"""Instrument lexical scopes of native timers plus PDNGen's generation entry points."""

import re
from pathlib import Path


def instrument(src, out):
    files = [
        src / s
        for s in ["src/psm/src/ir_solver.cpp", "src/pdn/src/PdnGen.cc", "src/pdn/src/grid.cpp"]
    ]
    for p in [src / "src/psm/src/ir_network.cpp", *files]:
        dest = out / p.name
        s = (dest if dest.exists() else p).read_text()
        if p.suffix == ".cpp" and p.name != "grid.cpp":
            pat = r'(const utl::DebugScopedTimer\s+(\w+)\(\s*logger_,\s*utl::PSM,\s*"timer",\s*1,\s*"([^"]*)"[^;]*?\);)'
            s = re.sub(
                pat, lambda m: m[1] + "\n  AllocationScope alloc_" + m[2] + '("' + m[3] + '");', s
            )
        else:
            pat = r"(void (?:Grid|PdnGen)::(makeShapes|makeVias|writeToDb|buildGrids)\([^;{]*?\)\s*(?:const\s*)?\{)"
            s = re.sub(pat, lambda m: m[1] + '\n  AllocationScope alloc("' + m[2] + '");', s)
        dest.write_text('#include "scope.h"\n' + s)
    return files
