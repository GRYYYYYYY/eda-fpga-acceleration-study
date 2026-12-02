"""Pack original bytes once per chunk. Verify every file and optionally restore it."""

import argparse, hashlib, json, os, zipfile
from pathlib import Path

base = Path(__file__).resolve().parents[1]
archives = base / "results/raw"
manifest = base / "benchmarks/raw.json"


def pack(src):
    archives.mkdir(exist_ok=True)
    chunks = {}
    files = {}
    z = None
    try:
        for p in sorted(src.rglob("*")):
            if not p.is_file() or p.suffix == ".so" or p.name == "run.lock":
                continue
            digest = hashlib.sha256()
            keys = []
            with p.open("rb") as f:
                while b := f.read(4 << 20):
                    digest.update(b)
                    k = hashlib.sha256(b).hexdigest()
                    keys.append(k)
                    if k in chunks:
                        continue
                    if z is None or z.fp.tell() > 16 << 20:
                        if z:
                            z.close()
                        name = f"bundle-{len(set(chunks.values())):03d}.zip"
                        z = zipfile.ZipFile(
                            archives / name, "w", zipfile.ZIP_DEFLATED, compresslevel=5
                        )
                    z.writestr(k, b)
                    chunks[k] = name
            files[p.relative_to(src).as_posix()] = [p.stat().st_size, digest.hexdigest(), keys]
    finally:
        if z:
            z.close()
    manifest.write_text(json.dumps(dict(chunks=chunks, files=files), separators=(",", ":")) + "\n")


def verify(dest=None):
    m = json.loads(manifest.read_text())
    bundles = {}
    previous = set()
    try:
        for p, (size, digest, keys) in m["files"].items():
            if dest is None and (digest, size, tuple(keys)) in previous:
                continue
            h = hashlib.sha256()
            n = 0
            f = None
            if dest:
                target = dest / p
                target.parent.mkdir(exist_ok=True, parents=True)
                f = target.open("wb")
            try:
                for k in keys:
                    a = m["chunks"][k]
                    if a not in bundles:
                        bundles[a] = zipfile.ZipFile(archives / a)
                    data = bundles[a].read(k)
                    assert hashlib.sha256(data).hexdigest() == k
                    if f:
                        f.write(data)
                    h.update(data)
                    n += len(data)
            finally:
                if f:
                    f.close()
            assert n == size and h.hexdigest() == digest, p
            previous.add((digest, size, tuple(keys)))
    finally:
        for z in bundles.values():
            z.close()
    print("Verified", len(m["files"]), "paths,", len(m["chunks"]), "unique chunks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["pack", "verify", "restore"])
    parser.add_argument("directory", nargs="?", type=Path)
    arg = parser.parse_args()
    if arg.mode == "pack":
        pack(arg.directory)
    else:
        verify(arg.directory if arg.mode == "restore" else None)
