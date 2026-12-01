"""Validate every archived member, optionally restoring into a newly created directory."""
import argparse,hashlib,json,tarfile
from pathlib import Path,PurePosixPath
phase=Path(__file__).resolve().parent.parent
ap=argparse.ArgumentParser()
ap.add_argument('--into',type=Path,help='new output directory (must not exist)')
ap.add_argument('--groups',nargs='+')
args=ap.parse_args()
if args.into:args.into.mkdir(parents=True,exist_ok=False)
evidence=phase/'evidence'
archive_sums=dict(line.rstrip().split('  ',1)[::-1] for line in (evidence/'SHA256SUMS').read_text().splitlines())
items=0
for name,sha in sorted(archive_sums.items()):
    arc=evidence/name
    if args.groups and name.removesuffix('.tar.xz') not in args.groups:continue
    h=hashlib.sha256()
    with arc.open('rb') as fin:
        while b:=fin.read(1<<20):h.update(b)
    assert h.hexdigest()==sha,arc
    meta={r['path']:r for r in map(json.loads,(evidence/name.replace('.tar.xz','.jsonl')).read_text().splitlines()) if r['included']}
    with tarfile.open(arc,'r|xz') as tar:
        for member in tar:
            path=PurePosixPath(member.name)
            assert member.isfile() and not path.is_absolute() and '..' not in path.parts
            rec=meta.pop(member.name)
            assert member.size==rec['bytes']
            h=hashlib.sha256()
            dst=None
            if args.into:
                output=args.into/path
                output.parent.mkdir(parents=True,exist_ok=True);dst=output.open('xb')
            with tar.extractfile(member) as f:
                while b:=f.read(1<<20):
                    h.update(b)
                    if dst:dst.write(b)
            if dst:dst.close()
            assert h.hexdigest()==rec['sha256'],member.name
            items+=1
    assert not meta
print('Verified archived files:',items)
