#!/usr/bin/env python3
"""Assess a paired candidate against its frozen base and archive the decision."""
import statistics
import sys

sys.dont_write_bytecode = True
from run_experiment import check_review
from validate_result import (canonical, cli, digest, entry, load, lock, require, save, schema, validate)


def match(a, b):
    ma, mb = a["manifest"], b["manifest"]
    require(ma["candidate_commit"] == ma["base_commit"] == mb["base_commit"], "baseline must be unmodified shared base")
    require(ma["candidate_commit"] != mb["candidate_commit"], "comparison requires a changed candidate")
    for key in ("hypothesis_id", "loop", "tier", "base_commit", "command", "versions", "timeout_s", "cores"):
        require(ma[key] == mb[key], f"unmatched {key}")
    for key in ("benchmarks", "seeds", "metrics"):
        require(ma[key] == mb[key], f"unmatched {key}")
    require(ma.get("fixed_files", {}) == mb.get("fixed_files", {}), "unmatched fixed files")
    require(ma.get("tier_evidence", {}) == mb.get("tier_evidence", {}), "unmatched tier evidence")
    require(ma.get("noise_floors", {}) == mb.get("noise_floors", {}), "unmatched noise floors")
    for key in ("benchmarks", "budget", "acceptance", "hypothesis", "host", "harness_sha256"):
        require(a[key] == b[key], f"unmatched {key} snapshot")


def effects(a, b, policy):
    left = {(case["benchmark"], case["seed"]): case["metrics"] for case in a["cases"]}
    groups = {}
    for case in b["cases"]:
        name = case["benchmark"]
        reference = left[name, case["seed"]]
        for metric, value in case["metrics"].items():
            direction = policy["objectives"][metric]["direction"]
            require(direction in ("min", "max"), f"unsupported objective direction {direction}")
            gain = value - reference[metric]
            if "min_fraction" in policy["objectives"][metric]:
                gain /= reference[metric]
            groups.setdefault(name, {}).setdefault(metric, []).append(gain if direction == "max" else -gain)
    designs = {name: {k: statistics.median(v) for k, v in metrics.items()} for name, metrics in groups.items()}
    medians = {k: statistics.median(row[k] for row in designs.values()) for k in next(iter(designs.values()))}
    return designs, medians


def judge(a, b, reference, result, subject, review):
    m, policy = b["manifest"], b["acceptance"]
    decision = {"version": 1, "baseline_id": reference["id"], "candidate_id": result["id"],
                "subject_sha256": subject, "outcome": "reformulate", "reason": "",
                "scope": "ineligible", "pareto_relation": "ineligible", "review": review, "design_gains": {}, "median_gains": {}}
    try:
        match(a, b)
    except ValueError as exc:
        return dict(decision, reason=str(exc))
    if reference["status"] != "success" or result["status"] != "success":
        return dict(decision, reason="incomplete or invalid paired evidence")
    if (reference["artifacts_sha256"].get("evidence/executables.json") !=
            result["artifacts_sha256"].get("evidence/executables.json")):
        return dict(decision, reason="command or version-probe executable hashes differ")
    if reference["versions"] != result["versions"]:
        return dict(decision, reason="tool version outputs differ")
    gains, median = effects(reference, result, policy)
    positive = any(v > 0 for v in median.values())
    negative = any(v < 0 for v in median.values())
    relation = {(True, True): "tradeoff", (True, False): "candidate_dominates",
                (False, True): "baseline_dominates", (False, False): "equal"}[positive, negative]
    decision.update(design_gains=gains, median_gains=median, scope=b["budget"]["split"], pareto_relation=relation)
    if review and review["verdict"] in ("reject", "revise"):
        outcome = "discard" if review["verdict"] == "reject" else "reformulate"
        return dict(decision, outcome=outcome, reason=review["rationale"])
    if (m["tier"] < policy["min_keep_tier"] or len(gains) < policy["min_designs"] or
            len(m["seeds"]) < policy["min_seeds"]):
        return dict(decision, reason="screen only: replication or tier gate unmet")
    noise = m.get("noise_floors", {})
    if set(noise) != set(m["metrics"]):
        return dict(decision, reason="promotion needs a replicated baseline noise floor for every objective")

    def meaningful(metric):
        rule = policy["objectives"][metric]
        return max(rule.get("min_fraction", rule.get("min_absolute")), noise[metric])

    loss = any(-value >= meaningful(key) and value < -noise[key] for key, value in median.items())
    if loss and all(value <= noise[key] for key, value in median.items()):
        return dict(decision, outcome="discard", reason="baseline dominates beyond measured noise")
    guard = policy["max_design_regression_fraction"]
    if any(value < -guard for row in gains.values() for value in row.values()):
        return dict(decision, reason="individual design exceeds regression allowance")
    if not any(value >= meaningful(key) and value > noise[key] for key, value in median.items()):
        return dict(decision, reason="effect below the registered meaningful floor")
    if any(value < -noise[key] for key, value in median.items()) and review is None:
        return dict(decision, reason="bounded tradeoff needs explicit independent review")
    if review is None:
        return dict(decision, reason="eligible measurements need independent post-run review")
    return dict(decision, outcome="keep", reason=review["rationale"])


def main():
    parser = cli(__doc__, "baseline", "candidate")
    parser.add_argument("--digest", action="store_true", help="print the paired review subject")
    parser.add_argument("--review", help="path to a signed-off review JSON object")
    args = parser.parse_args()
    root = args.root.resolve()
    require(args.baseline != args.candidate, "baseline and candidate IDs coincide")
    a, reference = validate(root, args.baseline)
    b, result = validate(root, args.candidate)
    subject = digest({"baseline": digest(reference), "candidate": digest(result),
                      "acceptance": digest(b["acceptance"])})
    if args.digest:
        print(subject)
        return
    review = load(args.review) if args.review else None
    if review is not None:
        owners = [d[k]["owner"] for d in (a, b) for k in ("hypothesis", "candidate")]
        check_review(review, subject, owners)
    decision = judge(a, b, reference, result, subject, review)
    schema(root, "decision", decision)
    directory = root / "runs" / args.candidate / "decisions"
    latest = directory / (args.baseline + ".json")
    with lock(directory / ".lock", wait=True):
        archived = directory / "revisions" / args.baseline / (digest(decision) + ".json")
        if not archived.exists():
            save(archived, decision)
        if review is not None or not latest.exists() or not load(latest)["review"]:
            save(latest, decision)
    print(canonical(decision).decode())


if __name__ == "__main__":
    sys.exit(entry(main))
