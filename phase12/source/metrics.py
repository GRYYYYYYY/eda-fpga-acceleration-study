"""Per-flow and correlated per-circuit/seed measurements. Keep unsuccessful runs."""
import csv,json,re,gzip,statistics as st
from collections import Counter,defaultdict
import xml.etree.ElementTree as ET
from flow import P,read
def write(name,rows):
    with (P/'results'/name).open('w') as file:
        w=csv.DictWriter(file,fieldnames=sorted(set().union(*(r.keys() for r in rows))));w.writeheader();w.writerows(rows)
def main():
    audits=json.loads((P/'results/route-verification.json').read_text())
    trials={r['stream']:r for r in json.loads((P/'results/trials.json').read_text()) if '-panel-' not in r['stream']}
    allrows=[]
    for folder in ('flows','alternative','global','staged/packplace','staged/filter','staged/repair','offline/route'):
        for path in sorted((P/'results'/folder).glob('*/receipt.json')):
            d=path.parent;r=json.loads(path.read_text());c=r['circuit'];raw=read(d/'console.log.gz').decode(errors='replace')
            row={k:v for k,v in r.items() if k not in ('argv','cpu','hashes')}
            row.update(stage=folder,run=d.name,cpu=','.join(map(str,r['cpu'])))
            if not r['routed']:row.update(cpd_ns=None,wirelength=None,peak_channel=None)
            for key,pat in [('fixup_s',r'# Synchronize the packed netlist to routing optimization took ([\d.]+)'),('sta_s',r'Flow timing analysis took ([\d.]+)'),('vpr_s',r'The entire flow of VPR took ([\d.]+)')]:
                found=re.findall(pat,raw);row[key]=float(found[-1]) if found else None
            rr=re.findall(r'^\s*(\d+)\s+[\d.]+\s+[\d.e+]+\s+\d+\s+\S+\s+(\d+)\s+\d+\s+(\d+)\s+\(',raw,re.M)
            if rr:row.update(iterations=len(rr),rerouted_net_events=sum(int(x[1]) for x in rr if x[0]!='1'),last_overuse=int(rr[-1][2]))
            row['exit_class']='complete' if r['routed'] else 'pack_place_only' if folder=='staged/packplace' and r['place'] else 'timeout' if r['exit']==124 else 'placement_abort' if r['exit']==-6 else 'placement_failure' if r['pack'] and not r['place'] else 'router_failure' if r['place'] else 'packing_failure'
            if r['pack']:
                top=ET.fromstring(read(d/(c+'.net.gz')))
                counts=Counter();arcs=0
                for block in top.findall('block'):
                    if not block.get('instance').startswith('clb['):continue
                    for b in block.iter('block'):
                        if b.get('name')=='open':continue
                        if not b.findall('block'):counts[b.get('instance').split('[')[0]]+=1
                        for pin in b.findall('inputs/port')+b.findall('outputs/port'):
                            arcs+=sum('->' in v for v in (pin.text or '').split())
                row.update(active_luts=sum(n for k,n in counts.items() if k.startswith('lut')),active_ff=counts['ff'],active_pb_selectors=arcs)
            if str(d.relative_to(P)) in audits:
                a=audits[str(d.relative_to(P))];row.update(physical_inputs=a['physical']['inputs'],physical_outputs=a['physical']['outputs'],vertical_traversals=sum(a['rr']['cross'].values()))
            if folder=='flows':row.update({k:v for k,v in trials.get(d.name,{}).items() if k not in ('stream','policy')})
            allrows.append(row)
    write('native.csv',allrows)
    primary=[r for r in allrows if r['stage']=='flows' and r['arm']=='sparse' and r['contract']=='fixed' and r['budget']==128 and not r['rollback_test']]
    base={(r['circuit'],r['seed']):r for r in primary if r['policy']=='stock'}
    stats=[]
    for u in ('stock','trace','scalar','owner','permute','bounded','hybrid'):
        rows=[r for r in primary if r['policy']==u]
        x=dict(policy=u,routes=sum(r['routed'] for r in rows),placements=sum(r['place'] for r in rows),pairs=len(rows))
        for k in ('pack_s','wall_s','rss_kib'):
            vals=[r[k] for r in rows];x[k]=st.median(vals);x[k+'_iqr']=st.quantiles(vals,n=4,method='inclusive')[2]-st.quantiles(vals,n=4,method='inclusive')[0]
            pairs=[r[k]/base[r['circuit'],r['seed']][k] for r in rows if base[r['circuit'],r['seed']][k]]
            x[k+'_paired_ratio']=st.median(pairs);x[k+'_ratio_n']=len(pairs)
        for k in ('trials','accept','reject','cut1','cut2','cut3','permutation','reassignment','relay_defer','rollback','exact_TIMEOUT','exact_SAT','exact_UNSAT','nodes','moved','repaired_cluster_ids','prepare_ns','native_route_ns','native_commit_ns','native_rollback_ns','search_ns','route_ns','filter_ns','commit_ns','rollback_ns'):x[k]=sum(r.get(k,0) for r in rows)
        stats.append(x)
    write('paired-performance.csv',stats)
    print('primary',[(r['policy'],r['routes'],round(r['pack_s'],3),round(r['pack_s_paired_ratio'],2),round(r['wall_s'],2),round(r['wall_s_paired_ratio'],2)) for r in stats])
    panel=list(csv.DictReader(gzip.open(P/'results/same-stream.csv.gz','rt')))
    for u in set(x['policy'] for x in panel):
        xs=[x for x in panel if x['policy']==u];print(u,len(xs),sum(x['cut']!='0' for x in xs),sum(x['projection_sat']=='0' for x in xs),sum(x['stock_status']=='accept' and x['decision']=='reject' for x in xs))
if __name__=='__main__':main()
