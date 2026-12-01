"""Oracle for a routed metal-1 plane combined with placed Sky130 HS cell masters."""
import collections
import json
import os
import sys
import time
import klayout.db as db

gds, boxes_file, instance_file = sys.argv[1:]
layout = db.Layout()
layout.read(gds)
# Sky130 HS LEF routing level 2 is met1. Its GDS drawing layer is 68/20.
plane = os.environ.get("PLANE", "met1")
level_id, gds_number = {"li1": (1,67), "met1": (2,68)}[plane]
layer = layout.find_layer(gds_number, 20)
assert layer is not None
scale = 0.001 / layout.dbu
def units(x):
    v = x * scale
    assert abs(v - round(v)) < 1e-5
    return round(v)
top = layout.create_cell('STUDY_ROUTED_MET1')
orient = {'R0':0,'R90':1,'R180':2,'R270':3,'MX':4,'MXR90':5,'MY':6,'MYR90':7}
insts = []
with open(instance_file) as stream:
    for line in stream:
        master, rot, x, y = line.split()
        cell = layout.cell(master)
        if cell is None:
            raise ValueError(master)
        x_dbu, y_dbu = units(int(x)), units(int(y))
        tr = db.Trans(orient[rot] % 4, orient[rot] >= 4, x_dbu, y_dbu)
        assert (tr.disp.x, tr.disp.y, tr.angle, tr.is_mirror()) == (x_dbu, y_dbu, orient[rot] % 4, orient[rot] >= 4)
        insts.append((master, top.insert(db.CellInstArray(cell.cell_index(),tr))))
with open(boxes_file) as stream:
    for line in stream:
        _, level, *coords = map(int,line.split())
        if level == level_id:
            top.shapes(layer).insert(db.Box(*(units(x) for x in coords)))
gap = units(500)
def oracle():
    t = time.perf_counter()
    material = db.Region(top.begin_shapes_rec(layer)).merged()
    mid = time.perf_counter()
    markers = set()
    for pair in material.space_check(gap).each():
        markers.add(tuple(sorted((e.p1.x,e.p1.y,e.p2.x,e.p2.y)
                                 for e in (pair.first,pair.second))))
    return markers, mid-t, time.perf_counter()-mid
freq = collections.Counter(m for m,_ in insts)
base, a, b = oracle()
print(json.dumps(dict(plane=plane, instances=len(insts),masters=len(freq),dbu=layout.dbu,markers=len(base),merge_s=a,check_key_s=b)),flush=True)
# One physical instance edit and one repeated master edit. Both are synthetic ECOs.
master = next(m for m,count in freq.most_common() if not layout.cell(m).shapes(layer).is_empty()
              and (plane == "met1" or not any(k in m for k in ("__fill", "__tap", "__decap"))))
item = next(inst for m,inst in insts if m==master)
old = item.trans
item.trans = db.Trans(units(500),0)*old
for label in ('instance_move','master_deletion','rollback'):
    if label=='master_deletion':
        item.trans=old
        shapes=layout.cell(master).shapes(layer)
        shape=next(s for s in shapes.each() if s.is_box() or s.is_polygon())
        saved=shape.polygon
        shape.delete()
    elif label=='rollback':
        shapes.insert(saved)
    result,a,b=oracle()
    print(json.dumps(dict(edit=label,master=master,uses=freq[master],born=len(result-base),retired=len(base-result),merge_s=a,check_key_s=b)),flush=True)
    if label=='rollback' and base!=result:
        raise ValueError('rollback mismatch')
