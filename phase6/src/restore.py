"""Recreate the reference-run file tree from the checked-in compressed data."""
import gzip,shutil,sys
from pathlib import Path
from archive import restore
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
for p in sorted((root/'results/raw').glob('*.zip')):restore(p,out/p.stem)
for p in sorted((root/'results/traces').glob('*.gz')):
    if p.name.endswith('-events.jsonl.gz'):
        path=out/p.name.removesuffix('-events.jsonl.gz')/'events.jsonl.gz'
    elif p.name.endswith('-guides.json.gz'):
        path=out/p.name.removesuffix('-guides.json.gz')/'guides.json.gz'
    else:
        path=out/p.name.removesuffix('.jsonl.gz')/'trace.jsonl'
    path.parent.mkdir(exist_ok=True)
    if path.suffix=='.gz':shutil.copyfile(p,path)
    else:path.write_bytes(gzip.decompress(p.read_bytes()))
