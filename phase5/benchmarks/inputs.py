"""Record the identity of each external input used by these recipes."""
import hashlib
import os
from pathlib import Path
import sys
source=Path(os.environ['OR_SRC'])
orfs=Path(os.environ['ORFS'])
layouts=Path(os.environ['LAYOUTS'])
vtr=Path(os.environ['VTR'])
sets=[
    (source,'OR_SRC',[
        'src/psm/test/Nangate45/Nangate45.lef','src/psm/test/Nangate45/Nangate45_typ.lib',
        'src/psm/test/Nangate45_data/[ag]*.def','src/psm/test/Nangate45_data/*.sdc','src/psm/test/Vsrc_*_vdd.loc',
        'test/sky130hd/sky130hd.tlef','test/sky130hd/sky130_fd_sc_hd_merged.lef','src/sta/examples/gcd*','src/sta/examples/sky130*',
        'src/dbSta/test/MockArray.*','src/dbSta/test/Element.*','src/dbSta/test/asap7/*','src/dbSta/test/read_vcd.tcl','src/dbSta/test/helpers.tcl',
        'src/grt/test/gcd.def','src/grt/test/Nangate45/Nangate45.lef','src/drt/test/gcd_nangate45*','src/drt/test/Nangate45/Nangate45*.lef']),
    (orfs,'ORFS',['flow/platforms/sky130hs/lib/sky130_fd_sc_hs__tt_025C_1v80.lib']),
    (layouts,'LAYOUTS',['sky130hs/aes/routed.odb','sky130hs/ibex/routed.odb']),
    (vtr,'VTR',['vtr_flow/arch/timing/k6_N10_40nm.xml','vtr_flow/benchmarks/blif/alu4.blif','vtr_flow/benchmarks/blif/diffeq.blif','vtr_flow/benchmarks/blif/clma.blif'])]
print('root\tpath\tbytes\tsha256')
for root,name,patterns in sets:
    seen=set()
    for pattern in patterns:
        for path in sorted(root.glob(pattern)):
            if path.is_file() and path not in seen:
                seen.add(path);print(name,path.relative_to(root),path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),sep='\t')
