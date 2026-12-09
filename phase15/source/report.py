"""Compute paired design/seed summaries from raw native logs and verifier receipts."""
from work import *
import csv,statistics,re,collections,importlib.util
from concurrent.futures import ProcessPoolExecutor
mfile=ROOT/'phase14/source/metrics.py'
spec=importlib.util.spec_from_file_location('phase14_measurements',mfile)
metrics=importlib.util.module_from_spec(spec);spec.loader.exec_module(metrics)
def table(path,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fields);writer.writeheader();writer.writerows(rows)
def q(x):
    if not x:return None
    quart=statistics.quantiles(x,n=4,method='inclusive') if len(x)>1 else x*3
    return [round(v,6) for v in (quart[0],statistics.median(x),quart[2])]
def one(p):
    d=p.parent;r=json.loads(p.read_bytes());c=r['c']
    item={k:r[k] for k in ('c','seed','graph','arm','pack','place','route','exit','cpd','wl','wall','rss')}
    txt=read(d/'console.log.gz').decode(errors='replace')
    item.update(metrics.stages(d,r))
    fix=re.findall(r'# Synchronize the packed netlist to routing optimization took ([\d.]+)',txt)
    item['postroute_fixup_s']=float(fix[-1]) if fix else None
    item['place']=r['place'] and bool(native.positions(d,c)) and '--place' in r['argv']
    if item['place']:item.update(metrics.physical_metrics(d,r))
    if r['arm'].startswith('compare-') and r['contract']:
        assignment=Path(r['argv'][r['argv'].index('--read_vpr_constraints')+1]).stem
        a=json.loads((OUT/'partitioning/assignments'/(assignment+'.json')).read_bytes())
        item.update(partition_s=a['seconds'],cut_nets=a['after']['C'],estimated_owner_excess=a['after']['A'],reference_s=json.loads((folder(c,r['seed'],r['graph'],'reference')/'receipt.json').read_bytes())['wall'])
    item['pipeline_s']=r['wall']+item.get('partition_s',0)+item.get('reference_s',0)
    proposal=d/'proposals.tsv.gz'
    if proposal.exists():
        sums=collections.Counter()
        with gzip.open(proposal,'rt') as f:
            reader=csv.DictReader(f,delimiter='\t')
            for row in reader:
                if None in row.values() or not row['total_ns']:
                    assert r['exit']!=0;sums['partial_proposal_rows']+=1;continue
                sums['proposals']+=1;sums['accept']+=row['status']=='accept';sums['search_nodes']+=int(row['nodes'])
                sums['action_'+row['repair']]+=1
                for k,v in row.items():
                    if k.endswith('_ns'):sums[k]+=int(v)
        item.update(sums)
    tr=d/'transactions.tsv.gz'
    if tr.exists():
        sums=collections.Counter()
        for row in csv.DictReader(gzip.open(tr,'rt'),delimiter='\t'):
            if None in row.values() or not row['faults']:
                assert r['exit']!=0;sums['partial_transaction_rows']+=1;continue
            for k,v in row.items():
                if k not in ('seq','scope'):sums[k]+=int(v)
            if int(row['nets']):sums['scope'+row['scope']]+=1
        item.update(sums)
    if (d/'detail.tsv.gz').exists():
        names='members obligations primary_lb scratch_pb scratch_lb placement_stats reinsert final_lb nested_reinsert_lb'.split()
        window=[0]*len(names)
        for row in csv.reader(gzip.open(d/'detail.tsv.gz','rt'),delimiter='\t'):
            window=[total+int(value) for total,value in zip(window,row[1:])]
        item.update(zip(names,window))
    return item
