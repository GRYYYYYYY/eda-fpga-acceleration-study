#!/usr/bin/env python3
"""Run a registered candidate in fresh worktrees of a private scratch clone."""
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path, PurePosixPath

sys.dont_write_bytecode = True
from validate_result import (canonical, case_grid, cli, cost, digest, entry, filehash,
                             identifier, inventory, load, lock, metrics_at, record_history,
                             require, save, schema, validate)


def select(rows, field, key):
    matches = [row for row in rows if row.get(field) == key]
    require(len(matches) == 1, f"need exactly one registered {field}={key}")
    return matches[0]


def relative(name):
    path = PurePosixPath(name)
    require(bool(path.parts) and not path.is_absolute() and str(path) == name and
            ".." not in path.parts and ".git" not in path.parts and "\0" not in name,
            f"expected normalized repository-relative path: {name!r}")
    return name


def check_review(review, subject, owners, approval=False):
    require(isinstance(review, dict) and set(review) == {"reviewer", "subject_sha256", "verdict", "rationale"},
            "review requires reviewer, subject_sha256, verdict and rationale")
    name = review["reviewer"].strip().casefold()
    require(name and name not in {who.strip().casefold() for who in owners}, "independent reviewer required")
    require(review["subject_sha256"] == subject, "stale review subject")
    require(review["verdict"] in ("approve", "revise", "reject") and review["rationale"].strip(),
            "review requires verdict and rationale")
    require(not approval or review["verdict"] == "approve", "preflight not approved")


def snapshot(root, m):
    schema(root, "experiment", m)
    require(Path(m["repo"]).is_absolute() and Path(m["repo"]).is_dir(), "repo must be an absolute local checkout")
    budget = load(root / "evaluation/budget_policy.yaml")["tiers"][str(m["tier"])]
    acceptance = load(root / "evaluation/acceptance_policy.yaml")
    h = select(load(root / "search/hypothesis_tree.json")["nodes"], "id", m["hypothesis_id"])
    schema(root, "hypothesis", h)
    c = select(load(root / "search/candidate_registry.json")["candidates"], "id", m["candidate_id"])
    require(h["loop"] == m["loop"], "hypothesis loop mismatch")
    for key in ("loop", "hypothesis_id", "owner", "base_commit", "candidate_commit"):
        require(m[key] == c[key], f"candidate registry mismatch: {key}")
    editable = c.get("editable_paths", [])
    require(isinstance(editable, list), "editable_paths must be a list")
    for path in editable:
        relative(path)
    require(m["base_commit"] == m["candidate_commit"] or editable, "changed candidate requires scoped paths")
    surfaces = acceptance["loop_paths"]
    for side in ("A", "B"):
        for prefix in surfaces[side]:
            relative(prefix)
    require(all(x != y and not x.startswith(y + "/") and not y.startswith(x + "/")
                for x in surfaces["A"] for y in surfaces["B"]), "loop paths overlap")
    require(all(any(path == prefix or path.startswith(prefix + "/") for prefix in surfaces[m["loop"]])
                for path in editable), "editable_paths outside the registered loop surface")
    require(set(m.get("noise_floors", {})) <= set(m["metrics"]), "unknown noise floor objective")
    require(set(m["metrics"]).issubset(acceptance["objectives"]), "unknown objective")
    require(len(case_grid(m)) <= budget["max_cases"] and m["timeout_s"] <= budget["max_timeout_s"] and
            m["cores"] <= min(budget["max_cores"], len(os.sched_getaffinity(0))) and
            cost(m) <= budget["max_core_seconds"], "tier budget exceeded")
    if m["review"] is not None or budget["review_required"]:
        check_review(m["review"], digest(dict(m, review=None)), [c["owner"], h["owner"]], approval=True)
    if m["tier"] >= 2:
        evidence = m.get("tier_evidence", {})
        require(set(evidence) == {str(i) for i in range(m["tier"])},
                "higher tiers need reviewed evidence for each cheaper tier")
        require(all(path in m.get("fixed_files", {}) for path in evidence.values()),
                "tier evidence must be bound to fixed file hashes")
    registry = load(root / "evaluation/benchmark_registry.yaml")["benchmarks"]
    benches = {}
    for name in m["benchmarks"]:
        b = select(registry, "id", name)
        require(b["family"] and b["split"] == budget["split"], "wrong benchmark split or missing family")
        files = b["files"]
        require(isinstance(files, dict) and files, "benchmark needs materialized design inputs")
        # Renamed copies of an input set cannot count as independent designs.
        fingerprint = sorted(files.values())
        aliases = [row["id"] for row in registry if sorted((row.get("files") or {}).values()) == fingerprint]
        require(aliases == [name], f"duplicate design inputs: {aliases}")
        fixed = m.get("fixed_files", {})
        for path, sha in {**files, **fixed}.items():
            relative(path)
            require(re.fullmatch("[0-9a-f]{64}", sha), f"invalid SHA-256 for {path}")
            require(files.get(path, sha) == sha, f"conflicting hash for {path}")
        benches[name] = {k: b[k] for k in ("family", "split", "files")}
    return {"manifest": m, "hypothesis": h, "candidate": c, "benchmarks": benches,
            "budget": budget, "acceptance": acceptance}


