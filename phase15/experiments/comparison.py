"""Freeze tuning on three historical development designs, then unblind large designs."""
import sys,itertools,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'partitioning'))
from assign import *
from concurrent.futures import ProcessPoolExecutor
DEV=('C499','alu2','C6288')
LARGE=('spla','apex1','apex3','ex1010','pdc')
BUDGET={'external':[5,10],'ml-tc':[12,24],'owner':[12,24],'ml-combined':[12,24]}
def compare(j):
    c,s,g,m,b,tune=j;label=f'{m}-{b}'
    try:
        contract=None if m=='stock' else assignment(c,s,g,m,b)
        assert m=='stock' or contract
    except ValueError as e:
        print('PARTITION FAILED',j,str(e),flush=True);return
    policies=['full'] if tune else ['permute','full']
    if s==7:policies.reverse()
    for p in policies:
        r=run(c,s,g,'compare-'+label+'-'+p,p,contract);print(c,s,g,m,b,p,r['route'],flush=True)
def pool(jobs):
    with ProcessPoolExecutor(6) as p:list(p.map(compare,jobs,chunksize=1))
def select():
    scores={}
    for m,bb in BUDGET.items():
        by={}
        for b in bb:
            by[b]={}
            for c,s in itertools.product(DEV,(1,7)):
                p=folder(c,s,'frac-sparse',f'compare-{m}-{b}-full')/'receipt.json'
                if p.exists():
                    r=json.loads(p.read_bytes())
                    if r['route']:by[b][c,s]=r
        common=set(by[bb[0]]) & set(by[bb[1]])
        def score(b):
            cuts=[]
            for c,s in sorted(common):
                f=OUT/'partitioning/assignments'/f'{c}-{s}-frac-sparse-{m}-{b}.json'
                cuts.append(json.loads(f.read_bytes())['after']['C'])
            return (-len(by[b]),statistics.median(by[b][k]['cpd'] for k in common) if common else 0,sum(cuts),b)
        scores[m]={'chosen':min(bb,key=score),'scores':{b:score(b) for b in bb},'paired':len(common)}
    dump(OUT/'experiments/tuning.json',scores)
    return scores
if __name__=='__main__':
    stage=sys.argv[1]
    if stage=='dev':
        pool([(c,s,'frac-sparse',m,b,True) for c,s in itertools.product(DEV,(1,7)) for m,bb in BUDGET.items() for b in (bb if s==1 else bb[::-1])]);select()
    else:
        scores=json.loads((OUT/'experiments/tuning.json').read_bytes())
        jobs=[(c,s,'large',m,b,False) for c,s in itertools.product(LARGE,(1,7)) for m,b in [('stock',0),*((m,k['chosen']) for m,k in scores.items())]]
        pool(jobs)

