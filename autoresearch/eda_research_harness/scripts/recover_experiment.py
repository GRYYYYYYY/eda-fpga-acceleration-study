#!/usr/bin/env python3
"""Seal an abandoned run or reconcile an already sealed run with the ledgers."""
import sys

sys.dont_write_bytecode = True
from run_experiment import seal
from validate_result import cli, entry, identifier, lock, record_history, require, validate


def main():
    args = cli(__doc__, "id").parse_args()
    root = args.root.resolve()
    run = root / "runs" / identifier(args.id)
    require((run / "input.json").is_file(), f"no admitted manifest at {run}")
    with lock(root / "runs/.locks" / args.id):
        if (run / "result.json").is_file():
            _, result = validate(root, args.id)
            record_history(root, result)
        else:
            result = seal(root, run, "interrupted", "runner exited before terminal seal; replay under a new ID")
    print(f"{args.id} {result['status']} reconciled")


if __name__ == "__main__":
    sys.exit(entry(main))
