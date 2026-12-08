"""Deletion-minimal local obstructions from each fixed failure and the remaining free-arm failure."""
from concurrent.futures import ProcessPoolExecutor
from diagnose import *
def minimize(job):
    c,s,policy=job
    tag=f'diag-{policy}-{c}-{s}';rows=json.loads(read(OUT/'certificates'/(tag+'.json.gz')))
    f=Fabric('frac');mask=f.mask['sparse']
    item=next(r for r in rows if r['proof']);i=item['instance'];names=sorted(i['atoms'])
    for n in names[:]:
        trial=reduced(i,[v for v in names if v!=n])
        if decide(f,trial,mask)[1]:names.remove(n)
    i=reduced(i,names);_,cert,_=decide(f,i,mask);audit(f,i,mask,cert)
    mutants={}
    for n in names:
        sub=reduced(i,[v for v in names if v!=n]);w,_,_=decide(f,sub,mask);verify(f.g,sub,w,mask);mutants[n]=w
    name=f'core-{c}-{s}-{policy}';con=lock_fixture(name,i);trials={}
    for arm in ('frac-direct','frac-sparse'):
        r=run(name,s,arm,arm,con);trials[arm]=[r['pack'],r['place'],r['route']]
    dump(OUT/'certificates'/(name+'.json.gz'),dict(parent=tag,cluster=item['cluster'],instance=i,proof=cert,mutants=mutants,trials=trials))
def residual():
    c='C6288';s=1;d=folder(c,s,'local');tree,ws,groups=physical(d,c);pos=positions(d,c)
    f=Fabric('frac');mask=f.mask['sparse'];ev=[]
    for n,w in ws.items():
        i=instance(c,n,groups,pos);hidden=[a for p,a in w['opins'].items() if a in i['far'] and int(p[3:-1]) not in mask]
        if not hidden:continue
        i['far'].sort();w,cert,met=decide(f,i,mask)
        if cert:audit(f,i,mask,cert)
        else:verify(f.g,i,w,mask)
        ev.append(dict(cluster=n,hidden=hidden,instance=i,proof=cert,witness=w,nodes=met))
    assert ev;dump(OUT/'certificates/residual.json',ev)
    if not any(r['proof'] for r in ev):
        spec=ET.parse(ROOT/'phase11/architectures/frac.xml').find(".//complexblocklist/pb_type[@name='clb']")
        blocks={b.get('name'):b for b in tree.findall('block')}
        for r in ev:serialize(blocks[r['cluster']],r['witness'],r['instance'],spec)
        data=ET.tostring(tree);place=re.sub(rb'Netlist_ID: SHA256:[a-f0-9]{64}',b'Netlist_ID: SHA256:'+sha(data).encode(),read(d/(c+'.place.gz')))
        run(c,s,'exact-residual',constraints=OUT/'partitions'/'C6288-1-local.xml',packed={'net':data,'place':place})

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:list(pool.map(minimize,[(c,s,p) for c in ('apex4','misex3') for s in (1,7) for p in ('stock','permute','bounded')]))
    residual()
