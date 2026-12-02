import concurrent.futures, csv, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "benchmarks"), str(root / "prototypes")]
from spef import parse
from wave import coefficients, simulate

T = np.arange(0, 200.0001, 0.25)
window = (T >= 70) & (T <= 110)


def crossing(v):
    hits = np.flatnonzero((v[1:] >= 0.5) & (v[:-1] < 0.5))
    if not len(hits):
        raise ValueError("missing crossing")
    i = hits[0]
    return T[i] + (0.5 - v[i]) * (T[i + 1] - T[i]) / (v[i + 1] - v[i])


def elapsed(t):
    return (time.perf_counter_ns() - t) / 1e6


def trial(job):
    m, folder = job
    folder.mkdir(exist_ok=True, parents=True)
    start = time.perf_counter_ns()
    tau, coef = coefficients(m)
    setup = elapsed(start)
    cases = []
    cache = {}
    tref = None
    ref_spice = None
    for quiet in [False, True]:
        for offset in ["baseline", -40, -12, 0, 12, 40, "stagger"]:
            n = len(m["drivers"])
            sh = np.array(
                [0]
                + [
                    (
                        [-40, -12, 0, 12, 40][k % 5]
                        if offset == "stagger"
                        else 0
                        if offset == "baseline"
                        else offset
                    )
                    for k in range(n - 1)
                ]
            )
            starts = 80 + sh
            sign = np.array([int(not quiet)] + [0 if offset == "baseline" else -1] * (n - 1))
            t = time.perf_counter_ns()
            ref = simulate(T, tau, coef, starts, sign)
            direct = elapsed(t)
            t = time.perf_counter_ns()
            v = simulate(T, tau, coef, starts, sign, cache)
            cached = elapsed(t)
            assert np.allclose(v, ref, atol=1e-13, rtol=0)
            signs = sign.copy()
            signs[abs(sh) > 20] = 0
            screened = simulate(T, tau, coef, starts, signs, cache)
            tag = f"{int(quiet)}-{offset}"
            deck = folder / (tag + ".cir")
            t = time.perf_counter_ns()
            lines = ["* distributed SPEF victim and one-hop neighbors"]
            for k, (i, j, r) in enumerate(m["r"]):
                lines.append(f"R{k} {i + 1} {j + 1} {r:.17g}")
            for k, (i, j, c) in enumerate(m["c"]):
                lines.append(f"C{k} {i + 1} {j + 1} {c:.17g}p")
            for k, (node, st, s) in enumerate(zip(m["drivers"], starts, sign)):
                wave = (
                    f"PWL(0 {int(s < 0)} {st}p {int(s < 0)} {st + 20}p {int(s > 0)})" if s else "0"
                )
                lines.extend([f"V{k} in{k} 0 {wave}", f"Rd{k} in{k} {node + 1} 150"])
            lines.extend(
                [
                    ".options reltol=1e-7 abstol=1e-15 vntol=1e-10 method=trap",
                    ".control",
                    "set numdgt=15",
                    "tran .1p 200p 0 .1p",
                    f"wrdata {tag}.dat v({m['receive'] + 1})",
                    "quit",
                    ".endc",
                    ".end",
                ]
            )
            deck.write_text("\n".join(lines) + "\n")
            prep = elapsed(t)
            t = time.perf_counter_ns()
            with (folder / (tag + ".log")).open("w") as f:
                subprocess.run(
                    [os.environ.get("SPICE", "ngspice"), "-n", "-b", deck.name],
                    cwd=folder,
                    stdout=f,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            spice = elapsed(t)
            t = time.perf_counter_ns()
            raw = np.loadtxt(folder / (tag + ".dat"))
            analog = np.interp(T, raw[:, 0] * 1e12, raw[:, 1])
            read = elapsed(t)
            if not quiet and offset == "baseline":
                tref = crossing(v)
                ref_spice = crossing(analog)
            measure = lambda x, base: max(abs(x[window])) if quiet else crossing(x) - base
            metric = measure(analog, ref_spice)
            est = measure(v, tref)
            filt = measure(screened, tref)
            threshold = 0.010 if quiet else 0.2
            cases.append(
                dict(
                    net=m["net"],
                    tag=tag,
                    nodes=len(m["pins"]),
                    aggressors=n - 1,
                    quiet=int(quiet),
                    threshold=threshold,
                    oracle=metric,
                    model=est,
                    screen=filt,
                    fp=int(filt >= threshold > metric),
                    fn=int(filt < threshold <= metric),
                    model_fp=int(est >= threshold > metric),
                    model_fn=int(est < threshold <= metric),
                    max_wave_error_V=max(abs(analog - v)),
                    setup_ms=setup,
                    direct_ms=direct,
                    cached_ms=cached,
                    deck_ms=prep,
                    spice_ms=spice,
                    read_ms=read,
                    bytes_cache=sum(x.nbytes for x in cache.values()),
                )
            )
    return cases


if __name__ == "__main__":
    run = Path(os.environ.get("P7_RUN", "/tmp/p7-runs"))
    src = Path(os.environ["OR_SRC"])
    for d, path in [
        ("gcd", src / "src/sta/examples/gcd_sky130hd.spef"),
        ("i2c", src / "src/sta/test/ihp-sg13g2/designs/i2c.spef"),
    ]:
        for workers in [1, 4]:
            t = time.perf_counter_ns()
            models, stats = parse(path)
            parse_ms = elapsed(t)
            folder = run / f"si-{d}-{workers}"
            folder.mkdir(exist_ok=True, parents=True)
            jobs = [(m, folder / m["net"].replace("/", "_")) for m in models]
            if workers == 1:
                rows = [r for j in jobs for r in trial(j)]
            else:
                with concurrent.futures.ProcessPoolExecutor(workers) as pool:
                    rows = [r for group in pool.map(trial, jobs) for r in group]
            wall = elapsed(t)
            with (folder / "cases.csv").open("w") as f:
                w = csv.DictWriter(f, rows[0], lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
            (folder / "summary.json").write_text(
                json.dumps(
                    dict(
                        stats,
                        workers=workers,
                        ms=wall,
                        parse_ms=parse_ms,
                        models=len(models),
                        cases=len(rows),
                    ),
                    indent=2,
                )
            )
