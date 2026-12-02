from concurrent.futures import ProcessPoolExecutor
import csv, os, sys, subprocess, time
from pathlib import Path
import numpy as np
from si import parse, root

T = np.arange(0, 500.0001, 0.25)
window = (T >= 70) & (T <= 110)


def cross(v):
    ii = np.flatnonzero((v[1:] >= 0.9) & (v[:-1] < 0.9))
    if not len(ii):
        raise ValueError("receiver never crossed")
    k = ii[0]
    return T[k] + 0.25 * (0.9 - v[k]) / (v[k + 1] - v[k])


def work(job):
    m, folder = job
    folder.mkdir(exist_ok=True, parents=True)
    rows = []
    outputs = {}
    pdk = Path(os.environ.get("P7_PDK", "/tmp/p7-pdk"))
    inv = Path(os.environ.get("P7_INV", "/tmp/p7-device/inv.spice"))
    header = [
        "* distributed extracted RC with SKY130 inverter drivers",
        ".option scale=1u",
        ".param mc_mm_switch=0 mc_pr_switch=0",
        "Vdd rail 0 1.8",
    ]
    for dev in ["nfet_01v8", "pfet_01v8_hvt"]:
        for sub in ["mismatch", "tt"]:
            header.append(f'.include "{pdk}/cells/{dev}/sky130_fd_pr__{dev}__{sub}.corner.spice"')
    header.append(f'.include "{inv}"')
    for k, (i, j, r) in enumerate(m["r"]):
        header.append(f"R{k} {i + 1} {j + 1} {r:.17g}")
    for k, (i, j, c) in enumerate(m["c"]):
        header.append(f"C{k} {i + 1} {j + 1} {c:.17g}p")
    for quiet in (False, True):
        for offset in ["baseline", -40, -12, 0, 12, 40, "stagger"]:
            shifts = [0] + [
                (
                    [-40, -12, 0, 12, 40][k % 5]
                    if offset == "stagger"
                    else 0
                    if offset == "baseline"
                    else offset
                )
                for k in range(len(m["drivers"]) - 1)
            ]
            metrics = []
            for screen in (False, True):
                cases = [
                    None if k and (offset == "baseline" or screen and abs(sh) > 20) else sh
                    for k, sh in enumerate(shifts)
                ]
                key = (quiet, *cases)
                tag = f"{int(quiet)}-{offset}-{int(screen)}"
                if key not in outputs:
                    lines = header.copy()
                    for k, (pin, sh) in enumerate(zip(m["drivers"], cases)):
                        initial = 1.8 if k == 0 else 0.0
                        final = 1.8 - initial
                        wave = (
                            str(initial)
                            if sh is None or k == 0 and quiet
                            else f"PWL(0 {initial} {80 + sh}p {initial} {100 + sh}p {final})"
                        )
                        lines += [
                            f"V{k} in{k} 0 {wave}",
                            f"X{k} in{k} 0 0 rail rail {pin + 1} sky130_fd_sc_hd__inv_1",
                        ]
                    lines += [
                        ".options reltol=1e-6 abstol=1e-14 vntol=1e-8",
                        ".control",
                        "set numdgt=15",
                        "tran .2p 500p 0 .2p",
                        f"wrdata {tag}.dat v({m['receive'] + 1})",
                        "quit",
                        ".endc",
                        ".end",
                    ]
                    (folder / (tag + ".cir")).write_text("\n".join(lines) + "\n")
                    with (folder / (tag + ".log")).open("w") as log:
                        subprocess.run(
                            [os.environ.get("SPICE", "ngspice"), "-n", "-b", tag + ".cir"],
                            stdout=log,
                            stderr=subprocess.STDOUT,
                            cwd=folder,
                            check=True,
                        )
                    data = np.loadtxt(folder / (tag + ".dat"))
                    if data[-1, 0] < 499.99e-12:
                        raise ValueError("incomplete SPICE transient")
                    outputs[key] = np.interp(T, data[:, 0] * 1e12, data[:, 1])
                v = outputs[key]
                if not quiet and offset == "baseline":
                    base = cross(v)
                metrics.append(max(abs(v[window])) if quiet else cross(v) - base)
            actual, screened = metrics
            limit = 0.01 if quiet else 0.2
            rows.append(
                dict(
                    net=m["net"],
                    tag=f"{int(quiet)}-{offset}",
                    mode="quiet_noise_V" if quiet else "delta_delay_ps",
                    oracle=actual,
                    filtered=screened,
                    limit=limit,
                    fp=int(screened >= limit > actual),
                    fn=int(screened < limit <= actual),
                )
            )
    return rows


if __name__ == "__main__":
    wg = Path(os.environ.get("P7_RUN", "/tmp/p7-runs"))
    models, _ = parse(Path(os.environ["OR_SRC"]) / "src/sta/examples/gcd_sky130hd.spef")
    with ProcessPoolExecutor(4) as pool:
        rows = [
            r
            for group in pool.map(work, [(m, wg / "nonlinear" / m["net"]) for m in models])
            for r in group
        ]
    linear = {
        (r["net"], r["tag"]): float(r["model"])
        for r in csv.DictReader((wg / "si-gcd-1/cases.csv").open())
    }
    for row in rows:
        metric = linear[row["net"], row["tag"]] * (1.8 if row["mode"] == "quiet_noise_V" else 1.0)
        row.update(
            linear=metric,
            linear_fp=int(metric >= row["limit"] > row["oracle"]),
            linear_fn=int(metric < row["limit"] <= row["oracle"]),
        )
    with (wg / "nonlinear/cases.csv").open("w") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
