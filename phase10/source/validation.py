"""Exercise rejection paths on valid, corrupted, and deliberately mislabelled evidence."""
import copy
import gzip
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'oracle'))
from inputs import P,design,original,STOCK,FULL,remote
from check import verify,config_bits,init_mask
from replay import refute
from cut import evaluate

def rejected(tag,func,*args):
    try:
        func(*args)
    except (ValueError,AssertionError) as e:
        print(tag,'rejected',str(e))
        return
    raise AssertionError('accepted corruption '+tag)

b,i=next(iter(design('pair-stock')[0].values()))
w=original(b)
w['init']=config_bits(i,w)
verify(i,w,FULL)
rejected('mask',verify,i,w,STOCK)
for tag in ('INIT','interconnect','lost atom','collision','floating','rotation','OPIN identity'):
    v=copy.deepcopy(w)
    n=next(iter(v['atoms']))
    if tag=='INIT': v['init'][n]=hex(int(v['init'][n],16)^1)
    if tag=='interconnect': next(iter(v['arcs'].values()))[1]='nonexistent'
    if tag=='lost atom': del v['atoms'][n]
    if tag=='collision': v['atoms'][n]=list(v['atoms'].values())[1]
    if tag=='floating': v['banks'].clear()
    if tag=='rotation': v['atoms'][n][1]=[None]*len(v['atoms'][n][1])
    if tag=='OPIN identity': v['opins'][next(iter(v['opins']))]='alien'
    rejected(tag,verify,i,v,FULL)
rejected('false UNSAT',refute,i,STOCK)
b,i=design('alu4-dense-s7')[0]['[1540]']
w=original(b);w['init']=config_bits(i,w)
verify(i,w,FULL)
cut=evaluate(i,STOCK)
assert cut and refute(i,STOCK)
support={}
for n,a in i['atoms'].items():
    k=len(a['inputs'])
    bits=init_mask(tuple(map(tuple,a['cover'])),tuple(range(k)))
    support[n]=[j for j in range(k) if any((bits>>x ^ bits>>(x^(1<<j)))&1 for x in range(1<<k))]
assert all(len(v)==6 for v in support.values())
(P/'proofs/alu4-s7-1540.json').write_text(json.dumps(dict(instance=i,essential_inputs=support,remote=sorted(remote(i)),full_witness=w,sparse_cut=cut),indent=2)+'\n')
