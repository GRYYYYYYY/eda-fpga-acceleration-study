"""Lossless, content-addressed NPZ bundles. ZIP members are ordinary NPY arrays."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np

def pack(stem,files):
    manifest={}
    hashes=set()
    with ZipFile(stem,'w',ZIP_DEFLATED,compresslevel=6) as archive:
        for path in files:
            keys={}
            with np.load(path,allow_pickle=False) as data:
                for k in data.files:
                    buf=io.BytesIO()
                    np.save(buf,data[k],allow_pickle=False)
                    raw=buf.getvalue()
                    h=hashlib.sha256(raw).hexdigest()
                    if h not in hashes:archive.writestr(h,raw);hashes.add(h)
                    keys[k]=h
            manifest[path.name]=keys
        archive.writestr('manifest.json',json.dumps(manifest,sort_keys=True))
def restore(stem,folder):
    folder.mkdir(parents=True,exist_ok=True)
    with ZipFile(stem) as a:
        records=json.loads(a.read('manifest.json'))
        for name,keys in records.items():
            arrays={}
            for k,h in keys.items():
                raw=a.read(h)
                assert hashlib.sha256(raw).hexdigest()==h
                arrays[k]=np.load(io.BytesIO(raw),allow_pickle=False)
            np.savez_compressed(folder/name,**arrays)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['pack','restore']);p.add_argument('bundle',type=Path);p.add_argument('folder',type=Path)
    args=p.parse_args()
    if args.action=='pack':
        files=sorted(args.folder.glob('*.npz'))
        if args.folder.name.startswith('live-'):
            trace=[json.loads(l) for l in (args.folder/'trace.jsonl').read_text().splitlines()]
            keep={f"grid{r['gen']}.npz" for r in trace if not r['gen'] or r['path']!='ports'}
            files=[p for p in files if p.name.startswith('answer') or p.name in keep]
        pack(args.bundle,files)
    else:restore(args.bundle,args.folder)
