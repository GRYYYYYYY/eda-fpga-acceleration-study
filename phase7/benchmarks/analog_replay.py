"""Recover receiver decisions from archived transient samples, without a circuit simulator."""

import csv
import os
from pathlib import Path
import numpy as np

root = Path(os.environ["P7_RUN"])


def measure(path, quiet, swing, stop):
    samples = np.loadtxt(path)
    assert np.all(np.diff(samples[:, 0]) >= 0) and samples[-1, 0] * 1e12 >= stop - 1e-4
    t = np.arange(0.0, stop + 0.001, 0.25)
    v = np.interp(t, samples[:, 0] * 1e12, samples[:, 1])
    if quiet:
        return np.max(np.abs(v[(t >= 70) & (t <= 110)]))
    above = v >= swing / 2
    transitions = np.flatnonzero(~above[:-1] & above[1:])
    i = int(transitions[0])
    return t[i] + 0.25 * (swing / 2 - v[i]) / (v[i + 1] - v[i])


def records(p):
    with p.open() as f:
        return list(csv.DictReader(f))


count = 0
nonlinear = {}
for design in ["gcd", "i2c"]:
    folder = root / f"si-{design}-1"
    base = {}
    for row in records(folder / "cases.csv"):
        net, tag = row["net"], row["tag"]
        quiet = tag.startswith("1-")
        value = measure(folder / net / (tag + ".dat"), quiet, 1, 200)
        if tag == "0-baseline":
            base[net] = value
        value = value if quiet else value - base[net]
        assert abs(value - float(row["oracle"])) < 1e-9
        if design == "gcd":
            nonlinear[net] = int(row["aggressors"])
        count += 1
rows = records(root / "nonlinear/cases.csv")
cache = {}
base = {}
for row in rows:
    net, tag = row["net"], row["tag"]
    q, offset = tag.split("-", 1)
    quiet = int(q)
    offsets = [-40, -12, 0, 12, 40]
    shifts = [
        offsets[k % 5]
        if offset == "stagger"
        else 0
        if offset == "baseline"
        else int(offset)
        for k in range(nonlinear[net])
    ]
    for screen in [0, 1]:
        key = (
            net,
            quiet,
            *(
                None if offset == "baseline" or screen and abs(s) > 20 else s
                for s in shifts
            ),
        )
        deck = cache.setdefault(key, tag + "-" + str(screen) + ".dat")
        for source in ["nonlinear", "fine"]:
            val = measure(root / source / net / deck, quiet, 1.8, 500)
            if tag == "0-baseline":
                base[source, net] = val
            if not quiet:
                val -= base[source, net]
            ref = float(row["filtered" if screen else "oracle"])
            if source == "nonlinear":
                assert abs(val - ref) < 1e-9
            limit = float(row["limit"])
            assert (val >= limit) == (ref >= limit)
            count += 1
print(
    "Recomputed",
    count,
    "receiver measurements from transient data; all expected decisions agree.",
)
