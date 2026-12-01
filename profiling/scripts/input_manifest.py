"""Record input/engine hashes. Use site.sh to set installation paths."""
import hashlib
import os
from pathlib import Path
import sys

env = os.environ
study, shared, src, orfs, vtr = (Path(env[k]) for k in ('STUDY','SHARED','OR_SRC','ORFS','VTR'))
paths = [Path(env['OR_BIN']), shared/'ICLR2026/tools/openroad-install-20260909/bin/sta',
         shared/'ICLR2026/tools/yosys-install-20260909/bin/yosys-abc',vtr/'build_tileplace_vpr/vpr/vpr',
         vtr/'vtr_flow/arch/timing/k6_N10_40nm.xml',orfs/'flow/platforms/sky130hs/rcx_patterns.rules',
         orfs/'flow/platforms/sky130hs/gds/sky130_fd_sc_hs.gds',orfs/'flow/platforms/sky130hs/lef/sky130_fd_sc_hs.tlef']
paths += [vtr/f'vtr_flow/benchmarks/blif/{case}.blif' for case in ('alu4','diffeq','clma')]
paths += [Path(env['LAYOUTS'])/f'sky130hs/{case}/routed.odb' for case in ('aes','ibex')]
paths.extend((orfs/'flow/platforms/sky130hs/lib').glob('*.lib'))
paths.append(src/'test/aes_sky130hs.v')
paths += [src/f'test/{case}_nangate45.v' for case in ('aes','gcd','tinyRocket')]
for sub, patterns in {
   'test/Nangate45':['Nangate45.lef','Nangate45_typ.lib','fakeram45_64x32.*'],
   'src/rcx/test':['45_gcd.def','45_gcd.spefok','45_via_resistance.tcl','45_patterns.rules','Nangate45/Nangate45.lef','Nangate45/Nangate45_typ.lib'],
   'src/gpl/test':['ar01.def','nangate45.lef'],
   'src/grt/test':['gcd.def','Nangate45/Nangate45.lef'],
   'src/drt/test':['gcd_nangate45_preroute.def','gcd_nangate45.route_guide','Nangate45/Nangate45_tech.lef','Nangate45/Nangate45_stdcell.lef'],
   'src/psm/test':['Nangate45/Nangate45.lef','Nangate45/Nangate45_typ.lib','Nangate45_data/aes.*','Nangate45_data/gcd.*','Vsrc_*_vdd.loc']
}.items():
    for pattern in patterns:
        paths.extend((src/sub).glob(pattern))
paths.extend((study/'source_analysis/repos').glob('*.whl'))
paths.extend((study/'profiling/raw_results/native02').glob('*-export-0/boxes.tsv'))
paths.extend((study/'experiments/results/spatial01/generated').glob('*.tsv'))
with Path(sys.argv[1]).open('x') as out:
    print('sha256\tbytes\tpath',file=out)
    for path in sorted(set(paths)):
        h = hashlib.sha256()
        with path.open('rb') as f:
            for chunk in iter(lambda:f.read(1048576),b''): h.update(chunk)
        print(h.hexdigest(),path.stat().st_size,path.resolve(),sep='\t',file=out)