def git(cwd, *args):
    cmd = ["git", "-c", "core.hooksPath=/dev/null", "-C", str(cwd), *map(str, args)]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    require(p.returncode == 0, f"git {args[0]}: {p.stderr.decode(errors='replace').strip()}")
    return p.stdout


def prepare_repo(run, data):
    m = data["manifest"]
    repo = run / "repository.git"
    git(run, "clone", "--quiet", "--no-local", "--bare", "--", m["repo"], repo)
    for rev in (m["base_commit"], m["candidate_commit"]):
        # A local checkout can have a detached candidate which clone did not advertise.
        git(repo, "fetch", "--quiet", "--no-tags", "--", m["repo"], rev)
        require(git(repo, "cat-file", "-t", rev).strip() == b"commit", "expected a commit object")
    base, candidate = m["base_commit"], m["candidate_commit"]
    git(repo, "merge-base", "--is-ancestor", base, candidate)
    paths = [os.fsdecode(p) for p in git(repo, "diff", "--no-renames", "--name-only", "-z",
                                         base, candidate, "--").split(b"\0") if p]
    allowed = data["candidate"].get("editable_paths", [])
    for name in paths:
        require(any(name == p or name.startswith(p + "/") for p in allowed),
                f"change outside registered {m['loop']} scope: {name}")
    frozen = set(m.get("fixed_files", {}))
    for bench in data["benchmarks"].values():
        frozen.update(bench["files"])
    require(frozen.isdisjoint(paths), "candidate changes a matched input or evaluator")
    branch = "eda-run/" + m["id"]
    git(repo, "worktree", "add", "--quiet", "-b", branch, run / "worktree", candidate)
    save(run / "evidence/provenance.json", {"branch": branch, "base": base, "candidate": candidate,
                                            "changed_paths": paths})
    return repo


def check_files(work, files):
    for name, expected in files.items():
        path = work / name
        require(path.resolve() == path and path.is_file(), f"missing regular input {name}")
        git(work, "ls-files", "--error-unmatch", "--", name)
        require(filehash(path) == expected, f"content hash differs for {name}")


