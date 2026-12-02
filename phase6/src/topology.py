import gzip,json,os,sys,time
from pathlib import Path
import odb
root=Path(os.environ['PHASE6']);sys.path.insert(0,str(root/'src'))
from workload import Flow,signature,LIMITS
from oracle import export
name=os.environ['DESIGN'];out=Path(os.environ['RUN']);out.mkdir(exist_ok=True,parents=True);os.chdir(out)
f=Flow(name); live=os.environ['TOPO_MODE']=='live'
if live:
    from service import Service
    service=Service(f,out,'indexed')
else:f.tcl('set_debug_level PSM dump 2')
def dbref(s):return (s.getSWire(),s.getTechVia() or s.getBlockVia(),s.getViaXY(),s.getWireShapeType())
def ins(info):return odb.dbSBox_create(info[0],info[1],*info[2],info[3])
s=f.refs[1][0];orig=dbref(s)
pair=lambda m:(m.getBottomLayer().getName(),m.getTopLayer().getName())
masters=list(f.design.getBlock().getVias())+list(f.tech.getDB().getTech().getVias())
alt=next(m for m in sorted(masters,key=lambda m:m.getName()) if m.getName()!=orig[1].getName() and pair(m)==pair(orig[1]))
with gzip.open('events.jsonl.gz','wt') as outlog:
    for gen,cmd in enumerate(['initial','new_master','restore_master','cut','rejoin']):
        start=time.monotonic();edits=[]
        if gen in (1,2):
            old=signature(s);odb.dbSBox_destroy(s)
            wire,master,xy,kind=orig
            s=ins((wire,alt if gen==1 else master,xy,kind))
            edits.append(dict(old=old,new=signature(s)))
        if gen==3:
            vv=[s for w in f.net.getSWires() for s in w.getWires() if s.isVia()]
            level=lambda s:(s.getTechVia() or s.getBlockVia()).getTopLayer().getRoutingLevel()
            top=max(map(level,vv))
            cut=[v for v in vv if level(v)==top]
            removed=[dbref(v) for v in cut]
            for v in cut:
                edits.append(dict(old=signature(v),new=None));odb.dbSBox_destroy(v)
        if gen==4:
            for info in removed:edits.append(dict(old=None,new=signature(ins(info))))
        row=dict(gen=gen,cmd=cmd,edits=edits,edit_ms=1000*(time.monotonic()-start))
        if live:
            perf=dict(gen=gen,edit_ms=row['edit_ms'])
            service.process(perf,[dict(op=cmd)] if gen else [])
            row['service']=perf
        else:
            Path('psm_V.txt').unlink(missing_ok=True)
            try:
                f.analyze(True)
                if Path('psm_V.txt').exists():export(Path(f'{gen}.npz'));row['status']='solved'
                else:row['status']='no_solution'
            except RuntimeError as e:row.update(status='no_solution',message=str(e))
        print(json.dumps(row),file=outlog,flush=True)
