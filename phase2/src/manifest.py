"""Create version and immutable input fingerprints for the recorded site."""
import os,hashlib,json,sys,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[2]
out=Path(sys.argv[1]);out.mkdir()
def sha(p):
    d=hashlib.sha256()
    with p.open('rb') as f:
        while data:=f.read(1<<20):d.update(data)
    return d.hexdigest()
def write(name,pairs):
    with (out/name).open('x') as f:
        for portable,p in sorted(pairs):print(sha(p)+'  '+portable,file=f)
p2=root/'phase2'
write('inputs.sha256',[(str(p.relative_to(p2)),p) for p in (p2/'inputs').rglob('*') if p.is_file()])
orfs=Path(os.environ['ORFS']);src=Path(os.environ['OR_SRC']);shared=Path(os.environ['SHARED']);layouts=Path(os.environ['LAYOUTS'])
paths=[
 (src,'OR_SRC',['src/drt/test/gcd_nangate45_preroute.def','src/drt/test/gcd_nangate45.route_guide','src/drt/test/Nangate45/Nangate45_tech.lef','src/drt/test/Nangate45/Nangate45_stdcell.lef','src/rcx/test/45_patterns.rules','src/rcx/test/45_via_resistance.tcl','src/rcx/test/45_gcd.def','src/rcx/test/Nangate45/Nangate45.lef','src/rcx/test/Nangate45/Nangate45_fast.lib','src/rcx/test/Nangate45/Nangate45_slow.lib','src/rcx/test/Nangate45/Nangate45_typ.lib','src/psm/test/asap7_data/riscv.def','src/psm/test/asap7_data/asap7.lib','src/psm/test/asap7_data/fakeram7_256x32.lef','src/psm/test/asap7/asap7_tech_1x_201209.lef','src/psm/test/asap7/asap7sc7p5t_28_R_1x_220121a.lef','build-cpu-20260909/bin/openroad','build-cpu-20260909/compile_commands.json']),
 (orfs,'ORFS',['flow/platforms/sky130hs/gds/sky130_fd_sc_hs.gds','flow/platforms/sky130hs/rcx_patterns.rules','flow/platforms/asap7/gds/asap7sc7p5t_28_R_220121a.gds','flow/platforms/asap7/KLayout/asap7.lyt','flow/designs/nangate45/gcd/constraint.sdc']),
 (shared,'SHARED',['ICLR2026/tools/openroad-install-20260909/bin/sta']),
 (layouts,'LAYOUTS',[f'sky130hs/{n}/routed.odb' for n in ('aes','ibex')]),
 (root,'STUDY',[f'profiling/raw_results/hierarchy04/{n}/instances.tsv' for n in ('aes','ibex')]+[f'profiling/raw_results/native02/rcx-{n}-bench-1/result.spef' for n in ('gcd','aes','ibex')]+['source_analysis/repos/klayout-0.30.5-cp310-cp310-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl'])]
write('dependencies.sha256',[(f'{label}/{rel}',base/rel) for base,label,rels in paths for rel in rels])
