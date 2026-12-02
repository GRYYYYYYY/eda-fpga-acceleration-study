"""Independently check published identities, trial completeness, input and output digests."""

import csv, hashlib, json, re, sys
from pathlib import Path
from archive import verify, base, manifest

verify()
paths = json.loads(manifest.read_text())["files"]


def read(name):
    return list(csv.DictReader((base / name).open()))


def digest(path):
    return paths[path][1]


for p in csv.DictReader((base / "benchmarks/inputs.tsv").open(), delimiter="\t"):
    assert digest("inputs/" + p["relative_path"]) == p["sha256"]
for table in ["parity", "additional-parity"]:
    for row in read("results/" + table + ".csv"):
        key = row["artifact"]
        assert row["match"] == "True"
        assert (
            row["sha256"]
            == digest(row["run"] + "/" + key)
            == digest(row["reference"] + "/" + key)
            == row["reference_sha256"]
        )
rows = read("results/medians.csv")
assert len(rows) == 4 * (5 * 2 + 3 * 2) + 2 * 3 * 3 * 2
assert all(int(r["n"]) == (5 if r["series"] == "extended" else 3) for r in rows)
assert len(read("results/paired.csv")) == 32
assert len(read("results/holdout.csv")) == 24
assert sum(r["mode"] == "flatline" for r in read("results/holdout.csv")) == 8
assert len(read("results/timestep-check.csv")) == 224
assert all(r["decision_agrees"] == "True" for r in read("results/timestep-check.csv"))
si = read("results/si-decisions.csv")
assert [
    (int(r["FN"]), int(r["FP"]))
    for r in si
    if r["design"] == "BSIM-gcd" and r["method"] == "filtered"
] == [(10, 0), (4, 0)]
t = read("results/transactions.csv")
for d in ["gcd", "aes"]:
    for adj in ["0", ".5", ".85"]:
        for th in ["1", "4"]:
            selected = [
                r
                for r in t
                if r["design"] == d
                and r["family"] == "route"
                and r["adjust"] == adj
                and r["workers"] == th
                and r["rep"].isdigit()
            ]
            assert len(selected) == 9
            assert (
                len(
                    {
                        tuple(r[k] for k in ["wl_um", "vias", "slack_ns", "overflows", "nets"])
                        for r in selected
                    }
                )
                == 1
            )
for adj in ["0", ".5"]:
    assert {
        r["mode"] for r in t if r["rep"] == "drt" and r["adjust"] == adj and r["drc"] == "0"
    } == {"stock", "packed"}
assert len(read("01_RELATED_WORK_MATRIX.csv")) == (base / "references.bib").read_text().count(
    "@misc{"
)
for doc in base.rglob("*.md"):
    for link in re.findall(r"\[[^\]]*\]\(([^)]+)\)", doc.read_text()):
        if "://" not in link:
            assert (doc.parent / link.split("#")[0]).exists(), (doc, link)
print(
    "Validated independent electrical and route artifact identities, 100 design/mode/worker groups, analog decisions, QoR, citations and report links."
)
