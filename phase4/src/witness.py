"""Minimized shielding regression. Expose candidate status even when no marker exists."""
from model import Model,clean
from pathlib import Path
import json,sys
data={'a':[0,0,600,60],'b':[0,175,600,235],'screen':[-10,90,610,99]}
out={}
for name,data1 in [('screen',data),('removed',{k:v for k,v in data.items() if k!='screen'})]:
    e=Model(data1,140,'dependency');rows,xy=e.machine.audit()
    want={tuple(sorted((tuple(xy[a]),tuple(xy[b])))):(m,blocked,shown) for a,b,rule,m,blocked,shown in rows if rule==2 and m is not None}
    pair=tuple(sorted(((0,60,600,60),(600,175,0,175))))
    marker,blocked,shown=want[pair];native=tuple(marker) in clean(data1,140)
    assert shown==native==(name=='removed')
    out[name]=dict(input=data1,parents=pair,partial=marker,blockers=[xy[i] for i in blocked],native_marker=native)
with Path(sys.argv[1]).open('x') as f:json.dump(out,f,indent=1)
