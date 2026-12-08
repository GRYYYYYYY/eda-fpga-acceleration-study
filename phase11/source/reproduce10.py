"""Re-execute Phase 10 in a disposable copy, retaining new raw evidence."""
import argparse, gzip, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

P = Path(__file__).resolve().parents[1]
ROOT = P.parent
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('release', type=Path)
    parser.add_argument('out', type=Path)
    a=parser.parse_args()
    binary=(a.release/'bin/vpr').resolve()
    locked=json.loads((ROOT/'phase10/source/toolchain.json').read_text())
    assert hashlib.sha256(binary.read_bytes()).hexdigest()==locked['vpr_elf_sha256']
    for row in (ROOT/'phase10/source/VTR_SOURCE.sha256').read_text().splitlines():
        h,f=row.split(maxsplit=1)
        assert hashlib.sha256((a.release/'source'/f).read_bytes()).hexdigest()==h
    out=a.out.resolve();out.mkdir(parents=True)
    commands=[]
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp)
        h=d/'phase10'
        shutil.copytree(ROOT/'phase10',h)
        (d/'experiments').symlink_to(ROOT/'experiments')
        (d/'vtr').symlink_to(ROOT/'vtr')
        def run(args,log):
            cmd=[sys.executable,'-B',*map(str,args)]
            commands.append(cmd)
            (out/'commands.json').write_text(json.dumps(commands,indent=2))
            with (out/(log+'.log')).open('wb') as f:subprocess.run(cmd,cwd=d,stdout=f,stderr=subprocess.STDOUT,check=True)
        run(['phase10/source/verify.py'],'inventory')
        for mask in ('full','stock'):
            run(['phase10/oracle/realize.py','--case','alu4-dense-s7','--cluster','[1540]','--mask',mask,'--output',out/(mask+'.json')],mask)
        run(['phase10/source/validation.py'],'mutations')
        for name in ['zero','one','pair','multiple']:
            for tag in ['stock','full']:shutil.rmtree(h/'results/native'/(name+'-'+tag))
        shutil.rmtree(h/'results/native/multiple-merge-s2')
        run(['phase10/source/native.py','fixtures','--binary',binary],'native-fixtures')
        run(['phase10/source/fixtures.py'],'join-fixtures')
        init="import sys,runpy;sys.path.insert(0,'phase10/source');import native;from pathlib import Path;native.DEFAULT=Path("+repr(str(binary))+");"
        run(['-c',init+"runpy.run_module('merge_fixture',run_name='__main__')"],'merge')
        dest=h/'results/integration/apex4-s1-oracle'
        shutil.rmtree(dest)
        run(['-c',init+"import integrate;integrate.flow('apex4-s1','oracle')"],'repair')
        run(['-c',init+"import json;from validate_integration import validate;print(json.dumps(validate(Path('phase10/results/integration/apex4-s1-oracle'))))"],'join')
        stats=json.loads((out/'join.log').read_text());receipt=json.loads((dest/'receipt.json').read_text())
        assert receipt['route_success'] and receipt['solver_witnesses']==77 and not stats['failures'] and stats['input_disagreements']==stats['output_disagreements']==0
        for tag in ('full','stock'):
            assert json.loads((out/(tag+'.json')).read_text())['status']==('SAT' if tag=='full' else 'UNSAT')
        for folder in [dest,*[h/'results/native'/(c+'-'+t) for c in ['zero','one','pair','multiple'] for t in ['full','stock']],h/'results/native/multiple-merge-s2']:
            shutil.copytree(folder,out/folder.name)
        for f in ['minimal.json.gz','minimal-merge.json.gz']:shutil.copyfile(h/'results'/f,out/f)
        for f in ['minimal.json.gz','minimal-merge.json.gz']:
            new=json.load(gzip.open(out/f));old=json.load(gzip.open(ROOT/'phase10/results'/f))
            for x in [*new,*old]:
                for k in ('search','witness'):x.pop(k,None)
            assert new==old
        print('PASS',stats,flush=True)
if __name__=='__main__':main()
