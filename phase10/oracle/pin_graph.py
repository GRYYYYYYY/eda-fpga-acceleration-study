"""Direct SAT on pb_graph pins, with mode guards, rooted predecessors, LUTs and FFs."""
from collections import defaultdict
from time import monotonic
import re
from pysat.formula import IDPool
from pysat.solvers import Solver
from pysat.card import CardEnc
from check import graph,config_bits,verify
from inputs import remote


def superset():
    edges=defaultdict(set)
    luts={}
    ffs=set()
    for k in (5,6):
        for compute in (False,True):
            modes={'':'default'}
            for i in range(10):
                f=f'/fle[{i}]'
                modes[f]='n2_lut5' if k==5 else 'n1_lut6'
                parent=f
                if k==5:
                    parent=f+'/lut5inter[0]'
                    modes[parent]='default'
                for j in range(2 if k==5 else 1):
                    ble=f'{parent}/ble{k}[{j}]'
                    modes[ble]='default'
                    lut=f'{ble}/lut{k}[0]'
                    modes[lut]=f'lut{k}' if compute else 'wire'
                    luts[lut+'/lut[0]']=k
                    ffs.add(ble+'/ff[0]')
            es,_=graph(modes)
            for d,options in es.items():
                edges[d].update(options)
    return edges,luts,sorted(ffs)


