"""Untuned placement-only transfer to 0.25 nm GDS units; explicitly inventory missing macros."""
import os,sys,random,json,hashlib
from pathlib import Path
from collections import Counter
import klayout.db as k
dst,placements=map(Path,sys.argv[1:]);dst.mkdir()
lib=k.Layout()
gds=Path(os.environ['ORFS'])/'flow/platforms/asap7/gds/asap7sc7p5t_28_R_220121a.gds'
lib.read(str(gds));assert abs(lib.dbu-.00025)<1e-12
orients={'R0':0,'R90':1,'R180':2,'R270':3,'MX':4,'MXR90':5,'MY':6,'MYR90':7}
for kind in ('window','die'):
    masters={};instances={};missing=Counter()
    for i,line in enumerate(placements.read_text().splitlines()):
        m,o,x,y=line.split();x,y=int(x)*4,int(y)*4
        if kind=='window' and not (120000<=x<=180000 and 120000<=y<=180000):continue
        c=lib.cell(m)
        if c is None:
            missing[m]+=1;continue
        if m not in masters:
            ps=k.Region(c.begin_shapes_rec(lib.layer(19,0)))
            masters[m]={str(j):['met1',str(p)] for j,p in enumerate(ps.each())}
        instances[str(i)]=[m,orients[o],x,y]
    cfg=dict(design='riscv_top',dbu=lib.dbu,routes={},instances=instances,masters=masters,excluded=dict(missing),
             source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [gds,placements]})
    gen=random.Random(111);labels=sorted(instances)
    freq=Counter(v[0] for v in instances.values())
    # Modify a reused master, then batch transformed instances. No arm tuning on this design.
    m=next(m for m,n in freq.most_common() if masters[m] and 4<=n<=50)
    j=next(iter(masters[m]))
    ops=[('master-delete',[['master',m,j,None]])]
    for n in ([1,2,8,16]*3 if kind=='window' else [1,8]):
        batch=[]
        for i in gen.sample(labels,n):
            name,o,x,y=instances[i]
            batch.append(['inst',i,'',[name,o,x+36,y+40]])
        ops.append(('instance-move',batch))
    cfg['transactions']=ops
    (dst/(kind+'.json')).write_text(json.dumps(cfg,separators=(',',':')))
