#!/usr/bin/env python3
"""Replay the acceptance and recovery tests in newly created local Git repositories."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
ADAPTER = '''import json, os, sys, time
from pathlib import Path

out = Path(os.environ["EDA_OUTPUT"])
design = os.environ["EDA_BENCHMARK"]
seed = int(os.environ["EDA_SEED"])
inputs = json.loads(os.environ["EDA_INPUTS"])
assert f"designs/{design}.txt" in inputs
# A fresh checkout must not see the previous invocation's temporary files.
with Path("local-marker").open("x") as marker:
    marker.write(str(seed))
print("adapter-started", flush=True)
if len(sys.argv) > 1 and sys.argv[1] == "sleep":
    time.sleep(2)
setting = int(Path("cad/setting").read_text())
if setting < 0:
    sys.exit(7)
value = setting * (int(Path(f"designs/{design}.txt").read_text()) + seed)
(out / "witness.txt").write_text(f"{design} {seed} {setting}")
metrics = {"runtime_s": value}
if sys.argv[1:] == ["research"]:
    revised = Path("research_harness/rule").read_text() == "reviewed"
    metrics = {"decision_accuracy": 0.95 if revised else 0.80, "model_tokens": 110 if revised else 100}
(out / "metrics.json").write_text(json.dumps({"valid": True, "metrics": metrics}))
'''


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


def read(path):
    return json.loads(path.read_bytes())


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def cmd(args, cwd=None, code=0):
    p = subprocess.run(args, cwd=cwd, text=True, capture_output=True)
    require(p.returncode == code, f"{args} returned {p.returncode}\n{p.stdout}\n{p.stderr}")
    return p.stdout.strip() if code == 0 else p.stdout + p.stderr


def replay(directory):
    repo, h = directory / "fixture-repo", directory / "harness"
    repo.mkdir()
    for name in ("schemas", "scripts", "evaluation"):
        shutil.copytree(SOURCE / name, h / name)
    for name in ("history", "search", "runs"):
        (h / name).mkdir()
    for name in ("hypothesis_history", "experiment_history", "failure_catalog", "research_skills"):
        (h / "history" / (name + ".jsonl")).touch()

    def git(*args):
        return cmd(["git", *args], repo)

    git("init", "-q", "-b", "main")
    git("config", "user.name", "EDA fixture")
    git("config", "user.email", "fixture@invalid")
    git("config", "commit.gpgsign", "false")
    for name, value in {"cad/setting":"100", "designs/one.txt":"1", "designs/two.txt":"2",
                        "research_harness/rule":"fixed", "adapter.py":ADAPTER,
                        "mock-prerequisites.json":json.dumps({"fixture_only":True,"tiers":[0,1,2,3]})}.items():
        path = repo / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(value)
    git("add", ".")
    git("commit", "-qm", "frozen fixture and independent evaluator")
    base = git("rev-parse", "HEAD")
    git("branch", "historical", base)
    commits = {"baseline": base}
    for label, value in (("fast", 90), ("slow", 106), ("broken", -1), ("mixed", 95), ("zero", 0)):
        git("switch", "-qc", label, base)
        (repo / "cad/setting").write_text(str(value))
        if label == "mixed":
            (repo / "research_harness/rule").write_text("second surface")
        git("commit", "-qam", label)
        commits[label] = git("rev-parse", "HEAD")
    git("switch", "-qc", "meta", base)
    (repo / "research_harness/rule").write_text("reviewed")
    git("commit", "-qam", "one research harness rule")
    meta_commit = git("rev-parse", "HEAD")
    git("switch", "-q", "main")
    (repo / "cad/setting").write_text("user's uncommitted edit")
    (repo / "user-notes").write_text("private notes stay outside every clone")
    original = (git("show-ref"), git("status", "--porcelain"), git("worktree", "list", "--porcelain"))

    history = {"id":"older-note","kind":"observation","evidence":["fixture"]}
    (h/"history/failure_catalog.jsonl").write_text(json.dumps(history) + "\n")
    node = {"id":"mechanism","loop":"A","owner":"author","parent_id":None,"mechanism":"one tunable integer",
            "prediction":"10 percent lower synthetic runtime","falsifier":"no matched reduction"}
    meta_node = dict(node, id="study", loop="B", mechanism="one reviewer rule",
                     prediction="improved decision accuracy", falsifier="worse decisions or higher cost")
    write(h/"search/hypothesis_tree.json", {"version":1,"nodes":[node,meta_node]})
    rows = [{"id":k,"hypothesis_id":"mechanism","loop":"A","owner":"engineer","base_commit":base,
             "candidate_commit":v,"editable_paths":["cad"]} for k,v in commits.items()]
    commits.update(meta_base=base, meta_fast=meta_commit)
    for label in ("meta_base", "meta_fast"):
        rows.append(dict(rows[0], id=label, hypothesis_id="study", loop="B", candidate_commit=commits[label],
                         editable_paths=["research_harness"]))
    write(h/"search/candidate_registry.json", {"version":1,"candidates":rows})
    benches = []
    for name in ("one", "two"):
        path = f"designs/{name}.txt"
        benches.append({"id":name,"family":"tiny","split":"development",
                        "files":{path:hashlib.sha256((repo/path).read_bytes()).hexdigest()}})
    write(h/"evaluation/benchmark_registry.yaml", {"version":1,"benchmarks":benches})
    policy = h/"evaluation/acceptance_policy.yaml"
    # The fixture uses the same floors and replication count as the shipped policy.
    require(read(policy)["min_seeds"] == 3, "fixture expects the Phase 9 promotion policy")

    def args(script, *a):
        return [sys.executable,"-B",str(h/"scripts"/(script+".py")),*map(str,a),"--root",str(h)]

    def run(script, *a, code=0):
        return cmd(args(script,*a), code=code)

    def review(subject, who="independent"):
        return dict(reviewer=who, subject_sha256=subject, verdict="approve", rationale="Reviewed fixture evidence and validity")

    def manifest(label, id_, tier=3, **kw):
        m = dict(id=id_,candidate_id=label,hypothesis_id="mechanism",loop="A",owner="engineer",tier=tier,
                 repo=str(repo),base_commit=base,candidate_commit=commits[label],benchmarks=["one","two"],
                 seeds=[1,3,7],timeout_s=4,cores=1,command=[sys.executable,"adapter.py"],
                 versions={"python":[sys.executable,"--version"]},metrics=["runtime_s"],
                 fixed_files={"adapter.py":hashlib.sha256((repo/"adapter.py").read_bytes()).hexdigest()},review=None)
        if tier >= 2:
            gate = "mock-prerequisites.json"
            m["tier_evidence"] = {str(t): gate for t in range(tier)}
            m["fixed_files"][gate] = hashlib.sha256((repo/gate).read_bytes()).hexdigest()
        m.update(kw)
        m.setdefault("noise_floors", {k:0.0 for k in m["metrics"]})
        path = directory / (id_+".json")
        write(path,m)
        if tier >= 2:
            m["review"] = review(run("run_experiment",path,"--digest"))
            write(path,m)
        return path

    def check(name, condition=True):
        require(condition, name)
        print("PASS", name, flush=True)

    def verdict(baseline, candidate, reviewed=True):
        options = []
        if reviewed:
            token = run("compare_candidates",baseline,candidate,"--digest")
            report = directory/(candidate+"-review.json")
            write(report,review(token))
            options = ["--review",report]
        return json.loads(run("compare_candidates",baseline,candidate,*options))

    b = manifest("baseline","ref")
    fast = manifest("fast","faster")
    run("run_experiment",b)
    run("run_experiment",fast)
    check("two designs x three seeds; six clean worktrees per side",
          len(read(h/"runs/faster/result.json")["cases"]) == 6)
    rep = run("validate_result","faster")
    check("input, console, version and output evidence verified", "success" in rep)
    unsigned = verdict("ref","faster",False)
    approved = verdict("ref","faster")
    check("independent post-review gates a 10% paired effect",
          unsigned["outcome"] == "reformulate" and approved["outcome"] == "keep" and
          abs(approved["median_gains"]["runtime_s"] - 0.10) < 1e-10 and len(approved["design_gains"]) == 2)
    report = directory/"faster-review.json"
    write(report,review(approved["subject_sha256"],"ENGINEER"))
    check("self-review cannot approve", "independent" in run("compare_candidates","ref","faster","--review",report,code=2))
    run("run_experiment",fast)
    run("recover_experiment","faster")
    check("idempotent replay keeps both decision revisions and one run event",
          len(list((h/"runs/faster/decisions/revisions/ref").glob("*.json"))) == 2 and
          (h/"history/experiment_history.jsonl").read_text().count('"id":"run.faster"') == 1)
    slow = manifest("slow","slower")
    run("run_experiment",slow)
    check("baseline-dominated candidate is discarded", verdict("ref","slower")["outcome"] == "discard")
    only = manifest("fast","one-case",benchmarks=["one"])
    one_ref = manifest("baseline","one-ref",benchmarks=["one"])
    run("run_experiment",only)
    run("run_experiment",one_ref)
    check("single design and unmatched cohorts cannot earn keep",
          verdict("one-ref","one-case")["outcome"] == "reformulate" and
          "unmatched" in verdict("ref","one-case")["reason"])
    revised = dict(loop="B", hypothesis_id="study", command=[sys.executable,"adapter.py","research"],
                   metrics=["decision_accuracy","model_tokens"])
    meta_base = manifest("meta_base","meta-ref",**revised)
    meta_fast = manifest("meta_fast","meta-trial",**revised)
    run("run_experiment",meta_base)
    run("run_experiment",meta_fast)
    tradeoff = verdict("meta-ref","meta-trial")
    check("Loop B accuracy versus token-cost Pareto tradeoff leaves both candidates",
          tradeoff["outcome"] == "reformulate" and tradeoff["median_gains"]["model_tokens"] < 0 and
          tradeoff["median_gains"]["decision_accuracy"] > 0)
    for label, run_id in (("baseline","noisy-ref"),("fast","noisy-trial")):
        run("run_experiment",manifest(label,run_id,noise_floors={"runtime_s":0.12}))
    check("replicated baseline uncertainty can exceed the practical floor",
          "below" in verdict("noisy-ref","noisy-trial")["reason"])
    fail = manifest("broken","bad",0,benchmarks=["one","two"],seeds=[1])
    check("nonzero exits retained for all cases and entered in failure catalog",
          "exited 7" in run("run_experiment",fail,code=1) and len(read(h/"runs/bad/result.json")["cases"]) == 2)
    run("validate_result","bad")
    zero = manifest("zero","invalid-metric",0,benchmarks=["one"],seeds=[1])
    check("invalid adapter measurements fail closed", "positive" in run("run_experiment",zero,code=1))
    bad_scope = manifest("mixed","both-loops",0,benchmarks=["one"],seeds=[1])
    check("opposite-loop Git edit rejected", "outside registered" in run("run_experiment",bad_scope,code=1))
    unreviewed = manifest("fast","unsigned",2)
    m = read(unreviewed)
    m["review"] = None
    write(unreviewed,m)
    check("preflight required at tier 2", "review requires" in run("run_experiment",unreviewed,code=2))
    gated = manifest("fast","over-budget",0,timeout_s=31,seeds=[1])
    check("per-case budget enforced before launch", "budget exceeded" in run("run_experiment",gated,code=2))
    held = manifest("fast","wrong-split",4)
    check("heldout tier rejects development inputs", "split" in run("run_experiment",held,code=2))
    timed = manifest("fast","timeout",0,benchmarks=["one"],seeds=[1],timeout_s=1,
                     command=[sys.executable,"adapter.py","sleep"])
    check("wall timeout sealed with console log", "timeout after 1 s" in run("run_experiment",timed,code=1))

    abandoned = manifest("fast","interrupted",0,benchmarks=["one"],seeds=[1],
                         command=[sys.executable,"adapter.py","sleep"])
    with subprocess.Popen(args("run_experiment",abandoned),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as child:
        log = h/"runs/interrupted/evidence/case-0000/console.log"
        deadline = time.monotonic()+15
        while not (log.is_file() and b"adapter-started" in log.read_bytes()):
            require(time.monotonic() < deadline and child.poll() is None, "adapter start timed out")
            time.sleep(0.02)
        child.kill()
        child.wait()
    check("orphan monitor retains run lock after runner SIGKILL",
          "active operation" in run("recover_experiment","interrupted",code=2))
    deadline = time.monotonic()+10
    while True:
        proc = subprocess.run(args("recover_experiment","interrupted"),text=True,capture_output=True)
        if proc.returncode == 0:
            break
        require("active operation" in proc.stderr and time.monotonic()<deadline, proc.stderr)
        time.sleep(0.1)
    run("recover_experiment","interrupted")
    check("interrupted evidence sealed once and original failure history preserved",
          read(h/"runs/interrupted/result.json")["status"] == "interrupted" and
          (h/"history/failure_catalog.jsonl").read_text().count('"id":"failure.interrupted"') == 1 and
          json.loads((h/"history/failure_catalog.jsonl").read_text().splitlines()[0]) == history)
    # Simulate loss of the second ledger publication after the result is durable.
    catalog = h/"history/failure_catalog.jsonl"
    catalog.write_bytes(b"".join(line for line in catalog.read_bytes().splitlines(True)
                                 if json.loads(line)["id"] != "failure.bad"))
    run("recover_experiment","bad")
    run("recover_experiment","bad")
    check("post-seal recovery repairs missing failure event exactly once",
          catalog.read_text().count('"id":"failure.bad"') == 1)
    raw = h/"runs/faster/evidence/case-0000/output/witness.txt"
    original_bytes = raw.read_bytes()
    raw.write_bytes(b"changed")
    check("offline evidence modification detected", "inventory mismatch" in run("validate_result","faster",code=2))
    raw.write_bytes(original_bytes)
    prior = read(fast)
    prior["timeout_s"] = 5
    write(fast,prior)
    check("run ID cannot be rebound", "another manifest" in run("run_experiment",fast,code=2))
    prior["timeout_s"] = 4
    write(fast,prior)
    source_now = (git("show-ref"), git("status","--porcelain"), git("worktree","list","--porcelain"))
    check("all source refs, historical branch, dirty checkout and worktree list preserved",
          original == source_now and (repo/"cad/setting").read_text() == "user's uncommitted edit")
    check("candidate branch lives in the private clone",
          cmd(["git","-C",str(h/"runs/faster/worktree"),"symbolic-ref","--short","HEAD"]) == "eda-run/faster")
    summary = json.loads(run("summarize_history"))
    check("history reconciles every terminal run", not any(summary[k] for k in ("unfinished","missing_run_events","missing_results")))
    print(json.dumps(summary,indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workdir",type=Path,help="retain an inspectable fixture in a new directory")
    args = parser.parse_args()
    if args.workdir:
        work = args.workdir.resolve()
        work.mkdir(parents=True,exist_ok=False)
        replay(work)
    else:
        with tempfile.TemporaryDirectory(prefix="eda-harness-fixture-") as d:
            replay(Path(d))


if __name__ == "__main__":
    main()
