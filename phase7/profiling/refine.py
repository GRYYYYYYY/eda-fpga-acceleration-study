"""Independently halve the transient timestep for all unique BSIM decks."""

import csv, os, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from nonlinear import T, cross, window

root = Path(os.environ["P7_RUN"])


def verify(deck):
    out = root / "fine" / deck.parent.name
    out.mkdir(exist_ok=True, parents=True)
    (out / deck.name).write_text(
        deck.read_text().replace("tran .2p 500p 0 .2p", "tran .1p 500p 0 .1p")
    )
    with (out / (deck.stem + ".log")).open("w") as log:
        subprocess.run(
            [os.environ.get("SPICE", "ngspice"), "-n", "-b", deck.name],
            stdout=log,
            stderr=subprocess.STDOUT,
            cwd=out,
            check=True,
        )
    curves = []
    for d in (deck.parent, out):
        v = np.loadtxt(d / (deck.stem + ".dat"))
        assert v[-1, 0] >= 499.99e-12
        curves.append(np.interp(T, v[:, 0] * 1e12, v[:, 1]))
    fun = (lambda v: max(abs(v[window]))) if deck.stem.startswith("1-") else cross
    return (
        deck.parent.name,
        deck.stem,
        max(abs(curves[0] - curves[1])),
        fun(curves[0]),
        fun(curves[1]),
    )


with ThreadPoolExecutor(4) as pool:
    rows = list(pool.map(verify, sorted((root / "nonlinear").glob("*/*.cir"))))
with (root / "fine/steps.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["net", "scenario", "max_diff_V", "coarse_value", "fine_value"])
    w.writerows(rows)
