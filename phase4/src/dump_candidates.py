"""Archive each native relation test, provisional key and all blocker memberships at epoch zero."""
import gzip,json,sys
from pathlib import Path
from model import Model,k,edges
src,out=map(Path,sys.argv[1:]);cfg=json.loads(src.read_text())
e=Model(cfg['rectangles'],cfg['distance'],'dependency');rows,xy=e.machine.audit()
owner={edge:i for poly,i in e.ids.items() for edge in edges(k.Polygon.from_s(poly))}
with gzip.open(out,'xt') as f:
    def line(v):print(json.dumps(v,separators=(',',':')),file=f)
    line(dict(design=cfg['design'],distance=cfg['distance'],edge_fields=['id','owner','x1','y1','x2','y2'],
              record_fields=['parent1','parent2','rule','partial_key_or_null','blocker_edge_ids','visible']))
    line(dict(edges=[[i,owner[tuple(e)],*e] for i,e in sorted(xy.items())]))
    for row in rows:line(row)
