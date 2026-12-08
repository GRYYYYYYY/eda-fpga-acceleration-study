"""Archive DIMACS and literal meanings for representative joint packing and routing reductions."""
import gzip,json,sys
from native import P,save
sys.path.insert(0,str(P/'oracle'))
from domain import Fabric,cases
from solver import Cover
f=Fabric('frac')
for c,seed,n,arm in [('ten',1,'y0','sparse'),('C6288',7,'_6200gat_2403_','spread')]:
    i=cases('frac',c,seed)[n][0];m=Cover(f,i,f.mask[arm])
    prefix=P/'proofs'/f'{c}-{seed}-{arm}'
    cnf=f'p cnf {m.pool.top} {len(m.cnf)}\n'+''.join(' '.join(map(str,row))+' 0\n' for row in m.cnf)
    save(prefix.with_suffix('.cnf.gz'),cnf.encode());save(prefix.with_suffix('.vars.json.gz'),json.dumps(m.lits).encode())
