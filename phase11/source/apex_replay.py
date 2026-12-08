"""Regenerate all 77 Phase 10 apex4 repair witnesses from the original mapped input."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

P = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True)
    vpr = (args.release / 'bin/vpr').resolve()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        h = work / 'phase10'
        shutil.copytree(P.parent / 'phase10', h)
        (work / 'experiments').symlink_to(P.parent / 'experiments')
        (work / 'vtr').symlink_to(P.parent / 'vtr')
        init = "import sys;sys.path.insert(0,'phase10/source');from pathlib import Path;import native;native.DEFAULT=Path("+repr(str(vpr))+");"
        packed = h / 'results/native/apex4-s1'
        shutil.rmtree(packed)
        bundle = h / 'results/oracle/apex4-s1.json.gz'
        bundle.unlink()
        integrated = h / 'results/integration/apex4-s1-oracle'
        shutil.rmtree(integrated)
        cmds = [
            ['-c', init+"native.run(native.DEFAULT,'apex4-s1',native.BENCH/'apex4.blif',1)"],
            ['phase10/oracle/study.py','apex4-s1'],
            ['phase10/oracle/replay.py', 'phase10/results/oracle/apex4-s1.json.gz'],
            ['-c',init+"import integrate;integrate.flow('apex4-s1','oracle')"],
            ['-c',init+"import json;from validate_integration import validate;print(json.dumps(validate(Path('phase10/results/integration/apex4-s1-oracle'))))"]]
        (output/'commands.json').write_text(json.dumps(cmds,indent=2)+'\n')
        for j,cmd in enumerate(cmds):
            with (output/f'{j}.log').open('wb') as log:
                subprocess.run([sys.executable,'-B',*cmd],cwd=work,stdout=log,stderr=subprocess.STDOUT,check=True)
        pins = json.loads((output/'4.log').read_text())
        receipt = json.loads((integrated/'receipt.json').read_text())
        assert receipt['route_success'] and receipt['solver_witnesses']==77
        assert not pins['failures'] and pins['input_disagreements']==pins['output_disagreements']==0
        assert sum(r['condition']=='C' and r['status']=='SAT' for r in json.load(gzip.open(bundle)))==91
        shutil.copy(bundle,output/bundle.name)
        shutil.copytree(integrated,output/'integration')
        shutil.copytree(packed,output/'native')
        print('Verified',receipt['solver_witnesses'],'fresh repairs',pins)
if __name__=='__main__':main()
