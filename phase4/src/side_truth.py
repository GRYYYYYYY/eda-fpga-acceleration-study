"""Clean geometric oracle for the two different Phase 3 output contracts."""
from pathlib import Path
import gzip,json,sys
from model import P3
from coverage import load_cases,oracle as cut_oracle
from oracle import full as axis_oracle,digest
from bench import apply
def run(src,out,contract,shard,parts):
    base,cuts,tx=load_cases(src);cfg=json.loads(src.read_text())
    def check(m,c):return cut_oracle(m,c) if contract=='cut' else axis_oracle(m.values(),140)
    initial=check(base,cuts)
    with gzip.open(out,'xt') as f:
        for j,(kind,ops) in enumerate(tx):
            if j%parts!=shard or (contract=='axis' and j>=len(cfg['transactions'])):continue
            m,c=base.copy(),cuts.copy();prev=initial
            undo=[(l,k,(m if l=='m' else c).get(k)) for l,k,v in reversed(ops)]
            for inv,ed in enumerate([ops,undo]):
                for l,k,v in ed:apply(m if l=='m' else c,[(k,v)])
                want=check(m,c)
                print(json.dumps(dict(index=j,inverse=inv,hash=digest(want),bh=digest(want-prev),rh=digest(prev-want),born=len(want-prev),retired=len(prev-want))),file=f)
                prev=want
            assert prev==initial and m==base and c==cuts
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],int(sys.argv[4]),int(sys.argv[5]))
