"""Pin the implementation and locate the operations discussed in the source audit."""

import csv, hashlib, os, re, subprocess
from pathlib import Path

root = Path(__file__).parent
repos = {
    "OpenROAD": Path(os.environ["OR_SRC"]),
    "OpenSTA": Path(os.environ["OR_SRC"]) / "src/sta",
    "ORFS": Path(os.environ["ORFS"]),
    "VTR": Path(os.environ["VTR"]),
    "CUGR": Path("/tmp/p5-cugr"),
    "InstantGR": Path("/tmp/p7-instant"),
}
queries = {
    "OpenROAD": {
        "src/pdn/src/*": "makeShapes|buildGrids|writeToDb|makeVias|generateVias|makeStraps|makeGrid|makeVia|mergeShapes",
        "src/psm/src/*": "::(construct|build|generate|mergeNodes|removeNodes|connectLayerNodes|getSharedShapeNodes|cleanupNodes|connectNodes|getNodes|solve|checkOpen|checkShort|analyzePowerGrid|getResistance|writeEM)",
        "src/grt/src/**/graph2d.cpp": "Graph2D::(update|getCost|addCongested|clear)",
        "src/grt/src/**/maze.cpp": "::(getOverflow|mazeRoute|ripup)",
        "src/grt/src/GlobalRouter.cpp": "GlobalRouter::(globalRoute|update|findDirty|addDirty|setCongestion|saveGuides|writeGuides)",
        "src/drt/src/dr/*": "::(route_queue|route|addPathCost|subPathCost|addMarkerCost|searchRepair|initRegionQuery|update)\\w*\\(",
        "src/rcx/src/*": "::(couplingFlow|couplingCaps|makeNetRCsegs|writeSPEF|measureRC)",
    },
    "OpenSTA": {
        "parasitics/*": "SpefReader::|reduceToPi|makeCouplingCap",
        "dcalc/*.cc": "::(gateDelay|loadDelay|findDriver|findEffectiveCap)",
        "search/Property.cc": "arrival_min_rise|Properties::pinArrival",
        "search/Search.cc": "Search::(findArrivals|visit|enqueue)",
    },
    "ORFS": {
        "flow/scripts/*.tcl": "(^| )pdngen|^global_route|^detailed_route|^extract_parasitics|^analyze_power_grid"
    },
    "VTR": {
        "vpr/src/route/*": "^(void|float) (pathfinder_update|update_acc_cost)|pathfinder_update_cost_from_route_tree\\("
    },
    "CUGR": {
        "src/gr_db/GrRouteGrid.cpp": "GrRouteGrid::",
        "src/multi_net/*.cpp": "Scheduler::|Router::(run|route|commit)|CongestionMap::",
    },
    "InstantGR": {
        "src/*.hpp": "__global__|[bB]atch.*\\(|atomicAdd|cudaMemcpy",
        "src/main.cpp": "route|batch",
    },
}
with (root / "symbols.tsv").open("w") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["project", "revision", "path", "file_sha256", "line", "source"])
    for repo, patterns in queries.items():
        base = repos[repo]
        rev = subprocess.check_output(["git", "-C", base, "rev-parse", "HEAD"], text=True).strip()
        if repo == "VTR":
            rev = "8cb20aa5293b5ce5f6a05c88b37b38e1305d9b07 (vendored snapshot, see file hash)"
        for glob, pattern in patterns.items():
            for file in sorted(base.glob(glob)):
                if not file.is_file() or file.suffix not in {
                    ".cpp",
                    ".cc",
                    ".hpp",
                    ".h",
                    ".tcl",
                    ".tpp",
                }:
                    continue
                data = file.read_bytes()
                h = hashlib.sha256(data).hexdigest()
                for i, line in enumerate(data.decode(errors="replace").splitlines(), 1):
                    if re.search(pattern, line):
                        w.writerow([repo, rev, file.relative_to(base), h, i, line.strip()[:190]])
