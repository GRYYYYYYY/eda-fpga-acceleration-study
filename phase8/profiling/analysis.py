"""Inclusive construction, per-stage attribution, paired quiet comparisons and capacity accounting."""

from collections import defaultdict
from pathlib import Path
import csv, os, re
from statistics import median, stdev
from summarize import read, store, describe

run = Path(os.getenv("P8_RUN", "/tmp/p8-run"))
res = Path("phase8/results")
designs = ["ariane", "nvdla", "group", "tt02", "tt03"]


def run_summary():
    comparisons = []
    stages = []
    inc = []
    for d in designs:
        r = read(res / f"quiet-{d}.csv")
        values = {(e["mode"], int(e["round"])): float(e["complete_s"]) for e in r}
        for mode in ["csr-cert", "flatline-cert", "direct-cert", "stateless-cert"]:
            for ref in ["stock", "direct-cert", "stateless-cert", "flatline-cert"]:
                paired = [values[ref, i] / values[mode, i] for i in range(1, 21)]
                sort = sorted(paired)
                comparisons.append(
                    dict(
                        design=d,
                        reference=ref,
                        method=mode,
                        median_ratio=median(sort),
                        wins=sum(x > 1 for x in sort),
                        min=sort[0],
                        max=sort[-1],
                        sign_interval_low=sort[5],
                        sign_interval_high=sort[14],
                    )
                )
        for mode in [
            "stock",
            "direct",
            "stateless",
            "shared",
            "flatline",
            "csr",
            "projected",
            "adaptive",
            "direct-cert",
            "stateless-cert",
            "csr-cert",
            "flatline-cert",
            "projected-cert",
        ]:
            times = defaultdict(list)
            for k in (1, 2, 3):
                logfile = (
                    run
                    / ("cert-trials" if mode.endswith("-cert") else "trials")
                    / f"{d}-{mode}-4-{k}"
                    / "stdout"
                )
                counter = defaultdict(float)
                for stage, num, unit in re.findall(
                    r"\[DEBUG PSM-timer\] ([^\n]+?): ([0-9.e+-]+) (sec|msec|usec|nsec)",
                    logfile.read_text(),
                ):
                    counter[stage] += (
                        float(num)
                        * {"sec": 1, "msec": 0.001, "usec": 1e-6, "nsec": 1e-9}[unit]
                    )
                for stage, t in counter.items():
                    times[stage].append(t)
            for stage, t in times.items():
                stages.append(
                    dict(
                        design=d,
                        mode=mode,
                        workers=4,
                        stage=stage,
                        n=len(t),
                        median_s=median(t),
                    )
                )
        rows = read(res / f"lifetime-{d}.csv")
        assert len(rows) == 325
        for mode in sorted({r["mode"] for r in rows}):
            for n in (1, 2, 4, 8, 16):
                by_round = {
                    r["round"]: r
                    for r in rows
                    if r["mode"] == mode and int(r["workers"]) == n
                }
                base = {
                    r["round"]: r
                    for r in rows
                    if r["mode"] == "stock" and int(r["workers"]) == n
                }
                keys = ["1", "2", "3"]
                t = [float(by_round[k]["construct_s"]) for k in keys]
                p = [float(base[k]["construct_s"]) / v for k, v in zip(keys, t)]
                a = by_round["alloc"]
                record = dict(design=d, mode=mode, workers=n, n=3)
                record.update(
                    zip(["median_s", "min_s", "max_s", "mad_s", "sd_s"], describe(t))
                )
                record.update(
                    paired_vs_stock=median(p),
                    construction_allocations=int(a["construct_allocations"]),
                    requested_bytes=int(a["construct_requested_bytes"]),
                    check_rss_KiB=median(int(by_round[k]["rss_KiB"]) for k in keys),
                    check_cpu_percent=median(
                        float(by_round[k]["cpu_percent"].strip("%")) for k in keys
                    ),
                )
                inc.append(record)
    store("inclusive-construction.csv", inc)
    store("matched-quiet.csv", comparisons)
    store("stage-times.csv", stages)


if __name__ == "__main__":
    run_summary()
