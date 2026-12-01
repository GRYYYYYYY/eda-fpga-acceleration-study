"""Compare complete live marker sets as well as both deltas. Inputs to engines are raw edits."""
from pathlib import Path
import gzip,json,sys,random
from oracle import full,digest
from engines import ARMS
from patch import Tight
from truth import apply,flat

def rows(path):
    with gzip.open(path,'rt') as f:return list(map(json.loads,f))
def check(fixture,truth,dest):
    cfg=json.loads(fixture.read_text());x=flat(cfg);base=full(x.values(),cfg['distance'])
    golden=rows(truth)
    assert base==set(map(tuple,golden[0]['base']))
    es={k:cls(x,cfg['distance']) for k,cls in {**ARMS,'tight':Tight}.items()}
    assert all(e.keys==base for e in es.values())
    prev=base
    with gzip.open(dest,'xt') as f:
        def epoch(seq,j,inverse,ops,expect):
            nonlocal prev
            row={}
            for name,e in es.items():
                _,b,r=e.transaction(ops)
                row[name]=[e.keys==expect,b==expect-prev,r==prev-expect]
            print(json.dumps(dict(seq=seq,index=j,inverse=inverse,match=row,hash=digest(expect),
                                  born=len(expect-prev),retired=len(prev-expect))),file=f)
            assert all(all(v) for name,v in row.items() if name!='fixed'),row
            prev=expect
        for j,(_,_,ops) in enumerate(cfg['transactions']):
            left=set(map(tuple,golden[j+1]['retired']));right=set(map(tuple,golden[j+1]['born']))
            undo=[[k,x.get(k)] for k,v in reversed(ops)]
            epoch('individual',j,0,ops,(base-left)|right)
            epoch('individual',j,1,undo,base)
        # Compose physically disjoint net transplants to the native pass, then unwind each edit.
        nets=[(i,t[2]) for i,t in enumerate(cfg['transactions']) if t[0]=='native-net']
        random.Random(907).shuffle(nets);history=[];state=x.copy()
        for j,ops in nets:
            history.append((j,[[k,state.get(k)] for k,v in reversed(ops)]));apply(state,ops)
            epoch('joined-pass',j,0,ops,full(state.values(),cfg['distance']))
        if nets:
            complete=next(i for i,t in enumerate(cfg['transactions']) if t[0]=='native-pass')
            assert digest(prev)==golden[complete+1]['hash']
        for j,undo in history[::-1]:
            apply(state,undo);epoch('joined-pass',j,1,undo,full(state.values(),cfg['distance']))
        assert state==x and prev==base
if __name__=='__main__':check(*map(Path,sys.argv[1:]))
