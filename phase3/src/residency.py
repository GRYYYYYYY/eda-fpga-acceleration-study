"""Measure retained incremental Python state and a compact transfer inventory."""
import json,sys,tracemalloc,gc
from pathlib import Path
from time import perf_counter_ns as clock
from engines import Boundary,Rejoin
from patch import Tight
from truth import flat
for path in map(Path,sys.argv[1:]):
    cfg=json.loads(path.read_text());data=flat(cfg)
    for name,cls in [('boundary',Boundary),('rejoin',Rejoin),('tight',Tight)]:
        gc.collect();tracemalloc.start();t=clock();e=cls(data,cfg['distance'])
        cold=clock()-t;retained,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        idx=e.index
        row=dict(design=path.stem,arm=name,traced_cold_ns=cold,retained_bytes=retained,peak_bytes=peak,
                 objects=len(data),grid_cells=len(idx.bins),grid_refs=sum(map(len,idx.bins.values())),
                 cache_cells=len(getattr(e,'cache',{})),fragments=sum(map(len,getattr(e,'cache',{}).values())),
                 spans=sum(map(len,e.spans.values())),supports=len(e.spans),markers=len(e.keys))
        print(json.dumps(row),flush=True);del e
