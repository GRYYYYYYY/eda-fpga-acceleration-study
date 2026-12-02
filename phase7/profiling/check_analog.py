"""Compare all coarse decision IDs with a second transient using half the max step."""

import csv, os
from pathlib import Path
from si import parse
from summarize import save, root

models, _ = parse(Path(os.environ["OR_SRC"]) / "src/sta/examples/gcd_sky130hd.spef")
steps = {
    (r["net"], r["scenario"]): float(r["fine_value"])
    for r in csv.DictReader((root / "fine/steps.csv").open())
}
coarse = {(r["net"], r["tag"]): r for r in csv.DictReader((root / "nonlinear/cases.csv").open())}
rows = []
for model in models:
    net = model["net"]
    seen = {}
    for quiet in (0, 1):
        for offset in ("baseline", -40, -12, 0, 12, 40, "stagger"):
            start = [0] + [
                (
                    [-40, -12, 0, 12, 40][k % 5]
                    if offset == "stagger"
                    else 0
                    if offset == "baseline"
                    else offset
                )
                for k in range(len(model["drivers"]) - 1)
            ]
            tag = f"{quiet}-{offset}"
            ref = coarse[net, tag]
            for screen in (0, 1):
                key = (
                    quiet,
                    *(
                        None if k and (offset == "baseline" or screen and abs(x) > 20) else x
                        for k, x in enumerate(start)
                    ),
                )
                unique = seen.setdefault(key, tag + "-" + str(screen))
                value = steps[net, unique]
                if not quiet and offset == "baseline":
                    baseline = value
                if not quiet:
                    value -= baseline
                check = float(ref["filtered" if screen else "oracle"])
                limit = float(ref["limit"])
                rows.append(
                    dict(
                        net=net,
                        scenario=tag,
                        screen=screen,
                        fine=value,
                        coarse=check,
                        abs_difference=abs(value - check),
                        decision_agrees=(value >= limit) == (check >= limit),
                    )
                )
save("timestep-check.csv", rows)
assert all(r["decision_agrees"] for r in rows)
