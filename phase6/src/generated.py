"""Journal before/after native tool commands using in-memory object identities."""
import gzip
import json
import os
import sys
import time
from pathlib import Path
import openroad
root=Path(os.environ['PHASE6'])
sys.path.insert(0,str(root/'src'))
from workload import Flow,signature
from oracle import export
import numpy as np

name=os.environ['DESIGN']
d=Path(os.environ['OR_SRC'])/'src/pdn/test'
wd=Path(os.environ['RUN'])
wd.mkdir(parents=True,exist_ok=True)
os.chdir(wd)
if name in ('gcd','aes'):
    f=Flow(name)
    design=f.design
    commands=['set_wire_rc -layer metal3','estimate_parasitics -placement','repair_design -max_wire_length 100',
              'global_connect','detailed_placement']
    if os.environ.get('P6_CONNECT')=='1':
        commands+=['add_global_connection -net VDD -pin_pattern {^VDD$} -power',
                   'add_global_connection -net VSS -pin_pattern {^VSS$} -ground','global_connect']
elif name in ('repair','generate'):
    tech=openroad.Tech()
    if name=='repair':
        for lef in ['asap7_tech_1x_noviarules.lef','asap7sc7p5t_27_R_1x.lef']:
            tech.readLef(str(d/'asap7_vias'/lef))
        layout=d/'asap7_vias/floorplan_repair.def'
        commands=['repair_pdn_vias -all']
    else:
        tech.readLef(str(d/'Nangate45/Nangate45.lef'))
        layout=d/'nangate_gcd/floorplan.def'
        lines=(d/'core_grid_single_pin.tcl').read_text().splitlines()
        commands=[s for s in lines[lines.index('add_global_connection -net VDD -pin_pattern VDD -power'):lines.index('pdngen')+1] if s]
    design=openroad.Design(tech)
    design.readDef(str(layout))
def inventory():
    b=design.getBlock()
    inventory={}
    for net in b.getNets():
        if net.getSigType() not in ('POWER','GROUND'):continue
        for w in net.getSWires():
            for s in w.getWires():inventory['box'+str(s.getId())]=signature(s)
    for inst in b.getInsts():
        inventory['inst'+str(inst.getId())]=[inst.getName(),inst.getMaster().getName(),inst.getLocation(),str(inst.getOrient()),
            [(t.getMTerm().getName(),t.getNet().getName() if t.getNet() else None) for t in inst.getITerms()
             if t.getMTerm().getSigType() in ('POWER','GROUND')]]
    return inventory
live=os.environ.get('P6_TOOL_LIVE')=='1'
if live:
    from service import Service
    service=Service(f,wd,'indexed')
before=inventory()
with gzip.open('events.jsonl.gz','wt') as stream:
    for gen,cmd in enumerate(['initial']+commands):
        start=time.monotonic()
        msg=''
        if gen:
            msg=design.evalTclString('if {[catch {'+cmd+'} err]} {set err "P6_ERROR $err"}; set err')
        runtime=time.monotonic()-start
        observe=time.monotonic()
        after=inventory()
        edits=[dict(key=k,old=before.get(k),new=after.get(k)) for k in sorted(before.keys()|after.keys()) if before.get(k)!=after.get(k)]
        row=dict(gen=gen,cmd=cmd,message=msg,edit_ms=runtime*1000,edits=edits)
        row['inventory_diff_ms']=(time.monotonic()-observe)*1000
        if live and (not gen or edits):
            perf=dict(gen=gen,edit_ms=runtime*1000+row['inventory_diff_ms'])
            service.process(perf,[dict(op='opaque')] if gen else [])
            row['service']=perf
        elif name in ('gcd','aes') and (not gen or edits):
            f.tcl('set_debug_level PSM dump 2')
            Path('psm_V.txt').unlink(missing_ok=True)
            try:
                f.analyze(True)
                if Path('psm_V.txt').exists():
                    export(Path(f'{gen}.npz'))
                    row['status']='solved'
                else:row['status']='no_solution'
            except RuntimeError as e:row['status']=str(e)
        print(json.dumps(row),file=stream,flush=True)
        print('P6_GENERATED',gen,cmd,len(edits),row.get('status',''),flush=True)
        before=after
