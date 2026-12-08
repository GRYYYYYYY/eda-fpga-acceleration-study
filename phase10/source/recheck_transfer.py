"""Replay the same local certificates at independently placed sector coordinates."""
import gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'oracle'))
from inputs import design,P,FULL,STOCK
from check import verify
from replay import refute
report=[]
for seed in (1,7):
    case=f'C6288-s{seed}'
    alt=f'C6288-transport-s{seed}'
    new=design(alt)[0]
    old=design(case)[0]
    records=json.load(gzip.open(P/'results/oracle'/(case+'.json.gz')))
    lookup={(r['cluster'],r['condition']):r for r in records}
    for name,(_,inst) in new.items():
        prev=old[name][1]
        assert set(prev)==set(inst)
        assert all(prev[k]==inst[k] for k in prev if k not in ('xyz','place')) and prev['xyz'][2]==inst['xyz'][2]
        for cond,mask in [('C',STOCK),('D',FULL)]:
            r=lookup[name,cond]
            if r['status']=='SAT':
                while 'reference' in r:
                    r=lookup[name,r['reference']]
                verify(inst,r['witness'],mask)
            else:
                assert r['status']=='UNSAT'
                refute(inst,mask)
            report.append(dict(case=alt,cluster=name,condition=cond,xyz=inst['xyz'],pack=inst['pack'],
                         place=inst['place'],source=case,status=r['status']))
(P/'results/layout-transfer.json').write_text(json.dumps(report,indent=2)+'\n')
