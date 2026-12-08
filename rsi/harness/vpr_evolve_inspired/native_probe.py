"""Replay an independent seed-sensitivity control with stock VPR, outside the RSI comparison."""
import argparse
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('installation', type=Path, help='directory with bin/vpr and source/vtr_flow')
    p.add_argument('output', type=Path)
    args = p.parse_args()
    tool = args.installation.resolve() / 'bin/vpr'
    flow = args.installation.resolve() / 'source/vtr_flow'
    arch = flow / 'arch/timing/k6_N10_40nm.xml'
    design = flow / 'benchmarks/blif/tseng.blif'
    args.output.mkdir(parents=True, exist_ok=False)
    for seed in [11, 37]:
        out = args.output / str(seed)
        out.mkdir()
        cmd = [str(tool), str(arch), str(design), '--route_chan_width', '100', '--seed', str(seed), '--num_workers', '1']
        t = time.monotonic()
        with (out/'console.txt').open('w') as stream:
            result = subprocess.run(cmd, cwd=out, timeout=180, stdout=stream, stderr=subprocess.STDOUT)
        log = (out/'console.txt').read_text()
        row = dict(command=cmd, input_sha256={f.name:sha(f) for f in (tool, arch, design)}, exit=result.returncode,
                   seconds=time.monotonic()-t, success='VPR succeeded' in log and result.returncode==0,
                   wirelength=re.findall(r'Total wirelength:\s*([\d]+)',log),
                   cpd_ns=re.findall(r'Final critical path delay .*?:\s*([\d.]+) ns',log),
                   artifacts={f.name:sha(f) for f in sorted(out.glob('tseng.*')) if f.is_file()})
        (out/'receipt.json').write_text(json.dumps(row,indent=2)+'\n')
        if not row['success']:
            raise SystemExit('Full-flow control failed; see console.txt')

if __name__=='__main__':
    main()
