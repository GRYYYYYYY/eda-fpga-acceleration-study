"""Generate frozen single-edit cases, batch replacements and physical perturbations."""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib,json,random,sys

def read(p):
    nets=defaultdict(Counter)
    for line in p.read_text().splitlines():
        net,layer,*xy=line.split()
        if layer=='metal2': nets[net][tuple(map(int,xy))]+=1
    return nets

def fixture(src,out):
    left,right=(read(src/f'{j}.shapes') for j in (0,4))
    rectangles={}; edits={}; names=[]
    for n in sorted(left.keys()|right.keys()):
        ops=[]
        for box in sorted(left[n].keys()|right[n].keys()):
            for i in range(max(left[n][box],right[n][box])):
                key=str(len(names));names.append([n,box,i])
                if i<left[n][box]: rectangles[key]=box
                if (i<left[n][box])!=(i<right[n][box]): ops.append([key,box if i<right[n][box] else None])
        if ops: edits[n]=ops
    tx=[['native-net',[n],ops] for n,ops in edits.items()]
    ns=list(edits)
    for j in range(0,len(ns),8):
        batch=ns[j:j+8];tx.append(['native-batch',batch,sum((edits[n] for n in batch),[])])
    tx.append(['native-pass',ns,sum(edits.values(),[])])
    rng=random.Random(307)
    for i,key in enumerate(rng.sample(sorted(rectangles),min(210,len(rectangles)))):
        a,b,c,d=rectangles[key];mode=i%3
        if mode==0:
            # Shrink the short dimension of a real figure by one half.
            if c-a<=d-b: c=a+max(1,(c-a)//2)
            else: d=b+max(1,(d-b)//2)
            op=[key,[a,b,c,d]]
        else:
            dx,dy=(75,0) if i%2 else (0,-75)
            op=[key if mode==1 else 'added'+key,[a+dx,b+dy,c+dx,d+dy]]
        tx.append([('narrow','move','insert')[mode],[names[int(key)][0]],[op]])
    data=dict(design=src.name,distance=140,dbu_per_um=2000,rectangles=rectangles,objects=names,
              transactions=tx,source={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (src/'0.shapes',src/'4.shapes')})
    with out.open('x') as f:json.dump(data,f,separators=(',',':'))
if __name__=='__main__':fixture(Path(sys.argv[1]),Path(sys.argv[2]))
