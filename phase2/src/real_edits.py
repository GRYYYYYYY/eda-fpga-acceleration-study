"""Use native Nangate M1 and via1 material changes between consecutive router passes."""
from collections import Counter
import json,sys
from pathlib import Path
from fixtures import box
src=Path(__file__).resolve().parent.parent
dest=Path(sys.argv[1]);dest.mkdir()
inputs=src/'runs/rcgeom02'
def rectangles(path):
    out=Counter()
    for line in path.read_text().splitlines():
        n,l,*xy=line.split()
        if l in ('metal1','via1'):out[n,l,tuple(map(int,xy))]+=1
    return out
base=rectangles(inputs/'base.txt')
ids={}
routes={}
for shape,count in sorted(base.items()):
    ids[shape]=[]
    for j in range(count):
        i=str(len(routes)); ids[shape].append(i)
        n,l,xy=shape;routes[i]=box('met1' if l=='metal1' else 'mcon',*xy)
ops=[]
if len(sys.argv)>2:
    final=rectangles(Path(sys.argv[2]))
    all_diffs=base-final | (final-base)
    nets=sorted({shape[0] for shape in all_diffs})
    snapshots=[(n,Counter({s:c for s,c in base.items() if s[0]!=n})+Counter({s:c for s,c in final.items() if s[0]==n})) for n in nets]
else:
    snapshots=[(p.stem,rectangles(p)) for p in sorted(inputs.glob('edit*.txt'))]
for label,target in snapshots:
    edits=[]
    for s,count in (base-target).items():
        edits.extend([['route',i,'',None] for i in ids[s][:count]])
    for s,count in (target-base).items():
        n,l,xy=s
        for j in range(count):
            edits.append(['route','add'+str(len(edits)),'',box('met1' if l=='metal1' else 'mcon',*xy)])
    ops.append([label,edits])
(dest/'router-gcd.json').write_text(json.dumps(dict(design='GCD actual routes',routes=routes,masters={},instances={},transactions=ops),separators=(',',':')))
