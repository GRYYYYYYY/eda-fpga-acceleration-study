import os,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from work import *
def lane(pair):
    core,c=pair;os.sched_setaffinity(0,{core})
    g='frac-sparse' if c in ('C880','C6288','apex4','misex3') else 'n8-sparse'
    for k in (0,1):
        for s in (1,7):
            con=ROOT/'phase12/experiments'/f'{c}-{s}.xml' if g=='frac-sparse' else ROOT/'phase14/partitioning/assignments'/f'{c}-{s}-n8-sparse-margin-24.xml'
            methods=['full','saved'] if (s==1) != bool(k) else ['saved','full']
            for m in methods:
                r=run(c,s,g,f'last-{m}-{k}','full',con,Path(os.environ.get('P15_LAST_BIN','/tmp/p15-last/vpr')),env={'P15_LAST_ROUTE':'1'} if m=='saved' else {})
                print(c,s,k,m,r['route'],flush=True)
def block(args):
    core,circuits=args
    for c in circuits:lane((core,c))
if __name__=='__main__':
    cs=('C880','C6288','apex4','misex3','C499','C3540','C5315','ex5p')
    with ProcessPoolExecutor(4) as p:list(p.map(block,[(32+i,cs[i::4]) for i in range(4)]))

