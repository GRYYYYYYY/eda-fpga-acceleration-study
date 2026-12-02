"""Illustrative PCIe floors. Byte widths are architecture assumptions, not native ABI."""

import csv, os, re
from pathlib import Path

r = Path(os.environ.get("P7_RUN", "/tmp/p7-runs"))
with Path(__file__).with_name("traffic.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        [
            "design",
            "shape_rows",
            "initial_nodes",
            "premerge_hits",
            "retired_hits",
            "H2D_bytes",
            "D2H_bytes",
            "index_bytes",
            "PCIe_floor_ms_at_12GBps",
        ]
    )
    for design in ["gcd", "aes", "sky-aes", "sky-ibex", "asap7"]:
        p = r / (
            f"pdn-{design}-flatline-4-oracle-0"
            if design != "asap7"
            else "holdout-asap7-flatline-4-oracle"
        )
        shapes, hits, retired, *_ = map(
            int, re.search(r"P7_INCIDENCE (.*)", (p / "stdout").read_text())[1].split()
        )
        with (p / "psm_intital_nodes.txt").open() as nodes:
            count = sum(1 for _ in nodes)
        h2d = 24 * shapes + 16 * count
        d2h = 8 * (hits - retired)
        storage = 4 * (shapes + 1 + hits)
        w.writerow([design, shapes, count, hits, retired, h2d, d2h, storage, (h2d + d2h) / 12e6])
