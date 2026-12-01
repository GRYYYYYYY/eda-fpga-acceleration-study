"""Build auditable tables from raw epochs. Nearest-rank percentiles; no failed trial is silently timed."""
import os,csv,hashlib,json,math,re,statistics,sys
from pathlib import Path
from collections import defaultdict,Counter
root=Path(__file__).resolve().parents[2]
runs=Path(os.environ.get('P2_RUNS',root/'phase2/runs'))
out=Path(sys.argv[1]);out.mkdir()
def rows(p):return [json.loads(x) for x in p.read_text().splitlines()]
def q(v,p=.5):return sorted(v)[max(0,math.ceil(p*len(v))-1)]
def table(name,data):
    with (out/(name+'.csv')).open('x') as f:
        w=csv.DictWriter(f,list(dict.fromkeys(k for d in data for k in d)));w.writeheader();w.writerows(data)
timings=[];valid=[];strata=[]
for suite in ['drc01','drc02','sequence01','certified01','holdout02']:
    groups=defaultdict(list);cold=defaultdict(list);configs={}
    for f in sorted((runs/suite).glob('*.jsonl')):
        records=rows(f);init=records[0];v=records[1:]
        assert v and all(x['equal'] for x in v) and len(v)%2==0,f
        name,arm,*end=f.stem.rsplit('-',2) if suite!='holdout02' else (*f.stem.split('-'),'1')
        k=(name,arm if suite in ('sequence01','certified01','holdout02') else arm+'-'+end[0])
        groups[k]+=v;cold[k].append(init.get('cold_ns',0));configs[k]=init
        valid.append(dict(suite=suite,file=f.name,epochs=len(v),passed=sum(x['equal'] for x in v),forward=sum(not x['rollback'] for x in v),
                          rollback=sum(x['rollback'] for x in v),active=sum(bool(x['born']+x['retired']) for x in v),born=sum(x['born'] for x in v),retired=sum(x['retired'] for x in v)))
    for (n,a),v in groups.items():
        vals=[r['wall_ns']/1e6 for r in v];init=configs[n,a]
        record=dict(suite=suite,design=n,arm=a,n=len(v),objects=init['objects'],markers=init['markers'],
                    cold_ms=q(cold[n,a])/1e6 if any(cold[n,a]) else '',p50_ms=q(vals),p95_ms=q(vals,.95),p99_ms=q(vals,.99),
                    min_ms=min(vals),max_ms=max(vals),rss_max_kib=max(x['rss_kib'] for x in v),fallback=sum(x.get('fallback',0) for x in v),
                    active=sum(x['born']+x['retired']>0 for x in v))
        for k in ['expand_ns','closure_ns','mutation_ns','check_ns','commit_ns','dirty','scope_polys','closure','flat_edits','sum_worker_highwater_kib']:
            m=[x[k] for x in v if x.get(k) is not None]
            if m:record[k+'_p50']=q(m)
        timings.append(record)
        for typ in ['active','quiet']:
            z=[r['wall_ns']/1e6 for r in v if bool(r['born']+r['retired'])==(typ=='active')]
            if z:strata.append(dict(suite=suite,design=n,arm=a,stratum=typ,n=len(z),p50_ms=q(z),p95_ms=q(z,.95)))
table('drc_latency',timings);table('drc_checks',valid);table('drc_activity',strata)
magic=[]
for p in sorted((runs/'magic03').glob('*/matches.jsonl')):
    vs=rows(p);assert all(x['xor_dbu2']==0 for x in vs)
    for arm in ('incremental','fresh'):
        txt=(p.parent/arm/'stdout').read_text()
        times=[int(y)/1000 for x,y in re.findall(r'^US (-?\d+) (\d+)',txt,re.M) if int(x)>=0]
        magic.append(dict(design=p.parent.name,arm=arm,n=len(times),p50_ms=q(times),p95_ms=q(times,.95),p99_ms=q(times,.99),xor_failures=0))
table('magic',magic)
hardware=[]
for f in sorted((runs/'boundary01').glob('*.jsonl')):
    v=rows(f);h=rows(runs/'geomprofile01'/f.name)
    assert [(a['index'],a['rollback']) for a in v]==[(a['index'],a['rollback']) for a in h]
    best=[r for r in timings if r['suite']=='sequence01' and r['design']==f.stem]
    for launch_us in [0,5,20,100]:
        for bw in [4,12]:
            res=[];stream=[];dist=[];cpu=[r['wall_ns'] for r in v]
            for x,y in zip(v,h):
                # Hypothetical serialized full-duplex round trip, single aggregate launch latency.
                # GBytes/s translates directly to bytes/ns.
                host=x['expand_ns']+x['commit_ns']+x['pack_resident_ns']+x['unpack_ns']
                noncheck=x['wall_ns']-x['check_ns']
                common=x['unpack_ns']+launch_us*1000+x['d2h']/bw
                res.append(host+launch_us*1000+(x['h2d_resident']+x['d2h'])/bw)
                stream.append(noncheck+x['pack_scope_ns']+x['h2d_scope']/bw+common)
                # Use matched substage share from the separately instrumented execution.
                frac=(y.get('native_distance_ns',0)+y.get('native_boolean_ns',0))/y['wall_ns']
                dist.append(x['wall_ns']*(1-frac)+x['pack_scope_ns']+x['h2d_scope']/bw+common)
            row=dict(design=f.stem,n=len(v),launch_us=launch_us,GBs=bw,cpu_p95_ms=q(cpu,.95)/1e6,
                     followup_fastest_cpu_p95_ms=min(r['p95_ms'] for r in best),
                     resident_zero_compute_p95_ms=q(res,.95)/1e6,scope_zero_check_p95_ms=q(stream,.95)/1e6,
                     distance_only_zero_compute_p95_ms=q(dist,.95)/1e6,initial_wire_bytes=v[0]['initial_bytes'])
            for k in ['wall_ns','expand_ns','closure_ns','mutation_ns','check_ns','commit_ns','h2d_scope','h2d_resident','d2h','pack_scope_ns','pack_resident_ns','unpack_ns']:
                row['p50_'+k]=q([x[k] for x in v])
            for k in ['index_query_ns','index_query_calls','native_distance_ns','native_boolean_ns','canonicalize_ns','merge_ns','evaluated_markers']:
                row['profile_p50_'+k]=q([x.get(k,0) for x in h])
            hardware.append(row)
