"""Attribution replay. Computed after timing. Count merged components among scanned boxes."""
import gzip,json,sys
from pathlib import Path
import klayout.db as k
from engines import ARMS
import engines
from patch import Tight
from p3scan import scan
from truth import flat
def replay(source,out):
    cfg=json.loads(source.read_text());data=flat(cfg);capture=[]
    def observed(boxes,*args):
        capture.extend(boxes)
        return scan(boxes,*args)
    with gzip.open(out,'xt') as f:
        for name,cls in {**ARMS,'tight':Tight}.items():
            eng=cls(data,cfg['distance']);engines.scan=observed
            for j,(_,_,ops) in enumerate(cfg['transactions']):
                for inv,edits in enumerate((ops,[[k,data.get(k)] for k,v in reversed(ops)])):
                    capture.clear()
                    row,b,r=eng.transaction(edits,True)
                    # Geometry physically read, pooled over directions and epochs.
                    boxes=set(capture);reg=k.Region()
                    for box in boxes:reg.insert(k.Box(*box))
                    print(json.dumps(dict(arm=name,index=j,inverse=inv,distinct_boxes=len(boxes),
                         pooled_components=reg.merged().count(),initial=row['initial'],expanded=row['expanded'],
                         visited_edges=row['visited_edges'],candidate_pairs=row['candidate_pairs'],
                         exact_evaluations=row['exact_evaluations'],reason=row['reason'],fallback=row['fallback'],
                         descriptor=row['descriptor'],born=len(b),retired=len(r)),separators=(',',':')),file=f)
            engines.scan=scan
if __name__=='__main__':replay(*map(Path,sys.argv[1:]))
