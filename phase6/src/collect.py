"""Retain lossless reference snapshots and hierarchical raw transaction/command traces."""
import gzip,os,json,shutil
from pathlib import Path
from archive import pack
root=Path(__file__).resolve().parents[1]
wd=Path(os.environ.get('P6_RUN','/tmp/p6-runs'))
traces=root/'results/traces';traces.mkdir(exist_ok=True)
logs=root/'logs/native';logs.mkdir(exist_ok=True)
for path in sorted(wd.iterdir()):
    trace=path/'trace.jsonl'
    generated=path/'events.jsonl.gz';guide=path/'guides.json.gz'
    if trace.exists():
        if trace.stat().st_size==0:raise ValueError(path)
        with gzip.open(traces/(path.name+'.jsonl.gz'),'wb') as out:out.write(trace.read_bytes())
    for source in (generated,guide):
        if source.exists():shutil.copyfile(source,traces/(path.name+'-'+source.name))
    if (path/'log').exists():
        with gzip.open(logs/(path.name+'.log.gz'),'wb') as out:out.write((path/'log').read_bytes())
    if path.name=='tool-aes-connected' or path.name.startswith('route-') or (path.name.startswith('topo-') and path.name.endswith('-oracle')):
        pack(root/'results/raw'/(path.name+'.zip'),sorted(path.glob('*.npz')))
