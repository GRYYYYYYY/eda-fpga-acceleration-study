"""Single-writer in-memory publication. The before-image covers only edited raw keys."""
from threading import RLock
from model import Model,shape
class Service:
    def __init__(self,raw,d,arm,pitch=512,backend='compiled'):
        if arm not in ('dependency','frontier') or type(d) is not int or not 0<d<=1000000:raise ValueError('unsupported predicate configuration')
        self.lock=RLock();self.arguments=(d,arm,pitch,backend)
        for v in raw.values():self.validate(v)
        self.state=Model(raw,*self.arguments);self.epoch=0
    @staticmethod
    def validate(v):
        if v is None:return
        if isinstance(v,str):
            p=shape(v)
            if not p.is_rectilinear() or p.area()<=0:raise ValueError("requires positive rectilinear material")
            b=p.bbox();v=(b.left,b.bottom,b.right,b.top)
        if len(v)!=4 or any(type(x) is not int or abs(x)>500000000 for x in v) or v[0]>=v[2] or v[1]>=v[3]:
            raise ValueError("invalid native DBU box")
    @property
    def keys(self):
        with self.lock:return frozenset(self.state.keys)
    def transaction(self,ops):
        with self.lock:
            for key,v in ops:self.validate(v)
            before={k:self.state.raw.get(k) for k,v in ops}
            try:
                st,b,r=self.state.transaction(ops)
            except Exception:
                # Rebuild all derived state if execution failed after an arbitrary mutation.
                raw=self.state.raw.copy()
                for key,p in before.items():
                    if p is None:raw.pop(key,None)
                    else:raw[key]=p
                original={}
                for key,p in raw.items():
                    original[key]=str(p) if hasattr(p,'each_edge') and hasattr(p,'holes') else [p.left,p.bottom,p.right,p.top]
                self.state=Model(original,*self.arguments)
                raise
            self.epoch+=1
            return st,b,r
