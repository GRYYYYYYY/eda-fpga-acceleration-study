"""Run the pinned Phase 9 commands and both frozen reconstructions in a new directory."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

P10 = Path(__file__).resolve().parents[1]
ROOT = P10.parent
sys.path.insert(0, str(ROOT / "experiments/egress"))
import runner
import audit


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("release", type=Path, help="release with bin/vpr and source/")
    p.add_argument("archive", type=Path)
    p.add_argument("out", type=Path, help="new directory under this checkout")
    args = p.parse_args()
    release, out = args.release.resolve(), args.out.resolve()
    out.mkdir(parents=True)
    binary = release / "bin/vpr"
    source = release / "source"
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    lock = json.loads(runner.LOCK.read_text())
    assert sha(binary) == runner.ELF and sha(args.archive) == runner.TAR
    for batch in lock["inputs"].values():
        for name, digest in batch.items():
            assert sha(source / name) == digest, name
    files = {source / n: h for n, h in lock["inputs"]["development"].items()}
    xml = next(f for f in files if f.suffix == ".xml")
    arch = runner.slots_and_pins(xml)
    evidence = out / "evidence"
    q = evidence / "qualification"
    q.mkdir(parents=True)
    version = subprocess.check_output([binary, "--version"], cwd=q)
    assert b"9.0.0-dev+unkown" in version
    (q / "version.txt").write_bytes(version)
    prov = dict(input_sha256={str(f): h for f,h in files.items()}, binary_sha256=runner.ELF,
                source_archive_sha256=runner.TAR, vtr_release=lock["revision"],
                instrumentation_commit=subprocess.check_output(["git","rev-parse","HEAD"], cwd=ROOT,text=True).strip(),
                qualification_sha256={"version.txt":sha(q/"version.txt")})
    runner.save(q/"provenance.json", prov)
    tier = ROOT / "experiments/tier1"
    for script, argv in [("match", [xml,out/"matching.csv"]), ("check_independent",[xml,"--output",out/"independent.csv"])]:
        with (out/(script+".log")).open("w") as log:
            subprocess.run([sys.executable,tier/(script+".py"),*argv],stdout=log,check=True)
    assert (out/"matching.csv").read_bytes() == (tier/"matching.csv").read_bytes()
    assert (out/"independent.csv").read_bytes() == (tier/"check_independent.csv").read_bytes()
    runner.EVIDENCE = audit.EVIDENCE = evidence
    audit.HERE = out
    for case in runner.CASES:
        runner.run(*case,binary,files,prov,arch)
    (out/"audit").mkdir()
    audit.build(out/"audit")
    subprocess.run([sys.executable,ROOT/"experiments/binding/replay.py",out,"--out",out/"binding"],check=True)
    for fname in ("cases.csv","scopes.csv"):
        assert (out/"binding"/fname).read_bytes() == (ROOT/"experiments/binding/evidence"/fname).read_bytes()
    rows = []
    for folder in sorted(evidence.glob("*/result.json")):
        old = json.loads((ROOT/"experiments/egress/evidence"/folder.parent.name/"result.json").read_text())
        new = json.loads(folder.read_text())
        assert new["full_flow_success"]
        for ext in ("net","place","route","net.post_routing"):
            name = folder.parent.name.split("-")[0]+"."+ext
            digest = new["artifact_hashes"][name]["sha256"]
            assert digest == old["artifact_hashes"][name]["sha256"], (name, folder)
            rows.append((new["case"],name,digest))
    with (out/"reproduced_hashes.csv").open("w") as f:
        writer=csv.writer(f)
        writer.writerow(("case","artifact","sha256"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
