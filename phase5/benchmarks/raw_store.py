"""Store duplicate large native dumps once; verify every digest before removal/restore."""
import argparse
import csv
import gzip
import hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
store=root/'results'/'raw_objects'
manifest=root/'benchmarks'/'raw_manifest.tsv'
def sha(b):return hashlib.sha256(b).hexdigest()

def pack():
    if manifest.exists():raise FileExistsError(manifest)
    store.mkdir(exist_ok=True)
    rows=[]
    for p in sorted((root/'profiling').rglob('*')):
        if not p.is_file():continue
        if not (p.name.startswith('psm_') or p.name in ['incidence.txt','em.rpt','gcd_sky130hd.vcd','gcd.vvp'] or p.suffix in ['.route','.net','.post_routing','.maps','.aig'] or (p.suffix=='.rpt' and p.stat().st_size>50000)):continue
        data=p.read_bytes();digest=sha(data)
        dest=store/(digest+'.gz')
        if not dest.exists():dest.write_bytes(gzip.compress(data,compresslevel=6,mtime=0))
        if sha(gzip.decompress(dest.read_bytes()))!=digest:raise ValueError(dest)
        rows.append((p.relative_to(root),len(data),digest))
    with manifest.open('x') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['path','bytes','sha256']);w.writerows(rows)
    for path,_,digest in rows:
        target=root/path
        if sha(target.read_bytes())!=digest:raise ValueError(target)
        target.unlink()

def restore(target):
    for r in csv.DictReader(manifest.open(),delimiter='\t'):
        data=gzip.decompress((store/(r['sha256']+'.gz')).read_bytes())
        if sha(data)!=r['sha256'] or len(data)!=int(r['bytes']):raise ValueError(r['path'])
        if target:
            p=target/r['path'];p.parent.mkdir(parents=True,exist_ok=True)
            if p.exists() and sha(p.read_bytes())!=r['sha256']:raise FileExistsError(p)
            p.write_bytes(data)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['pack','verify','restore'])
    parser.add_argument('target',nargs='?',type=Path)
    args=parser.parse_args()
    if args.mode=='pack':pack()
    elif args.mode=='restore' and not args.target:parser.error('restore needs a destination phase5 directory')
    else:restore(args.target)
