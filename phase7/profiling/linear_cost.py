"""Measure the isolated CPU service with parsing, setup, and result publication."""

import csv, io, os, time, tracemalloc, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from si import parse, coefficients, simulate, T, crossing, window


def work(job):
    m, reuse = job
    tau, c = coefficients(m)
    cache = {} if reuse else None
    out = []
    for quiet in (False, True):
        for shift in ["baseline", -40, -12, 0, 12, 40, "stagger"]:
            n = len(m["drivers"])
            starts = [80] + [
                80
                + (
                    [-40, -12, 0, 12, 40][k % 5]
                    if shift == "stagger"
                    else 0
                    if shift == "baseline"
                    else shift
                )
                for k in range(n - 1)
            ]
            sign = np.array([int(not quiet)] + [0 if shift == "baseline" else -1] * (n - 1))
            curve = simulate(T, tau, c, starts, sign, cache)
            if not quiet and shift == "baseline":
                base = crossing(curve)
            out.append(
                (
                    m["net"],
                    quiet,
                    shift,
                    max(abs(curve[window])) if quiet else crossing(curve) - base,
                )
            )
    return out


if __name__ == "__main__":
    root = Path(os.environ["P7_RUN"]) / "linear-cost"
    root.mkdir(exist_ok=True)
    rows = []
    src = Path(os.environ["OR_SRC"]) / "src/sta"
    for name, file in [
        ("gcd", src / "examples/gcd_sky130hd.spef"),
        ("i2c", src / "test/ihp-sg13g2/designs/i2c.spef"),
    ]:
        for run in range(5):
            for mode in [0, 1]:
                for workers in [1, 4]:
                    start = time.perf_counter()
                    models, _ = parse(file)
                    parsed = time.perf_counter()
                    jobs = [(m, mode) for m in models]
                    if workers == 1:
                        groups = list(map(work, jobs))
                    else:
                        with ProcessPoolExecutor(workers) as pool:
                            groups = list(pool.map(work, jobs))
                    computed = time.perf_counter()
                    with (root / f"{name}-{mode}-{workers}.csv").open("w") as f:
                        csv.writer(f).writerows(r for group in groups for r in group)
                    stop = time.perf_counter()
                    rows.append(
                        (
                            name,
                            run,
                            mode,
                            workers,
                            parsed - start,
                            computed - parsed,
                            stop - computed,
                            stop - start,
                        )
                    )
    with (root / "times.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["design", "rep", "reuse", "workers", "prepare_s", "solve_s", "publish_s", "total_s"]
        )
        w.writerows(rows)
    tracemalloc.start()
    models, _ = parse(src / "examples/gcd_sky130hd.spef")
    [work((m, 1)) for m in models]
    print("Python traced current and peak live bytes", tracemalloc.get_traced_memory())
    for stat in tracemalloc.take_snapshot().statistics("lineno")[:15]:
        print(stat)
