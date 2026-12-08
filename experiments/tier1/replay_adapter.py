"""Replay the sealed Tier 1 result through the EDA experiment manager."""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

here = Path(__file__).resolve().parent
out = Path(os.environ["EDA_OUTPUT"])
start = time.perf_counter()
subprocess.run([sys.executable, "-I", str(here / "match.py"), sys.argv[1],
                str(out / "matching.csv")], check=True)
elapsed = time.perf_counter() - start
actual = hashlib.sha256((out / "matching.csv").read_bytes()).hexdigest()
expected = json.loads((here / "gate.json").read_text())["hashes"]["matching.csv"]
(out / "metrics.json").write_text(json.dumps({
    "valid": actual == expected,
    "metrics": {"runtime_s": elapsed},
    "expected_sha256": expected,
    "observed_sha256": actual
}) + "\n")
