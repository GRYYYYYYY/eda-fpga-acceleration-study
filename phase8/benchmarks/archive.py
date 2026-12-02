"""Reuse the historical byte-preserving chunk codec with phase-local destinations."""

import argparse, importlib.util, os
from pathlib import Path

phase = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "phase7_archive", phase.parent / "phase7/benchmarks/archive.py"
)
codec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(codec)


def configure(group):
    codec.archives = phase / "results/raw" / group
    codec.manifest = phase / "benchmarks" / (group + "-manifest.json")


def stage(group):
    run = Path(os.getenv("P8_RUN", "/tmp/p8-run"))
    src = Path(os.getenv("P8_INPUT", "/tmp/p8-input"))
    dst = run.parent / ("p8-archive-" + group)
    dst.mkdir(exist_ok=True)

    def add(prefix, path):
        for f in [path] if path.is_file() else path.rglob("*"):
            if not f.is_file() or f.name in ["run.lock"]:
                continue
            target = dst / prefix / (f.name if path.is_file() else f.relative_to(path))
            target.parent.mkdir(exist_ok=True, parents=True)
            if not target.exists():
                target.symlink_to(f.resolve())

    if group == "evidence":
        add("inputs", src)
        for key in ("oracle", "mixed", "caravel", "repro", "smoke", "pilot", "failed"):
            add(key, run / key)
        add("caravel-input", Path(os.getenv("P8_CARAVEL", "/tmp/p8-caravel")))
        add("mixed-input", Path(os.getenv("P8_EXTRA", "/tmp/p8-extra")))
        platform = Path(os.environ["ORFS"]) / "flow/platforms"
        for path in [
            "sky130hd/lef/sky130_fd_sc_hd.tlef",
            "sky130hd/lef/sky130_fd_sc_hd_merged.lef",
            "sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib",
            "nangate45/grid_strategy-M1-M4-M7.tcl",
            "nangate45/lib/NangateOpenCellLibrary_typical.lib",
        ]:
            add("orfs/" + str(Path(path).parent), platform / path)
        add("native-asap7", Path(os.environ["OR_SRC"]) / "src/psm/test/asap7/setRC.tcl")
    elif group == "spice":
        add("spice", run / "spice")
    elif group == "shuttle":
        add("shuttle-input", Path(os.environ.get("P8_SHUTTLE", "/tmp/p8-shuttle")))
        add("shuttle", run / "shuttle")
        for d in ("tt02", "tt03"):
            add("oracle/" + d, run / "oracle" / d)
            for f in sorted((src / "edited").glob(d + "-*.odb")):
                add("inputs/edited", f)
        add(
            "orfs/sky130hd",
            Path(os.environ["ORFS"]) / "flow/platforms/sky130hd/setRC.tcl",
        )
    else:
        for key in ("trials", "cert-trials", "quiet", "legacy-perf", "lifetime"):
            add(key, run / key)
    return dst


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["pack", "verify", "restore"])
    parser.add_argument("group", choices=["evidence", "shuttle", "timing", "spice"])
    parser.add_argument("dest", nargs="?", type=Path)
    args = parser.parse_args()
    configure(args.group)
    if args.mode == "pack":
        codec.archives.mkdir(parents=True, exist_ok=True)
        codec.pack(stage(args.group))
    else:
        codec.verify(args.dest if args.mode == "restore" else None)
