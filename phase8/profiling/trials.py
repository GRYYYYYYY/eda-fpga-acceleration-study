"""Pinned, rotated crossover within each design. Keep every timed command log and EM digest."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv, hashlib, os, re, subprocess, time

study = Path(os.environ["STUDY"])
phase = study / "phase8"
root = Path(os.getenv("P8_RUN", "/tmp/p8-run")) / "trials"
build = Path(os.getenv("P8_BUILD", "/tmp/p8-build"))
cert_series = bool(os.getenv("P8_CERT_SERIES"))
series = "cert-trials" if cert_series else "trials"
modes = "stock direct stateless shared flatline csr projected adaptive".split()
if cert_series:
    root = root.parent / series
    build = Path(os.getenv("P8_CERT_BUILD", "/tmp/p8-cert"))
    modes = "stock direct csr direct-cert stateless-cert csr-cert flatline-cert projected-cert".split()


def seconds(log, stage):
    m = re.search(
        r"\] " + re.escape(stage) + r": ([0-9.e+-]+) (nsec|usec|msec|sec)", log
    )
    return float(m[1]) * {"sec": 1, "msec": 1e-3, "usec": 1e-6, "nsec": 1e-9}[m[2]]


def trial(design, mode, workers, round_id, cpus):
    key = f"{design}-{mode}-{workers}-{round_id}"
    cwd = root / key
    cwd.mkdir(exist_ok=True, parents=True)
    env = dict(
        os.environ,
        DESIGN=design,
        P7_MODE=mode.removesuffix("-cert"),
        P7_WORKERS=str(workers),
    )
    for var in ["P8_AUDIT", "P8_EXACT", "DUMP", "EDIT_TCL", "ALLOCSTAGE", "LD_PRELOAD"]:
        env.pop(var, None)
    env.pop("P8_CERT", None)
    if mode.endswith("-cert"):
        env["P8_CERT"] = "1"
    if round_id == "alloc":
        lib = str(root.parent / "alloc_stage.so")
        env.update(ALLOCSTAGE=lib, LD_PRELOAD=lib)
    binary = env["OR_BIN"] if mode == "stock" else str(build / "openroad")
    cmd = [
        "/usr/bin/time",
        "-f",
        "%e %U %S %P %M %I %O %c %w",
        "-o",
        "usage",
        "taskset",
        "-c",
        cpus,
        binary,
        "-no_init",
        "-threads",
        str(workers),
        "-exit",
        str(
            phase
            / (
                "benchmarks/shuttle.tcl"
                if design.startswith("tt")
                else "profiling/command.tcl"
            )
        ),
    ]
    if not (cwd / "done").exists():
        with (cwd / "stdout").open("w") as output:
            subprocess.run(
                cmd,
                env=env,
                cwd=cwd,
                stdout=output,
                stderr=subprocess.STDOUT,
                check=True,
            )
        em = cwd / "em.rpt"
        (cwd / "em.sha256").write_text(
            hashlib.file_digest(em.open("rb"), "sha256").hexdigest()
            if hasattr(hashlib, "file_digest")
            else hashlib.sha256(em.read_bytes()).hexdigest()
        )
        em.unlink()
        (cwd / "done").touch()
    s = (cwd / "stdout").read_text()
    t0, t1, t2 = map(int, re.search(r"TIMES (\d+) (\d+) (\d+)", s).groups())
    usage = (cwd / "usage").read_text().splitlines()[-1].split()
    alloc = re.search(r"ALLOC (\d+) (\d+)", s)
    return [
        design,
        mode,
        workers,
        round_id,
        cpus,
        seconds(s, "Construct"),
        t0 / 1e6,
        t1 / 1e6,
        t2 / 1e6,
        *usage[:5],
        *(alloc.groups() if alloc else ("", "")),
        (cwd / "em.sha256").read_text(),
    ]


def lane(args):
    design, base = args
    if cert_series:
        # Keep the same design lane exclusive across experiment blocks.
        prior = phase / f"results/trials-{design}.csv"
        while len(prior.read_text().splitlines()) < 201:
            time.sleep(3)
    with (phase / f"results/{series}-{design}.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(
            "design mode workers round affinity construct_s load_s analyze_s complete_s process_s user_s system_s utilization peak_KiB analyze_allocations requested_bytes em_sha256".split()
        )
        for r in ("warm", 1, 2, 3, "alloc"):
            for i, n in enumerate([1, 2, 4, 8, 16] if r != 2 else [16, 8, 4, 2, 1]):
                offset = (i + {"warm": 0, 1: 2, 2: 4, 3: 6, "alloc": 1}[r]) % len(modes)
                order = modes[offset:] + modes[:offset]
                if r == 2:
                    order.reverse()
                for mode in order:
                    w.writerow(trial(design, mode, n, r, f"{base}-{base + n - 1}"))
                    f.flush()


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                lane,
                [("tt02", 64), ("tt03", 80)]
                if os.getenv("P8_SHUTTLES")
                else [("ariane", 0), ("nvdla", 16), ("group", 32)],
            )
        )