def solve(inst,mask,seconds=20,forced=None):
    edges,luts,ffs=superset()
    atoms=inst['atoms']; regs=inst.get('ff',{})
    drivers=set(atoms)|set(regs)
    signals=sorted(drivers|set().union(*(set(a['inputs']) for a in atoms.values()))|
                   {r[k] for r in regs.values() for k in ('d','clock')})
    sites={n:[p for p,k in luts.items() if k>=len(a['inputs'])] for n,a in atoms.items()}
    sites.update({n:ffs for n in regs})
    pool=IDPool()
    def v(*key): return pool.id(key)
    cnf=[]
    def unique(xs,require=False):
        if require: cnf.append(xs)
        if len(xs)>1: cnf.extend(CardEnc.atmost(xs,1,vpool=pool).clauses)
    def modeguards(path):
        m=re.search(r'/fle\[(\d+)\]/(ble6|lut5inter)',path)
        if m:
            w=v('wide',int(m[1]))
            return [w if m[2]=='ble6' else -w]
        return []
    pins=set(edges)|{src for es in edges.values() for src,_ in es}
    for pin in sorted(pins):
        unique([v('label',pin,n) for n in signals])
    occupants=defaultdict(list)
    for n,candidates in sites.items():
        unique([v('place',n,p) for p in candidates],True)
        for p in candidates:
            a=v('place',n,p)
            occupants[p].append(a)
            for g in modeguards(p): cnf.append([-a,g])
            output='Q' if n in regs else 'out'
            cnf.append([-a,v('label',p+':'+output+'[0]',n)])
            if n in regs:
                r=regs[n]
                if r['edge']!='re': raise ValueError('INCOMPLETE MODEL FF type')
                for key,pn in [('d','D'),('clock','clk')]:
                    cnf.append([-a,v('label',p+':'+pn+'[0]',r[key])])
            else:
                cr=v('compute',p.rpartition('/')[0])
                cnf.append([-a,cr])
                for index,net in enumerate(atoms[n]['inputs']):
                    choices=[]
                    for j in range(luts[p]):
                        rot=v('rot',p,index,j)
                        cnf.append([-a,-rot,v('label',f'{p}:in[{j}]',net)])
                        choices.append(rot)
                    cnf.append([-a,*choices])
                    unique(choices)
    for p,choices in occupants.items(): unique(choices)
    for p,k in luts.items():
        for j in range(k): unique([v('rot',p,bit,j) for bit in range(k)])
    outputpin={p+':out[0]':p for p in luts}
    outputpin.update({p+':Q[0]':p for p in ffs})
    far=remote(inst)
    for n in signals:
        exits=[v('label',f':O[{p}]',n) for p in range(20)]
        unique(exits,n in inst['sinks'])
        for pin in pins:
            label=v('label',pin,n)
            if pin in outputpin:
                p=outputpin[pin]
                cnf.append([-label,v('place',n,p)] if p in sites.get(n,[]) else [-label])
            elif pin.startswith((':I',':clk')) and n in drivers:
                cnf.append([-label,*exits])
        for p,lit in enumerate(exits):
            if n not in drivers or (n in far and p not in mask):
                cnf.append([-lit])
    for n,p in (forced or {}).items():
        cnf.append([v('label',f':O[{p}]',n)])
    opts={}
    for dst in sorted(edges):
        opts[dst]=[]
        for src,sw in sorted(edges[dst]):
            sel=v('mux',dst,src,sw)
            opts[dst].append((sel,src,sw))
            for g in modeguards(dst)+modeguards(src):
                cnf.append([-sel,g])
            if sw.startswith('complete:'):
                cnf.append([-sel,-v('compute',dst.split(':')[0])])
            elif sw.startswith('direct:'):
                lut=(dst if '/lut[0]:' in dst else src).split(':')[0].rpartition('/')[0]
                cnf.append([-sel,v('compute',lut)])
            for n in signals:
                cnf.append([-sel,-v('label',dst,n),v('label',src,n)])
        selects=[s for s,*_ in opts[dst]]
        unique(selects)
        for n in signals: cnf.append([-v('label',dst,n),*selects])
    start=monotonic()
    with Solver(name='g4',bootstrap_with=cnf) as solver:
        while monotonic()-start<seconds:
            solver.conf_budget(2000)
            ok=solver.solve_limited()
            if ok is None:continue
            if not ok:return 'UNKNOWN',None
            m=set(solver.get_model())
            w=dict(modes={'':'default'},atoms={},ff={},arcs={},opins={},banks={})
            terminal={}
            wanted=[]
            for n,ss in sites.items():
                p=next(p for p in ss if v('place',n,p) in m)
                if n in regs:
                    r=regs[n];w['ff'][n]=[p,r['edge'],r['init']]
                    terminal[p+':Q[0]']=n
                    wanted.extend([p+':D[0]',p+':clk[0]'])
                else:
                    rot=[None]*luts[p]
                    for idx,net in enumerate(atoms[n]['inputs']):
                        j=next(j for j in range(luts[p]) if v('rot',p,idx,j) in m)
                        rot[j]=idx;wanted.append(f'{p}:in[{j}]')
                    w['atoms'][n]=[p,rot];terminal[p+':out[0]']=n
            exits={n:f':O[{j}]' for j in range(20) for n in drivers if v('label',f':O[{j}]',n) in m}
            wanted.extend(exits[n] for n in inst['sinks'])
            cycle=[]
            def trace(pin):
                history={}
                while pin not in terminal:
                    if pin in history:
                        lits=list(history.values())
                        cycle.extend(lits[list(history).index(pin):]);return
                    if pin in opts:
                        sel,src,sw=next(o for o in opts[pin] if o[0] in m)
                        w['arcs'][pin]=[src,sw]
                        if pin.startswith(':O'):
                            w['opins'][pin]=next(n for n,p in exits.items() if p==pin)
                        history[pin]=sel
                        pin=src
                    else:
                        n=next(n for n in signals if v('label',pin,n) in m)
                        w['banks'][pin]=n
                        if n not in drivers:return
                        history[pin]=v('label',pin,n)
                        # A different reentry OPIN would open this cycle.
                        history[pin+'#exit']=v('label',exits[n],n)
                        pin=exits[n]
            for pin in wanted:
                trace(pin)
                if cycle:break
            if cycle:
                solver.add_clause([-lit for lit in cycle]);continue
            paths=set(terminal)|set(w['arcs'])|{src for src,_ in w['arcs'].values()}
            for pin in paths:
                path=pin.partition(':')[0]
                parent=''
                for chunk in filter(None,path.split('/')):
                    parent+='/'+chunk
                    if chunk.startswith('fle['):
                        i=int(chunk[4:-1]);w['modes'][parent]='n1_lut6' if v('wide',i) in m else 'n2_lut5'
                    elif chunk.startswith(('ble','lut5inter')):w['modes'][parent]='default'
                    elif chunk in ('lut5[0]','lut6[0]'):w['modes'][parent]=chunk[:4] if v('compute',parent) in m else 'wire'
            w['init']=config_bits(inst,w)
            verify(inst,w,mask)
            return 'SAT',w
    return 'TIMEOUT',None
