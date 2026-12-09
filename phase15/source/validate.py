"""Reconstruct local and global electrical connectivity; separately check all atom inventories."""
from work import *
import join,importlib.util
spec=importlib.util.spec_from_file_location("phase14_inventory",ROOT/"phase14/source/audit.py")
audit=importlib.util.module_from_spec(spec);sys.modules[spec.name]=audit;spec.loader.exec_module(audit)
from concurrent.futures import ProcessPoolExecutor
def main():
    join.OUT=OUT;join.CACHE=RR;join.checker.bench=bench
    (OUT/'proofs').mkdir(exist_ok=True,parents=True);join.main()
    proofs=json.loads((OUT/'proofs/native.json').read_bytes())
    records={};refs={}
    for p in sorted((OUT/'results/native').glob('*/receipt.json')):
        r=json.loads(p.read_bytes());c=r['c'];records.setdefault(c,[]).append(p)
        if r['arm']=='reference':refs[c]=p.parent/(c+'.net.gz')
    for c in set(records)-refs.keys():
        opts=[*sorted((ROOT/'phase14/results/native').glob(f'{c}-1-*-reference/{c}.net.gz')),*sorted((ROOT/'phase13/results/native').glob(f'{c}-1-free/{c}.net.gz'))]
        refs[c]=opts[0]
    with ProcessPoolExecutor(5) as pool:
        keys=sorted(records);counts=dict(zip(keys,pool.map(audit.verify,[(refs[c],records[c]) for c in keys])))
    dump(OUT/'proofs/inventory.json',counts)
    bad={k:v for k,v in proofs.items() if 'error' in v}
    assert not bad and len(proofs)==sum(a[2] for a in counts.values()),str(bad)[:1000]
if __name__=='__main__':main()

