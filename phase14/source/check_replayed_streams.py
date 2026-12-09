"""Compare every deterministic proposal field with a fresh native replay."""
import argparse,csv,gzip,itertools,json
from collections import Counter
from pathlib import Path
P=Path(__file__).resolve().parents[1]
def main(generated):
    pattern='results/native/*/proposals.tsv.gz'
    original={p.relative_to(P) for p in P.glob(pattern)}
    assert original=={p.relative_to(generated) for p in generated.glob(pattern)}
    stats=Counter()
    for p in sorted(original):
        def sample(a,b,keys,header):
            with gzip.open(a,'rt') as x,gzip.open(b,'rt') as y:
                u=csv.reader(x,delimiter='\t');v=csv.reader(y,delimiter='\t')
                if header:assert next(u)==next(v)
                n=0
                for s,t in itertools.zip_longest(u,v):
                    assert s and t and all(s[i]==t[i] for i in keys),(a,n)
                    n+=1
                return n
        with gzip.open(P/p,'rt') as f:cols=next(f).strip().split('\t')
        keep=[i for i,k in enumerate(cols) if not k.endswith('_ns')]
        stats['native_streams']+=1;stats['native_proposals']+=sample(P/p,generated/p,keep,True)
        for panel in sorted((P/p).parent.glob('panel-*.tsv.gz')):
            stats['counterfactual_streams']+=1
            stats['counterfactual_evaluations']+=sample(panel,generated/panel.relative_to(P),keep,False)
    print(json.dumps(stats,sort_keys=True))
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('generated',type=Path)
    main(parser.parse_args().generated)
