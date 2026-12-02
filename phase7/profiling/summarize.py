"""Derive reports from native logs and independently compare all publication artifacts."""

import csv, hashlib, os, re, statistics as st
from pathlib import Path
from collections import defaultdict, Counter

root = Path(os.environ.get("P7_RUN", "/tmp/p7-runs"))
out = Path(__file__).resolve().parents[1] / "results"


def save(name, rows):
    if not rows:
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with (out / name).open("w") as f:
        w = csv.DictWriter(f, keys, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(2097152):
            h.update(chunk)
    return h.hexdigest()


def match(pat, s, func=int):
    hit = re.search(pat, s)
    return func(hit[1]) if hit else ""


def scan():
    perf = []
    stages = []
    parity = []
    stats = []
    for d in sorted(root.iterdir()):
        pat = r"(pdn|route)-(sky-ibex|sky-aes|aes|gcd)-(\w+)-(\d+)-(\w+)-([.\d]+)$"
        hit = re.fullmatch(pat, d.name)
        if not hit or not (d / "usage").exists():
            continue
        family, design, mode, t, rep, adj = hit.groups()
        s = (d / "stdout").read_text()
        times = dict((k, int(v) / 1000) for k, v in re.findall(r"^STAGE (\w+) (\d+)$", s, re.M))
        if ("analyze" if family == "pdn" else "metrics") not in times:
            continue
        u = (d / "usage").read_text().strip().split()
        if len(u) != 9:
            continue
        timers = defaultdict(list)
        for key, num, unit in re.findall(
            r"\[DEBUG PSM-timer\] (.*?): ([.\d]+) (nsec|usec|msec|sec)", s
        ):
            timers[key].append(
                float(num) * {"nsec": 1e-6, "usec": 0.001, "msec": 1, "sec": 1000}[unit]
            )
        tags = dict(family=family, design=design, mode=mode, workers=int(t), rep=rep, adjust=adj)
        for key, vals in timers.items():
            stages.append(dict(**tags, timer=key, invocations=len(vals), inclusive_ms=sum(vals)))
        h = [list(map(int, k.split())) for k in re.findall(r"^P7_HISTORY (.*)$", s, re.M)]
        total = re.search(r"^Total\s+\d+\s+\d+\s+[\d.]+%\s+\d+\s*/\s*\d+\s*/\s*(\d+)", s, re.M)
        rec = dict(
            **tags,
            wall_s=u[0],
            user_s=u[1],
            system_s=u[2],
            cpu=u[3],
            rss_KiB=int(u[4]),
            in_blocks=u[5],
            out_blocks=u[6],
            invol_cs=u[7],
            vol_cs=u[8],
            **times,
            construct_ms=sum(timers.get("Construct", [])),
            history_calls=len(h),
            visits=sum(r[0] for r in h),
            active=sum(r[1] for r in h) if mode == "packed" else "",
            history_ms=sum(r[3] for r in h) * 1e-6,
            wl_um=match(r"Total wirelength: (\d+)", s),
            vias=match(r"Final number of vias: (\d+)", s),
            slack_ns=match(r"worst slack max ([\d.-]+)", s, float),
            overflows=int(total[1]) if total else "",
            drc=match(r"DETAILED_DRC (\d+)", s),
            nets=match(r"Routed nets: (\d+)", s),
            shapes=match(r"Total shapes: (\d+)", s),
            nodes=match(r"Total nodes: (\d+)", s),
            connections=match(r"Total connections: (\d+)", s),
        )
        perf.append(rec)
        alloc = re.findall(r"ALLOC_REQUESTS (\d+) REQUESTED_BYTES (\d+)", s)
        if alloc:
            calls, bytes_ = max(alloc, key=lambda item: int(item[0]))
            stats.append(dict(run=d.name, stage="process", requests=calls, requested_bytes=bytes_))
        for stage, calls, bytes_ in re.findall(r"ALLOC_STAGE (\w+) (\d+) (\d+)", s):
            stats.append(dict(run=d.name, stage=stage, requests=calls, requested_bytes=bytes_))
        if rep == "oracle" and family == "pdn":
            compare(
                d,
                root / f"pdn-{design}-stock-1-oracle-0",
                ["psm_nodes.txt", "psm_G.txt", "psm_J.txt", "psm_V.txt", "em.rpt"],
                parity,
            )
        if family == "route" and (rep.isdigit() or rep == "oracle"):
            ref = root / f"route-{design}-stock-{t}-1-{adj}"
            if (ref / "out.guide").is_file():
                compare(d, ref, ["out.guide", "segments.txt"], parity)
            if rep == "oracle" and (d / "history.bin").exists():
                compare(d, root / f"route-{design}-native-1-oracle-{adj}", ["history.bin"], parity)
    for d in sorted(root.glob("edited-*-flatline/*")):
        if not d.is_dir():
            continue
        ref = Path(str(d).replace("-flatline/", "-stock/"))
        files = ["edits.json"] + (
            ["failure"]
            if (ref / "failure").exists()
            else ["psm_nodes.txt", "psm_G.txt", "psm_J.txt", "psm_V.txt", "em.rpt"]
        )
        compare(d, ref, files, parity)
    save("transactions.csv", perf)
    save("stage-timers.csv", stages)
    save("parity.csv", parity)
    save("allocations.csv", stats)
    assert all(r["match"] for r in parity), [r for r in parity if not r["match"]][:3]
    return perf


def compare(d, ref, files, rows):
    for k in files:
        a, b = d / k, ref / k
        h = sha(a) if a.is_file() else ""
        v = sha(b) if b.is_file() else ""
        rows.append(
            dict(
                run=d.relative_to(root),
                reference=ref.relative_to(root),
                artifact=k,
                sha256=h,
                reference_sha256=v,
                match=bool(h) and h == v,
            )
        )


def aggregate(perf):
    groups = defaultdict(list)
    for r in perf:
        rep = r["rep"]
        series = "extended" if rep.startswith("ext") else "primary" if rep.isdigit() else ""
        if series:
            groups[series, r["family"], r["design"], r["mode"], r["workers"], r["adjust"]].append(r)
    rows = []
    for k, rs in sorted(groups.items()):
        row = dict(zip(["series", "family", "design", "mode", "workers", "adjust"], k))
        row["n"] = len(rs)
        for col in [
            "wall_s",
            "construct_ms",
            "analyze",
            "route",
            "history_ms",
            "publish",
            "metrics",
            "rss_KiB",
        ]:
            vals = [float(r[col]) for r in rs if col in r]
            if vals:
                row[col] = st.median(vals)
                row[col + "_range"] = f"{min(vals):.4g}..{max(vals):.4g}"
        rows.append(row)
    save("medians.csv", rows)


if __name__ == "__main__":
    aggregate(scan())
