from service import Service
from model import clean
import json
raw={str(i):[0,12*i,700,12*i+3] for i in range(120)}
d=1800;s=Service(raw,d,'dependency')
assert s.keys==clean(raw,d)
strip=[-1,716,701,717];ops=[('block',strip)]
base=s.keys;st,b,r=s.transaction(ops);want=clean(dict(raw,block=strip),d)
assert st.get('scope_fallback')==1 and s.keys==want and b==want-base and r==base-want
st2,b2,r2=s.transaction([('block',None)])
assert s.keys==base and b2==r and r2==b
print(json.dumps(dict(shapes=len(raw),distance=d,insert=st,rollback=st2,born=len(b),retired=len(r),equal=True)))
