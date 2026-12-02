"""Fresh stock and optimized reconstructions; archive each artifact and its SHA-256."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv, os, hashlib, re, subprocess

root = Path(os.environ.get("P8_RUN", "/tmp/p8-run")) / "oracle"
study = Path(os.environ["STUDY"])
src = Path(os.environ["P8_INPUT"])
modes = [
    "stock",
    "exact",
    "direct",
    "stateless",
    "shared",
    "flatline",
    "csr",
    "projected",
    "adaptive",
]
cert_series = bool(os.getenv("P8_CERT_SERIES"))
if cert_series:
    modes = [
        "stock",
        "exact",
        "direct-cert",
        "stateless-cert",
        "csr-cert",
        "flatline-cert",
        "projected-cert",
    ]


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1048576), b""):
            h.update(b)
    return h.hexdigest()


def run(case):
    design, edit = case
    stock = {}
    exact = {}
    entries = []
    for mode in modes:
        wd = root / design / edit / mode
        wd.mkdir(parents=True, exist_ok=True)
        private = mode not in ["stock", "exact"]
        env = dict(
            os.environ,
            DESIGN=design,
            P7_MODE=mode.removesuffix("-cert"),
            P7_WORKERS="4",
            DUMP="1",
        )
        if private:
            env["P8_AUDIT"] = "1"
        if mode.endswith("-cert"):
            env["P8_CERT"] = "1"
        if mode != "stock":
            env["P8_EXACT"] = "1"
        inp = study / "phase8/profiling/command.tcl"
        if design.startswith("tt"):
            inp = study / "phase8/benchmarks/shuttle.tcl"
        if design == "macro":
            inp = study / "phase7/profiling/holdout.tcl"
        elif design.startswith("legacy-"):
            env["DESIGN"] = design.removeprefix("legacy-")
            env["FAMILY"] = "pdn"
            inp = study / (
                "phase7/profiling/holdout.tcl"
                if design == "legacy-asap7"
                else "phase7/profiling/native.tcl"
            )
        elif edit != "base":
            env["P8_ODB"] = str(src / f"edited/{design}-{edit}.odb")
        binary = (
            env["OR_BIN"]
            if mode == "stock"
            else str(
                Path(
                    os.getenv("P8_ORACLE", "/tmp/p8-oracle")
                    if mode == "exact"
                    else (
                        os.getenv("P8_CERT_BUILD", "/tmp/p8-cert")
                        if cert_series
                        else os.getenv("P8_BUILD", "/tmp/p8-build")
                    )
                )
                / "openroad"
            )
        )
        if not (wd / "status").exists():
            with (wd / "stdout").open("w") as f:
                p = subprocess.run(
                    [
                        "taskset",
                        "-c",
                        "48-51",
                        binary,
                        "-no_init",
                        "-threads",
                        "4",
                        "-exit",
                        str(inp),
                    ],
                    cwd=wd,
                    env=env,
                    stdout=f,
                    stderr=subprocess.STDOUT,
                )
            (wd / "status").write_text(str(p.returncode))
        log = (wd / "stdout").read_text()
        status = (wd / "status").read_text()
        files = sorted(p for p in wd.iterdir() if p.suffix in [".txt", ".hex", ".rpt"])
        d = {p.name: digest(p) for p in files}
        if mode == "stock":
            stock = d
            ref_status = status
        elif mode == "exact":
            exact = d
        reference = stock if mode in ["stock", "exact"] else exact
        expected = set(reference)
        if mode == "exact" and "em.rpt" in stock:
            expected.add("electrical.hex")
        if set(d) != expected or status != ref_status:
            raise RuntimeError(
                (case, mode, status, ref_status, set(d) ^ expected, log[-1000:])
            )
        if not d or not ("em.rpt" in d or "errors.rpt" in d or "disconnected.rpt" in d):
            raise ValueError((case, mode, log[-1000:]))
        for k, v in d.items():
            if k in reference and v != reference[k]:
                raise ValueError((case, mode, k, v, reference[k]))
            entries.append([design, edit, mode, status, k, v, reference.get(k, v)])
    return entries


if __name__ == "__main__":
    cases = [
        (d, e)
        for d in ("ariane", "nvdla", "group")
        for e in ("base", "parallel", "delete", "repair", "stray")
    ] + [("macro", "base")]
    name = "cert-parity" if cert_series else "electrical-parity"
    if os.getenv("P8_LEGACY"):
        cases = [
            ("legacy-" + d, "base")
            for d in ("gcd", "aes", "sky-aes", "sky-ibex", "asap7")
        ]
        name = "legacy-" + name
    if os.getenv("P8_SHUTTLES"):
        cases = [
            (d, e)
            for d in ["tt02", "tt03"]
            for e in ["base", "parallel", "delete", "repair", "stray"]
        ]
        name = "shuttle-" + name
    with (
        (study / f"phase8/results/{name}.csv").open("w") as f,
        ThreadPoolExecutor(3) as pool,
    ):
        w = csv.writer(f)
        w.writerow("design edit mode exit artifact sha256 reference_sha256".split())
        for result in pool.map(run, cases):
            w.writerows(result)
            f.flush()
