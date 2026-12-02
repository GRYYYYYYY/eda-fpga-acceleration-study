"""Four-worker supplemental comparisons on the existing high-sharing standard-cell control."""

from pathlib import Path
import csv, hashlib, os, re, subprocess
from trials import seconds

phase = Path(os.environ["STUDY"]) / "phase8"
out = Path(os.environ.get("P8_RUN", "/tmp/p8-run")) / "legacy-perf"
with (phase / "results/legacy-performance.csv").open("w") as f:
    w = csv.writer(f)
    w.writerow(
        "design mode round construct_s analyze_s load_to_em_s process_s rss_KiB em_sha256".split()
    )
    for design in ["sky-aes", "aes"]:
        modes = ["stock", "direct-cert", "stateless-cert", "csr-cert", "flatline-cert"]
        for r in range(6):
            order = modes[r % 5 :] + modes[: r % 5]
            if r % 2 == 0:
                order.reverse()
            for mode in order:
                wd = out / f"{design}-{mode}-{r}"
                wd.mkdir(parents=True, exist_ok=True)
                env = dict(
                    os.environ,
                    DESIGN=design,
                    P7_MODE=mode.removesuffix("-cert"),
                    P7_WORKERS="4",
                    FAMILY="pdn",
                )
                if mode.endswith("-cert"):
                    env["P8_CERT"] = "1"
                bin = (
                    env["OR_BIN"]
                    if mode == "stock"
                    else str(
                        Path(os.getenv("P8_CERT_BUILD", "/tmp/p8-cert")) / "openroad"
                    )
                )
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
                            "48-51",
                            bin,
                            "-no_init",
                            "-threads",
                            "4",
                            "-exit",
                            str(phase.parent / "phase7/profiling/native.tcl"),
                        ],
                        env=env,
                        cwd=wd,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        check=True,
                    )
                s = (wd / "stdout").read_text()
                times = dict(
                    (k, int(v) * 1e-6) for k, v in re.findall(r"STAGE (\w+) (\d+)", s)
                )
                em = wd / "em.rpt"
                digest = hashlib.sha256(em.read_bytes()).hexdigest()
                em.unlink()
                w.writerow(
                    [
                        design,
                        mode,
                        r,
                        seconds(s, "Construct"),
                        times["analyze"],
                        sum(times.values()),
                        *(wd / "usage").read_text().split(),
                        digest,
                    ]
                )
                f.flush()
