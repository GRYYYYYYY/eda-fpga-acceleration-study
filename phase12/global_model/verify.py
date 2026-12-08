"""Replay node-cut proofs directly from native RR XML; check actual routed edge/switch triples."""
import hashlib,json,re,sys
import xml.parsers.expat as expat
from collections import Counter,defaultdict,deque
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from flow import CACHE,P,H,read
sys.path.insert(0,str(H/'oracle'));from domain import read_trees
class Inventory:
    def __init__(self,path):
        self.extents={};self.direction={};self.vertices={};self.edges=set();self.adj=defaultdict(list);node=None
        def start(tag,a):
            nonlocal node
            if tag=='node':
                node=int(a['id']);self.vertices[node]=[a['type'],int(a['capacity'])];self.direction[node]=a.get('direction')
            if tag=='loc' and node is not None:
                self.extents[node]=tuple(int(a[k]) for k in ('xhigh','yhigh','layer'))
                self.vertices[node].extend([tuple(int(a[k]) for k in ('xlow','ylow','layer')),int(a['ptc'])])
            if tag=='edge':
                u,v,s=(int(a[k]) for k in ('src_node','sink_node','switch_id'))
                self.edges.add((u,v,s));self.adj[u].append(v)
        def end(tag):
            nonlocal node
            if tag=='node':node=None
        x=expat.ParserCreate();x.StartElementHandler=start;x.EndElementHandler=end
        with path.open('rb') as f:x.ParseFile(f)
    def reach(self,roots,blocked):
        reached=set(roots)-set(blocked);q=deque(reached)
        while q:
            for v in self.adj[q.popleft()]:
                if v not in reached and v not in blocked:reached.add(v);q.append(v)
        return reached
    def route(self,path):
        raw=read(path);raw=re.sub(rb'^Net \d+ \([^\n]+\): global net connecting:\n(?:\n|Block [^\n]+\n)*',b'',raw,flags=re.M)
        occ=Counter();cross=Counter();nn=0;branches=0;tree=read_trees(raw)
        for net,tr in tree.items():
            prev=None;seen=set()
            for node,sw,_ in tr:
                kind,cap,xyz,ptc=self.vertices[node.rr]
                assert (kind,xyz,ptc)==(node.kind,node.xyz,node.ptc),(net,node)
                assert self.extents[node.rr]==node.end
                if prev and prev.kind=='SINK':
                    assert node.rr in seen;branches+=1
                elif prev:
                    assert (prev.rr,node.rr,old_sw) in self.edges,(net,prev,node,old_sw)
                    if prev.xyz[2]!=xyz[2]:cross[kind]+=1
                seen.add(node.rr);prev=node;old_sw=sw
            occ.update(seen);nn+=1
        assert all(v<=self.vertices[k][1] for k,v in occ.items())
        return dict(nets=nn,nodes=len(occ),branches=branches,cross=dict(cross))
def certify():
    spec=json.loads((P/'architectures/global.json').read_text());arms={};report={}
    for arm in ('negative','positive'):
        path=CACHE/('p12-'+arm+'.xml')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==spec['graphs'][arm]['sha256']
        g=Inventory(path);arms[arm]=g
        for seed in (1,7):
            p=json.loads((P/'proofs'/f'global-{seed}.json').read_text())
            for n,coord in zip(('a','b'),('A','B')):
                roots={v for v,(k,cap,xyz,ptc) in g.vertices.items() if k=='OPIN' and xyz==tuple(spec[coord])}
                assert roots
                witness={int(k):v for k,v in p[arm]['individual'][n].items()}
                for v,parent in witness.items():
                    if parent is None:assert v in roots
                    else:assert v in g.adj[parent]
                ends=set(p['terminals'][n]);assert ends<=set(witness)
                assert any(g.vertices[v][2][2]==1 for v in ends)
                removed=p[arm]['choices'][n];remain=g.reach(roots,removed)
                assert not any(g.vertices[v][0]=='IPIN' and g.vertices[v][2][2]==1 for v in remain)
                assert ends<=g.reach(roots,[])
            if arm=='negative':
                cert=p[arm]['certificate'];assert set(cert['nets'])=={'a','b'} and cert['resources']==[spec['shared']]
                assert g.vertices[spec['shared']][1]==cert['capacity']==1
                crossings={v for u,v,s in g.edges if g.vertices[u][2][2]==0 and g.vertices[v][2][2]==1}
                assert sum(g.vertices[v][1] for v in crossings)>2
                report['aggregate_entry_capacity']=sum(g.vertices[v][1] for v in crossings)
            else:
                report[str(seed)]=g.route(P/'results/global'/f'pairs-{seed}-fixed-joint-stock-128/pairs.route.gz')
    assert arms['negative'].vertices==arms['positive'].vertices
    assert not arms['negative'].edges-arms['positive'].edges
    delta=arms['positive'].edges-arms['negative'].edges;assert len(delta)==1
    u,v,s=delta.pop();assert v==spec['alternate']
    # Deliberate invalid certificate: the former negative separator no longer separates A.
    g=arms['positive'];roots=[k for k,(t,_,xyz,j) in g.vertices.items() if t=='OPIN' and xyz==tuple(spec['A'])]
    assert set(p['terminals']['a'])<=g.reach(roots,[spec['shared']])
    report.update(positive_added_edge=[u,v,s],failed_cut_detected=True)
    return report
if __name__=='__main__':
    report=certify();(P/'results/global-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
