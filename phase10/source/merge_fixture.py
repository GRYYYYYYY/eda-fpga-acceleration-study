"""Find a concrete native merge on the existing four-output fixture, in seed order."""
from native import run,DEFAULT,ARCH,P
from pathlib import Path
import gzip,json,sys
from itertools import combinations
sys.path.insert(0,str(P/'oracle'))
from inputs import design,original,STOCK,validate_routes
from search import Model
from check import verify

folder=P/'fixtures/multiple'
attempts=[]
for seed in range(2,33):
    case=f'multiple-merge-s{seed}'
    run(DEFAULT,case,folder/'multiple.blif',seed,ARCH,folder/'constraints.xml')
    rows,pack,loc,_,raw=design(case)
    trees=validate_routes(raw('route'),pack,loc)
    record=dict(case=case,merges=[])
    for b,i in rows.values():
        bindings={n:next(iter(trees[n]['pins'])) for n in i['sinks']}
        owners={n:pack.owners[n][0].fle for n in bindings}
        for a,c in combinations(bindings,2):
            if owners[a]!=owners[c] and bindings[a]//2==bindings[c]//2:
                record['merges'].append([a,c])
        if record['merges']:
            m=Model(i,STOCK,relays=False,explicit_pins=True)
            for n,p in bindings.items():m.cnf.append([m.var('pin',p,n)])
            status,w,_=m.solve(10)
            assert status=='SAT'
            verify(i,w,STOCK)
            record.update(bindings=bindings,owners=owners,witness=w)
    attempts.append(record)
    if record['merges']:
        print(case,record['merges'],record['bindings'],record['owners']);break
assert attempts[-1]['merges']
(P/'results/minimal-merge.json.gz').write_bytes(gzip.compress(json.dumps(attempts).encode(),mtime=0))
