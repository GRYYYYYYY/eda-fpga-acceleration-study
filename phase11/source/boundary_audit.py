"""Verify all local SAT witnesses with the exact placed cluster's post-route input pins."""
from collections import Counter
import gzip
import json
from audit import case, P, Fabric, read, verify
from input_boundary import bind, terminals

def main():
    evidence = []
    for tag in ('frac', 'simple'):
        fabric = Fabric(tag)
        for file in sorted((P/'results/local').glob(tag+'-*-sparse.json.gz')):
            _, circuit, seed, _ = file.name.split('.')[0].split('-')
            rows, post, _, _ = case(tag, circuit, int(seed))
            source = P/'results/native'/f'{tag}-{circuit}-{seed}-direct'
            arrivals, ideal = terminals(source, circuit)
            for arm in (('direct','sparse','spread','profile','sink','sb') if tag=='frac' else ('direct','sparse','spread','sink')):
                restricted = arm in ('sparse','spread','profile')
                records = json.loads(read(file.with_name(f'{tag}-{circuit}-{seed}-{arm if restricted else "sparse"}.json.gz')))
                for rec in records:
                    if restricted and rec['status']!='SAT':
                        continue
                    name=rec['cluster']
                    instance, original, _ = rows[name]
                    w = (rec['witness'] or original) if restricted else original
                    bound, rr = bind(fabric, instance, w, post[name], arrivals, ideal)
                    verify(fabric.g, instance, bound, fabric.mask[arm if restricted else 'direct'])
                    delta={d:s for d,s in bound['arcs'].items() if s!=w['arcs'][d]}
                    evidence.append(dict(fabric=tag,circuit=circuit,seed=int(seed),cluster=name,arm=arm,
                                         banks=bound['banks'],rr=rr,changed_predecessors=delta))
    out=P/'results/input-boundaries.json.gz'
    out.write_bytes(gzip.compress(json.dumps(evidence,sort_keys=True,separators=(',',':')).encode(),mtime=0))
    print('Checked input-boundary witnesses',dict(Counter((r['fabric'],r['arm']) for r in evidence)))
if __name__=='__main__':main()
