from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,sys,os
out=Path(sys.argv[1]);out.mkdir()
jobs=[]
for d in ('fifo1','eth_miim'):
    p=f'phase4/inputs/{d}.json'
    jobs.append((d+'-models',['phase4/src/representations.py',p,str(out/(d+'-models.gz'))]))
    for arm in ['axis-boundary','axis-fixed','axis-closure','axis-rejoin','axis-full','cut-certified','cut-cached']:
        for seed in (1,7,23):
            name=f'{d}-{arm}-{seed}'
            jobs.append((name,['phase4/src/sidearms.py',p,str(out/(name+'.gz')),arm,str(seed)]))
def run(item):
    i,(name,args)=item
    with (out/(name+'.log')).open('x') as f:
        rc=subprocess.run(['taskset','-c',str(sorted(os.sched_getaffinity(0))[(64+i)%len(os.sched_getaffinity(0))]),sys.executable,*args],stdout=f,stderr=f).returncode
    return name,rc
with ThreadPoolExecutor(24) as ex:
    for row in ex.map(run,enumerate(jobs)):print(*row,flush=True)
