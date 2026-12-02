import csv, os, re, statistics as st, json
from pathlib import Path
from summarize import root, save, compare

parity = []
metrics = []
pairs = []
for design in ["gcd", "aes", "sky-aes", "sky-ibex"]:
    for i in range(1, 9):
        paths = [root / f"pdn-{design}-{mode}-4-pair{i}-0" for mode in ["stock", "flatline"]]
        compare(paths[1], paths[0], ["em.rpt"], parity)
        data = [
            (
                float(p.joinpath("usage").read_text().split()[0]),
                int(re.search("STAGE analyze (\\d+)", p.joinpath("stdout").read_text())[1]) / 1e6,
            )
            for p in paths
        ]
        pairs.append(
            dict(
                design=design,
                pair=i,
                first="stock" if i % 2 else "flatline",
                stock_wall=data[0][0],
                flatline_wall=data[1][0],
                stock_command=data[0][1],
                flatline_command=data[1][1],
                saved_s=data[0][1] - data[1][1],
                ratio=data[0][1] / data[1][1],
            )
        )
for p in sorted(root.glob("holdout-*")):
    _, design, mode, t, rep = p.name.split("-")
    s = (p / "stdout").read_text()
    ref = root / f"holdout-{design}-stock-1-oracle"
    if rep == "oracle":
        files = (
            ["disconnected.rpt"]
            if design == "macro"
            else ["psm_nodes.txt", "psm_G.txt", "psm_J.txt", "psm_V.txt", "em.rpt"]
        )
        compare(p, ref, files, parity)
        if design == "macro":
            assert "CHECK 1 PSM-0069" in s
    if design == "asap7":
        time = re.search(r"Construct: ([.\d]+) sec", s)
        duration = re.search(r"STAGE analyze (\d+)", s)
        metrics.append(
            dict(
                design=design,
                mode=mode,
                workers=t,
                rep=rep,
                construct_s=float(time[1]),
                analyze_s=int(duration[1]) / 1e6,
                process_s=float((p / "usage").read_text().split()[0]),
            )
        )
save("paired.csv", pairs)
save("holdout.csv", metrics)
save("additional-parity.csv", parity)
assert all(r["match"] for r in parity), [r for r in parity if not r["match"]][:2]
