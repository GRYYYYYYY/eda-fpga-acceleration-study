"""Full rebuild after committed geometry edits, using the previous immutable edit generator."""

import json, os, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(os.environ["STUDY"]) / "phase6/src"))
from workload import Flow

flow = Flow(os.environ["DESIGN"])
flow.tcl("set_debug_level PSM timer 1")
flow.tcl("set_debug_level PSM dump 2")
root = Path.cwd()
for name, ops in [
    ("parallel", [("add", 1, "a"), ("add", 3, "b")]),
    ("shift", [("wire_move",)]),
    ("repair", [("repair",)]),
]:
    folder = root / name
    folder.mkdir(exist_ok=True)
    os.chdir(folder)
    edits = [flow.edit(*op) for op in ops]
    Path("edits.json").write_text(json.dumps(edits, indent=2))
    flow.design.getPDNSim().clearSolvers()
    t = time.perf_counter()
    try:
        flow.tcl(f"analyze_power_grid -net VDD -vsrc {flow.src} -enable_em -em_outfile em.rpt")
    except RuntimeError as exc:
        Path("failure").write_text(str(exc))
    print("EDIT_REBUILD", name, time.perf_counter() - t, flush=True)
