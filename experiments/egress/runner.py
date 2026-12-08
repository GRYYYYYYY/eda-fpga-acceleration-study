"""Execute the frozen development screen exactly once per case on Linux."""
import argparse
import datetime
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import traceback

from exposure import analyze
from packed import slots_and_pins

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT.parent
EVIDENCE = HERE / "evidence"
LOCK = ROOT / "experiments/input_lock.json"
SCIENTIFIC = [LOCK, ROOT / "experiments/PREREGISTRATION.md", ROOT / "experiments/PROTOCOL_ADDENDUM.md",
              ROOT / "hypotheses/INDEPENDENT_REVIEW.md"]
CASES = [(c, p, s, False) for c in ("C880", "alu4") for p in ("dense", "light") for s in (1,7)]
CASES.append(("C880", "dense", 1, True))
ELF = "5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6"
TAR = "b606c9014099b091e1857ad546f5ac3b06d39c3a59bb5088e3edde3390edc886"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def qualify():
    lock = json.loads(LOCK.read_text())
    gate_path = CACHE / "TIER1_PASS"
    gate = json.loads(gate_path.read_bytes())
    if not (gate["release"] == lock["revision"] and gate["experiment"] == "P9-EGRESS"
            and gate["state_count"] == 66 and gate["two_independent_evaluators_agree"] is True):
        raise ValueError("Tier 1 gate has not passed")
    handoff_path = CACHE / "workers/native-interface.md"
    handoff = handoff_path.read_text()
    if not all(word in handoff for word in ("Ready", ELF, TAR, lock["revision"])):
        raise ValueError("stock native worker handoff unavailable")
    binary = Path(re.search(r"^VPR=(/.*)$", handoff, re.M)[1])
    source = Path(re.search(r"^SOURCE=(/.*)$", handoff, re.M)[1])
    if sha(binary.read_bytes()) != ELF:
        raise ValueError("native ELF hash changed")
    files = {source / name: digest for name, digest in lock["inputs"]["development"].items()}
    for path, digest in files.items():
        if sha(path.read_bytes()) != digest:
            raise ValueError(f"development input hash changed {path}")
    if git("branch", "--show-current") != "p9/exposure":
        raise ValueError("incorrect worktree")
    frozen = SCIENTIFIC + sorted(HERE.glob("*.py"))
    for path in frozen:
        if git("rev-parse", f"HEAD:{path.relative_to(ROOT)}") != git("hash-object", str(path)):
            raise ValueError(f"unfrozen instrumentation or scientific input {path}")
    return lock, gate_path, handoff_path, binary, files, frozen


def number(pattern, log, cast):
    match = re.search(pattern, log, re.M)
    return cast(match[1]) if match else None


def measure(log, out, c, code):
    files = {ext: (out / f"{c}.{ext}").exists() for ext in ("net", "place", "route")}
    legal = "Completed routing consistency check successfully." in log
    place_check = "Completed placement consistency check successfully." in log
    routed = "Circuit successfully routed with a channel width factor of 300." in log
    wl = number(r"^\s*Total wirelength: (\d+),", log, int)
    raw_cpd = number(r"^Final critical path delay \(least slack\): (\S+) ns", log, str)
    cpd = float(raw_cpd) if raw_cpd else None
    if cpd is not None and (not math.isfinite(cpd) or cpd <= 0):
        cpd = None
    success = code == 0 and "VPR succeeded" in log
    grid = re.findall(r"FPGA sized to (\d+) x (\d+): (\d+) grid tiles \(([^)]+)\)", log)
    resources = re.findall(r"Netlist\s+(\d+)\s+blocks of type: (\w+)\s+Architecture\s+((?:\s*\d+\s+blocks of type: \w+)+)", log)
    counts = {kind: dict(used=int(n), supply={k:int(s) for s,k in re.findall(r"(\d+)\s+blocks of type: (\w+)", supply)})
              for n,kind,supply in resources}
    return dict(vpr_success=success, pack_file=files["net"], place_file=files["place"],
                route_file=files["route"], placement_consistency_pass=place_check,
                route_consistency_pass=legal, routed_at_width_300=routed,
                analysis_wirelength_reported=wl is not None, wirelength=wl, cpd_ns=cpd,
                final_cpd_raw=raw_cpd, grid=grid[-1] if grid else None, device_resources=counts,
                full_flow_success=success and all(files.values()) and place_check and legal and routed and wl is not None,
                router_iterations=number(r"Successfully routed after (\d+) routing iterations", log, int),
                native_errors=[l for l in log.splitlines() if "error" in l.lower() and
                               ("error " in l.lower() or "error:" in l.lower())][-12:])


