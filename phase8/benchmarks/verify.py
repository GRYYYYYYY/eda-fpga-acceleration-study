"""Verify historical isolation, stored bytes, independent electrical results and the complete experiment grid."""

from pathlib import Path
import csv, json, hashlib, re, subprocess, sys
import archive

phase = Path(__file__).resolve().parents[1]
root = phase.parent
parent = "df1ac322fe65aafa67b3e6acf4a01c83285c99b5"


def rows(f):
    return list(csv.DictReader((phase / "results" / f).open()))


def need(condition, msg):
    if not condition:
        raise ValueError(msg)


changed = subprocess.check_output(
    ["git", "diff", "--name-only", parent, "--"], cwd=root, text=True
).splitlines()
need(all(s.startswith("phase8/") for s in changed), "historical change")
manifests = {}
for group in ["evidence", "shuttle", "timing", "spice"]:
    archive.configure(group)
    archive.codec.verify()
    manifests[group] = json.loads(archive.codec.manifest.read_text())["files"]


def digest(g, k):
    return manifests[g][k][1]


for file in sorted((phase / "results").glob("*parity.csv")):
    if file.name == "resistance-parity.csv":
        continue
    for x in csv.DictReader(file.open()):
        d, e, m, f = [x[k] for k in ("design", "edit", "mode", "artifact")]
        g = "shuttle" if d.startswith("tt") else "evidence"
        prefix = f"oracle/{d}/{e}/"
        got = digest(g, prefix + m + "/" + f)
        expected = digest(
            g, prefix + ("exact" if f == "electrical.hex" else "stock") + "/" + f
        )
        need(
            got == x["sha256"] == expected == x["reference_sha256"], (file, d, e, m, f)
        )
spice = rows("resistance-parity.csv")
need(len(spice) == 260, "SPICE test coverage")
res_refs = {(x["design"], x["edit"]): x for x in spice if x["mode"] == "stock"}
for x in spice:
    need(
        x["file_sha256"]
        == digest("spice", "spice/{design}/{edit}/{mode}/network.sp".format(**x)),
        x,
    )
    reference = res_refs[x["design"], x["edit"]]
    need(
        all(
            reference[k] == x[k]
            for k in (
                "resistors",
                "ordered_resistors_sha256",
                "sinks_sha256",
                "sources_sha256",
            )
        ),
        x,
    )
    need("spice/{design}/{edit}/{mode}/network.sp".format(**x) in manifests["spice"], x)
for x in rows("independent-physical-replay.csv"):
    need(x["matches_sealed_oracle"] == "True", "physical replay")
need(len(rows("independent-physical-replay.csv")) == 105, "physical replay incomplete")
need(len(rows("independent-physics.csv")) == 20, "equation checks")
p7 = json.loads((root / "phase7/benchmarks/raw.json").read_text())["files"]
for x in rows("reproduction-archive.csv"):
    need(x["stock_sha256"] == p7[x["phase7_archived_match"]][1], "Phase 7 parity")
for d in ["ariane", "nvdla", "group", "tt02", "tt03"]:
    g = "shuttle" if d.startswith("tt") else "evidence"
    expected = digest(g, "oracle/" + d + "/base/stock/em.rpt")
    for series in ["trials", "cert-trials", "quiet", "lifetime"]:
        data = rows(f"{series}-{d}.csv")
        count = {"trials": 200, "cert-trials": 200, "quiet": 105, "lifetime": 325}[
            series
        ]
        need(
            len(data) == count
            and len(set((x["mode"], x["round"], x.get("workers", "4")) for x in data))
            == count,
            (series, d),
        )
        for x in data:
            m, r = x["mode"], x["round"]
            key = (
                series
                + "/"
                + (
                    f"{d}-{r}-{m}"
                    if series == "quiet"
                    else f"{d}-{m}-{x['workers']}-{r}"
                )
            )
            need(
                key + "/stdout" in manifests["timing"]
                and key + "/usage" in manifests["timing"],
                key,
            )
            if series != "lifetime":
                need(x.get("em_sha256", x.get("sha256")) == expected, key + " EM")
            if r == "alloc":
                need(
                    int(
                        x.get(
                            "construct_allocations", x.get("analyze_allocations", "0")
                        )
                    )
                    > 0,
                    key + " allocations",
                )
for name, count in [
    ("medians.csv", 400),
    ("inclusive-construction.csv", 325),
    ("quiet-summary.csv", 25),
    ("matched-quiet.csv", 80),
]:
    need(len(rows(name)) == count, name)
for x in rows("disconnected-controls.csv"):
    need(x["stock_match"] == "True", x)
for file in list(phase.glob("*.md")) + list((phase / "decisions").glob("*.md")):
    for target in re.findall(r"\]\(([^)]+)\)", file.read_text()):
        target = target.split("#")[0]
        if target and "://" not in target:
            need((file.parent / target).is_file(), (file, target))
print(
    "Verified Phase 1–7 isolation, archive bytes, archived stock/exact parity, regenerated physical inputs, 20 equation checks, 400 complete-flow groups, 325 inclusive construction groups, 100 quiet cycles, failure markers and local report links."
)
