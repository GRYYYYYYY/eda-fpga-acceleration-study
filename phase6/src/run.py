import os
import sys
import time
import json
from pathlib import Path
root=Path(os.environ['PHASE6']).resolve()
sys.path.insert(0,str(root/'src'))
from workload import Flow,schedule,LIMITS
from oracle import export

mode=os.environ['MODE']
name=os.environ['DESIGN']
out=Path(os.environ['RUN']).resolve()
out.mkdir(exist_ok=True,parents=True)
os.chdir(out)
def clock():return time.perf_counter_ns()/1e6
def save(row):
    with (out/'trace.jsonl').open('a') as f:
        print(json.dumps(row,allow_nan=False),file=f)
(out/'trace.jsonl').write_text('')
t=clock()
flow=Flow(name)
load_ms=clock()-t
if mode=='oracle':flow.tcl('set_debug_level PSM dump 2')
if mode not in ('oracle','native'):
    from service import Service
    service=Service(flow,out,mode)
for gen,(label,actions) in enumerate(schedule()[:int(os.environ.get('P6_STEPS',31))]):
    row=dict(gen=gen,label=label,design=name,mode=mode)
    t=clock()
    edits=[]
    for a in actions:
        edits.append(flow.edit(*a))
    row.update(edits=edits,edit_ms=clock()-t)
    if gen==0:row['design_load_ms']=load_ms
    if mode in ('oracle','native'):
        if mode=='oracle':Path('psm_V.txt').unlink(missing_ok=True)
        t=clock()
        try:
            flow.analyze(clear=True)
            row['analysis_ms']=clock()-t
            if mode=='oracle' and Path('psm_V.txt').exists():
                export(out/f'{gen}.npz')
            elif mode=='oracle':
                row['status']='no_solution'
        except RuntimeError as e:
            row.update(status='native_error',message=str(e),analysis_ms=clock()-t)
    elif mode=='stock' and (('P6_COLD' in os.environ and gen==0) or
                            ('P6_DEFER' in os.environ and gen%3!=0)):
        row.update(path='unqueried',queries=[],published_sha256=[],transaction_ms=row['edit_ms'])
    else:
        service.process(row,edits)
    save(row)
