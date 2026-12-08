"""Read-only verification from archived BLIF, placement, XML, native PB echo, RR and path records."""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import product
import gzip,hashlib,json,re,sys,xml.etree.ElementTree as ET
from native import P,CACHE,read
from rr import inventory
from fabric import expand,check_echo
sys.path.insert(0,str(P/'oracle'))
from domain import Fabric,cases,original,qnum
from checker import verify,refute
from partition import audit
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def case(tag,c,seed,folder=None,blif=None):
    rows=cases(tag,c,seed,folder,blif)
    d=folder or P/'results/native'/f'{tag}-{c}-{seed}-direct'
    final={b.get('name'):original(b,rows[b.get('name')][0]['ff']) for b in ET.fromstring(read(d/(c+'.net.post_routing.gz'))).findall('block') if b.get('name') in rows}
    coords={i['xyz']:n for n,(i,_,_) in rows.items()}
    pads={(int(w[1]),int(w[2]),int(w[4]),int(w[3])):w[0] for line in read(d/(c+'.place.gz')).decode().splitlines() if len(w:=line.partition('#')[0].split())==5 and w[-1].isdigit() and w[0] not in rows}
    return rows,final,coords,pads
def net_paths(i,w,entry,nodes,adj,post,coords,pads):
    assert not entry['failed'] and set(entry['trees'])==set(i['ends'])
    occupied=set();tot=Counter()
    for n,pairs in entry['trees'].items():
        prev=dict(zip(pairs[::2],pairs[1::2]));assert len(prev)*2==len(pairs)
        assert occupied.isdisjoint(prev);occupied.update(prev)
        q=next(qnum(p) for p,v in w['opins'].items() if v==n)
        ends=set(i['ends'][n]);got=set()
        for a,b in prev.items():
            kind,site,pin=nodes[a]
            if b==-1:assert (kind,site,pin)==('OPIN',tuple(i['xyz']),f'clb.O[{q}]')
            else:
                assert b in prev and a in adj[b]
                if nodes[b][1][2]!=site[2]:tot[nodes[b][0]+'->'+kind]+=1
            if kind=='IPIN':
                assert a in ends
                if m:=re.fullmatch(r'io\[(\d+)\]\.outpad\[0\]',pin):got.add(pads[(*site,int(m[1]))])
                else:
                    owner=coords[site];got.add(owner)
                    assert post[owner]['banks'][':'+pin.split('.',1)[1]]==n
            elif kind!='OPIN':assert kind in ('CHANX','CHANY')
        assert got-{i['name']}==set(i['sinks'][n])
        visited=set()
        for end in ends:
            path=set();v=end
            while v>=0 and v not in visited:
                assert v not in path;path.add(v);v=prev[v]
            visited|=path
        assert visited==set(prev)
    assert dict(tot)==entry['crossing']
def rrcheck(tag,arm,f,base,raw):
    nodes,graph=inventory(raw)
    edges={(int(e.get('src_node')),int(e.get('sink_node')),int(e.get('switch_id'))) for e in graph.find('rr_edges')}
    for key in ('rr_nodes','switches','segments','grid','block_types','channels'):
        assert ET.tostring(graph.find(key))==base[0][key]
    if arm=='sb':
        delta=gzip.decompress((P/'architectures/frac-sb.edges.gz').read_bytes())
        ext={(int(e.get('src_node')),int(e.get('sink_node')),int(e.get('switch_id'))) for e in ET.fromstring(b'<e>'+delta+b'</e>')}
        assert all(nodes[a][0] in ('CHANX','CHANY') and nodes[b][0] in ('CHANX','CHANY') and nodes[b][0]!=nodes[a][0] and nodes[a][1][2]!=nodes[b][1][2] for a,b,_ in ext)
    else:ext=set()
    mask=f.mask['sparse' if arm=='sb' else arm]
    adj=[set() for _ in nodes];per=defaultdict(Counter);fanin=Counter();switches=Counter()
    for a,b,sw in base[1]:
        ka,site,pin=nodes[a];kb,dst,_=nodes[b]
        keep=True
        if site[2]!=dst[2]:
            if kb=='IPIN':keep=arm=='sink'
            elif ka=='OPIN' and pin.startswith('clb.'):keep=qnum(pin) in mask
            else:assert ka=='OPIN'
        assert ((a,b,sw) in edges)==keep
    assert edges-base[1]==ext
    for a,b,sw in edges:
        adj[a].add(b);ka,site,pin=nodes[a]
        if site[2]!=nodes[b][1][2] and ka=='OPIN' and pin.startswith('clb.'):
            per[site][qnum(pin)]+=1;fanin[b]+=1;switches[sw]+=1
    assert len(per)==200 and all(set(pins)==mask for pins in per.values())
    info=dict(clb_sites=len(per),clb_crossing_switches=dict(switches),edges=len(edges),
              clb_fanin_histogram=dict(Counter(fanin.values())),per_site_crossings=sorted({sum(v.values()) for v in per.values()}))
    return nodes,adj,info
