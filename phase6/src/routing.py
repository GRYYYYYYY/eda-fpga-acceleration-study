import gzip,json,os,sys,time
from pathlib import Path
root=Path(os.environ['PHASE6'])
sys.path.insert(0,str(root/'src'))
from workload import Flow
from oracle import export
out=Path(os.environ['RUN']);out.mkdir(exist_ok=True,parents=True);os.chdir(out)
f=Flow(os.environ['DESIGN']);f.tcl('set_debug_level PSM dump 2')
f.analyze(True);export(Path('0.npz'))
def guides():
    result={}
    for net in f.design.getBlock().getNets():
        rr=[]
        for guide in net.getGuides():
            r=guide.getBox()
            rr.append([guide.getLayer().getName(),r.xMin(),r.yMin(),r.xMax(),r.yMax()])
        if rr:result[net.getName()]=rr
    return result
before=guides()
t=time.monotonic()
try:
    f.tcl('set_routing_layers -signal metal2-metal6 -clock metal2-metal6')
    f.tcl('global_route -allow_congestion')
    status='committed'
except RuntimeError as e:status=str(e)
elapsed=time.monotonic()-t
after=guides()
with gzip.open('guides.json.gz','wt') as stream:
    json.dump(dict(status=status,seconds=elapsed,edits={k:[before.get(k),after.get(k)]
         for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}),stream)
f.analyze(True);export(Path('1.npz'))
