import csv,json
from scipy.sparse.linalg import splu
from pathlib import Path
import sys
import numpy as np
from rail import load_grid
# Fixture preparation is an offline export for matched CPU replay.
a,b,native,_=load_grid(Path(sys.argv[1]))
q=list(csv.DictReader(open(sys.argv[2])))
# Select one threshold per independent edit. Repeated thresholds would share one response.
q=[r for i,r in enumerate(q) if i%3==(i//3)%3]
with open(sys.argv[3],'w') as f:
    meta=json.loads(Path(sys.argv[2]).with_name('electrical.json').read_text())
    print(a.shape[0],a.nnz,len(q),meta['physical_model_enclosure_V'],file=f)
    coo=a.tocoo()
    np.savetxt(f,np.column_stack([coo.row,coo.col,coo.data]),fmt=['%d','%d','%.17g'])
    np.savetxt(f,np.column_stack([b,native,splu(a).solve(b)]),fmt='%.17g')
    for r in q: print(*(r[k] for k in ['i','j','relative_delta','limit_V','gap_V']),file=f)
