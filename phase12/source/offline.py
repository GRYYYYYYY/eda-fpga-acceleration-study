"""Exact offline reference on the stock Phase 12 sparse placements."""
import gzip,hashlib,json,re,sys,time
import xml.etree.ElementTree as ET
from flow import P,H,read,run,circuits
sys.path.insert(0,str(H/'oracle'));sys.path.insert(0,str(H/'source'))
from domain import Fabric,read_blif,original
from partition import decide,audit
from checker import verify
from serialize import serialize
def execute(c,s,f):
    folder=P/'results/offline';folder.mkdir(exist_ok=True)
    base=P/'results/flows'/f'{c}-{s}-fixed-sparse-stock-128'
    place=read(base/(c+'.place.gz'));root=ET.fromstring(read(base/(c+'.net.gz')))
    bench=H/('fixtures' if c=='ten' else 'benchmarks')/(c+'.blif')
    lut,ff,users=read_blif(bench);assert not ff
    pos={w[0]:int(w[4]) for line in place.decode().splitlines() if len(w:=line.partition('#')[0].split())==5 and w[4].isdigit()}
    blocks={b.get('name'):b for b in root.findall('block') if b.get('instance').startswith('clb[')}
    packed={n:original(b,{}) for n,b in blocks.items()}
    owners={atom:n for n,w in packed.items() for atom in w['atoms']}
    spec=ET.parse(H/'architectures/frac.xml').find(".//complexblocklist/pb_type[@name='clb']")
    rows=[];mask=f.mask['sparse'];start=time.monotonic()
    for n,b in blocks.items():
        w=packed[n];sinks={a:sorted({owners.get(k,k) for k in users.get(a,())}-{n}) for a in w['atoms']}
        sinks={a:v for a,v in sinks.items() if v};far=sorted(a for a,bs in sinks.items() if lut[a]['inputs'] and any(pos[k]!=pos[n] for k in bs))
        i=dict(name=n,atoms={a:lut[a] for a in w['atoms']},ff={},sinks=sinks,far=far)
        t=time.monotonic();w1,cert,metrics=decide(f,i,mask);sec=time.monotonic()-t
        if cert:audit(f,i,mask,cert)
        else:verify(f.g,i,w1,mask);serialize(b,w1,i,spec)
        rows.append(dict(cluster=n,witness=w1,certificate=cert,metrics=metrics,seconds=sec))
    evidence=folder/f'{c}-{s}.json.gz';evidence.write_bytes(gzip.compress(json.dumps(rows,separators=(',',':')).encode(),mtime=0))
    result=dict(clusters=len(rows),refuted=sum(bool(r['certificate']) for r in rows),prepare_s=time.monotonic()-start,routed=False)
    if not result['refuted']:
        net=ET.tostring(root);place=re.sub(rb'Netlist_ID: SHA256:[0-9a-f]{64}',b'Netlist_ID: SHA256:'+hashlib.sha256(net).hexdigest().encode(),place)
        result['routed']=run(c,s,'stock','sparse',root=folder/'route',reload=dict(net=net,place=place))['routed']
    (folder/f'{c}-{s}.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    f=Fabric('frac')
    for s in (1,7):
        for c in (circuits if s==1 else circuits[::-1]):execute(c,s,f)
