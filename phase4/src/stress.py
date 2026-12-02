"""Density sensitivity on identical routed geometry with a deliberately relaxed 1000 DBU search radius."""
import json,random,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:]);cfg=json.loads(src.read_text())
tx=cfg['transactions'];idx=sorted(random.Random(673).sample(range(len(tx)),120))
cfg['original_indices']=idx;cfg['distance']=1000;cfg['transactions']=[tx[i] for i in idx]
with out.open('x') as f:json.dump(cfg,f,separators=(',',':'))
