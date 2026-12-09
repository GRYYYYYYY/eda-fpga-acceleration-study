"""Unconstrained upstream VPR control on the same N10 device."""
from panel import DEV,HIST,HOLD,ProcessPoolExecutor,run
def trial(job):
    c,s=job
    return run(c,s,'frac-sparse','stock-free',policy='stock')['route']
if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        print(list(pool.map(trial,[(c,s) for s in (1,7) for c in DEV+HIST+HOLD])))