def compress(path):
    raw = path.read_bytes()
    gz = path.with_name(path.name + ".gz")
    with gz.open("xb") as fd:
        fd.write(gzip.compress(raw, compresslevel=6, mtime=0))
    data = gz.read_bytes()
    if gzip.decompress(data) != raw:
        raise IOError(f"archive verification failed {path}")
    info = dict(bytes=len(raw), sha256=sha(raw), gzip_sha256=sha(data), gzip_bytes=len(data))
    path.unlink()
    return info


def run(c, policy, seed, repeat, binary, files, provenance, arch):
    case = f"{c}-{policy}-s{seed}" + ("-repeat" if repeat else "")
    out = EVIDENCE / case
    out.mkdir()  # No reuse or replacement of an attempted case.
    xml = next(p for p in files if p.suffix == ".xml")
    blif = next(p for p in files if p.name == c + ".blif")
    cmd = [str(binary), str(xml), str(blif), "--pack", "--place", "--route", "--analysis",
           "--device", "auto", "--timing_analysis", "on", "--route_chan_width", "300",
           "--num_workers", "1", "--seed", str(seed), "--target_ext_pin_util",
           "clb:1.0," + ("1.0" if policy == "dense" else "0.6")]
    wrapper = ["/usr/bin/time", "-f", "%x\t%e\t%M\t%U\t%S", "-o", "resources.tsv",
               "timeout", "--signal=KILL", "300s", *cmd]
    manifest = dict(case=case, circuit=c, repeat=repeat, policy=policy, seed=seed, cwd=str(out),
                    argv=cmd, supervisor_argv=wrapper, qualification=provenance,
                    timeout_s=300, rss_review_kib=4*1024**2, started_utc=utc())
    save(out / "manifest.json", manifest)
    start = time.monotonic()
    with (out / "console.log").open("xb") as log:
        proc = subprocess.run(wrapper, cwd=out, stdout=log, stderr=subprocess.STDOUT, check=False)
    wall = time.monotonic() - start
    end = utc()
    usage = (out / "resources.tsv").read_text().splitlines()[-1].split()
    rss = int(usage[2])
    result = dict(case=case, ended_utc=end, wall_s=wall, returncode=proc.returncode,
                  timed_out_or_killed=proc.returncode in (124,137,-9), peak_rss_kib=rss,
                  rss_exceeds_review=rss > manifest["rss_review_kib"], user_s=float(usage[3]),
                  system_s=float(usage[4]), manifest_sha256=sha((out / "manifest.json").read_bytes()))
    result.update(measure((out / "console.log").read_text(errors="replace"), out, c, proc.returncode))
    result["exposure"] = None
    if result["pack_file"]:
        try:
            record = analyze(*(out / (c + ext) for ext in (".net", ".place", ".route")), arch)
            result["exposure"] = record["summary"]
            save(out / "exposure.json", record)
        except Exception:
            result["parser_failure"] = traceback.format_exc()
    result["artifact_hashes"] = {p.name: compress(p) for p in sorted(out.iterdir())
                                 if p.is_file() and p.name != "manifest.json"}
    save(out / "result.json", result)
    print(case, "exit", proc.returncode, "full_flow", result["full_flow_success"],
          "RSS KiB", rss, flush=True)
    if result["rss_exceeds_review"]:
        raise SystemExit("4 GiB threshold exceeded; retained case for review")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", required=True)
    parser.parse_args()
    lock, gate, handoff, binary, files, frozen = qualify()
    EVIDENCE.mkdir()  # This CLI cannot silently repeat a scientific invocation.
    qual = EVIDENCE / "qualification"
    qual.mkdir()
    for path in (gate, handoff, CACHE / "native-v9.0.0/logs/verify-archive.log"):
        shutil.copyfile(path, qual / path.name)
    result = subprocess.run([str(binary), "--version"], cwd=qual, capture_output=True, check=True)
    (qual / "version.txt").write_bytes(result.stdout + result.stderr)
    if b"Version: 9.0.0-dev+unkown\nRevision: unkown\n" not in result.stdout + result.stderr:
        raise ValueError("unexpected native version")
    arch = slots_and_pins(next(p for p in files if p.suffix == ".xml"))
    save(qual / "architecture.json", arch)
    with (qual / "unit.log").open("wb") as output:
        subprocess.run(["python3", "-B", "-m", "unittest", "-v", "test_probe"], cwd=HERE,
                       stdout=output, stderr=subprocess.STDOUT, check=True)
    provenance = dict(instrumentation_commit=git("rev-parse", "HEAD"), vtr_release=lock["revision"],
                      binary_sha256=ELF, source_archive_sha256=TAR,
                      input_sha256={str(p): h for p,h in files.items()},
                      frozen_sha256={str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in frozen},
                      qualification_sha256={p.name:sha(p.read_bytes()) for p in qual.iterdir()})
    save(qual / "provenance.json", provenance)
    for case in CASES:
        run(*case, binary, files, provenance, arch)


if __name__ == "__main__":
    main()

