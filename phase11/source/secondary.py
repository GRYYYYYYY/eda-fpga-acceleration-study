"""Additional independent-fabric scalar boundary and equal-budget symmetry controls."""
import sys
from native import P,run
sys.path.insert(0,str(P/'oracle'))
from study import run as local
from rr import make
if __name__=='__main__':
    make('simple',['spread'])
    for seed in (1,7):
        order=['C880','cm138a']
        for c in (order if seed==1 else order[::-1]):
            run('simple',c,seed)
            for arm in ('sparse','spread'):local('simple',c,seed,arm)
        local('simple','four',seed,'spread')
