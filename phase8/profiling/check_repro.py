"""Independently compare the replay of frozen Phase 7 physical outputs."""

from pathlib import Path
import csv, hashlib, os, re, statistics

root = Path(os.getenv("P8_RUN", "/tmp/p8-run")) / "repro"
out = Path("phase8/results")
with (out / "reproduction.csv").open("w") as f:
    w = csv.writer(f)
    w.writerow(["control", "artifact", "stock_sha256", "dense_sha256"])
    for a in sorted(root.glob("*stock*")):
        if "oracle" not in a.name and a.name.startswith("pdn"):
            continue
        b = root / a.name.replace("stock", "flatline")
        for p in sorted([*a.glob("*.txt"), *a.glob("*.rpt")]):
            pair = [hashlib.sha256(t.read_bytes()).hexdigest() for t in (p, b / p.name)]
            w.writerow([a.name, p.name, *pair])
            assert pair[0] == pair[1], (a.name, p.name)
with (out / "reproduction_times.csv").open("w") as f:
    w = csv.writer(f)
    w.writerow(["mode", "round", "construct_s", "analyze_s", "process_s"])
    for mode in ("stock", "flatline"):
        for k in (1, 2, 3):
            d = root / f"pdn-aes-{mode}-4-{k}-0"
            s = (d / "stdout").read_text()
            w.writerow(
                [
                    mode,
                    k,
                    re.search(r"Construct: (\S+)", s)[1],
                    int(re.search(r"STAGE analyze (\d+)", s)[1]) / 1e6,
                    (d / "usage").read_text().split()[0],
                ]
            )


import json
from collections import defaultdict

index = defaultdict(list)
for path, (_, digest, _) in json.loads(Path("phase7/benchmarks/raw.json").read_text())[
    "files"
].items():
    index[(Path(path).name, digest)].append(path)
with (out / "reproduction-archive.csv").open("w") as f:
    w = csv.writer(f)
    w.writerow(["control", "artifact", "stock_sha256", "phase7_archived_match"])
    for row in csv.DictReader((out / "reproduction.csv").open()):
        hits = index[(row["artifact"], row["stock_sha256"])]
        assert hits, (row["control"], row["artifact"])
        w.writerow(
            [
                row["control"],
                row["artifact"],
                row["stock_sha256"],
                next((h for h in hits if "-stock" in h), hits[0]),
            ]
        )
