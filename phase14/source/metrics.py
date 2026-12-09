"""Join native outcomes, actual resource balance, forwarding, time and proposal snapshots."""
from common import *
import csv,statistics
from collections import Counter,defaultdict
def stages(d,r):
    msg=read(d/'console.log.gz').decode(errors='replace')
    timing=re.findall(r'Flow timing analysis took ([\d.]+) seconds',msg)
    return {**r['stage_times'],'Timing analysis':float(timing[-1]) if timing else None}
def stream(path):
    with gzip.open(path,'rt') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    return dict(n=len(rows),accept=sum(r['status']=='accept' for r in rows),actions=Counter(r['repair'] for r in rows),search_nodes=sum(int(r['nodes']) for r in rows),fallback=Counter(r['exact'] for r in rows),ns={k:sum(int(r[k]) for r in rows) for k in rows[0] if k.endswith('_ns')} if rows else {})
def physical_metrics(d,r):
    c=r['c'];tree,ws,groups=physical(d,c);loc=positions(d,c);by=Counter();sinks=defaultdict(set)
    for n,w in ws.items():
        by['atoms'+str(loc[n][2])]+=len(w['atoms']);by['clbs'+str(loc[n][2])]+=1
        for a in w['banks'].values():sinks[a].add(n)
    for n in set(groups)-set(ws):
        by['pads'+str(loc[n][2])]+=1
        if n.startswith('out:'):sinks[n[4:]].add(n)
    for n,w in ws.items():
        sources={p+':out[0]':a for a,(p,_) in w['atoms'].items()}
        for pin,net in w['opins'].items():
            if not any(loc[v][2]!=loc[n][2] for v in sinks[net]):continue
            by['remote_clb_outputs']+=1;p=pin;seen=set();wire=False
            while p in w['arcs']:
                assert p not in seen;seen.add(p);a,_=w['arcs'][p]
                wire|=w['modes'].get(p.rpartition(':')[0])=='wire' and a.rpartition(':')[0]==p.rpartition(':')[0]
                p=a
            if wire:by['wire_remote']+=1
    by['membership_hash']=sha(json.dumps(sorted(sorted(aa) for n,aa in groups.items() if n in ws)).encode());return by
def main():
    verified=json.loads((OUT/'proofs/native.json').read_bytes());out=[];panel={}
    for p in sorted((OUT/'results/native').glob('*/*.json')):
        d=p.parent;r=json.loads(p.read_bytes())
        if p.name=='upstream.json':
            ref=json.loads((folder(r['c'],r['seed'],'frac-sparse','reference')/'receipt.json').read_bytes())
            r.update(reference_s=ref['wall'],pipeline_s=ref['wall'],rss=ref['rss']);out.append(r);continue
        if p.name!='receipt.json':continue
        c,s,g,a=(r[k] for k in ('c','seed','graph','arm'))
        item={k:r[k] for k in ('c','seed','graph','arm','exit','pack','place','route','wall','rss','cpd','wl')}
        item['stage_s']=stages(d,r)
        sel=a[10:] if a.startswith('forwarded-') else a
        if r['contract']:
            orig=Path(r['argv'][r['argv'].index('--read_vpr_constraints')+1])
            meta=OUT/'partitioning/assignments'/orig.with_suffix('.json').name
            if meta.exists():
                part=json.loads(meta.read_bytes());item.update(proxy=part['after'],candidate_exchanges=part['candidates'],accepted_exchanges=len(part['moves']),partition_s=part['seconds'],reference_atom_load=part['atom_load'])
                ref=json.loads((folder(c,s,'n8-sparse' if g.startswith('n8') else 'frac-sparse','reference')/'receipt.json').read_bytes())
                item['reference_s']=ref['wall'];item['pipeline_s']=r['wall']+part['seconds']+ref['wall']
        if r['place'] and a!='reference':
            item.update(physical_metrics(d,r))
        if r['route']:
            checked=verified[d.name];item['verified']='error' not in checked
            item['vertical_transitions']=sum(checked.get('rr',{}).get('cross',{}).values())
        t=d/'proposals.tsv.gz'
        if t.exists():item['proposals']=stream(t)
        for t in sorted(d.glob('panel-*.tsv.gz')):
            with gzip.open(d/'proposals.tsv.gz','rt') as f:fields=next(f).strip().split('\t')
            with gzip.open(t,'rt') as f:rows=list(csv.DictReader(f,delimiter='\t',fieldnames=fields))
            panel[t.name]=[(r['seq'],r['cluster'],r['before'],r['candidate'],r['domain'],r['far']) for r in rows]
        out.append(item)
    assert panel and all(v==next(iter(panel.values())) for v in panel.values())
    dump(OUT/'proofs/same-stream.json',dict(methods=sorted(panel),matched=len(next(iter(panel.values()))),sha=sha(json.dumps(next(iter(panel.values()))).encode())))
    dump(OUT/'results/trials.json.gz',out)
    print('trials',len(out),'checked',len(verified),'panel',len(next(iter(panel.values()))))
if __name__=='__main__':main()
