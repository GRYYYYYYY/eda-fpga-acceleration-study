"""Retrieve the pinned DEF bytes and check them against the pre-measurement manifest."""

import hashlib
import json
import os
from pathlib import Path
from urllib.request import urlopen

root = Path(os.getenv("P8_INPUT", "/tmp/p8-input"))
root.mkdir(parents=True, exist_ok=True)
records = json.loads(Path(__file__).with_name("upstream.json").read_text())
for name, record in records.items():
    dest = root / (name + ".def")
    data = dest.read_bytes() if dest.exists() else urlopen(record["url"]).read()
    if hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError(f"Input digest mismatch for {dest}")
    if not dest.exists():
        dest.write_bytes(data)
