"""Compare negative-result markers, and expose geometry distributions on the out-of-regime controls."""

import hashlib, csv, os, re
from pathlib import Path
from trials import seconds

phase = Path("phase8")
run = Path(os.getenv("P8_RUN", "/tmp/p8-run"))
with (phase / "results/disconnected-controls.csv").open("w") as f:
    w = csv.writer(f)
    w.writerow(
        "layout net mode construct_s geometric_nodes shapes connections code markers_sha256 stock_match".split()
    )
    for parent in [run / "mixed", *sorted((run / "caravel").iterdir())]:
        for mode in sorted(p for p in parent.iterdir() if p.is_dir()):
            log = (mode / "stdout").read_text()

            def number(key):
                return int(re.search(r"^Total " + key + r": (\d+)", log, re.M)[1])

            def digest(folder):
                return hashlib.sha256((folder / "errors.rpt").read_bytes()).hexdigest()

            assert "[ERROR PSM-0069]" in log
            ref = digest(parent / "stock")
            value = digest(mode)
            assert ref == value, (parent, mode)
            w.writerow(
                [
                    parent.parent.name if parent.name != "mixed" else "mixed-Ariane",
                    parent.name if parent.name != "mixed" else "VDD",
                    mode.name,
                    seconds(log, "Construct"),
                    number("nodes"),
                    number("shapes"),
                    number("connections"),
                    "PSM-0069",
                    value,
                    ref == value,
                ]
            )
with (phase / "results/supplemental-incidence.csv").open("w") as f:
    w = csv.writer(f)
    w.writerow(
        "design layer nodes shapes memberships max_row sum_squared_lengths candidates shared_nodes retired_memberships retained_bytes".split()
    )
    for log in [
        *sorted(run.glob("oracle/legacy-*/base/csr-cert/stdout")),
        run / "mixed/audit/stdout",
        run / "caravel/vccd/audit/stdout",
        run / "caravel/vccd2/audit/stdout",
    ]:
        s = log.read_text().replace("\\nP8_", "\nP8_")
        names = re.findall(r"^Shapes on (\w+):", s, re.M)
        size = {
            int(k): list(map(int, v))
            for k, *v in re.findall(r"P8_CAPACITY (\d+) (\d+) (\d+) (\d+)", s)
        }
        dead = {int(k): int(v) for k, v in re.findall(r"P8_RETIRED (\d+) (\d+)", s)}
        rows = re.findall(r"P8_LAYER (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)", s)
        design = log.parents[2].name if "oracle" in log.parts else log.parents[1].name
        for name, entry in zip(names, rows, strict=True):
            k, n, ss, h, longest, squares, _ = map(int, entry)
            bytes_, scanned, shared = size[k]
            w.writerow(
                [
                    design,
                    name,
                    n,
                    ss,
                    h,
                    longest,
                    squares,
                    scanned,
                    shared,
                    dead.get(k, 0),
                    bytes_,
                ]
            )
