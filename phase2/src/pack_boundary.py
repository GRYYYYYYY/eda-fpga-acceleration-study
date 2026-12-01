"""Host-side serialization for two hypothetical contracts. No device-kernel timing."""
import json,struct,sys
from time import perf_counter_ns as tick
from pathlib import Path
from bench import digest
from engine import Engine
from geometry import edit,logical,oracle
class Pack:
    def __init__(self):self.data=bytearray()
    def put(self,fmt,*args):self.data.extend(struct.pack('<'+fmt,*args))
    def ring(self,pts):
        self.put('I',len(pts))
        for x,y in pts:self.put('ii',x,y)
    def poly(self,p):
        self.put('I',1+p.holes())
        for it in [p.each_point_hull(),*(p.each_point_hole(i) for i in range(p.holes()))]:
            self.ring([(pt.x,pt.y) for pt in it])
def deltas(updated,ids):
    out=Pack();out.put('I',len(updated))
    for key,v in updated.items():
        if key not in ids:ids[key]=len(ids)+1
        out.put('QB',ids[key],0 if v is None else (1 if v[0]=='met1' else 2))
        if v: out.poly(v[1])
    return out.data
def scope_packet(groups):
    out=Pack();out.put('I',len(groups))
    for group in groups:
        out.put('I',len(group))
        for l,p in group:
            out.put('B',1 if l=='met1' else 2);out.poly(p)
    return out.data
names=['width140','space140','space130','enclose30','uncovered','stress500']
def encode_markers(born,retired):
    out=Pack();out.put('II',len(born),len(retired))
    for m in [*born,*retired]:
        out.put('B',names.index(m[0]))
        if m[0]=='uncovered':
            out.put('I',1+len(m[2]))
            for pts in (m[1],*m[2]):out.ring(pts)
        else:out.put('8i',*m[1],*m[2])
    return out.data
def decode_markers(buf):
    pos=0
    def get(fmt):
        nonlocal pos
        row=struct.unpack_from('<'+fmt,buf,pos);pos+=struct.calcsize('<'+fmt)
        return row
    counts=get('II');groups=[]
    for n in counts:
        s=set();groups.append(s)
        for _ in range(n):
            name=names[get('B')[0]]
            if name=='uncovered':
                rings=[tuple(get('ii') for _ in range(get('I')[0])) for _ in range(get('I')[0])]
                s.add((name,rings[0],tuple(rings[1:])))
            else:s.add((name,get('4i'),get('4i')))
    assert pos==len(buf)
    return groups
def main(f,out):
    cfg=json.loads(f.read_text())
    engine=Engine(cfg,'certified',1);traced=Engine(cfg,'certified',1);traced.trace=True
    ids={key:j+1 for j,key in enumerate(engine.raw)}
    base=oracle(cfg,[])
    init=deltas(engine.raw,ids)
    with out.open('x') as log:
        for i,(label,ops) in enumerate(cfg['transactions']):
            inv=edit(logical(cfg),ops)
            for rb,changes in enumerate([ops,inv]):
                t=tick();row,b,r=engine.transaction(changes);wall=tick()-t
                _,bt,rt=traced.transaction(changes)
                assert (b,r)==(bt,rt)
                raw,stages=traced.packet
                t=tick();hp=deltas(raw,ids);resident=tick()-t
                t=tick();sp=scope_packet(stages);stream=tick()-t
                dev=encode_markers(b,r)
                t=tick();decoded=decode_markers(dev);decode=tick()-t
                assert decoded==[b,r] and engine.keys==(base if rb else oracle(cfg,ops))
                print(json.dumps(dict(**row,index=i,label=label,rollback=rb,wall_ns=wall,initial_bytes=len(init),
                                      h2d_resident=len(hp),h2d_scope=len(sp),d2h=len(dev),pack_resident_ns=resident,
                                      pack_scope_ns=stream,unpack_ns=decode,born=len(b),retired=len(r))),file=log,flush=True)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
