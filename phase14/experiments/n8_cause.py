from panel import *
def trial(job):
    c,s=job;con=ROOT/'phase13/partitions'/f'{c}-{s}-hash.xml'
    return run(c,s,'n8-remote','placer-control',con,'remote')['route']
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:print(list(pool.map(trial,[(c,s) for c in ('C1908','C3540','dalu') for s in (1,7)])))
