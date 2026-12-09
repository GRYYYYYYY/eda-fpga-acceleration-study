import csv,os,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from work import *
FAULTS='permutation assignment route commit rollback shared_mode atom_map reservation interrupt select_route'.split()
def trial(f):
    c='apex4' if f=='panel' else 'C880';g='frac-sparse';s=1
    contract=ROOT/'phase12/experiments'/f'{c}-{s}.xml'
    if f=='panel':
        r=run(c,s,g,'matched','panel14',contract,env=dict(P15_PANEL='1',P12_PANEL_STRIDE='23'))
        d=folder(c,s,g,'matched');rows=list(csv.DictReader(read(d/'proposals.tsv.gz').decode().splitlines(),delimiter='\t'))
        fields=list(rows[0]);indices=[0,1,2,3,4,5];stats={}
        for p in ('full','permute','reuse','hybrid','selective'):
            stream=list(csv.reader(read(d/f'panel-{p}.tsv.gz').decode().splitlines(),delimiter='\t'))
            assert len(stream)==len(rows[::23])
            assert all(all(a[i]==b[fields[i]] for i in indices) for a,b in zip(stream,rows[::23]))
            stats[p]={'identical_proposals':len(stream),'accepted':sum(a[7]=='accept' for a in stream),'repairs':{k:sum(a[13]==k for a in stream) for k in sorted({a[13] for a in stream})}}
        dump(OUT/'proofs/streams.json',stats)
    else:
        r=run(c,s,g,'fault-'+f,'selective' if f=='select_route' else 'full',contract,Path(os.environ.get('P15_AUDIT','/tmp/p15-audit/vpr')),env=dict(P15_FAULT=f,P14_AUDIT='1'))
        d=folder(c,s,g,'fault-'+f)
        rows=[s.split('\t') for s in read(d/'fingerprints.tsv.gz').decode().splitlines()]
        assert rows and all(a==b and g==f for _,g,a,b in rows)
        print(f,len(rows),r['route'],flush=True)
if __name__=='__main__':
    (OUT/'proofs').mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(4) as pool:list(pool.map(trial,['panel',*FAULTS]))

