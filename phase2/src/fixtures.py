"""Capture reproducible hierarchical subdesigns. Keep whole figures selected by the window."""
import collections, gzip, hashlib, json, os, sys, random
from pathlib import Path
import klayout.db as k
P=Path
root=P(__file__).resolve().parents[2]
def save(dst,cfg):
    ops=[]
    routes=cfg['routes']
    ids=sorted(routes)
    used=collections.Counter(row[0] for row in cfg['instances'].values())
    for master,n in used.most_common():
        if n>=2 and cfg['masters'][master]:
            j=next(iter(cfg['masters'][master]))
            ops.append(('shared-master', [['master',master,j,None]]))
            break
    instances=sorted(cfg['instances'])
    if instances:
        ops.append(('move-instances',[['inst',i,'', [m,r,x+190,y+30]] for i in instances[:2]
                                     for m,r,x,y in [cfg['instances'][i]]]))
    gen=random.Random(23)
    for i in range(50):
        count=(1,1,2,8,16)[i%5]
        chosen=gen.sample(ids,min(count,len(ids)))
        edits=[]
        for j in chosen:
            layer,s=routes[j]
            poly=k.Polygon.from_s(s).moved(gen.choice([-430,-90,90,430]),gen.choice([0,100]))
            if i%3==0: edits.append(['route',j,'',None])
            elif i%3==1: edits.append(['route','new'+j,'',[layer,str(poly)]])
            else: edits.append(['route',j,'',[layer,str(poly)]])
        ops.append((('delete','insert','move')[i%3],edits))
    if 'stress' in cfg:
        ops[:0]=cfg['stress']
    cfg['transactions']=ops
    dst.write_text(json.dumps(cfg,sort_keys=True,separators=(',',':'))+'\n')
def box(l,*xy): return [l,str(k.Polygon(k.Box(*xy)))]
def make(case,span,export):
    lib=k.Layout()
    gds=P(os.environ['ORFS'])/'flow/platforms/sky130hs/gds/sky130_fd_sc_hs.gds'
    lib.read(str(gds))
    assert abs(lib.dbu-.001)<1e-12
    base=250000 if case=='aes' else 310000
    win=k.Box(base,base,base+span,base+span)
    routes={}
    inp=export/case/'routing.txt.gz'
    with gzip.open(inp,'rt') as f:
        for line_id,line in enumerate(f):
            layer,*coords=line.split()
            b=k.Box(*map(int,coords))
            if win.touches(b): routes[str(line_id)]=[layer,str(k.Polygon(b))]
    masters,ins={},{}
    instfile=root/f'profiling/raw_results/hierarchy04/{case}/instances.tsv'
    orients={'R0':0,'R90':1,'R180':2,'R270':3,'MX':4,'MXR90':5,'MY':6,'MYR90':7}
    for line_id,line in enumerate(instfile.read_text().splitlines()):
        name,angle,x,y=line.split(); x,y=int(x),int(y)
        cell=lib.cell(name)
        r=orients[angle]
        trans=k.Trans(r%4,r>=4,x,y)
        if not win.touches(cell.bbox().transformed(trans)): continue
        ins[str(line_id)]=[name,r,x,y]
        if name not in masters:
            master={}
            for layer,num,dt in [('mcon',67,44),('met1',68,20)]:
                shapes=k.Region(cell.begin_shapes_rec(lib.layer(num,dt)))
                for p in shapes.each(): master[str(len(master))]=[layer,str(p)]
            masters[name]=master
    return dict(design=case,window=str(win),routes=routes,masters=masters,instances=ins,
                sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [inp,instfile,gds]})
def synthetic():
    rings=['met1','(0,0;0,900;900,900;900,0/200,200;700,200;700,700;200,700)']
    start={'a':box('met1',0,0,300,500),'b':box('met1',500,0,800,500),'bridge':box('met1',280,150,520,350),
           'partial':box('met1',600,100,900,400),'via':box('mcon',730,420,890,580),'long':box('met1',0,1250,24000,1380),
           'duplicate':box('met1',0,0,300,500),'ring':['met1',str(k.Polygon.from_s(rings[1]).moved(3000,0))]}
    return dict(design='stress',routes=start,masters={'abut':{'p':box('met1',0,0,1000,140),'cut':box('mcon',10,0,170,160)}},
                instances={'a':['abut',0,0,2000],'b':['abut',2,2000,2140]},
                stress=[['split',[['route','bridge','',None]]],['merge',[['route','merge','',box('met1',0,495,800,1300)]]],
                        ['cover',[['route','coat','',box('met1',-20,-20,910,580)]]],
                        ['long-crossing',[['route','cut','',box('mcon',14100,1340,14270,1510)]]]])
if __name__=='__main__':
    dest=P(sys.argv[1]);dest.mkdir()
    save(dest/'stress.json',synthetic())
    for case in ['aes','ibex']:
        for span in [12000,36000]:
            save(dest/f'{case}-{span}.json',make(case,span,P(sys.argv[2])))
