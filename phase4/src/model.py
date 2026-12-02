from pathlib import Path
import sys
from statistics import median
from time import perf_counter_ns as clock
import klayout.db as k
import ledger
P3=Path(__file__).resolve().parents[2]/'phase3/src'
sys.path.extend([str(P3),str(P3.parent.parent/'phase2/src')])
from index import Index

def mask(values):
    r=k.Region()
    for p in values:r.insert(p)
    return r.merged()

def edges(poly):
    return [(e.p1.x,e.p1.y,e.p2.x,e.p2.y) for e in poly.each_edge()]

def public(reg,d):
    out=set()
    for rule,pairs in enumerate((reg.width_check(d),reg.space_check(d)),1):
        for pair in pairs.each():
            coords=sorted((e.p1.x,e.p1.y,e.p2.x,e.p2.y) for e in (pair.first,pair.second))
            out.add((rule,*coords[0],*coords[1]))
    return out

def shape(value):
    if isinstance(value,str):return k.Polygon.from_s(value)
    return k.Box(*value)

def coordinates(b):
    return b.left,b.bottom,b.right,b.top

class CompiledIndex:
    def __init__(self,pitch):
        self.grid=ledger.RawIndex(pitch);self.next=0;self.ids={};self.keys={}
    def add(self,key,b):
        self.next+=1;self.keys[self.next]=key;self.ids[key]=self.next
        self.grid.put(self.next,coordinates(b))
    def remove(self,key):
        i=self.ids.pop(key);del self.keys[i];self.grid.erase(i)
    def closure(self,boxes,limit):
        return {self.keys[i] for i in self.grid.closure([coordinates(b) for b in boxes],limit)}
    def commit(self):pass

class Model:
    def __init__(self,data,d,arm,pitch=512,backend='grid'):
        self.d,self.arm,self.pitch=d,arm,pitch
        self.backend=backend
        self.raw={key:shape(v) for key,v in data.items()}
        self.ids={};self.serial=0
        if backend=="compiled":
            scale=median([min(p.bbox().width(),p.bbox().height()) for p in self.raw.values()] or [d])
            self.idx=CompiledIndex(int(max(2*d,min(16*d,4*scale))))
        else:self.idx=Index(backend)
        if arm!="full":
            for key,p in self.raw.items():self.idx.add(key,p.bbox())
        self.keys=self.build()
    def build(self):
        r=mask(self.raw.values())
        if self.arm=='full':return public(r,self.d)
        self.machine=ledger.Ledger(self.d,self.arm=='dependency',self.pitch);self.ids.clear()
        _,items=self.components({}, {str(p):p for p in r.each()})
        try:b,_,_=self.machine.apply([],items)
        except ledger.OrderTie:
            self.machine=None
            return public(r,self.d)
        return set(map(tuple,b))
    def components(self,left,right):
        gone=[self.ids.pop(s) for s in left.keys()-right.keys()]
        added=[]
        for name in sorted(right.keys()-left.keys()):
            self.serial+=1;self.ids[name]=self.serial
            added.append((self.serial,edges(right[name])))
        return gone,added
    def transaction(self,ops):
        t=clock();updates={key:shape(v) if v is not None else None for key,v in ops}
        values=[p for key,v in updates.items() for p in (self.raw.get(key),v) if p is not None]
        closure=set();left={};t1=clock()
        fallback=self.arm!='full' and (self.machine is None or len(updates)>max(16,len(self.raw)//20))
        if self.arm!='full' and not fallback:
            queue=[p.bbox() for p in values]
            if self.backend=="compiled":
                closure=self.idx.closure(queue,max(64,len(self.raw)//3))
                fallback=len(closure)>max(64,len(self.raw)//3);queue=[]
            while queue:
                found=self.idx.query(queue.pop())-closure;closure.update(found)
                if len(closure)>max(64,len(self.raw)//3):
                    fallback=True;break
                queue.extend(self.raw[i].bbox() for i in found)
            if not fallback:left={str(p):p for p in mask(self.raw[i] for i in closure).each()}
        t2=clock()
        for i,v in updates.items():
            if i in self.raw:
                if self.arm!="full":self.idx.remove(i)
                del self.raw[i]
            if v is not None:
                self.raw[i]=v
                if self.arm!="full":self.idx.add(i,v.bbox())
        self.idx.commit()
        if self.arm=='full' or fallback:
            current=self.build()
            if fallback:
                native=public(mask(self.raw.values()),self.d)
                if native!=current:raise RuntimeError('full rebuild differs from native')
                current=native
            b=current-self.keys;r=self.keys-current
            self.keys=current;st={};t3=clock()
        else:
            scope=closure|updates.keys()
            right={str(p):p for p in mask(self.raw[i] for i in scope if i in self.raw).each()}
            gone,added=self.components(left,right);t3=clock()
            try:nb,nr,st=self.machine.apply(gone,added)
            except ledger.OrderTie:st={'scope_fallback':1,'order_tie':1}
            if st.get('scope_fallback'):
                fallback=True
                candidate=self.build();current=public(mask(self.raw.values()),self.d)
                if candidate!=current:raise RuntimeError('scope rebuild differs from native')
                b=current-self.keys;r=self.keys-current;self.keys=current
            else:
                b=set(map(tuple,nb));r=set(map(tuple,nr))
                self.keys.difference_update(r);self.keys.update(b)
        end=clock()
        st.update(convert_ns=t1-t,closure_ns=t2-t1,material_ns=t3-t2,edge_commit_ns=end-t3,
                  fallback=int(fallback),raw_closure=len(closure),edited=len(updates))
        return st,b,r

def clean(data,d):
    # Reconstruct physical instances in a new database. Separate key encoder.
    layout=k.Layout();top=layout.create_cell("REFERENCE");layer=layout.layer(2,0)
    cell=top.shapes(layer)
    for v in data.values():cell.insert(k.Polygon.from_s(v) if isinstance(v,str) else k.Box(*v))
    complete=k.Region(top.begin_shapes_rec(layer)).merged();result=set()
    for label,pairs in [(1,complete.width_check(d)),(2,complete.space_check(d))]:
        for p in pairs.each():
            a,b=sorted(tuple(t for pt in [e.p1,e.p2] for t in [pt.x,pt.y]) for e in [p.first,p.second])
            result.add((label,)+a+b)
    return result
