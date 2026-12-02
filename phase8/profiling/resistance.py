"""Compare native SPICE resistance values, owning directed nodes, sink associations and voltage sources."""

import csv, hashlib, os, subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

root = Path(os.getenv("P8_RUN", "/tmp/p8-run")) / "spice"
phase = Path(os.environ["STUDY"]) / "phase8"


def hashes(folder):
    r = hashlib.sha256()
    n = 0
    sinks = []
    sources = []
    with (folder / "network.sp").open("rb") as f:
        for line in f:
            if line.startswith(b"R"):
                r.update(line)
                n += 1
            elif line.startswith(b"I"):
                sinks.append(line.split(None, 1)[1])
            elif line.startswith(b"V"):
                sources.append(line.split(None, 1)[1])
    return [
        n,
        r.hexdigest(),
        hashlib.sha256(b"".join(sorted(sinks))).hexdigest(),
        hashlib.sha256(b"".join(sorted(sources))).hexdigest(),
    ]


def verify(case):
    design, edit, cpu = case
    data = []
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
        "flatline-cert",
        "csr-cert",
        "projected-cert",
    ]:
        wd = root / design / edit / mode
        wd.mkdir(exist_ok=True, parents=True)
        env = dict(
            os.environ,
            DESIGN=design,
            P7_MODE=mode.removesuffix("-cert"),
            P7_WORKERS="4",
        )
        if mode.endswith("-cert"):
            env["P8_CERT"] = "1"
        if edit != "base":
            env["P8_ODB"] = str(Path(env["P8_INPUT"]) / f"edited/{design}-{edit}.odb")
        binary = (
            env["OR_BIN"]
            if mode == "stock"
            else str(
                Path(
                    os.getenv("P8_CERT_BUILD", "/tmp/p8-cert")
                    if mode.endswith("-cert")
                    else os.getenv("P8_BUILD", "/tmp/p8-build")
                )
                / "openroad"
            )
        )
        with (wd / "stdout").open("w") as log:
            subprocess.run(
                [
                    "taskset",
                    "-c",
                    f"{cpu}-{cpu + 3}",
                    binary,
                    "-no_init",
                    "-threads",
                    "4",
                    "-exit",
                    str(phase / "profiling/resistance.tcl"),
                ],
                env=env,
                cwd=wd,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        result = hashes(wd)
        if mode == "stock":
            reference = result
        assert result == reference and result[0] > 0, (design, edit, mode)
        data.append(
            [
                design,
                edit,
                mode,
                *result,
                hashlib.sha256((wd / "network.sp").read_bytes()).hexdigest(),
            ]
        )
    return data


if __name__ == "__main__":
    cases = [
        (d, e, 4 * i)
        for d in ["ariane", "nvdla", "group", "tt02", "tt03"]
        for i, e in enumerate(["base", "parallel", "delete", "repair"])
    ]
    with (
        ThreadPoolExecutor(8) as pool,
        (phase / "results/resistance-parity.csv").open("w") as f,
    ):
        w = csv.writer(f)
        w.writerow(
            "design edit mode resistors ordered_resistors_sha256 sinks_sha256 sources_sha256 file_sha256".split()
        )
        for batch in pool.map(verify, cases):
            w.writerows(batch)
            f.flush()
