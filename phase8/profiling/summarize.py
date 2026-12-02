"""Pair by design/worker/round. Never treat warmups, alloc replays, or failed commands as timings."""

from pathlib import Path
from collections import defaultdict
from statistics import median, stdev
import csv, re, os, math, json

base = Path("phase8/results")
run = Path(os.getenv("P8_RUN", "/tmp/p8-run"))


def read(p):
    return list(csv.DictReader(p.open()))


def store(name, rows):
    with (base / name).open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def med(rows, key):
    return median(float(r[key]) for r in rows)


def describe(vals):
    mid = median(vals)
    return mid, min(vals), max(vals), median(abs(v - mid) for v in vals), stdev(vals)


def build():
    summary = []
    quiet = []
    layers = []
    stat = []
    for d in ["ariane", "nvdla", "group", "tt02", "tt03"]:
        phy = json.loads((base / f"physical-{d}.json").read_text())
        dist = (
            (run / f"oracle/{d}/base/csr-cert/stdout")
            .read_text()
            .replace("\\nP8_", "\nP8_")
        )
        layer_names = re.findall(r"^Shapes on (\w+):", dist, re.M)
        dead = {int(k): int(v) for k, v in re.findall(r"P8_RETIRED (\d+) (\d+)", dist)}
        capacity = {
            int(k): list(map(int, a))
            for k, *a in re.findall(r"P8_CAPACITY (\d+) (\d+) (\d+) (\d+)", dist)
        }
        for layer, m in zip(
            layer_names,
            re.findall(r"P8_LAYER (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)", dist),
            strict=True,
        ):
            first, n, rows, hit, mx, sq, form = map(int, m)
            avg = hit / rows
            cap, scanned, shared = capacity[first]
            layers.append(
                dict(
                    design=d,
                    layer=layer,
                    initial_nodes=n,
                    shapes=rows,
                    memberships=hit,
                    mean=avg,
                    max=mx,
                    variance=sq / rows - avg**2,
                    shared_nodes=shared,
                    retired_memberships=dead.get(first, 0),
                    axis_candidates=scanned,
                    retained_capacity_bytes=cap,
                )
            )
        l = [x for x in layers if x["design"] == d]
        h = sum(x["memberships"] for x in l)
        retired = sum(x["retired_memberships"] for x in l)
        z = dict(
            design=d,
            pg_shapes=sum(phy["metal_shapes"].values()),
            vias=sum(phy["vias"].values()),
            native_shapes=sum(x["shapes"] for x in l),
            incidences=h,
            retired=retired,
            final_nodes=int(re.search(r"^Total nodes: (\d+)", dist, re.M)[1]),
            matrix_nodes=int(re.search(r"Nodes in matrix: (\d+)", dist)[1]),
        )
        stat.append(
            dict(
                **z,
                **dict(
                    zip(
                        "cleanup_tested cleanup_skipped connect_tested chain_used".split(),
                        map(
                            int,
                            re.search(
                                r"P8_CERT_ROWS (\d+) (\d+) (\d+) (\d+)", dist
                            ).groups(),
                        ),
                    )
                ),
            )
        )
        for series in ["trials", "cert-trials"]:
            allrows = read(base / f"{series}-{d}.csv")
            for m in sorted({r["mode"] for r in allrows}):
                for n in [1, 2, 4, 8, 16]:
                    rows = [
                        r for r in allrows if r["mode"] == m and int(r["workers"]) == n
                    ]
                    a = next(r for r in rows if r["round"] == "alloc")
                    vals = sorted(
                        (r for r in rows if r["round"] in ["1", "2", "3"]),
                        key=lambda r: r["round"],
                    )
                    stock = sorted(
                        (
                            r
                            for r in allrows
                            if r["mode"] == "stock"
                            and int(r["workers"]) == n
                            and r["round"] in ["1", "2", "3"]
                        ),
                        key=lambda r: r["round"],
                    )
                    assert (
                        len(vals) == len(stock) == 3
                        and len({r["em_sha256"] for r in allrows}) == 1
                    )
                    entry = dict(**z, series=series, mode=m, workers=n, n=3)
                    for key in ["construct_s", "complete_s", "analyze_s", "process_s"]:
                        numbers = [float(r[key]) for r in vals]
                        for name, x in zip(
                            ["median", "min", "max", "mad", "sd"], describe(numbers)
                        ):
                            entry[key + "_" + name] = x
                        entry[key + "_paired_speedup"] = median(
                            float(s[key]) / v for s, v in zip(stock, numbers)
                        )
                    entry.update(
                        rss_KiB=med(vals, "peak_KiB"),
                        cpu_percent=median(
                            float(r["utilization"].strip("%")) for r in vals
                        ),
                        allocations=a["analyze_allocations"],
                        requested_bytes=a["requested_bytes"],
                    )
                    summary.append(entry)
        q = read(base / f"quiet-{d}.csv")
        for m in sorted({r["mode"] for r in q}):
            rows = [r for r in q if r["mode"] == m and int(r["round"]) > 0]
            assert len(rows) == 20
            x = [float(r["complete_s"]) for r in rows]
            ref = {r["round"]: r for r in q if r["mode"] == "stock"}
            paired = [float(ref[r["round"]]["complete_s"]) / v for r, v in zip(rows, x)]
            quiet.append(
                dict(
                    design=d,
                    mode=m,
                    n=len(rows),
                    median_s=median(x),
                    p95_s=sorted(x)[18],
                    min_s=min(x),
                    max_s=max(x),
                    mad_s=median(abs(v - median(x)) for v in x),
                    process_median_s=med(rows, "process_s"),
                    paired_vs_stock=median(paired),
                    wins_vs_stock=sum(v > 1 for v in paired),
                    median_rss_KiB=med(rows, "rss_KiB"),
                )
            )
    store("medians.csv", summary)
    store("quiet-summary.csv", quiet)
    store("layer-distributions.csv", layers)
    store("geometry.csv", stat)


if __name__ == "__main__":
    build()
