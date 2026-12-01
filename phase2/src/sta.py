from pathlib import Path
import os,re,sys,subprocess,json
dest=Path(sys.argv[1]).resolve(); dest.mkdir()
src=Path(__file__).resolve().parent
base=src.parent/'runs/rceco01/base-1'
v=(base/'design.v').read_text()
spef=(base/'result.spef').read_text()
match=next(m for m in re.finditer(r'NAND2_X1 (\w+) \(\.A1\((\w+)\),\s*\.A2\((\w+)\)',v) if m[2]!=m[3] and (not os.environ.get("P2_TARGET") or m[1]==os.environ["P2_TARGET"]))
inst,a,b=match.groups()
mid=re.search(r'^\*(\d+) '+inst+r'$',spef,re.M)[1]
assert all('*'+mid+':'+pin in spef for pin in ['A1','A2'])
edited=spef.replace('*'+mid+':A1','*'+mid+':TEMP').replace('*'+mid+':A2','*'+mid+':A1').replace('*'+mid+':TEMP','*'+mid+':A2')
(dest/'post.spef').write_text(edited)
if os.environ.get('P2_PARTIAL'):
    from check_rc import parse
    header,blocks,_=parse(edited)
    (dest/'partial.spef').write_text(header+blocks[a]+blocks[b])

(dest/'post.v').write_text(v[:match.start()]+f'NAND2_X1 {inst} (.A1({b}),\n    .A2({a})'+v[match.end():])
sdc=Path(os.environ['ORFS'])/'flow/designs/nangate45/gcd/constraint.sdc'
(dest/'normal.sdc').write_text(sdc.read_text())
(dest/'masked.sdc').write_text(sdc.read_text()+'\nset_false_path -through [get_pins '+inst+'/A1]\nset_multicycle_path 2 -setup -from [get_ports reset]\n')
exe=Path(os.environ['SHARED'])/'ICLR2026/tools/openroad-install-20260909/bin/sta'
print('SWAP',inst,a,b,flush=True)
for rep in range(5):
    for arm in ['fresh','incremental']:
        run=dest/f'{arm}{rep}';run.mkdir()
        env=dict(os.environ,ARM=arm,INSTANCE=inst,NETA=a,NETB=b,INPUT=str(dest),POST=str(dest/('partial.spef' if os.environ.get('P2_PARTIAL') else 'post.spef')),NETLIST=str((base/'design.v') if arm=='incremental' else dest/'post.v'),PARASITICS=str((base/'result.spef') if arm=='incremental' else dest/'post.spef'))
        with (run/'stdout').open('w') as f:
            subprocess.run(['taskset','-c','6',str(exe),'-no_init','-exit',str(src/'sta.tcl')],cwd=run,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
        if 'Error:' in (run/'stdout').read_text(): raise ValueError(run)
