import os,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from work import *
def trial(j):
    c,s,g,method=j
    if method=='profile':
        con=ROOT/'phase12/experiments'/f'{c}-{s}.xml' if g=='frac-sparse' else ROOT/'phase14/partitioning/assignments'/f'{c}-{s}-n8-sparse-margin-24.xml'
        r=run(c,s,g,method,'full',con,Path(os.environ.get('P15_PROFILE_BIN','/tmp/p15-profile/vpr')))
    elif method=='stock':
        r=run(c,s,g,'free-stock','trace',env={'P12_POLICY':'stock'})
    else:
        budget=json.loads((OUT/'experiments/tuning.json').read_bytes())['external']['chosen']
        con=OUT/'partitioning/assignments'/f'{c}-{s}-{g}-external-{budget}.xml'
        if not con.exists():
            assert (OUT/'partitioning/inputs'/f'{c}-{s}-{g}-{budget}'/'status.json').exists()
            return
        r=run(c,s,g,'external-'+method,method,con)
    print(c,s,g,method,r['route'],flush=True)
if __name__=='__main__':
    jobs=[(c,s,g,'profile') for s in (1,7) for g,cs in [('frac-sparse',['C880','C6288','apex4','misex3']),('n8-sparse',['C499','C3540','C5315','ex5p'])] for c in cs] if sys.argv[1]=='profile' else [(c,s,'large',m) for c in ('spla','apex1','apex3','ex1010','pdc') for s in (1,7) for m in ('stock','reuse','hybrid')]
    with ProcessPoolExecutor(4) as pool:list(pool.map(trial,jobs))

