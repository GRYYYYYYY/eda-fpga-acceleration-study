import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tarfile

archive = Path(sys.argv[1])
roots = list(map(Path, sys.argv[2:]))
names = set()
counts = {"files": 0, "directories": 0, "symlinks": 0}

def digest(stream):
    h = hashlib.sha256()
    for part in iter(lambda: stream.read(1 << 20), b""):
        h.update(part)
    return h.digest()

with tarfile.open(archive, 'r|gz') as entries:
    for entry in entries:
        name = Path(*Path(entry.name).parts[1:])
        if not name.parts:
            continue
        names.add(name)
        if entry.isreg():
            counts["files"] += 1
            with entries.extractfile(entry) as stream:
                expected = digest(stream)
        elif entry.isdir():
            counts["directories"] += 1
        elif entry.issym():
            counts["symlinks"] += 1
        else:
            raise ValueError((name, entry.type))
        for root in roots:
            path = root / name
            bits = path.lstat().st_mode
            if entry.isreg():
                assert stat.S_ISREG(bits) and (entry.mode & 0o111) == (bits & 0o111), path
                with path.open('rb') as stream:
                    assert digest(stream) == expected, path
            elif entry.isdir():
                assert stat.S_ISDIR(bits), path
            else:
                assert stat.S_ISLNK(bits) and os.readlink(path) == entry.linkname, path
    commit = entries.pax_headers.get('comment')
print(archive.name, 'commit', commit, counts, flush=True)
for root in roots:
    extras = sorted(str(item.relative_to(root)) for item in root.rglob('*') if item.relative_to(root) not in names)
    print(root, 'extra entries', len(extras), 'extras outside Catch2', [e for e in extras if not e.startswith('libs/EXTERNAL/libcatch2/')][:40], flush=True)
    assert not extras or all(e.startswith('libs/EXTERNAL/libcatch2/') for e in extras), root
