"""Measure construction with temporaries destroyed inside the timer. Matched stock wrapper."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv, os, re, subprocess, time
from trials import seconds

phase = Path(os.environ["STUDY"]) / "phase8"
run = Path(os.getenv("P8_RUN", "/tmp/p8-run"))
modes = "stock direct stateless shared flatline csr projected adaptive direct-cert stateless-cert flatline-cert csr-cert projected-cert".split()


def lane(args):
    d, cpu = args
    complete = phase / f"results/quiet-{d}.csv"
    while not complete.exists() or len(complete.read_text().splitlines()) != 106:
        time.sleep(2)
    expected = re.search(
        r"^Total nodes: (\d+)",
        (run / f"oracle/{d}/base/stock/stdout").read_text(),
        re.M,
    )[1]
    with (phase / f"results/lifetime-{d}.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(
            "design mode workers round position construct_s process_s user_s system_s cpu_percent rss_KiB construct_allocations construct_requested_bytes nodes".split()
        )
        for rnd in ["warm", "1", "2", "3", "alloc"]:
            for i, n in enumerate([1, 2, 4, 8, 16] if rnd != "2" else [16, 8, 4, 2, 1]):
                k = (i + {"warm": 1, "1": 0, "2": 4, "3": 8, "alloc": 2}[rnd]) % len(
                    modes
                )
                ordered = modes[k:] + modes[:k]
                if rnd == "2":
                    ordered.reverse()
                for j, mode in enumerate(ordered):
                    wd = run / "lifetime" / f"{d}-{mode}-{n}-{rnd}"
                    wd.mkdir(exist_ok=True, parents=True)
                    env = dict(
                        os.environ,
                        DESIGN=d,
                        P7_WORKERS=str(n),
                        P7_MODE=mode.removesuffix("-cert"),
                    )
                    if mode.endswith("-cert"):
                        env["P8_CERT"] = "1"
                    if rnd == "alloc":
                        env["LD_PRELOAD"] = str(run / "alloc_stage.so")
                    binary = (
                        Path(
                            os.getenv("P8_STOCK_INCLUSIVE", "/tmp/p8-stock-inclusive")
                            if mode == "stock"
                            else os.getenv("P8_INCLUSIVE", "/tmp/p8-inclusive")
                        )
                        / "openroad"
                    )
                    if not (wd / "done").exists():
                        with (wd / "stdout").open("w") as log:
                            subprocess.run(
                                [
                                    "/usr/bin/time",
                                    "-f",
                                    "%e %U %S %P %M",
                                    "-o",
                                    "usage",
                                    "taskset",
                                    "-c",
                                    f"{cpu}-{cpu + n - 1}",
                                    str(binary),
                                    "-no_init",
                                    "-threads",
                                    str(n),
                                    "-exit",
                                    str(phase / "profiling/construction.tcl"),
                                ],
                                env=env,
                                cwd=wd,
                                stdout=log,
                                stderr=subprocess.STDOUT,
                                check=True,
                            )
                        (wd / "done").touch()
                    log = (wd / "stdout").read_text()
                    assert "All shapes on net" in log
                    assert re.search(r"^Total nodes: (\d+)", log, re.M)[1] == expected
                    a = re.search(r"SCOPE_ALLOC (\d+) (\d+) construct_inclusive", log)
                    if rnd == "alloc":
                        assert a
                    w.writerow(
                        [
                            d,
                            mode,
                            n,
                            rnd,
                            j,
                            seconds(log, "Construct"),
                            *(wd / "usage").read_text().splitlines()[-1].split(),
                            *(a.groups() if a else ("", "")),
                            expected,
                        ]
                    )
                    f.flush()


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                lane,
                [
                    ("ariane", 0),
                    ("nvdla", 16),
                    ("group", 32),
                    ("tt02", 64),
                    ("tt03", 80),
                ],
            )
        )