table('hardware_bounds',hardware)
def norm(s):return re.sub(rb'^\*(DATE|VERSION).*\n',b'',s,flags=re.M)
stage=[]
for design in ['gcd','aes','ibex']:
    old=root/f'profiling/raw_results/native02/rcx-{design}-bench-1/result.spef'
    golden=json.loads((root/'phase2/results/manifests01/normalized_spef.json').read_text())[design]
    if old.is_file(): assert hashlib.sha256(norm(old.read_bytes())).hexdigest()==golden
    for cohort in ['native-control01','native-order01','stages01']:
        for rep in range(4):
            d=runs/cohort/f'rcx-{design}-bench-{rep}'; log=(d/'stdout').read_text()
            digest=hashlib.sha256(norm((d/'result.spef').read_bytes())).hexdigest()
            assert digest==golden,(design,cohort,rep)
            row=dict(design=design,cohort=cohort,rep=rep,sha256=digest)
            row.update({k+'_ms':int(t)/1000 for k,t in re.findall(r'^STAGE (\w+) (\d+)',log,re.M)})
            for k,c,t in re.findall(r'^EXCLUSIVE (\w+) (\d+) (\d+)',log,re.M):row[k+'_exclusive_ms']=int(t)/1e6;row[k+'_calls']=int(c)
            spans=Counter()
            for mode,k,t in re.findall(r'^RC_CLOCK (start|end) (\w+) (\d+)',log,re.M):spans[k]+=(1 if mode=='end' else -1)*int(t)
            row.update({k+'_inclusive_ms':v/1e6 for k,v in spans.items()});stage.append(row)
table('rc_stages',stage)
comparisons=[]
for suite in ['rcoracle01','rcoracle02','rcoracle03','rcpaired01','rcpaired02']:
    for f in sorted((runs/suite).glob('*/comparison.json')):
        d=json.loads(f.read_text())
        comparisons.append(dict(suite=suite,case=f.parent.name,net=d['net'],writable=d['writable'],context=d['context'],native_changed=len(d['edited_native_nets']),
            different=len(d['differing_owners']),cc_mismatches=d['owner_pair_mismatches'],remote=d.get('remote_repairs',''),ambiguous=len(d.get('ambiguous_totals',[])),
            native_cc_born=d['coupling_born'],native_cc_retired=d['coupling_retired'],downstream=d['downstream_equal'],byte_equal=d['byte_equal']))
table('rc_equivalence',comparisons)
rctx=[dict(case=f.parent.name,**json.loads(f.read_text())) for f in sorted((runs/'rctx01').glob('*/outcome.json'))]
assert len(rctx)==24 and all(x['canonical_equal'] for x in rctx)
table('rc_transactions',rctx)
sta=[]
for suite in ['sta01','sta03','sta04']:
    for rep in range(5):
        inc=runs/suite/f'incremental{rep}';fresh=runs/suite/f'fresh{rep}'
        files=list(inc.glob('after.*'))
        diff=[f.name for f in files if f.read_bytes()!=(fresh/f.name.replace('after','before',1)).read_bytes()]
        txt=(inc/'stdout').read_text()
        row=dict(suite=suite,rep=rep,files=len(files),incorrect=len(diff),changed=sum(f.read_bytes()!=(inc/f.name.replace('after','before',1)).read_bytes() for f in files),
                 unannotated=int(re.search(r'Found (\d+) unannotated drivers',txt)[1]),endpoint_rows=sum(len(re.findall(r'^.* \((?:MET|VIOLATED)\)$',f.read_text(),re.M)) for f in inc.glob('after.*.end')),
                 witnesses=sum(f.read_text().count('Startpoint:') for f in inc.glob('after.*.paths')))
        row.update({k:int(t) for k,t in re.findall(r'(EDIT_US|ANNOTATE_US|QUERY_US|TOTAL_US) (\d+)',txt)})
        assert (not diff)==(suite!='sta04')
        if suite!='sta01':assert 'No paths found' in (inc/'after.late.exception').read_text() and 'Startpoint:' in (inc/'after.quick.exception').read_text()
        sta.append(row)
table('sta',sta)
print('PASS',len(valid),'DRC files;',sum(x['epochs'] for x in valid),'epoch-arm comparisons;',len(stage),'native SPEF digests;',len(comparisons),'RC decisions;',len(sta),'STA trials')
