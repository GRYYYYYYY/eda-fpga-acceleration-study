"""Two constrained modes and two real Sky130 temperature libraries. No wire SPEF."""
from pathlib import Path
import os
import re
import subprocess
import sys
dest=Path(sys.argv[1]).resolve()
dest.mkdir()
source=Path(os.environ['OR_SRC'])/'test/aes_sky130hs.v'
src=source.read_text()
m=re.search(r'(?m)^  sky130_fd_sc_hs__inv_1 (\w+) \(',src)
assert m is not None
edited=dest/'edited.v'
edited.write_text(src[:m.start()]+m[0].replace('__inv_1','__inv_2')+src[m.end():])
binary=Path(os.environ['SHARED'])/'ICLR2026/tools/openroad-install-20260909/bin/sta'
for arm in ('incremental','fresh'):
    for rep in range(4):
        run=dest/f'{arm}-{rep}'
        run.mkdir()
        for name,period in [('fast',3),('slow',6)]:
            (run/f'{name}.sdc').write_text(f'create_clock -name clock -period {period} [get_ports clk]\n')
        env=dict(os.environ, ARM=arm, TARGET=m[1], NETLIST=str(source if arm=='incremental' else edited))
        with (run/'stdout').open('w') as f:
            subprocess.run(['/usr/bin/time','-f','%e %U %S %P %M','-o','usage','taskset','-c','5',str(binary),'-no_init','-exit',str(Path(__file__).with_name('multiscene.tcl').resolve())],stdout=f,stderr=subprocess.STDOUT,cwd=run,env=env,check=True)
        if 'Error:' in (run/'stdout').read_text(): raise RuntimeError(run)
for scene in ('cool_fast','hot_slow'):
    ref=(dest/'fresh-1'/f'{scene}.txt').read_text()
    if len(ref.splitlines())<20 or 'No paths' in ref: raise ValueError(scene)
    # Tie order among paths is immaterial; require identical reported endpoint rows.
    for p in dest.glob(f'*-*/{scene}.txt'):
        assert sorted(p.read_text().splitlines()) == sorted(ref.splitlines()), p
    print(scene,len(ref.splitlines()),m[1], 'reports agree')
