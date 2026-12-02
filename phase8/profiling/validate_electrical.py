"""Independent replay of GV=J, constrained nodes and the directed EM record stream."""

from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import csv, math, re, os

root = Path(os.getenv("P8_RUN", "/tmp/p8-run")) / "oracle"


def check(p):
    folder = p.parent
    names = []
    for line in (folder / "psm_nodes.txt").open():
        m = re.match(r"(\d+): (.*?Node): \(([^,]+), ([^)]+)\) on ([^:\s]+)", line)
        assert m and int(m[1]) == len(names), line
        names.append((m[2], m[5], m[3], m[4]))
    v = []
    j = []
    source = {}
    loads = []
    for line in p.open():
        tag, *a = line.split()
        if tag == "JV":
            assert int(a[0]) == len(v)
            j.append(float.fromhex(a[1]))
            v.append(float.fromhex(a[2]))
        elif tag == "SOURCE":
            source[int(a[0])] = float.fromhex(a[1])
        elif tag == "LOAD":
            loads.append((int(a[0]), float.fromhex(a[1])))
    assert len(names) == len(v) and all(math.isfinite(x) for x in v)
    lhs = [0.0] * len(v)
    scale = [0.0] * len(v)
    nsource = 0
    nedge = 0
    with (folder / "em.rpt").open() as f:
        em = csv.reader(f)
        next(em)
        for line in p.open():
            tag, *a = line.split()
            if tag not in ("G", "EDGE"):
                continue
            i, k = int(a[0]), int(a[1])
            g = float.fromhex(a[2])
            if tag == "G":
                lhs[i] += g * v[k]
                scale[i] += abs(g * v[k])
                if i in source:
                    assert g == 1 and j[i] == source[i] and abs(v[k] - source[i]) < 1e-9
                    nsource += 1
            elif names[i][0] == "Node" and names[k][0] == "Node":
                rec = next(em)
                assert tuple(rec[:6]) == (*names[i][1:], *names[k][1:]), (i, k, rec)
                val = abs(v[i] - v[k]) * g
                assert float(rec[6]) == float(f"{val:.3e}"), (val, rec)
                nedge += 1
        assert next(em, None) is None
    err = [abs(x - y) for x, y in zip(lhs, j)]
    scaled = max(e / max(1.0, s + abs(y)) for e, s, y in zip(err, scale, j))
    assert nsource == len(source) and nedge > 0 and scaled < 1e-11
    assert all(abs(j[i] + x) < 1e-12 for i, x in loads) and any(x > 0 for i, x in loads)
    return [
        folder.parent.parent.name,
        folder.parent.name,
        len(v),
        len(source),
        len(loads),
        nedge,
        max(err),
        scaled,
        min(v[i] for i, x in loads),
        sum(x for _, x in loads),
    ]


if __name__ == "__main__":
    with (
        (Path("phase8/results/independent-physics.csv")).open("w") as f,
        ProcessPoolExecutor(3) as pool,
    ):
        w = csv.writer(f)
        w.writerow(
            "design edit nodes sources loaded_entries em_branches max_residual scaled_residual min_load_V summed_load_A".split()
        )
        for row in pool.map(
            check,
            sorted(
                p
                for p in root.glob("*/*/exact/electrical.hex")
                if p.parents[2].name in {"ariane", "nvdla", "group", "tt02", "tt03"}
            ),
        ):
            w.writerow(row)
