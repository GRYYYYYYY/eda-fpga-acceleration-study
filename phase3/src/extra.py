"""Additional SPI stress stratum. Freeze all remaining samples before oracle labeling."""
import json,random,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:])
d=json.loads(src.read_text());used={key.removeprefix('added') for kind,_,ops in d['transactions'] if kind in ['narrow','move','insert'] for key,_ in ops}
keys=sorted(d['rectangles'].keys()-used)
random.Random(1009).shuffle(keys);tx=[]
for key in keys[:256]:
    a,b,c,h=d['rectangles'][key]
    if c-a<h-b:c=a+max(1,(c-a)//2)
    else:h=b+max(1,(h-b)//2)
    tx.append(['extra-narrow',[d['objects'][int(key)][0]],[[key,[a,b,c,h]]]])
d['transactions']=tx
with out.open('x') as f:json.dump(d,f,separators=(',',':'))