def main():
    paths=sorted((OUT/'results/native').glob('*/receipt.json'))
    with ProcessPoolExecutor(6) as p:rows=list(p.map(one,paths))
    proofs=json.loads((OUT/'proofs/native.json').read_bytes())
    for r in rows:
        key=folder(r['c'],r['seed'],r['graph'],r['arm']).name
        if r['route']:
            w=proofs[key];r['crossings']=sum(w['rr']['cross'].values());r['pin_checks']=sum(w['pin_checks'].values())
    table(OUT/'results/design-seed.csv',rows)
    by={};pairs=[]
    for r in rows:
        if r['arm'].startswith('fixed-'):
            _,method,rep=r['arm'].split('-');by[r['c'],r['seed'],rep,method]=r
    fixed=[]
    for g in ('frac-sparse','n8-sparse','both'):
        for m in ('stock','permute','full','selective','reuse','hybrid'):
            a=[(r,by[c,s,rep,'full']) for (c,s,rep,meth),r in by.items() if meth==m and (g=='both' or r['graph']==g)]
            ok=[(r,b) for r,b in a if r['route'] and b['route']]
            item=dict(graph=g,method=m,runs=len(a),success=sum(r['route'] for r,_ in a),pair_success=len(ok))
            for field in ('Packing','wall','Placement','Routing','rss'):
                vals=[r[field] for r,_ in a if r['route'] and r.get(field)!=None]
                item[field]=q(vals)
                item[field+'_paired_ratio']=q([r[field]/b[field] for r,b in ok if r.get(field)!=None and b.get(field)])
            item['failure_wall']=q([r['wall'] for r,_ in a if not r['route']])
            for field in ('inner_ns','total_ns','full_route_ns','select_route_ns','scan_ns','full_alloc_ns','copy_ns','restore_ns','scope0','scope1','scope2','nets','kept','search_nodes','proposals','commit_ns','rollback_ns','prepare_ns','filter_ns','search_ns'):
                item[field]=sum(r.get(field,0) for r,_ in a)
            fixed.append(item)
    large=collections.defaultdict(list)
    for r in rows:
        if r['graph']=='large' and r['arm']!='reference':large[r['arm']].append(r)
    panel=[]
    for arm,rr in sorted(large.items()):
        item=dict(arm=arm,success=sum(r['route'] for r in rr),tried=len(rr),pack=sum(r['pack'] for r in rr),place=sum(r['place'] for r in rr))
        for c in ('spla','apex1','apex3','ex1010','pdc'):item[c]=sum(r['route'] for r in rr if r['c']==c)
        for k in ('cpd','wl','wall','pipeline_s','rss','wire_remote','crossings','cut_nets','partition_s'):
            item[k]=q([r[k] for r in rr if r['route'] and r.get(k)!=None])
        item['failed_wall']=q([r['wall'] for r in rr if not r['route']]);panel.append(item)
    prof=[r for r in rows if r['arm']=='profile']
    detail={k:sum(r.get(k,0) for r in prof) for k in 'proposals members obligations primary_lb scratch_pb scratch_lb placement_stats reinsert final_lb nested_reinsert_lb full_route_ns prepare_ns filter_ns search_ns commit_ns rollback_ns full_alloc_ns checkpoint_ns restore_ns inner_ns total_ns'.split()}
    for x,y in [('ml-tc','ml-combined'),('external','ml-combined')]:
        for p in ('full','permute'):
            a=next((v for k,v in large.items() if k.startswith('compare-'+x+'-') and k.endswith('-'+p)),[])
            b=next((v for k,v in large.items() if k.startswith('compare-'+y+'-') and k.endswith('-'+p)),[])
            join=[(u,v) for u in a for v in b if (u['c'],u['seed'])==(v['c'],v['seed'])]
            ok=[(u,v) for u,v in join if u['route'] and v['route']]
            pairs.append(dict(baseline=x,proposed=y,packer=p,pairs=len(join),gained=sum(not u['route'] and v['route'] for u,v in join),lost=sum(u['route'] and not v['route'] for u,v in join),joint=len(ok),cpd_ratio=q([v['cpd']/u['cpd'] for u,v in ok]),wl_ratio=q([v['wl']/u['wl'] for u,v in ok])))
    raw=[json.loads(p.read_bytes()) for p in (OUT/'partitioning/inputs').glob('*/status.json')]
    result=dict(runs=len(rows),verified=len(proofs),fixed=fixed,large=panel,paired=pairs,detail=detail,external=dict(trials=len(raw),raw_balanced=sum(r['valid'] for r in raw),returned=sum(r['exit']==0 for r in raw)))
    dump(OUT/'results/summary.json',result);print({k:result[k] for k in ('runs','verified','external','detail')})
if __name__=='__main__':main()

