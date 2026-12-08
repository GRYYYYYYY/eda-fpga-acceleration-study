"""Certify the intact-group residual when all ten FLEs have no spare LUT relay."""
import gzip
import json
from inputs import P,design,remote
from collections import defaultdict

def saturated(inst,w):
    groups=defaultdict(list)
    for a,(p,r) in w['atoms'].items():
        groups[p.split('/')[1]].append((a,len(r)))
    if len(groups)!=10 or not all(sorted(r for _,r in g) in ([6],[5,5]) for g in groups.values()):
        return None
    crossing=[k for k,g in groups.items() if any(a in remote(inst) for a,_ in g)]
    if len(crossing)>6:
        return dict(kind='intact-saturated',remote_groups=sorted(crossing),accessible_groups=6,
                    groups={site:sorted(items) for site,items in groups.items()})
    return None

if __name__=='__main__':
    report=[]
    for p in sorted((P/'results/oracle').glob('*.gz')):
        records=json.load(gzip.open(p))
        for r in records:
            if r['status']=='TIMEOUT' and r['condition']=='B-intact':
                i=design(r['case'])[0][r['cluster']][1]
                w=next(x['witness'] for x in records if x['cluster']==r['cluster'] and x['condition']=='D')
                proof=saturated(i,w)
                assert proof
                report.append(dict(case=r['case'],cluster=r['cluster'],initial='TIMEOUT',final='UNSAT',proof=proof))
    (P/'proofs/intact-residuals.json').write_text(json.dumps(report,indent=2)+'\n')
