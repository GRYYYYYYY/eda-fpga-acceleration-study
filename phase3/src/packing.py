"""Host preparation trace, unsynchronized with CPU timings. No device executes."""
import gzip,json,struct,sys
from pathlib import Path
from statistics import median
from time import perf_counter_ns as clock
import engines
from truth import flat
from p3scan import scan as original

def replay(path,out):
    cfg=json.loads(path.read_text());data=flat(cfg)
    names=sorted(data.keys()|{k for _,_,ops in cfg['transactions'] for k,_ in ops});ids={k:i for i,k in enumerate(names)}
    e=engines.Boundary(data,cfg['distance'])
    buf=struct.Struct('<4i');marker=struct.Struct('<6i');update=struct.Struct('<6i')
    def hooked(rects,axis,d,lo,hi,low,high):
        result=original(rects,axis,d,lo,hi,low,high)
        payloads.append((rects,result[0]));return result
    with gzip.open(out,'xt') as f:
        for j,(kind,_,ops) in enumerate(cfg['transactions']):
            payloads=[];engines.scan=hooked
            _,born,retired=e.transaction(ops);engines.scan=original
            times=[];dt=[]
            for rep in range(5):
                t=clock()
                packets=[b''.join(buf.pack(*b) for b in boxes) for boxes,fs in payloads]
                fragments=[b''.join(marker.pack(*m) for m in fs) for boxes,fs in payloads]
                times.append(clock()-t);t=clock()
                inputs=b''.join(update.pack(ids[k],int(v is not None),*(v or [0]*4)) for k,v in ops)
                outputs=b''.join(struct.pack('<7i',sign,*m) for sign,items in [(0,retired),(1,born)] for m in items)
                dt.append(clock()-t)
            print(json.dumps(dict(index=j,kind=kind,packing_ns=median(times),resident_pack_ns=median(dt),shape_bytes=sum(map(len,packets))+32*len(payloads),
                fragment_bytes=sum(map(len,fragments)),resident_bytes=len(inputs)+len(outputs),calls=len(payloads))),file=f)
            e.transaction([[k,data.get(k)] for k,v in reversed(ops)])
if __name__=='__main__':replay(*map(Path,sys.argv[1:]))
