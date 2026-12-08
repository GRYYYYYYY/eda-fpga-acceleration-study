"""Expand XML hierarchy and reconcile every source pin's destinations with VPR's echo."""
from collections import Counter,defaultdict
from itertools import product
import hashlib,json,re,xml.etree.ElementTree as ET
from native import P,read
def rng(s,n):
    if s is None:return range(n)
    ends=list(map(int,s.split(':')))
    assert all(0<=i<n for i in ends)
    return range(min(ends),max(ends)+1)
def expand(arch):
    clb=ET.parse(arch).find(".//complexblocklist/pb_type[@name='clb']")
    pins={};sites={};arcs=[];modes={}
    def ports(t):return {e.get('name'):e for e in t if e.tag in ('input','output','clock')}
    def addports(t,path,guard,leaf=False):
        for name,e in ports(t).items():
            for j in range(int(e.get('num_pins'))):
                pins[f'{path}:{name}[{j}]']=dict(direction=e.tag,equivalence='full' if leaf and e.tag=='input' else e.get('equivalent','none'),guards=guard)
    def emit(a,b,sw,g):arcs.append([a,b,sw,g,1])
    def walk(t,path,guard):
        tag=t.get('name');addports(t,path,guard)
        if t.get('class')=='lut':
            child=path+'/lut[0]';mode=guard+[[path,tag]];modes[path]=['wire',tag]
            sites[child]=dict(model='.names',guards=mode);addports(t,child,mode,True)
            ins=[p for p in pins if p.split(':')[0]==path and pins[p]['direction']=='input']
            out=next(p for p in pins if p.split(':')[0]==path and pins[p]['direction']=='output')
            for a in ins:
                emit(a,out,'complete:'+tag,guard+[[path,'wire']])
                emit(a,child+':'+a.split(':')[-1],'direct:'+tag,mode)
            emit(child+':'+out.split(':')[-1],out,'direct:'+tag,mode)
        elif t.get('blif_model'):
            sites[path]=dict(model=t.get('blif_model'),guards=guard)
        else:
            scopes=t.findall('mode') or [t]
            modes[path]=[s.get('name') if s is not t else 'default' for s in scopes]
            for s,m in zip(scopes,modes[path]):
                g=guard+[[path,m]]
                children={e.get('name'):e for e in s.findall('pb_type')}
                def bits(expr):
                    result=[]
                    for term in expr.split():
                        blk,r,port,span=re.fullmatch(r'(\w+)(?:\[([\d:]+)\])?\.(\w+)(?:\[([\d:]+)\])?',term).groups()
                        typ=t if blk==tag else children[blk]
                        paths=[path] if blk==tag else [f'{path}/{blk}[{i}]' for i in rng(r,int(typ.get('num_pb')))]
                        result.extend(f'{b}:{port}[{j}]' for b in paths for j in rng(span,int(ports(typ)[port].get('num_pins'))))
                    return result
                for e in s.findall('interconnect/*'):
                    src,dst=bits(e.get('input')),bits(e.get('output'))
                    if e.tag=='direct':assert len(src)==len(dst)
                    else:assert e.tag in ('mux','complete')
                    for a,b in (zip(src,dst) if e.tag=='direct' else product(src,dst)):emit(a,b,e.get('name'),g)
                for name,ch in children.items():
                    for j in range(int(ch.get('num_pb'))):walk(ch,f'{path}/{name}[{j}]',g)
    walk(clb,'',[])
    return dict(pins=pins,sites=sites,modes=modes,arcs=arcs)
def check_echo(g,raw):
    scope=[];out=False;out_edges=Counter();native_pins=set()
    chunk=raw.decode().split('\ntype clb\n')[1].split('\ntype ')[0]
    for line in chunk.splitlines():
        if m:=re.match(r'^(\t+)Physical Block: type "(\w+)"  index (\d+)',line):
            level=len(m[1]);scope=scope[:level-1]+[f'{m[2]}[{m[3]}]']
        elif m:=re.search(r'\bPin (\d+) port name "(\w+)" num input edges',line):
            path=''.join('/'+s for s in scope[1:])
            src=f'{path}:{m[2]}[{m[1]}]';native_pins.add(src);out=False
        elif 'Output edge outputs' in line:out=True
        elif 'edge inputs' in line or 'Input edge outputs' in line:out=False
        elif out and (m:=re.search(r'pin number (\d+) port_name "(\w+)" parent type "(\w+)" parent index (\d+)',line)):
            out_edges[src,f'{m[3]}[{m[4]}]:{m[2]}[{m[1]}]']+=1
    projected=Counter((a,(b.rsplit('/',1)[-1] if '/' in b else 'clb[0]'+b)) for a,b,*_ in g['arcs'])
    assert native_pins==g['pins'].keys(),(len(native_pins),len(g['pins']))
    assert projected==out_edges,(list((projected-out_edges).items())[:3],list((out_edges-projected).items())[:3])
    return dict(native_pins=len(native_pins),native_arcs=sum(out_edges.values()))
def build(tag):
    arch=P/'architectures'/(tag+'.xml')
    g=expand(arch);file=next((P/'results/native').glob(tag+'-*-export/pb_graph.echo.gz'))
    g['verification']=check_echo(g,read(file))
    g.update(fabric=tag,architecture=hashlib.sha256(arch.read_bytes()).hexdigest(),die_instances=[0,1],
        edges_schema=['from_pin','to_pin','native_interconnect','required_modes','capacity'],root_access={arm:json.loads((P/'architectures'/f'{tag}-{arm}.json').read_text()) for arm in ('direct','sparse','sink')},
        rr_export=str(next((P/'results/native').glob(tag+'-*-export/base.xml.gz')).relative_to(P)))
    dest=P/'architectures'/tag;dest.mkdir(exist_ok=True)
    (dest/'local_fabric_graph.json').write_text(json.dumps(g,separators=(',',':'))+'\n')
    print(tag,g['verification'])
if __name__=='__main__':
    for tag in ('frac','simple'):build(tag)
