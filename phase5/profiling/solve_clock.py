"""Observe line-buffered native debug phase boundaries; separate from main runs."""
import os
from pathlib import Path
import subprocess
import time
import sys

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
tcl=out/'clock.tcl'
tcl.write_text('set_debug_level PSM solve 1\nsource $::env(P5_NATIVE)\n')
env=dict(os.environ,MODE='bench',FAMILY='pdn',P5_NATIVE=str(root/'profiling/native.tcl'))
for d in ['gcd','aes']:
    for rep in range(3):
        proc=subprocess.Popen(['stdbuf','-oL',env['OR_BIN'],'-no_splash','-no_init','-threads','1','-exit',str(tcl)],cwd=out,env=dict(env,DESIGN=d),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        with (out/f'{d}-{rep}.txt').open('w') as log:
            start=time.monotonic_ns()
            for line in proc.stdout:log.write(f'{(time.monotonic_ns()-start)/1e6:.4f} {line}')
        if proc.wait():raise RuntimeError(d)
