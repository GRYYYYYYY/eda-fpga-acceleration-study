"""Compare every published ID array to the clean-binary oracle outside recorded timings."""
import csv,gzip,hashlib,json,os,statistics as st
from pathlib import Path
import numpy as np
from verify import read_grid,maxabs
def traces(path):
    return [json.loads(line) for line in path.read_text().splitlines()]
from workload_constants import limits
root=Path(__file__).resolve().parents[1];out=root/'results';wd=Path(os.environ.get('P6_RUN','/tmp/p6-runs'))

def write(name,rows):
    with (out/f'{name}.csv').open('w') as f:
        writer=csv.DictWriter(f,sorted(set().union(*(r.keys() for r in rows))),lineterminator='\n');writer.writeheader();writer.writerows(rows)
def digest(a):
    return hashlib.sha256(np.asarray(a,dtype='i4').tobytes()).hexdigest()
times=[];checks=[];generated=[];prefix_counts=[];active_rows=[];lifetime=[]
for design in ['gcd','aes']:
    refs={}
    for path in sorted((wd/f'oracle-{design}').glob('*.npz')):
        f=np.load(path)
        dg=np.diff(f['ptr']);idx=f['idx'];ns=len(dg)
        # Auxiliary ideal-source MNA multiplier rows are last.
        phys=ns-np.count_nonzero(np.char.startswith(f['names'],'Source Node'))
        refs[int(path.stem)]=f['v'][:phys]
    dirs=[p for p in wd.iterdir() if any(p.name.startswith(f'{m}-{design}') for m in
          ['indexed','stock','prepared','chol','checked','strict','batch','batch1','single','tie'])]
    for p in sorted(dirs):
        label=p.name.split('-')[0];suffix=p.name.split(design,1)[1]
        final='final' in suffix
        count=suffix.startswith('count');active=suffix=='active'
        paired=suffix.startswith(('paired','checkedpair'))
        cold=suffix.startswith('cold');defer=suffix.startswith('defer');payback=suffix=='payback'
        if not (payback or cold or defer or paired or final or count or active or p.name==f'strict-{design}' or suffix=='exact'):continue
        trace=traces(p/'trace.jsonl')
        assert len(trace)==(3 if payback else 2 if cold else 10 if count or active or paired else 31),p
        bad=[]
        for rec in trace:
            gen=rec['gen'];idx=[]
            for q in rec['queries']:
                idx.append(np.flatnonzero(refs[gen]<q['limit']))
            hashes=[digest(ids) for ids in idx]
            if hashes!=rec.get('published_sha256',[]):bad.append(gen)
            if active:
                for q,ids in zip(rec['queries'],idx):
                    t=q['limit']
                    changes=np.count_nonzero((refs[gen]<t)!=(refs[max(0,gen-1)]<t))
                    active_rows.append(dict(design=design,mode=label,gen=gen,threshold=t,alarms=len(ids),
                                    changed=changes,evaluated=q['evaluated'],ambiguous=q['ambiguous']))
        checks.append(dict(run=p.name,queries=sum(len(r['queries']) for r in trace),mismatch_generations=bad))
        if payback:
            lifetime.append(dict(design=design,mode=label,schedule=suffix,k=1,setup_ms=trace[0]["transaction_ms"],
                       first_ms=sum(x["transaction_ms"] for x in trace[:2]),total_ms=sum(x["transaction_ms"] for x in trace),queries=2))
        if cold or defer:
            lifetime.append(dict(design=design,mode=label,schedule='cold' if cold else 'defer',
                                 k=int(suffix[4:] if cold else suffix[5:]),setup_ms=trace[0]['transaction_ms'],
                                 total_ms=sum(r['transaction_ms'] for r in trace),queries=sum(len(r['queries']) for r in trace)))
        if final or paired or label=='strict':
            init=trace[0]['transaction_ms']; commits=sum(r['transaction_ms'] for r in trace[1:])
            times.append(dict(design=design,run=p.name,mode=label,load_ms=trace[0]['design_load_ms'],init_ms=init,
                         prefix_ms=sum(r['transaction_ms'] for r in trace[1:10]),commit_ms=commits,total_ms=init+commits,
                         edit_ms=sum(r['edit_ms'] for r in trace[1:]),fallback_ms=sum(r.get('rebuild_ms',0) for r in trace[1:]),
                         recognition_ms=sum(r.get('recognition_ms',0) for r in trace[1:]),
                         state_ms=sum(r.get('state_ms',0) for r in trace[1:]),setup_ms=trace[0].get('setup_ms',0),
                         queries=sum(len(r['queries']) for r in trace),pub_ms=sum(q['publish_ms'] for r in trace for q in r['queries']),
                         query_ms=sum(q['query_ms'] for r in trace for q in r['queries'])))
        if count:
            prefix_counts.append(dict(design=design,mode=label,k=int(suffix[5:]),init_ms=trace[0]['transaction_ms'],
                  first_ms=trace[1]['transaction_ms'],commits_ms=sum(r['transaction_ms'] for r in trace[1:]),
                  total_ms=sum(r['transaction_ms'] for r in trace)))
    for row in map(json.loads,gzip.open(wd/f'tool-{design}-live/events.jsonl.gz','rt')):
        if 'service' not in row:continue
        oracle=wd/f'tool-{design}'/f"{row['gen']}.npz"
        names,g,j,v=read_grid(oracle)
        actual=v[np.flatnonzero(g.diagonal()>0)]
        matches=[digest(np.flatnonzero(actual<t)) for t in limits]==row['service']['published_sha256']
        generated.append(dict(design=design,gen=row['gen'],command=row['cmd'],changed_objects=len(row['edits']),
                        added=sum(e['old'] is None for e in row['edits']),removed=sum(e['new'] is None for e in row['edits']),
                        physical=len(actual),native_ids_match=matches,path=row['service']['path'],
                        edit_ms=row['edit_ms'],inventory_ms=row['inventory_diff_ms'],transaction_ms=row['service']['transaction_ms']))
    route=json.load(gzip.open(wd/f'route-{design}/guides.json.gz','rt'))
    n,a,j,v=read_grid(wd/f'route-{design}/0.npz');nn,b,k,y=read_grid(wd/f'route-{design}/1.npz')
    generated.append(dict(design=design,command='global_route',status=route['status'],changed_objects=len(route['edits']),
                    names_match=np.array_equal(n,nn),delta_G=maxabs((a-b).data),delta_J=maxabs(j-k),delta_V=maxabs(v-y)))
write('lifetime',lifetime);write('transactions',times);write('query_counts',prefix_counts);write('active-queries',active_rows);write('generated',generated)
write('publication-checks',checks)
print('Publication mismatches:',[x for x in checks if x['mismatch_generations']])
print('Generated:',[(x['design'],x['command'],x.get('native_ids_match',x.get('status'))) for x in generated])

assert all(not r['mismatch_generations'] for r in checks), 'published ordered IDs differ from clean reconstruction'
assert all(x.get('native_ids_match',True) for x in generated), 'generated-workload publication differs'
