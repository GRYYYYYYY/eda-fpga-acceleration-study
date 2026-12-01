import os,csv,hashlib,json,math,re,sys
from pathlib import Path
from decimal import Decimal
from collections import Counter
from statistics import median
from shorts import data,full
import klayout.db as k
phase=Path(__file__).resolve().parent.parent
runs=Path(os.environ.get('P2_RUNS',phase/'runs'));out=Path(sys.argv[1]);out.mkdir()
def read(p):return [json.loads(l) for l in p.read_text().splitlines()]
def q(rows,p):return sorted(rows)[math.ceil(len(rows)*p)-1]
def save(name,rows):
    with (out/name).open('x') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
results=[]
arms={}
for f in sorted((runs/'shorts01').glob('*.jsonl')):
    init,*v=read(f)
    expected=2*(init['edits']+math.ceil(init['edits']/8)+1);assert len(v)==expected and all(r['equal'] for r in v)
    arms[f.stem]=[(r['index'],r['rollback'],r['digest'],r['born'],r['retired']) for r in v]
    for label,group in [('all',v),('single',[r for r in v if r['n']==1]),('active',[r for r in v if r['born']+r['retired']]),('whole-pass',[r for r in v if r['n']==init['edits']])]:
        ms=[r['wall_ns']/1e6 for r in group]
        results.append(dict(arm=f.stem,stratum=label,n=len(group),markers_changed=sum(bool(r['born']+r['retired']) for r in group),
                            p50_ms=q(ms,.5),p95_ms=q(ms,.95),p99_ms=q(ms,.99),candidates_p50=q([r.get('candidate_pairs',0) for r in group],.5) if f.stem!='full' else ''))
assert all(v==arms['full'] for v in arms.values());save('shorts.csv',results)
# Map native Short reports to positive-area components. Preserve unmatched markers.
marks=full(data(runs/'rcgeom02/base.txt'))
pat=r'violation type: ([^\n]+)\n\s*srcs: net:(\S+) net:(\S+)\n\s*bbox = \(([^,]+), ([^)]+)\) - \(([^,]+), ([^)]+)\) on Layer (\w+)'
native=[]
for typ,a,b,*pos,layer in re.findall(pat,(runs/'router02/drc.rpt').read_text()):
    if typ!='Short' or layer!='metal2':continue
    box=k.Region(k.Box(*(int(Decimal(x)*2000) for x in pos)))
    matches=[]
    for n,m,h,holes in marks:
        if {n,m}!={a,b}:continue
        poly=k.Polygon([k.Point(*xy) for xy in h])
        for hole in holes:poly.insert_hole([k.Point(*xy) for xy in hole])
        matches.append((k.Region(poly)&box).area())
    native.append(dict(net_a=a,net_b=b,reported_box=str(pos),matching_pair=bool(matches),common_positive_area=any(matches)))
save('router_marker_scope.csv',native)
bounds=[]
for f in sorted((runs/'boundary01').glob('*.jsonl')):
    v=read(f);profile=read(runs/'geomprofile01'/f.name)
    cand={p.stem.rsplit('-',1)[-1]:read(p) for p in sorted((runs/'matched01').glob(f.stem+'-*.jsonl'))}
    assert len(cand)==4 and all(len(vals)==len(v) and all(row['equal'] for row in vals) for vals in cand.values())
    for a,vals in cand.items():
        b=[x['wall_ns']/1e6 for x in vals]
        bounds.append(dict(design=f.stem,arm=a,n=len(v),p50_ms=q(b,.5),p95_ms=q(b,.95),p99_ms=q(b,.99)))
    for name in ('resident','scope','geometry'):
        model=[]
        for x,y in zip(v,profile):
            # Sensitivity point only. 250 MHz, 2 effective lanes, 50% useful
            # issue, 12 GB/s payload, 4 GB/s geometry store, one 20 us round trip.
            io=(x['d2h']+x['h2d_resident' if name=='resident' else 'h2d_scope'])/12+20000+x['unpack_ns']
            if name=='resident':
                fixed=x['expand_ns']+x['commit_ns']+x['pack_resident_ns']
                work=max(x['h2d_scope']/4,4*(y.get('index_query_calls',0)+y.get('evaluated_markers',0)))
            elif name=='scope':
                fixed=x['wall_ns']-x['check_ns']+x['pack_scope_ns'];work=x['h2d_scope']/4
            else:
                frac=(y.get('native_distance_ns',0)+y.get('native_boolean_ns',0))/y['wall_ns']
                fixed=x['wall_ns']*(1-frac)+x['pack_scope_ns'];work=x['h2d_scope']/4
            model.append((io+fixed+work)/1e6)
        bounds.append(dict(design=f.stem,arm='optimistic-'+name,n=len(v),p50_ms=q(model,.5),p95_ms=q(model,.95),p99_ms=q(model,.99)))
save('matched.csv',bounds)
print('PASS shorts epochs',sum(map(len,arms.values())),'matched CPU epochs',sum(r['n'] for r in bounds if not r['arm'].startswith('optimistic')))
