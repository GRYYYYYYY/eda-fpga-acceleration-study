"""Run the two additional circuits on the unmodified reference oracle in a disposable tree."""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
from native import P,VPR
def main():
    dest=P/'results/reference';dest.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);h=root/'phase10'
        shutil.copytree(P.parent/'phase10',h)
        (root/'experiments').symlink_to(P.parent/'experiments')
        for c in ('cm138a','C1355'):
            shutil.copy(P/'benchmarks'/(c+'.blif'),h/'benchmarks')
        setup="import sys;sys.path.insert(0,'phase10/source');import native;from pathlib import Path;"
        for seed in (1,7):
            for c in (['cm138a','C1355'] if seed==1 else ['C1355','cm138a']):
                case=f'{c}-s{seed}'
                args=[sys.executable,'-B','-c',setup+f"native.run(Path({str(VPR)!r}),{case!r},native.BENCH/{(c+'.blif')!r},{seed})"]
                subprocess.run(args,cwd=root,check=True)
                subprocess.run([sys.executable,'-B','phase10/oracle/study.py',case],cwd=root,check=True)
                bundle='phase10/results/oracle/'+case+'.json.gz'
                subprocess.run([sys.executable,'-B','phase10/oracle/replay.py',bundle],cwd=root,check=True)
                shutil.copytree(h/'results/native'/case,dest/case)
                shutil.copy(root/bundle,dest);shutil.copy(h/'proofs'/(case+'.json.cuts.json'),dest)
if __name__=='__main__':main()
