"""Verify full archived states, both deltas, checksums and nine requested reports."""
import hashlib,json,gzip,subprocess,sys,tempfile
from pathlib import Path
from verify import run
from analysis import analyze,stratify
ROOT=Path(__file__).resolve().parents[2]
R=ROOT/'phase4/results'
def check():
    import os
    os.chdir(ROOT)
    subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=ROOT/'phase4',check=True)
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        for name,gold,arms,expected in [
            ('paired01','paired01',None,'verified01'),
            ('final-tech02','paired01',['dependency','frontier'],'final-tech-verified02'),
            ('final-stress02','stress01',['dependency','frontier'],'final-stress-verified02'),
            ('stress-controls01','stress01',['full','certified','empirical','collar'],'stress-controls-verified01')]:
            target=out/(name+'.json')
            run(R/name,target,R/gold,arms)
            actual=json.loads(target.read_text());assert actual==json.loads((R/(expected+'.json')).read_text())
            for design in actual.values():
                for arm,summary in design['arm'].items():
                    if arm!='empirical':assert not summary['mismatches']
        for d in ('fifo1','eth_miim'):
            expect=json.loads((R/'strata03.json').read_text())[d]
            assert analyze(R,d)==expect['side']
            assert stratify(R,d,False)==expect['tech'] and stratify(R,d,True)==expect['stress']
        for p in [*(R/'history01').glob('*.gz'),*(R/'final-regression03').glob('*.gz'),R/'fanout01.gz']:
            with gzip.open(p,'rt') as f:assert all(r['equal'] for r in map(json.loads,f)),p
        assert json.loads((R/'final-regression03/scope.json').read_text())['equal']
        assert json.loads((R/'final-regression03/witness.json').read_text())==json.loads((ROOT/'phase4/inputs/minimal-shield.json').read_text())
    print('Archive hashes, independent semantic replays, both output deltas and aggregated metrics verified.')
if __name__=='__main__':check()
