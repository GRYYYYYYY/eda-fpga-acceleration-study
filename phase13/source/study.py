from concurrent.futures import ProcessPoolExecutor
from native import *
sys.path.insert(0,str(P/'solvers'));from assign import assign
def trial(job):
    c,s,stage=job
    if stage=='baseline':
        run(c,s,'free')
        part=assign(c,s,'hash')
        run(c,s,'hash',constraints=part,policy='permute')
    elif stage=='methods':
        for m in (['comm','local'] if s==1 else ['local','comm']):
            part=assign(c,s,m)
            run(c,s,m,constraints=part,policy='permute')
            if m=='local':run(c,s,'local-stock',constraints=part)
    elif stage=='fabric':
        for graph in (['n8-full','n8-sparse','n8-remote'] if s==1 else ['n8-remote','n8-sparse','n8-full']):
            run(c,s,graph,graph,constraints=OUT/'partitions'/f'{c}-{s}-hash.xml')
    print(job,flush=True)
if __name__=='__main__':
    stage=sys.argv[1];cs=['C1908','dalu','C3540'] if stage=='fabric' else DESIGNS
    with ProcessPoolExecutor(8) as pool:list(pool.map(trial,[(c,s,stage) for s in (1,7) for c in (cs if s==1 else cs[::-1])]))
