"""Enumerate primitive and OPIN projections separately on isolated LUT fixtures."""
from itertools import permutations,product
import json
from inputs import P,design,remote,STOCK,FULL
from check import SPEC


def enumeration(inst,mask):
    atoms=list(inst['atoms'])
    assert len(atoms)<=4 and set(inst['sinks'])==set(atoms)
    ext=set().union(*(set(inst['atoms'][a]['inputs']) for a in atoms))
    assert not ext.intersection(atoms) and len(ext)<=10
    # Every external input can be duplicated in each ten-pin bank. Every source
    # FLE reaches at least one A..E input at every other FLE (read the XML).
    import re
    accessible=set()
    for mux in SPEC.findall('interconnect/complete'):
        if mux.get('name') in ('lutA','lutB','lutC','lutD','lutE'):
            for hi,lo in re.findall(r'fle\[(\d+):(\d+)\]\.out_local',mux.get('input')):
                accessible.update(range(int(lo),int(hi)+1))
    assert accessible==set(range(10)) and len(mask)//2>=len(atoms)
    counts=0
    # 0,1 denote dual-mode children; 2 denotes the wide-mode LUT.
    for sites in permutations(range(30),len(atoms)):
        groups={}
        for n,p in zip(atoms,sites):
            groups.setdefault(p//3,[]).append((p%3,n))
        if all(len(g)==1 or (len(g)==2 and all(k!=2 for k,n in g) and
              len(set().union(*(set(inst['atoms'][n]['inputs']) for k,n in g)))<=5) for g in groups.values()):
            # One unused, accessible FLE can forward each inaccessible remote
            # driver. There are at least 6 - occupied-accessible such FLEs.
            counts+=1
    # Any requested pair on consecutive pins can be placed directly on that
    # FLE, with all external logical inputs available through the four banks.
    assert all(len(set(inst['atoms'][a]['inputs']+inst['atoms'][b]['inputs']))<=5 for a,b in permutations(atoms,2))
    far=remote(inst)
    pins=sum(all(n not in far or p in mask for p,n in zip(out,atoms)) for out in permutations(range(20),len(atoms)))
    return dict(atoms=len(atoms),remote=len(far),projected_atom_mappings=counts,projected_output_bindings=pins)

if __name__=='__main__':
    report={}
    for circuit,access in product(('zero','one','pair','multiple'),('stock','full')):
        case=circuit+'-'+access
        report[case]=enumeration(next(iter(design(case)[0].values()))[1],STOCK if access=='stock' else FULL)
    (P/'results/small-counts.json').write_text(json.dumps(report,indent=2)+'\n')
