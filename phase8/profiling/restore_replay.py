"""Restore only original physical inputs from the evidence archives, regenerate, and compare."""

from pathlib import Path
import os, json, hashlib, zipfile, subprocess, csv

phase = Path(__file__).resolve().parents[1]
root = Path(os.getenv("P8_REPLAY", "/tmp/p8-independent-replay"))


def restore(group, prefix, dest):
    m = json.loads((phase / f"benchmarks/{group}-manifest.json").read_text())
    files = {}
    try:
        for path, (n, h, keys) in m["files"].items():
            if (
                not path.startswith(prefix + "/")
                or path.endswith(".odb")
                or "/edited/" in path
            ):
                continue
            p = dest / path.removeprefix(prefix + "/")
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("wb") as f:
                for k in keys:
                    bundle = m["chunks"][k]
                    if bundle not in files:
                        files[bundle] = zipfile.ZipFile(
                            phase / "results/raw" / group / bundle
                        )
                    f.write(files[bundle].read(k))
            assert hashlib.sha256(p.read_bytes()).hexdigest() == h
    finally:
        for z in files.values():
            z.close()


def run(d, bin, script, env, wd):
    wd.mkdir(parents=True, exist_ok=True)
    with (wd / "stdout").open("w") as f:
        subprocess.run(
            [str(bin), "-no_init", "-threads", "4", "-exit", str(script)],
            cwd=wd,
            env=dict(os.environ, DESIGN=d, **env),
            stdout=f,
            stderr=subprocess.STDOUT,
            check=True,
        )


if __name__ == "__main__":
    restore("evidence", "inputs", root / "inputs")
    restore("shuttle", "shuttle-input", root / "shuttles")
    env = {"P8_INPUT": str(root / "inputs"), "P8_SHUTTLE": str(root / "shuttles")}
    with (phase / "results/independent-physical-replay.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(["design", "build", "artifact", "sha256", "matches_sealed_oracle"])
        for d in ["ariane", "nvdla", "group", "tt02", "tt03"]:
            tt = d.startswith("tt")
            if not tt:
                run(
                    d,
                    os.environ["OR_BIN"],
                    phase / "benchmarks/generate.tcl",
                    env,
                    root / d / "generate",
                )
            script = phase / (
                "benchmarks/shuttle.tcl" if tt else "profiling/command.tcl"
            )
            group = "shuttle" if tt else "evidence"
            m = json.loads((phase / f"benchmarks/{group}-manifest.json").read_text())[
                "files"
            ]
            for mode, bin in [
                ("stock", os.environ["OR_BIN"]),
                (
                    "csr-cert",
                    str(
                        Path(os.environ.get("P8_INCLUSIVE", "/tmp/p8-inclusive"))
                        / "openroad"
                    ),
                ),
            ]:
                wd = root / d / mode
                opts = dict(env, DUMP="1", P7_MODE="csr", P7_WORKERS="4")
                if mode != "stock":
                    opts.update(P8_CERT="1", P8_EXACT="1", P8_AUDIT="1")
                run(d, bin, script, opts, wd)
                for p in sorted(
                    [*wd.glob("*.rpt"), *wd.glob("*.txt"), *wd.glob("*.hex")]
                ):
                    k = hashlib.sha256(p.read_bytes()).hexdigest()
                    ref = m[f"oracle/{d}/base/{mode}/{p.name}"][1]
                    assert ref == k, (d, mode, p.name)
                    w.writerow([d, mode, p.name, k, True])
