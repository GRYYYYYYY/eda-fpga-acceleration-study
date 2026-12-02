from service import Service
import json
from concurrent.futures import ThreadPoolExecutor
base={'a':[0,0,500,80],'b':[0,180,500,260]}
svc=Service(base,140,'dependency');old=svc.keys
fn=svc.state.transaction
def fault(ops):
    fn(ops)
    raise RuntimeError("injected post-mutation error")
svc.state.transaction=fault
try:svc.transaction([('b',None)])
except RuntimeError:pass
assert svc.keys==old and svc.epoch==0
try:svc.transaction([('b',[20,5,10,30])])
except ValueError:pass
assert svc.keys==old and svc.epoch==0
def write():
    for _ in range(80):
        svc.transaction([('b',None)]);svc.transaction([('b',base['b'])])
def read():
    for _ in range(400):
        assert svc.keys in (old,removed)
removed=Service({'a':base['a']},140,'dependency').keys
with ThreadPoolExecutor(5) as pool:
    fs=[pool.submit(read) for _ in range(4)]+[pool.submit(write)]
    for f in fs:f.result()
assert svc.epoch==160 and old==svc.keys
print(json.dumps(dict(injected_failure_recovered=True,invalid_input_rejected=True,epochs=svc.epoch,reader_samples=1600)))
