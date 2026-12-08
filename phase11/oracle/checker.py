"""Replay explicit PB predecessor selections against XML and refute capacity independently."""
from itertools import product
import re
from domain import qnum
def verify(g,i,w,mask):
    atoms=i['atoms'];assert set(w['atoms'])==set(atoms)
    assert len({p for p,_ in w['atoms'].values()})==len(atoms)
    for p,m in w['modes'].items():assert m in g['modes'][p]
    drivers={}
    for n,(p,rot) in w['atoms'].items():
        assert g['sites'][p]['model']=='.names' and all(w['modes'].get(k)==v for k,v in g['sites'][p]['guards'])
        drivers[p+':out[0]']=n
    regs=w.get('ff',{})
    assert regs.keys()==i['ff'].keys() and len({r[0] for r in regs.values()})==len(regs)
    for n,(p,edge,init) in regs.items():
        assert g['sites'][p]['model']=='.latch' and all(w['modes'].get(k)==v for k,v in g['sites'][p]['guards'])
        assert i['ff'][n]['edge']==edge=='re' and init==i['ff'][n]['init']
        drivers[p+':Q[0]']=n
    arcs=set((a,b,k) for a,b,k,guards,_ in g['arcs'] if all(w['modes'].get(p)==m for p,m in guards))
    for b,(a,k) in w['arcs'].items():assert (a,b,k) in arcs,(a,b,k)
    def signal(p):
        seen=set()
        while p not in drivers:
            assert p not in seen;seen.add(p)
            if p in w['banks']:
                n=w['banks'][p]
                assert p.startswith(':') and g['pins'][p]['direction'] in ('input','clock')
                if n in atoms or n in regs:p=next(k for k,v in w['opins'].items() if v==n);continue
                return n
            p=w['arcs'][p][0]
        return drivers[p]
    for n,(p,rot) in w['atoms'].items():
        a=atoms[n];assert sorted(j for j in rot if j is not None)==list(range(len(a['inputs'])))
        assert len(rot)==sum(x.startswith(p+':in[') for x in g['pins'])
        for j,idx in enumerate(rot):
            if idx is not None:assert signal(f'{p}:in[{j}]')==a['inputs'][idx]
        init=int(w['init'][n],16);assert 0<=init<1<<(1<<len(rot))
        for word in range(1<<len(rot)):
            bits=''.join(str(word>>rot.index(j)&1) for j in range(len(a['inputs'])))
            v=int(bool(a['cover']) and a['cover'][0][-1]=='0')
            for row in a['cover']:
                if re.fullmatch((row[0] if len(row)>1 else '').replace('-','.'),bits):v=int(row[-1])
            assert (init>>word)&1==v
    for n,(p,_,_) in regs.items():
        assert signal(p+':D[0]')==i['ff'][n]['d']
        assert signal(p+':clk[0]')==i['ff'][n]['clock']
    assert set(i['sinks'])<=set(w['opins'].values()) and len(w['opins'])==len(set(w['opins'].values()))
    assert set(w['opins']) == {p for p in w['arcs'] if p.startswith(':O[')}
    for p,n in w['opins'].items():assert p.startswith(':O[') and signal(p)==n and (n not in i['far'] or qnum(p) in mask)
    for p in w['arcs']:signal(p)
def refute(f,i,mask,cert):
    if cert['kind']=='scalar':
        assert cert['demand']==len(i['far'])>len(mask);return
    assert cert['kind']=='mode-envelope' and not i['ff']
    k=cert['threshold'];assert k in {len(a['inputs']) for a in i['atoms'].values()} or k in {v['k'] for v in f.templates.values()}
    big={n for n,a in i['atoms'].items() if len(a['inputs'])>=k}
    # Independently visit every complete mode assignment. All compatible LUTs
    # are credited even if they cannot share inputs or route a signal.
    for assignment in product(*(f.g['modes'][s] for s in f.slots)):
        active=[v for v in f.templates.values() if dict(zip(f.slots,assignment))[v['slot']]==v['mode']]
        large=[v for v in active if v['k']>=k];accessible=[v for v in active if v['q'] in mask]
        relays=max(0,len(big.intersection(i['far']))-sum(v['q'] in mask for v in large))
        assert len(active)<len(i['atoms'])+relays or len(accessible)<len(i['far']) or len(large)<len(big)
