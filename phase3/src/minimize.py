"""Reduce the raw-box depth counterexample while keeping the exact failure predicate."""
from pathlib import Path
import io,json,sys
from adversary import replay
from native import configure
def fails(c):
    buf=io.StringIO();replay(c,buf,False)
    first=json.loads(buf.getvalue().splitlines()[0])
    return first['identical_rim'] and first['outside_delta'] and not first['arms']['fixed']['equal']
if __name__=='__main__':
    configure('tech');src,out=map(Path,sys.argv[1:]);c=json.loads(src.read_text())[12]
    assert fails(c)
    while True:
        for key in list(c['routes']):
            shorter=dict(c,routes={k:v for k,v in c['routes'].items() if k!=key})
            if fails(shorter):c=shorter;break
        else:break
    assert all(not fails(dict(c,routes={k:v for k,v in c['routes'].items() if k!=key})) for key in c['routes'])
    with out.open('x') as f:json.dump([c],f,indent=1)
