"""Deterministic, committed OpenDB mutations shared by the oracle and service."""
import os
from pathlib import Path
import openroad
import odb

from workload_constants import limits as LIMITS
SLOTS = [1, 3, 6, 8, 11, 15]

def signature(s):
    via = bool(s.isVia())
    master = (s.getTechVia() or s.getBlockVia()) if via else None
    row = dict(id=s.getId(), wire=s.getSWire().getId(), net=s.getSWire().getNet().getName(),
               rect=[s.xMin(),s.yMin(),s.xMax(),s.yMax()], type=s.getWireShapeType(),
               direction=s.getDirection(), layer=None if via else s.getTechLayer().getName())
    if via:
        row.update(master=master.getName(), master_id=master.getId(), xy=s.getViaXY(),
                   layers=[master.getBottomLayer().getName(),master.getTopLayer().getName()],
                   enclosure=[[b.getTechLayer().getName(),b.xMin(),b.yMin(),b.xMax(),b.yMax()]
                              for b in master.getBoxes()])
    return row

class Flow:
    def __init__(self, design):
        d = Path(os.environ['OR_SRC'])/'src/psm/test'
        self.tech = openroad.Tech()
        self.tech.readLef(str(d/'Nangate45/Nangate45.lef'))
        self.tech.readLiberty(str(d/'Nangate45/Nangate45_typ.lib'))
        self.design = openroad.Design(self.tech)
        self.design.readDef(str(d/f'Nangate45_data/{design}.def'))
        self.tcl(f'read_sdc {d}/Nangate45_data/{design}.sdc')
        self.net = self.design.getBlock().findNet('VDD')
        self.src = d/f'Vsrc_{design}_vdd.loc'
        self.refs = {}
        self.copies = {}
        shapes = [s for w in self.net.getSWires() for s in w.getWires()]
        vias = [s for s in shapes if s.isVia()]
        self.stripe = next(s for s in shapes if not s.isVia() and s.getDirection() in (1,2))
        self.metal = self.stripe.getTechLayer()
        self.wire = self.stripe.getSWire()
        self.geom = signature(self.stripe)
        self.term = next(iter(self.net.getITerms()))
        for k in SLOTS:
            s = vias[len(vias)*k//16]
            self.refs[k]=(s,s.getSWire(),s.getTechVia() or s.getBlockVia(),signature(s))
        self.initial_ids = {k:r[3]['id'] for k,r in self.refs.items()}

    def tcl(self, command):
        # evalTclString may return a Tcl error as a string. Propagate it explicitly.
        result = self.design.evalTclString('if {[catch {'+command+'} err]} {set err "P6_ERROR $err"}; set err')
        if result.startswith('P6_ERROR'):
            raise RuntimeError(result)
        return result

    def analyze(self, clear=False):
        if clear:
            self.design.getPDNSim().clearSolvers()
        self.tcl(f'analyze_power_grid -net VDD -vsrc {self.src}')

    def edit(self, op, slot=0, key=''):
        if op in ('add','drop','delete','restore'):
            orig,wire,master,meta = self.refs[slot]
            if op in ('add','restore'):
                s=odb.dbSBox_create(wire,master,*meta['xy'],meta['type'])
                new=signature(s)
                if op=='add':
                    self.copies[key]=s
                else:
                    self.refs[slot]=(s,wire,master,new)
                return dict(op=op,slot=slot,old=None,new=new)
            s=self.copies.pop(key) if op=='drop' else orig
            old=signature(s)
            odb.dbSBox_destroy(s)
            return dict(op=op,slot=slot,old=old,new=None)
        if op.startswith('wire'):
            old=None
            new=None
            if self.stripe:
                old=signature(self.stripe)
                odb.dbSBox_destroy(self.stripe)
                self.stripe=None
            if op!='wire_delete':
                r=list(self.geom['rect'])
                if op=='wire_move':
                    grid=self.tech.getDB().getTech().getManufacturingGrid()
                    r=[r[0]+grid,r[1],r[2]+grid,r[3]]
                self.stripe=odb.dbSBox_create(self.wire,self.metal,*r,self.geom['type'],self.geom['direction'])
                new=signature(self.stripe)
            return dict(op=op,old=old,new=new)
        if op in ('disconnect','reconnect'):
            old=self.term.getNet()
            if op=='disconnect':
                self.term.disconnect()
            else:
                self.term.connect(self.net)
            return dict(op=op,id=self.term.getId(),terminal=self.term.getName(),old=old.getName() if old else None,
                        new=self.term.getNet().getName() if self.term.getNet() else None)
        if op=='load':
            name=self.tcl('get_full_name [lindex [get_cells -filter "ref_name == DFF_X1" *] 0]')
            self.tcl(f'set_pdnsim_inst_power -inst {name} -power 0.001')
            return dict(op=op,instance=name,old='STA-derived',new_watts=.001)
        if op=='source':
            rows=[line.split(',') for line in self.src.read_text().splitlines() if line.strip()]
            self.src=Path.cwd()/'source.loc'
            self.src.write_text(''.join(','.join(r[:-1]+[str(float(r[-1])-.010)])+'\n' for r in rows))
            return dict(op=op,old=rows,new=self.src.read_text().splitlines())
        if op=='repair':
            def boxes():
                return {s.getId():signature(s) for w in self.net.getSWires() for s in w.getWires() if s.isVia()}
            before=boxes()
            self.tcl('repair_pdn_vias -net VDD')
            after=boxes()
            changed=sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k))
            return dict(op=op,changes=[(before.get(k),after.get(k)) for k in changed])
        raise ValueError(op)

def schedule():
    steps=[
        ('add1',[('add',1,'a')]),('add1_again',[('add',1,'b')]),
        ('add3',[('add',3,'c')]),('rollback',[('drop',3,'c')]),
        ('reapply',[('add',3,'c')]),('batch_drop',[('drop',1,'a'),('drop',1,'b'),('drop',3,'c')]),
        ('batch_distinct',[('add',1,'a'),('add',3,'b'),('add',6,'c')]),
        ('undo_distinct',[('drop',1,'a'),('drop',3,'b'),('drop',6,'c')]),
        ('replace',[('delete',1),('restore',1)])]
    for slot in SLOTS:
        steps.extend([(f'delete{slot}',[('delete',slot)]),(f'restore{slot}',[('restore',slot)])])
    for op in ('wire_delete','wire_restore','wire_move','wire_restore','disconnect','reconnect','load','source','repair'):
        steps.append((op,[(op,)]))
    return [('initial',[])]+steps
