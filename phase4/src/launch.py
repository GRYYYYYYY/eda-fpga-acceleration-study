"""Run independent replays on pinned CPUs, preserving every attempt in a fresh folder."""
from concurrent.futures import ThreadPoolExecutor
import os,subprocess,sys
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir()
arms=sys.argv[2].split(',');seeds=list(map(int,sys.argv[3].split(',')));jobs=[]
cpus=sorted(os.sched_getaffinity(0))
for n,design in enumerate(('fifo1','eth_miim')):
    for i,arm in enumerate(arms):
        for j,seed in enumerate(seeds):
            if arm=='oracle' and j:continue
            name=f'{design}-{arm}-{seed}'
            jobs.append((name,cpus[(n*23+i*3+j)%len(cpus)],design,arm,seed))
def work(job):
    name,cpu,design,arm,seed=job
    with (out/(name+'.log')).open('x') as f:
        proc=subprocess.run(['taskset','-c',str(cpu),sys.executable,'phase4/src/bench.py',f'phase4/inputs/{design}.json',str(out/(name+'.gz')),arm,str(seed)],stdout=f,stderr=f)
    return name,proc.returncode,cpu
with ThreadPoolExecutor(min(36,len(jobs))) as ex:
    for row in ex.map(work,jobs):print(*row,flush=True)
