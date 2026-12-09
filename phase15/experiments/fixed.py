"""Pair policies within a CPU-pinned design/seed block and reverse their order."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from work import *
from concurrent.futures import ProcessPoolExecutor
def trial(arg):
    core,c,s,g,rep=arg;os.sched_setaffinity(0,{core})
    con=ROOT/'phase12/experiments'/f'{c}-{s}.xml' if g=='frac-sparse' else ROOT/'phase14/partitioning/assignments'/f'{c}-{s}-n8-sparse-margin-24.xml'
    methods=['stock','permute','full','selective','reuse','hybrid']
    if (s==7) != (rep==1):methods.reverse()
    for m in methods:
        policy='trace' if m=='stock' else 'n8-permute' if g=='n8-sparse' and m=='permute' else m
        env={'P12_POLICY':'stock'} if m=='stock' else {}
        r=run(c,s,g,f'fixed-{m}-{rep}',policy,con,env=env);print(c,s,g,m,rep,r['exit'],r['route'],flush=True)
def lane(arg):
    core,items=arg
    for c,s,g,rep in items:trial((core,c,s,g,rep))
if __name__=='__main__':
    tasks=[(c,s,g,k) for k in (0,1) for s in (1,7) for g,cs in [('frac-sparse',['C880','apex4','misex3','C6288']),('n8-sparse',['C499','C3540','C5315','ex5p'])] for c in cs]
    with ProcessPoolExecutor(4) as pool:list(pool.map(lane,[(j+12,tasks[j::4]) for j in range(4)]))
