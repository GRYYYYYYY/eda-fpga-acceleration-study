from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from work import *
def main(exe):
    contract=ROOT/'phase14/partitioning/assignments/alu2-1-frac-sparse-margin-24.xml'
    old=json.loads((ROOT/'phase14/results/native/alu2-1-frac-sparse-forwarded-margin/receipt.json').read_bytes())
    for arm,env in [('bbox-original',{'P15_ORIGINAL_BB':'1'}),('bbox-fixed',{})]:
        r=run('alu2',1,'frac-sparse',arm,'full',contract,exe,env=dict(P15_BB_AUDIT='1',**env))
        assert r['files']['alu2.net']==old['files']['alu2.net']
        print(arm,r['exit'],r['route'],flush=True)
if __name__=='__main__':main(Path(sys.argv[1]))
