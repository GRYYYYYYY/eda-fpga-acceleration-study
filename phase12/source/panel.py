"""Compare native policies on identical copy-on-write VPR proposal states."""
import os,sys
from concurrent.futures import ProcessPoolExecutor
from flow import P,circuits,run
def trial(pair):
    c,s=pair
    os.environ['P12_PANEL_STRIDE']='1' if c in ('C880','ten','cm138a') else '24'
    return run(c,s,'panel',root=P/'results/panel')
if __name__=='__main__':
    cs=circuits[-2:] if sys.argv[1]=='held' else circuits[:-2]
    with ProcessPoolExecutor(3) as pool:list(pool.map(trial,[(c,s) for c in cs for s in (1,7)]))
