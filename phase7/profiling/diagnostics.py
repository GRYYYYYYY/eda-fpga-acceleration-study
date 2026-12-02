"""Compute occupancy visibility, nominal STA-window coverage, and analog decision errors."""

import csv, os, re, json, statistics as st
from pathlib import Path
from collections import defaultdict, Counter
import numpy as np
from si import parse
from summarize import save, root

src = Path(os.environ["OR_SRC"]) / "src/sta"
events = []
for p in sorted(root.glob("route-*-events-*/usage.bin")):
    data = np.fromfile(p, dtype=np.int32).reshape(-1, 7)
    last = {}
    users = defaultdict(set)
    discontinuities = 0
    for direction, x, y, net, old, new, cap in data:
        edge = (direction, x, y)
        if edge in last and last[edge] != old:
            discontinuities += 1
        last[edge] = new
        users[edge].add(net)
    prior, after, cap = data[:, 4:].T
    events.append(
        dict(
            run=p.parent.name,
            events=len(data),
            increase=int(sum(after > prior)),
            decrease=int(sum(after < prior)),
            edges=len(last),
            nets=len(set(data[:, 3])),
            multi_net_edges=sum(len(u) > 1 for u in users.values()),
            max_nets_on_edge=max(map(len, users.values())),
            cap_cross_up=int(sum((prior <= cap) & (after > cap))),
            cap_cross_down=int(sum((prior > cap) & (after <= cap))),
            discontinuities=discontinuities,
            bytes=data.nbytes,
        )
    )
save("occupancy.csv", events)
windows = []
for d, file in [
    ("gcd", src / "examples/gcd_sky130hd.spef"),
    ("i2c", src / "test/ihp-sg13g2/designs/i2c.spef"),
]:
    names = dict(re.findall(r"^(\*\d+) (\S+)$", file.read_text().split("*D_NET", 1)[0], re.M))
    tab = {
        r["pin"]: r for r in csv.DictReader((root / f"windows-{d}/pins.tsv").open(), delimiter="\t")
    }
    models, _ = parse(file)
    for m in models:

        def bounds(index, edge):
            pin = m["pins"][m["drivers"][index]].split(":")
            name = "/".join([names.get(pin[0], pin[0]), *pin[1:]])
            row = tab.get(name, {})
            try:
                limits = tuple(float(row[k + "_" + edge]) for k in ["min", "max"])
                if (
                    np.isfinite(limits).all()
                    and max(map(abs, limits)) < 1e10
                    and limits[0] <= limits[1]
                ):
                    return name, limits
            except (ValueError, KeyError):
                pass
            return name, None

        v, vr = bounds(0, "rise")
        for k in range(1, len(m["drivers"])):
            a, ar = bounds(k, "fall")
            windows.append(
                dict(
                    design=d,
                    cluster=m["net"],
                    victim=v,
                    aggressor=a,
                    v_ns=vr,
                    a_ns=ar,
                    nominal_overlap=""
                    if ar is None or vr is None
                    else int(max(ar[0], vr[0]) <= min(ar[1], vr[1])),
                )
            )
save("arrival-pairs.csv", windows)
stats = []
for design in ["gcd", "i2c", "BSIM-gcd"]:
    bsim = design.startswith("BSIM")
    rows = list(
        csv.DictReader(
            (root / ("nonlinear" if bsim else "si-" + design + "-1") / "cases.csv").open()
        )
    )
    for quiet in [False, True]:
        group = [r for r in rows if r["tag"].startswith(str(int(quiet)) + "-")]
        for model in ["filtered", "linear"] if bsim else ["screen", "model"]:
            ref = np.array([float(r["oracle"]) for r in group])
            estimated = np.array([float(r[model]) for r in group])
            limit = 0.01 if quiet else 0.2
            truth = ref >= limit
            prediction = estimated >= limit
            stats.append(
                dict(
                    design=design,
                    contract="quiet_V" if quiet else "delay_ps",
                    method=model,
                    cases=len(ref),
                    critical_cases=int(sum(truth)),
                    FP=int(sum(prediction & ~truth)),
                    FN=int(sum(~prediction & truth)),
                    affected_victims=len(
                        {r["net"] for r, b in zip(group, ~prediction & truth) if b}
                    ),
                    max_abs_error=max(abs(ref - estimated)),
                    rms_error=np.mean((ref - estimated) ** 2) ** 0.5,
                )
            )
save("si-decisions.csv", stats)
