#!/usr/bin/env python3
"""Validate one sealed evidence bundle. Shared format and ledger routines."""
import argparse
import contextlib
import fcntl
import hashlib
import json
import math
import os
import re
import stat
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identifier(value):
    require(isinstance(value, str) and IDENT.fullmatch(value), f"invalid ID {value!r}")
    return value


def load(path):
    return json.loads(Path(path).read_bytes())


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def filehash(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def replace(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(data)
        temp.flush()
        os.fsync(temp.fileno())
    os.replace(temp.name, path)
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def save(path, value):
    replace(path, json.dumps(value, indent=2, sort_keys=True, allow_nan=False).encode() + b"\n")


@contextlib.contextmanager
def lock(path, wait=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as fd:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except BlockingIOError as exc:
            raise ValueError(f"active operation owns {path}") from exc
        yield fd


def schema(root, name, value):
    """Evaluate the vocabulary used in the four shipped Draft 2020-12 schemas."""
    def walk(spec, v, p):
        if "anyOf" in spec:
            for option in spec["anyOf"]:
                try:
                    walk(option, v, p)
                    return
                except ValueError:
                    pass
            raise ValueError(f"{p}: does not match any allowed shape")
        if "enum" in spec:
            require(v in spec["enum"], f"{p}: unsupported value {v!r}")
        if "const" in spec:
            require(canonical(v) == canonical(spec["const"]), f"{p}: wrong constant")
        types = {"string": str, "integer": int, "array": list, "object": dict,
                 "null": type(None), "number": (int, float)}
        if "type" in spec:
            t = spec["type"]
            require(isinstance(v, types[t]) and type(v) is not bool, f"{p}: expected {t}")
        if type(v) in (int, float):
            require(math.isfinite(v), f"{p}: nonfinite value")
            for key, passed in (("minimum", v >= spec.get("minimum", v)),
                                ("maximum", v <= spec.get("maximum", v)),
                                ("exclusiveMinimum", "exclusiveMinimum" not in spec or v > spec["exclusiveMinimum"])):
                require(passed, f"{p}: violates {key}")
        if isinstance(v, str):
            require(len(v) >= spec.get("minLength", 0), f"{p}: empty string")
            if "pattern" in spec:
                require(re.fullmatch(spec["pattern"], v), f"{p}: malformed string")
        if isinstance(v, list):
            require(len(v) >= spec.get("minItems", 0), f"{p}: insufficient items")
            if spec.get("uniqueItems"):
                require(len(set(map(canonical, v))) == len(v), f"{p}: duplicate item")
            for i, item in enumerate(v):
                walk(spec.get("items", {}), item, f"{p}[{i}]")
        if isinstance(v, dict):
            require(len(v) >= spec.get("minProperties", 0), f"{p}: insufficient properties")
            missing = set(spec.get("required", [])) - v.keys()
            require(not missing, f"{p}: missing {sorted(missing)}")
            props = spec.get("properties", {})
            for key, item in v.items():
                rule = props.get(key, spec.get("additionalProperties", True))
                require(rule is not False, f"{p}: unexpected {key}")
                if isinstance(rule, dict):
                    walk(rule, item, f"{p}.{key}")
    walk(load(root / "schemas" / f"{name}.schema.json"), value, name)


def inventory(run):
    evidence = run / "evidence"
    result = {}
    if evidence.exists():
        for path in sorted(evidence.rglob("*")):
            mode = path.lstat().st_mode
            if stat.S_ISREG(mode):
                value = filehash(path)
            elif stat.S_ISLNK(mode):
                value = digest({"symlink": os.readlink(path)})
            elif stat.S_ISDIR(mode):
                continue
            else:
                value = digest({"special_mode": mode})
            result[str(path.relative_to(run))] = value
    return result


def metrics_at(path, names, objectives):
    require(path.is_file() and not path.is_symlink(), f"missing regular {path}")
    packet = load(path)
    require(isinstance(packet, dict) and packet.get("valid") is True, "adapter validity check failed")
    values = packet.get("metrics")
    require(isinstance(values, dict) and set(values) == set(names), "objective names differ")
    for name, v in values.items():
        require(type(v) in (float, int) and math.isfinite(v), f"nonfinite objective {name}")
        if "min_absolute" in objectives[name]:
            require(0 <= v <= 1, f"rate outside [0,1]: {name}")
        else:
            require(v > 0, f"ratio objective must be positive: {name}")
    return values


def cost(manifest):
    return len(manifest["benchmarks"]) * len(manifest["seeds"]) * manifest["timeout_s"] * manifest["cores"]


def case_grid(m):
    return [(b, s) for b in m["benchmarks"] for s in m["seeds"]]


def validate(root, run_id):
    run = root / "runs" / identifier(run_id)
    data = load(run / "input.json")
    m = data["manifest"]
    result = load(run / "result.json")
    schema(root, "experiment", m)
    schema(root, "result", result)
    require(run_id == m["id"] == result["id"], "run identity mismatch")
    require(digest(data) == result["input_sha256"], "input digest mismatch")
    require(inventory(run) == result["artifacts_sha256"], "evidence inventory mismatch")
    require(result["reserved_core_seconds"] == cost(m), "reservation mismatch")
    require(result["host"] == data["host"], "host mismatch")
    versions_path = run / "evidence/versions.json"
    require(result["versions"] == (load(versions_path) if versions_path.exists() else {}), "version record mismatch")
    for index, name in enumerate(sorted(result["versions"])):
        probe = run / "evidence" / f"probe-{index:04d}"
        require((probe / "console.log").read_text(errors="replace").strip() == result["versions"][name],
                "version probe log mismatch")
    grid = case_grid(m)
    cases = result["cases"]
    require([(c["benchmark"], c["seed"]) for c in cases] == grid[:len(cases)], "case coverage mismatch")
    success = result["status"] == "success"
    if success:
        require(len(cases) == len(grid) and set(result["versions"]) == set(m["versions"]), "incomplete run")
        require(not result["reason"], "success has failure reason")
        # Format 1 recorded version-probe logs. Format 2 also seals executable hashes.
        if data.get("capture_format", 1) >= 2 or (run / "evidence/executables.json").exists():
            binary_map = load(run / "evidence/executables.json")
            require(set(binary_map) == {m["command"][0], *(v[0] for v in m["versions"].values())}
                    and all(re.fullmatch("[a-f0-9]{64}", v) for v in binary_map.values()), "missing binary identities")
        provenance = load(run / "evidence/provenance.json")
        require(provenance["base"] == m["base_commit"] and provenance["candidate"] == m["candidate_commit"]
                and provenance["branch"] == "eda-run/" + run_id, "Git provenance mismatch")
    else:
        require(result["reason"].strip(), "failure needs a reason")
    observed = sum(c["elapsed_s"] for c in cases) * m["cores"]
    require(math.isclose(result["observed_case_core_seconds"], observed), "observed cost mismatch")
    for i, c in enumerate(cases):
        directory = run / "evidence" / f"case-{i:04d}"
        record = load(directory / "case.json")
        require(record == c, "case journal mismatch")
        invocation = load(directory / "invocation.json")
        require(all(c[key] == invocation[key] for key in ("returncode", "elapsed_s")), "invocation receipt mismatch")
        if c["status"] == "success":
            require(c["returncode"] == 0 and not c["reason"], "invalid successful case")
            require(c["metrics"] == metrics_at(directory / "output/metrics.json", m["metrics"], data["acceptance"]["objectives"]),
                    "case metrics differ from raw metrics")
            require((directory / "console.log").is_file(), "case log missing")
        else:
            require(not success and not c["metrics"] and c["reason"], "invalid failed case")
    ledger = root / "history/experiment_history.jsonl"
    if ledger.exists():
        for line in ledger.read_bytes().splitlines():
            if line.strip():
                row = json.loads(line)
                if row.get("id") == "run." + run_id:
                    require(row["result_sha256"] == digest(result), "sealed result differs from ledger")
    return data, result


def record_history(root, result):
    run_id = result["id"]
    event = {"id": "run." + run_id, "kind": "run", "run_id": run_id, "status": result["status"],
             "input_sha256": result["input_sha256"], "result_sha256": digest(result),
             "evidence": [f"runs/{run_id}/result.json"]}
    targets = [("experiment_history", event)]
    if result["status"] != "success":
        targets.append(("failure_catalog", dict(event, id="failure." + run_id, kind="failure", reason=result["reason"])))
    with lock(root / "history/.events.lock", wait=True):
        for name, row in targets:
            path = root / "history" / (name + ".jsonl")
            previous = path.read_bytes() if path.exists() else b""
            found = [entry for line in previous.splitlines() if line.strip()
                     for entry in [json.loads(line)] if entry.get("id") == row["id"]]
            require(not found or found == [row], f"conflicting history {row['id']}")
            if not found:
                newline = b"" if not previous or previous.endswith(b"\n") else b"\n"
                replace(path, previous + newline + canonical(row) + b"\n")


def cli(description, *names):
    parser = argparse.ArgumentParser(description=description)
    for name in names:
        parser.add_argument(name)
    parser.add_argument("--root", type=Path, default=ROOT, help="harness root")
    return parser


def entry(main):
    try:
        return main()
    except (KeyError, TypeError, ValueError, OSError, OverflowError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def main():
    args = cli(__doc__, "id").parse_args()
    _, result = validate(args.root.resolve(), args.id)
    print(f"{result['id']} evidence verified ({result['status']})")


if __name__ == "__main__":
    sys.exit(entry(main))
