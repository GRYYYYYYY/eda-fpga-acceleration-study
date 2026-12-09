"""Tune on development only, then execute frozen policy schedules."""
from pathlib import Path
import sys,statistics
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'partitioning'))
from exchange import *
METHODS=list(KEYS)
def work(job):
    c,s,g,m,b=job
    if m=='free':return run(c,s,g,'free',policy='permute')['route']
    a=f'{m}-{b}';con=assignment(c,s,g,m,b)
    if con is None:
        # Reference packing failed before any group contract existed.
        dump(folder(c,s,g,a)/'upstream.json',dict(c=c,seed=s,graph=g,arm=a,route=False,reason='reference_packing_failed'))
        return False
    return run(c,s,g,a,con,policy='remote' if g.startswith('n8') else 'permute')['route']
def batch(jobs):
    with ProcessPoolExecutor(int(os.environ.get('P14_WORKERS',12))) as pool:
        for job,ok in zip(jobs,pool.map(work,jobs)):print(*job,ok,flush=True)
def choose():
    choices={}
    for m in METHODS:
        opts=[12,24];data=[[json.loads((folder(c,s,'frac-sparse',f'{m}-{b}')/'receipt.json').read_bytes()) for c in DEV for s in (1,7)] for b in opts]
        common=[j for j in range(6) if all(rs[j]['route'] for rs in data)]
        def key(k):
            return (-sum(r['route'] for r in data[k]),*[sum(data[k][j][metric]/min(rs[j][metric] for rs in data) for j in common) for metric in ('cpd','wl')],opts[k])
        choices[m]=opts[min(range(2),key=key)]
    dump(OUT/'experiments/selected.json',choices)
if __name__=='__main__':
    stage=sys.argv[1];jobs=[]
    if stage=='tune':
        for s in (1,7):
            for c in DEV:
                for m in (METHODS if s==1 else METHODS[::-1]):
                    for b in ((12,24) if s==1 else (24,12)):jobs.append((c,s,'frac-sparse',m,b))
        batch(jobs);choose()
    else:
        selected=json.loads((OUT/'experiments/selected.json').read_text())
        for g in (['frac-sparse'] if stage=='primary' else ['n8-sparse','n8-remote','n8-full']):
            for s in (1,7):
                for c in (DEV+HIST+HOLD if stage=='primary' else N8):
                    methods=(['free']+([] if c in DEV else METHODS)) if stage=='primary' else ['balanced','comm','tc','owner','margin']
                    for m in (methods if s==1 else methods[::-1]):jobs.append((c,s,g,m,selected.get(m,0)))
        batch(jobs)