def main():
    for row in (P/'experiments/inputs.sha256').read_text().splitlines():
        h,n=row.split();assert sha((P/n).read_bytes())==h
    for p in (P/'results/native').glob('*/receipt.json'):
        for n,h in json.loads(p.read_text())['hashes'].items():assert sha(read(p.parent/(n+'.gz')))==h
    result={};resid=json.loads(read(P/'results/residual.json.gz'))
    for tag in ('frac','simple'):
        f=Fabric(tag);folder=next((P/'results/native').glob(tag+'-*-export'))
        g=expand(P/'architectures'/(tag+'.xml'))
        for key in g:assert g[key]==f.g[key]
        assert check_echo(g,read(folder/'pb_graph.echo.gz'))==f.g['verification']
        root=ET.fromstring(read(folder/'base.xml.gz'))
        base=({k:ET.tostring(root.find(k)) for k in ('rr_nodes','switches','segments','grid','block_types','channels')},
              {(int(e.get('src_node')),int(e.get('sink_node')),int(e.get('switch_id'))) for e in root.find('rr_edges')})
        del root
        for arm in (['direct','sparse','sink','sb','spread','profile'] if tag=='frac' else ['direct','sparse','sink','spread']):
            meta=json.loads((P/'architectures'/f'{tag}-{arm}.json').read_text());rr=(CACHE/f'{tag}-{arm}.xml').read_bytes()
            assert sha(rr)==meta['sha256']
            nodes,adj,info=rrcheck(tag,arm,f,base,rr);del rr
            paths={(r['circuit'],r['seed'],r['cluster']):r for r in json.loads(read(P/'results/paths'/f'{tag}-{arm}.json.gz'))}
            counts=Counter()
            for file in sorted((P/'results/local').glob(tag+'-*-'+(arm if arm in ('spread','profile') else 'sparse')+'.json.gz')):
                _,c,ss,_=file.name.split('.')[0].split('-');seed=int(ss)
                rows,post,coords,pads=case(tag,c,seed)
                rec=json.loads(read(file));assert {r['cluster'] for r in rec}==rows.keys() and len(rec)==len(rows)
                for r in rec:
                    n=r['cluster'];i,w,_=rows[n]
                    if arm in ('sparse','spread','profile') and r['status']!='SAT':
                        cert=r['certificate'];mask=f.mask[arm]
                        if r['status']=='TIMEOUT':
                            extra=next(x for x in resid if x['case']==file.name and x['cluster']==n)
                            cert=extra['certificate'];assert cert and cert['kind']=='saturated-small-exits'
                            from residual import refute_saturated,assign
                            assert refute_saturated(f,i,mask,cert['threshold'])==cert and assign(f,i,mask)[0] is None
                        elif cert['kind']=='uniform-site-partition':audit(f,i,mask,cert)
                        else:refute(f,i,mask,cert)
                        counts['UNSAT']+=1;continue
                    if arm in ('sparse','spread','profile'):w=r['witness'] or w
                    verify(g,i,w,f.mask[arm] if arm in ('sparse','spread','profile') else f.mask['direct'])
                    net_paths(i,w,paths.pop((c,seed,n)),nodes,adj,post,coords,pads)
                    counts['SAT']+=1
            assert not paths
            result[tag+'-'+arm]=dict(**info,verified=dict(counts));print(tag,arm,counts,flush=True)
    if 'frac-spread' in result:
        a,b=result['frac-sparse'],result['frac-spread']
        for k in ('edges','clb_sites','clb_crossing_switches','per_site_crossings'):assert a[k]==b[k]
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
