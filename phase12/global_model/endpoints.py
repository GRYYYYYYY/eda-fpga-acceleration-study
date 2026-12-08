"""Screen placed pad and CLB obligations against actual reachable sink-pin classes."""
import gzip,json,sys
from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET
from verify import P,H,CACHE,Inventory,read
from graph import allocation
sys.path.insert(0,str(H/'oracle'));from domain import original,qnum,read_blif
def index(g):
    inputs=defaultdict(set);outputs=defaultdict(set);reverse=defaultdict(list)
    for v,(kind,cap,xyz,ptc) in g.vertices.items():
        if kind=='IPIN':inputs[xyz,ptc].add(v)
        if kind=='OPIN':outputs[xyz,ptc].add(v)
    for a,b,sw in g.edges:
        if g.vertices[a][0] in ('OPIN','CHANX','CHANY') and g.vertices[b][0] in ('CHANX','CHANY','IPIN'):reverse[b].append(a)
    return inputs,outputs,reverse
def main():
    g=Inventory(CACHE/'frac-sparse.xml');ip,op,rev=index(g)
    cache={};report={}
    def upstream(terminals):
        k=tuple(sorted(terminals))
        if k not in cache:
            seen=set(k);queue=list(k);sources=set()
            while queue:
                for a in rev[queue.pop()]:
                    if a in seen:continue
                    seen.add(a)
                    if g.vertices[a][0]=='OPIN':sources.add(a)
                    else:queue.append(a)
            cache[k]=sources
        return cache[k]
    for d in sorted((P/'results/staged/packplace').glob('*-fixed-sparse-*')):
        r=json.loads((d/'receipt.json').read_text());c=r['circuit']
        if not r['place']:report[d.name]=dict(status='placement_failure');continue
        pos={w[0]:((int(w[1]),int(w[2]),int(w[4])),int(w[3])) for l in read(d/(c+'.place.gz')).decode().splitlines() if len(w:=l.partition('#')[0].split())==5 and w[4].isdigit()}
        blocks={b.get('name'):original(b,{}) for b in ET.fromstring(read(d/(c+'.net.gz'))).findall('block') if b.get('instance').startswith('clb[')}
        owner={a:k for k,b in blocks.items() for a in b['atoms']}
        lut,_,users=read_blif(H/'benchmarks'/(c+'.blif'))
        rows=[];groups=defaultdict(dict)
        for n,consumers in users.items():
            src=owner.get(n,n)
            if src not in pos or n in lut and not lut[n]['inputs']:continue
            xyz,sub=pos[src]
            for dest in sorted({owner.get(a,a) for a in consumers}):
                if dest not in pos or pos[dest][0][2]==xyz[2]:continue
                z,ss=pos[dest]
                if dest in blocks:
                    assert n in blocks[dest]['banks'].values()
                    terminals=set().union(*(ip[z,j] for j in range(40)))
                else:terminals=ip[z,3*ss]
                if src in blocks:
                    pin,=[qnum(p) for p,v in blocks[src]['opins'].items() if v==n]
                    roots=op[xyz,40+pin];relaxed=set().union(*(op[xyz,40+j] for j in range(20)))
                else:roots=relaxed=op[xyz,3*sub+1]
                assert terminals and roots and relaxed
                allowed=upstream(terminals);groups[dest][n]=terminals
                rows.append([n,src,dest,len(terminals),bool(roots&allowed),bool(relaxed&allowed)])
        cuts=[]
        for dest,nets in groups.items():
            cap={v:g.vertices[v][1] for vs in nets.values() for v in vs}
            _,cut=allocation(nets,cap)
            if cut:cuts.append([dest,cut])
        report[d.name]=dict(rows=sorted(rows),sink_cuts=sorted(cuts),fixed_unreachable=sum(not row[4] for row in rows),relaxed_unreachable=sum(not row[5] for row in rows))
    raw=json.dumps(report,separators=(',',':')).encode()
    (P/'results/endpoint-screen.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    print('placed',sum('rows' in r for r in report.values()),'sink checks',sum(len(r.get('rows',[])) for r in report.values()),'fixed unreachable',sum(r.get('fixed_unreachable',0) for r in report.values()),'relaxed unreachable',sum(r.get('relaxed_unreachable',0) for r in report.values()),'sink cuts',sum(len(r.get('sink_cuts',[])) for r in report.values()))
if __name__=='__main__':main()
