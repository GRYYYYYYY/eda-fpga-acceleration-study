#!/usr/bin/env python3
"""Summarize terminal runs, decisions, failures and recovery gaps as JSON."""
import json
import sys
from collections import Counter

sys.dont_write_bytecode = True
from validate_result import cli, digest, entry, load, require, validate


def main():
    args = cli(__doc__).parse_args()
    root = args.root.resolve()
    events = {}
    for name in ("hypothesis_history", "experiment_history", "failure_catalog", "research_skills"):
        rows = [json.loads(line) for line in (root / "history" / (name+".jsonl")).read_bytes().splitlines() if line.strip()]
        ids = [row["id"] for row in rows]
        require(len(set(ids)) == len(ids), f"duplicate ID in {name}")
        events[name] = rows
    terminal = {row["run_id"]: row for row in events["experiment_history"] if row.get("kind") == "run"}
    incomplete, gaps = [], []
    outcomes, states = Counter(), Counter()
    accounted = 0
    for run in sorted((root / "runs").iterdir()):
        if not run.is_dir() or run.name.startswith("."):
            continue
        if not (run / "result.json").exists():
            incomplete.append(run.name)
            continue
        _, result = validate(root, run.name)
        states[result["status"]] += 1
        accounted += result["observed_case_core_seconds"]
        row = terminal.pop(run.name, None)
        if row:
            require(row["result_sha256"] == digest(result), f"ledger mismatch: {run.name}")
        else:
            gaps.append(run.name)
        for p in (run / "decisions").glob("*.json"):
            outcomes[load(p)["outcome"]] += 1
    print(json.dumps({"history_rows": {k: len(v) for k,v in events.items()}, "runs": states,
                      "decisions": outcomes, "unfinished": incomplete, "missing_run_events": gaps,
                      "missing_results": sorted(terminal), "observed_case_core_seconds": accounted}, indent=2))


if __name__ == "__main__":
    sys.exit(entry(main))
