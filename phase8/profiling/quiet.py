"""Twenty four-worker cycles, each method in each ordinal position four times."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv, hashlib, os, re, subprocess, time

root = Path(os.getenv("P8_RUN", "/tmp/p8-run"))
phase = Path(os.environ["STUDY"]) / "phase8"
modes = ["stock", "direct-cert", "stateless-cert", "csr-cert", "flatline-cert"]


def lane(args):
    design, base = args
    path = phase / f"results/cert-trials-{design}.csv"
    while not path.exists() or len(path.read_text().splitlines()) < 201:
        time.sleep(3)
    with (phase / f"results/quiet-{design}.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(
            "design mode round order complete_s analyze_s process_s rss_KiB sha256".split()
        )
        for r in range(21):
            order = modes[:] if (r // 5) % 2 == 0 else list(reversed(modes))
            start = r % 5
            order = order[start:] + order[:start]
            for i, m in enumerate(order):
                wd = root / "quiet" / f"{design}-{r}-{m}"
                wd.mkdir(exist_ok=True, parents=True)
                env = dict(
                    os.environ,
                    DESIGN=design,
                    P7_MODE=m.removesuffix("-cert"),
                    P7_WORKERS="4",
                    P8_QUIET="1",
                )
                if m.endswith("-cert"):
                    env["P8_CERT"] = "1"
                bin = (
                    env["OR_BIN"]
                    if m == "stock"
                    else str(
                        Path(os.getenv("P8_CERT_BUILD", "/tmp/p8-cert")) / "openroad"
                    )
                )
                if not (wd / "sha256").exists():
                    with (wd / "stdout").open("w") as log:
                        subprocess.run(
                            [
                                "/usr/bin/time",
                                "-f",
                                "%e %M",
                                "-o",
                                "usage",
                                "taskset",
                                "-c",
                                f"{base}-{base + 3}",
                                bin,
                                "-no_init",
                                "-threads",
                                "4",
                                "-exit",
                                str(
                                    phase
                                    / (
                                        "benchmarks/shuttle.tcl"
                                        if design.startswith("tt")
                                        else "profiling/command.tcl"
                                    )
                                ),
                            ],
                            cwd=wd,
                            env=env,
                            stdout=log,
                            stderr=subprocess.STDOUT,
                            check=True,
                        )
                    em = wd / "em.rpt"
                    (wd / "sha256").write_text(
                        hashlib.sha256(em.read_bytes()).hexdigest()
                    )
                    em.unlink()
                times = re.search(
                    r"TIMES (\d+) (\d+) (\d+)", (wd / "stdout").read_text()
                )
                w.writerow(
                    [
                        design,
                        m,
                        r,
                        i,
                        int(times[3]) * 1e-6,
                        int(times[2]) * 1e-6,
                        *(wd / "usage").read_text().split(),
                        (wd / "sha256").read_text(),
                    ]
                )
                f.flush()


with ThreadPoolExecutor(3) as pool:
    list(
        pool.map(
            lane,
            [("tt02", 64), ("tt03", 80)]
            if os.getenv("P8_SHUTTLES")
            else [("ariane", 0), ("nvdla", 16), ("group", 32)],
        )
    )
