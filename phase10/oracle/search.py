"""Finite-domain SAT model for the pure .names fragment of the locked CLB."""
from collections import defaultdict, deque
from itertools import product
from time import monotonic
from pysat.formula import IDPool
from pysat.card import CardEnc
from pysat.solvers import Solver
from inputs import remote, STOCK
from check import graph, config_bits

# Derived from the six complete interconnects at the CLB root. Witness checking
# expands the architecture XML independently, including every nested direct.
BANKS=((4,3),(3,2),(2,1),(4,2),(3,1),(4,1))
LOCAL=((0,1,2,3,8),(2,3,4,5,9),(4,5,6,7,8),(0,1,4,5,9),(2,3,6,7,8),(0,1,6,7,9))
CELLS=range(20)
SLOTS=range(10)


class Model:
    def __init__(self,inst,mask,original=None,grouped=False,relays=True,explicit_pins=False):
        self.inst=inst
        self.mask=set(mask)
        self.pool=IDPool()
        self.cnf=[]
        self.relays=relays
        self.atoms=list(sorted(inst['atoms']))
        self.nets=sorted(set(self.atoms).union(*(a['inputs'] for a in inst['atoms'].values())))
        if any(len(a['inputs'])!=len(set(a['inputs'])) for a in inst['atoms'].values()):
            raise ValueError('INCOMPLETE MODEL repeated logical input')
        v=self.var
        add=self.cnf.append
        for n in self.atoms:
            self.one([v('atom',c,n) for c in CELLS],True)
        for c in CELLS:
            self.one([v('atom',c,n) for n in self.atoms])
            self.one([v('cell',c,n) for n in self.nets])
            wide=v('wide',c//2)
            for n in self.nets:
                cell=v('cell',c,n)
                if c%2:
                    add([-wide,-cell])
                if n in self.atoms:
                    atom=v('atom',c,n)
                    add([-atom,cell])
                    required=inst['atoms'][n]['inputs']
                    if len(required)>5:
                        add([-atom,wide])
                    for r in required:
                        add([-atom,*[v('in',c//2,j,r) for j in range(6)]])
                else:
                    atom=None
                choices=[atom] if atom else []
                if relays:
                    choices.extend(v('in',c//2,j,n) for j in range(6))
                add([-cell,*choices])
                # If a relay carries n, the LUT primitive is vacant. Atom->cell
                # and one-hot labels already exclude every other atom.
        if grouped:
            for old in SLOTS:
                self.one([v('map',old,i) for i in SLOTS],True)
            for i in SLOTS:
                self.one([v('map',old,i) for old in SLOTS])
            for n,(path,rot) in original['atoms'].items():
                old=int(path.split('[')[1].split(']')[0])
                for i in SLOTS:
                    m=v('map',old,i)
                    add([-m,v('atom',2*i,n),v('atom',2*i+1,n)])
                    add([-m,v('wide',i) if len(rot)==6 else -v('wide',i)])
        far=remote(inst)
        for n in self.nets:
            for b in range(1,5):
                if n in self.atoms:
                    add([-v('bank',b,n),*[v('exit',c,n) for c in CELLS]])
            if n in self.atoms:
                self.one([v('exit',c,n) for c in CELLS],n in inst['sinks'])
                for c in CELLS:
                    q=v('exit',c,n)
                    if n in far and c not in mask:
                        add([-q])
                    add([-q,v('cell',c,n)])
        if explicit_pins:
            for n in inst['sinks']:
                self.one([v('pin',p,n) for p in CELLS],True)
                for p in CELLS:
                    pin=v('pin',p,n)
                    if p%2:
                        add([-pin,v('exit',p,n),v('wide',p//2)])
                        add([-pin,v('exit',p,n),v('exit',p-1,n)])
                    else:
                        add([-pin,v('exit',p,n)])
                    if n in far and p not in mask:
                        add([-pin])
        for b in range(1,5):
            self.cnf.extend(CardEnc.atmost([v('bank',b,n) for n in self.nets],10,vpool=self.pool).clauses)
        for i,j in product(SLOTS,range(6)):
            self.one([v('in',i,j,n) for n in self.nets])
            for n in self.nets:
                t=v('in',i,j,n)
                if j==5:
                    add([-t,v('wide',i)])
                add([-t,*[v('bank',b,n) for b in BANKS[j]],
                     *[v('cell',2*k+l,n) for k in LOCAL[j] for l in range(2)]])
        # Wide-mode LUT data may leave on either lane. Every studied access mask
        # contains both or neither pin of a slot, so its even lane is canonical.
        assert all((p in mask)==((p^1) in mask) for p in CELLS)

    def var(self,*key):
        return self.pool.id(key)

    def one(self,lits,required=False):
        if required:
            self.cnf.append(lits)
        if len(lits)>1:
            self.cnf.extend(CardEnc.atmost(lits,1,vpool=self.pool).clauses)

    def witness(self,model):
        yes={self.pool.obj(k) for k in model if k>0 and self.pool.obj(k)}
        w=dict(modes={'':'default'},atoms={},arcs={},banks={},opins={})
        # The public certificate contains only actual mux selections and LUT bits.
        atom_at={c:n for tag,*rest in yes if tag=='atom' for c,n in [rest]}
        signals={c:n for tag,*rest in yes if tag=='cell' for c,n in [rest]}
        inputs={(i,j):n for tag,*rest in yes if tag=='in' for i,j,n in [rest]}
        exits={n:c for tag,*rest in yes if tag=='exit' for c,n in [rest]}
        binding={n:c for tag,*rest in yes if tag=='pin' for c,n in [rest]}
        banks={}
        for b in range(1,5):
            for bit,n in enumerate(n for n in self.nets if ('bank',b,n) in yes):
                banks[b,n]=f':I{b}[{bit}]'
        def fle(i): return f'/fle[{i}]'
        def char(i,j): return f'{fle(i)}:in_{chr(65+j)}[0]'
        def cellpin(c,kind): return f'{fle(c//2)}:out_{kind}[{c%2}]'
        paths={}
        for c,n in signals.items():
            i=c//2
            f=fle(i)
            wide=('wide',i) in yes
            k=6 if wide else 5
            w['modes'][f]='n1_lut6' if wide else 'n2_lut5'
            if wide:
                ble=f+'/ble6[0]'
            else:
                inter=f+'/lut5inter[0]'
                w['modes'][inter]='default'
                ble=inter+f'/ble5[{c%2}]'
            lut=ble+f'/lut{k}[0]'
            paths[c]=lut
            w['modes'][ble]='default'
            w['modes'][lut]=f'lut{k}' if c in atom_at else 'wire'
            if c in atom_at:
                pins=self.inst['atoms'][n]['inputs']
                rot=[pins.index(inputs[i,j]) if inputs.get((i,j)) in pins else None for j in range(k)]
                # The same signal may be selected twice at different physical inputs.
                for j,r in enumerate(rot):
                    if r is not None and r in rot[:j]:
                        rot[j]=None
                w['atoms'][n]=[lut+'/lut[0]',rot]
        edges,_=graph(w['modes'])
        downstream=defaultdict(list)
        for dst,choices in edges.items():
            for src,sw in choices:
                downstream[src].append((dst,sw))
        def link(src,dst):
            # Direct paths inside one FLE; CLB muxes are selected explicitly.
            pred={src:None}
            queue=deque([src])
            while queue and dst not in pred:
                pin=queue.popleft()
                for end,sw in downstream[pin]:
                    if sw.startswith('clbouts') or sw in ('lutA','lutB','lutC','lutD','lutE','lutF') or end in pred:
                        continue
                    pred[end]=(pin,sw)
                    queue.append(end)
            assert dst in pred,(src,dst)
            while dst!=src:
                edge=list(pred[dst])
                assert w['arcs'].setdefault(dst,edge)==edge
                dst=edge[0]
        # Find grounded paths. A circulating wire label alone cannot carry a net.
        source={}
        relay={}
        for n in self.nets:
            live={c for c,a in atom_at.items() if a==n}
            used=set()
            changed=True
            while changed:
                before=len(live)+len(used)
                for (i,j),val in inputs.items():
                    if val!=n or (i,j) in used:
                        continue
                    c=next((c for c in sorted(live) if c//2 in LOCAL[j]),None)
                    if c is not None:
                        src=cellpin(c,'local')
                    elif n not in self.atoms or exits.get(n) in live:
                        src=next((banks[b,n] for b in BANKS[j] if (b,n) in banks),None)
                    else:
                        src=None
                    if src is not None:
                        source[i,j]=src
                        used.add((i,j))
                for c,val in signals.items():
                    if val==n and c not in live:
                        js=[j for i,j in used if i==c//2]
                        if js:
                            relay[c]=min(js)
                            live.add(c)
                changed=before<len(live)+len(used)
            if any(v==n and key not in used for key,v in inputs.items()) or any(
                    v==n and c not in live for c,v in signals.items()):
                # Only variables for this net affect its rooted graph. This
                # exact no-good permits every other choice of sources for it.
                keys=[key for key in self.pool.obj2id if key[-1]==n and key[0] in ('atom','in','exit','cell','bank')]
                return None,[-self.var(*key) if key in yes else self.var(*key) for key in keys]
        for (i,j),src in source.items():
            w['arcs'][char(i,j)]=[src,'lut'+chr(65+j)]
            if src.startswith(':'):
                w['banks'][src]=inputs[i,j]
        for c,n in signals.items():
            lut=paths[c]
            if c in atom_at:
                path,rot=w['atoms'][n]
                for j,r in enumerate(rot):
                    if r is not None:
                        link(char(c//2,j),f'{path}:in[{j}]')
                origin=path+':out[0]'
            else:
                j=relay[c]
                link(char(c//2,j),f'{lut}:in[{j}]')
                w['arcs'][lut+':out[0]']=[f'{lut}:in[{j}]','complete:'+lut.split('/')[-1].split('[')[0]]
                origin=lut+':out[0]'
            if cellpin(c,'local') in source.values():
                link(origin,cellpin(c,'local'))
            if exits.get(n)==c:
                out=binding.get(n,c)
                link(origin,cellpin(out,'routing'))
                pin=f':O[{out}]'
                w['arcs'][pin]=[cellpin(out,'routing'),'clbouts'+str(1+c//2)]
                w['opins'][pin]=n
        w['init']=config_bits(self.inst,w)
        return w,None

    def solve(self,budget):
        started=monotonic()
        with Solver(name='g4',bootstrap_with=self.cnf) as s:
            cuts=0
            while monotonic()-started < budget:
                # Check the wall deadline between bounded conflict searches.
                s.conf_budget(2000)
                ok=s.solve_limited()
                if ok is None:
                    continue
                stats=dict(s.accum_stats(),seconds=monotonic()-started,grounding_cuts=cuts)
                if not ok:
                    return 'UNSAT-unverified',None,stats
                w,cut=self.witness(s.get_model())
                if cut is None:
                    return 'SAT',w,stats
                s.add_clause(cut)
                cuts+=1
            return 'TIMEOUT',None,dict(s.accum_stats(),seconds=monotonic()-started,grounding_cuts=cuts)
