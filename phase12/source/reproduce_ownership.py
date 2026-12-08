"""Run both equal-budget native arms on the same frozen Phase 11 placements."""
import gzip,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from flow import H,P,CACHE,STOCK
def main(out):
    dest=Path(out).resolve();dest.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        wd=Path(tmp);h=wd/'phase11';shutil.copytree(H,h)
        for name in ('phase10','experiments'):(wd/name).symlink_to(P.parent/name)
        for seed in (1,7):
            order=['ten','C880','alu4','C6288','apex4','cm138a','C1355','misex3']
            for c in order if seed==1 else reversed(order):
                for arm in (('sparse','spread') if seed==1 else ('spread','sparse')):
                    old=h/'results/native'/f'frac-{c}-{seed}-{arm}_exact'
                    if old.exists():shutil.rmtree(old)
                    code="import sys;sys.path.insert(0,'phase11/source');from integration import compare;compare("+repr(c)+','+str(seed)+','+repr(arm)+",['exact'])"
                    subprocess.run([sys.executable,'-B','-c',code],env=dict(os.environ,P11_CACHE=str(CACHE),P11_VPR=str(STOCK)),cwd=wd,check=True)
                    record=h/'results/flows'/f'{c}-{seed}-{arm}-exact.json';r=json.loads(record.read_text())
                    assert r['decision']==json.loads((H/'results/flows'/record.name).read_text())['decision']
                    shutil.copyfile(record,dest/record.name)
                    if old.exists():shutil.copytree(old,dest/old.name)
if __name__=='__main__': main(sys.argv[1])