def monitor():
    """Keep the per-run lock alive until the command group exits, even if the runner dies."""
    conf = load(sys.argv[2])
    affinity = conf["affinity"]
    os.sched_setaffinity(0, affinity)
    start = time.monotonic()
    result = {"returncode": None, "reason": ""}
    with open(conf["log"], "wb") as log:
        try:
            proc = subprocess.Popen(conf["argv"], cwd=conf["cwd"], env=conf["env"], stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                result["returncode"] = proc.wait(timeout=conf["timeout_s"])
                if proc.returncode:
                    result["reason"] = f"adapter exited {proc.returncode}"
            except subprocess.TimeoutExpired:
                result["reason"] = f"timeout after {conf['timeout_s']} s"
            finally:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
        except OSError as exc:
            result["reason"] = str(exc)
    result["elapsed_s"] = round(time.monotonic() - start, 6)
    save(Path(conf["receipt"]), result)


def invoke(directory, work, argv, env, timeout, affinity, fd, log):
    receipt = directory / "invocation.json"
    request = directory / "request.json"
    save(request, {"cwd": str(work), "argv": argv, "env": env, "timeout_s": timeout,
                   "affinity": affinity, "receipt": str(receipt), "log": str(log)})
    with subprocess.Popen([sys.executable, "-B", __file__, "--monitor", str(request)],
                          start_new_session=True, pass_fds=(fd.fileno(),)) as monitor_process:
        try:
            monitor_process.wait()
        except KeyboardInterrupt:
            monitor_process.wait()
            raise
    require(monitor_process.returncode == 0 and receipt.is_file(), "invocation monitor interrupted")
    return load(receipt)


def host(m):
    return {"machine": platform.machine(), "node": platform.node(), "kernel": platform.release(),
            "affinity": sorted(os.sched_getaffinity(0))[:m["cores"]]}


def execute(run, data, fd):
    m = data["manifest"]
    repo = prepare_repo(run, data)
    pinned = sorted(os.sched_getaffinity(0))[:m["cores"]]
    env = {"PATH": os.environ["PATH"], "LANG": "C", "LC_ALL": "C", "TZ": "UTC",
           "OMP_NUM_THREADS": str(m["cores"]), "OPENBLAS_NUM_THREADS": str(m["cores"]),
           "PYTHONDONTWRITEBYTECODE": "1"}
    binaries = {}
    for name in {m["command"][0], *(argv[0] for argv in m["versions"].values())}:
        if "/" in name:
            executable = (run / "worktree" / name).resolve()
        else:
            hit = shutil.which(name, path=env["PATH"])
            require(hit, f"executable missing from PATH: {name}")
            executable = Path(hit)
        binaries[name] = filehash(executable)
    save(run / "evidence/executables.json", binaries)
    versions = {}
    for i, (name, argv) in enumerate(sorted(m["versions"].items())):
        directory = run / "evidence" / f"probe-{i:04d}"
        directory.mkdir()
        log = directory / "console.log"
        receipt = invoke(directory, run / "worktree", argv, env, min(15, m["timeout_s"]), pinned, fd, log)
        require(not receipt["reason"], f"version probe {name}: {receipt['reason']}")
        require(log.stat().st_size <= 1024 * 1024, f"version probe {name}: use a shorter version command")
        version = log.read_text(errors="replace").strip()
        require(version, f"empty version for {name}")
        versions[name] = version
    save(run / "evidence/versions.json", versions)
    failures = []
    for i, (name, seed) in enumerate(case_grid(m)):
        directory = run / "evidence" / f"case-{i:04d}"
        output = directory / "output"
        output.mkdir(parents=True)
        work = run / "worktrees" / f"case-{i:04d}"
        git(repo, "worktree", "add", "--quiet", "--detach", work, m["candidate_commit"])
        files = {**data["benchmarks"][name]["files"], **m.get("fixed_files", {})}
        check_files(work, files)
        case_env = dict(env, EDA_BENCHMARK=name, EDA_SEED=str(seed), EDA_INPUTS=canonical(files).decode(),
                        EDA_OUTPUT=str(output))
        receipt = invoke(directory, work, m["command"], case_env, m["timeout_s"], pinned, fd, directory/"console.log")
        case = dict(receipt, benchmark=name, seed=seed, status="failed", metrics={})
        if not case["reason"]:
            try:
                check_files(work, files)
                require(all(not p.is_symlink() and (p.is_file() or p.is_dir()) for p in output.rglob("*")),
                        "output contains a symlink or special file")
                case["metrics"] = metrics_at(output / "metrics.json", m["metrics"], data["acceptance"]["objectives"])
                case["status"] = "success"
            except (OSError, ValueError, TypeError) as exc:
                case["reason"] = str(exc)
        save(directory / "case.json", case)
        if case["status"] == "failed":
            failures.append(f"{name} seed {seed}: {case['reason']}")
    require(not failures, " | ".join(failures))


def seal(root, run, status, reason):
    data = load(run / "input.json")
    m = data["manifest"]
    evidence = run / "evidence"
    versions = evidence / "versions.json"
    cases = [load(p) for p in sorted(evidence.glob("case-*/case.json"))]
    result = {"version": 1, "id": m["id"], "status": status, "reason": reason,
              "input_sha256": digest(data), "versions": load(versions) if versions.exists() else {},
              "host": data["host"], "cases": cases, "artifacts_sha256": inventory(run),
              "reserved_core_seconds": cost(m),
              "observed_case_core_seconds": sum(c["elapsed_s"] for c in cases) * m["cores"]}
    schema(root, "result", result)
    save(run / "result.json", result)
    validate(root, m["id"])
    record_history(root, result)
    return result


def main():
    parser = cli(__doc__, "manifest")
    parser.add_argument("--digest", action="store_true", help="print preflight review subject")
    args = parser.parse_args()
    root = args.root.resolve()
    m = load(args.manifest)
    schema(root, "experiment", m)
    if args.digest:
        print(digest(dict(m, review=None)))
        return 0
    run = root / "runs" / identifier(m["id"])
    with lock(root / "runs/.locks" / m["id"]) as fd:
        if (run / "input.json").exists():
            require(load(run / "input.json")["manifest"] == m, "run ID already binds another manifest")
            require((run / "result.json").is_file(), "unfinished run; use recover_experiment.py")
            _, result = validate(root, m["id"])
            record_history(root, result)
        else:
            data = snapshot(root, m)
            data["capture_format"] = 2
            data["host"] = host(m)
            scripts = Path(__file__).resolve().parent
            data["harness_sha256"] = {p.name: filehash(p) for p in sorted(scripts.glob("*.py"))}
            require(not run.exists(), "unexpected existing run directory")
            staging = Path(tempfile.mkdtemp(prefix=".admitting-", dir=run.parent))
            save(staging / "input.json", data)
            (staging / "evidence").mkdir()
            os.rename(staging, run)
            status, reason = "success", ""
            try:
                execute(run, data, fd)
            except (OSError, ValueError, TypeError, KeyboardInterrupt) as exc:
                status, reason = "failed", str(exc) or type(exc).__name__
            result = seal(root, run, status, reason)
    print(f"{run / 'result.json'} {result['status']} {result['reason']}".rstrip())
    return 0 if result["status"] == "success" else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--monitor"]:
        monitor()
    else:
        sys.exit(entry(main))
