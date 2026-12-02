"""Inspect actual placed macro and PG geometry, or write one deterministic fresh OpenDB edit."""

from collections import Counter
from pathlib import Path
import json, os, sys
import odb, openroad

root = Path(os.environ["P8_INPUT"])
study = Path(os.environ["STUDY"])
sys.path.insert(0, str(study / "phase6/src"))
from workload import signature

name = os.environ["DESIGN"]
edit = os.getenv("P8_EDIT", "base")
tech = openroad.Tech()
design = openroad.Design(tech)
design.readDb(os.getenv("P8_ODB", str(root / (name + ".odb"))))
block = design.getBlock()
supply = os.getenv("P8_NET", "VDD")
net = block.findNet(supply)
vias = []
via_layers = Counter()
metals = Counter()
length = Counter()
pins = Counter()
masters = {}
for inst in block.getInsts():
    master = inst.getMaster()
    m = master.getName()
    if m not in masters:
        masters[m] = dict(
            width=master.getWidth(),
            height=master.getHeight(),
            count=0,
            type=master.getType(),
        )
    masters[m]["count"] += 1
    for it in inst.getITerms():
        if it.getSigType() in ("POWER", "GROUND"):
            term = it.getMTerm()
            for mpin in term.getMPins():
                for box in mpin.getGeometry():
                    pins[
                        (it.getSigType(), term.getName(), box.getTechLayer().getName())
                    ] += 1
for wire in net.getSWires():
    for s in wire.getWires():
        if s.isVia():
            vias.append(s)
            v = s.getTechVia() or s.getBlockVia()
            via_layers[
                v.getBottomLayer().getName() + "/" + v.getTopLayer().getName()
            ] += 1
        else:
            lay = s.getTechLayer().getName()
            metals[lay] += 1
            length[lay] = max(length[lay], s.xMax() - s.xMin(), s.yMax() - s.yMin())
if edit == "base":
    data = dict(
        design=name,
        dbu=block.getDbUnitsPerMicron(),
        masters=masters,
        pg_pin_shapes={"|".join(k): n for k, n in pins.items()},
        vdd_iterms=len(list(net.getITerms())),
        vdd_bterms=len(list(net.getBTerms())),
        metal_shapes=metals,
        max_dimension_dbu=length,
        vias=via_layers,
    )
    (study / f"phase8/results/physical-{name}.json").write_text(
        json.dumps(data, indent=2) + "\n"
    )
else:
    selected = min(vias, key=lambda s: s.getId())
    old = signature(selected)
    if edit in ("parallel", "stray", "repair"):
        x, y = old["xy"]
        if edit == "stray":
            box = block.getDieArea()
            x = box.xMax() + 10000
            y = box.yMax() + 10000
        new = odb.dbSBox_create(
            selected.getSWire(),
            selected.getTechVia() or selected.getBlockVia(),
            x,
            y,
            selected.getWireShapeType(),
        )
        after = signature(new)
    elif edit == "delete":
        odb.dbSBox_destroy(selected)
        after = None
    else:
        raise ValueError(edit)
    if edit == "repair":
        msg = design.evalTclString(
            "if {[catch {repair_pdn_vias -net "
            + supply
            + "} e]} {set e P8_FAILURE:$e};set e"
        )
        if "P8_FAILURE" in msg:
            raise ValueError(msg)
    dest = root / "edited"
    dest.mkdir(exist_ok=True)
    design.writeDb(str(dest / f"{name}-{edit}.odb"))
    (study / f"phase8/results/edit-{name}-{edit}.json").write_text(
        json.dumps(
            dict(
                edit=edit,
                before=old,
                after_insert_or_delete=after,
                final_vias=sum(
                    s.isVia() for w in net.getSWires() for s in w.getWires()
                ),
            ),
            indent=2,
        )
        + "\n"
    )
