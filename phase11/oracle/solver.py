"""Certified mode capacity bounds, low-disturbance permutation, and exact cover of crossbar modes."""
from collections import defaultdict,deque
from functools import lru_cache
from itertools import combinations
from time import monotonic
import re
from pysat.solvers import Solver
from pysat.formula import IDPool
from pysat.card import CardEnc
from domain import slot,qnum,config_bits
@lru_cache(None)
def envelope(f,k,mask):
    states={(0,0,0,0)}
    for s in f.slots:
        opts=set()
        for m in f.g['modes'][s]:
            t=[v for v in f.templates.values() if v['slot']==s and v['mode']==m]
            opts.add((len(t),sum(v['k']>=k for v in t),sum(v['k']>=k and v['q'] in mask for v in t),sum(v['q'] in mask for v in t)))
        states={tuple(a+b for a,b in zip(u,v)) for u in states for v in opts}
    return states
def capacity(f,i,mask):
    far=set(i['far']);atoms=i['atoms']
    if len(far)>len(mask):return {'kind':'scalar','demand':len(far)}
    for k in sorted({len(a['inputs']) for a in atoms.values()},reverse=True):
        big={n for n,a in atoms.items() if len(a['inputs'])>=k}
        states=envelope(f,k,frozenset(mask))
        if not any(b>=len(big) and q>=len(far) and c>=len(atoms)+max(0,len(big&far)-e) for c,b,e,q in states):
            return dict(kind='mode-envelope',threshold=k,states=len(states))
    return None
def permute(f,i,w,mask):
    count={}
    for s in f.slots:
        if s not in w['modes']:continue
        count[s]=sum(slot(p)==s for p,_ in w['atoms'].values())
    far=set(i['far']);qname={q:sw for a,b,sw,*_ in f.g['arcs'] if b.startswith(':O[') for q in [qnum(b)]}
    exits=defaultdict(list)
    for p,n in w['opins'].items():exits[slot(f.owners[qnum(p)])].append((qnum(p),n))
    old=sorted(count)
    def pin(q,src,dst):return f.outnum[f.owners[q].replace(src+':',dst+':')]
    @lru_cache(None)
    def assignment(k,used):
        if k==len(old):return (0,0),()
        s=old[k];best=None
        for j,d in enumerate(f.slots):
            if used>>j&1 or any(n in far and pin(q,s,d) not in mask for q,n in exits[s]):continue
            tail=assignment(k+1,used|1<<j)
            if tail is None:continue
            cost,rest=tail
            candidate=((cost[0]+(s!=d)*count[s],cost[1]+(s!=d)*len(exits[s])),(d,)+rest)
            if best is None or candidate<best:best=candidate
        return best
    ans=assignment(0,0);metrics=dict(nodes=assignment.cache_info().currsize)
    if ans is None:return None,metrics
    cost,dests=ans;trans=dict(zip(old,dests))
    def move(p):
        if p.startswith(':O['):
            q=qnum(p);s=slot(f.owners[q]);return f':O[{pin(q,s,trans[s])}]'
        if p.startswith('/'):
            s=p.split(':')[0].split('/')[1];return trans['/'+s]+p[len(s)+1:]
        return p
    output=dict(modes={move(p):m for p,m in w['modes'].items()},atoms={n:[move(p),rot] for n,(p,rot) in w['atoms'].items()},
         banks=w['banks'],opins={move(p):n for p,n in w['opins'].items()},init=w['init'],
         arcs={move(b):[move(a),qname[qnum(move(b))] if b.startswith(':O[') else sw] for b,(a,sw) in w['arcs'].items()})
    return output,dict(metrics,moved=cost[0],bindings=cost[1])
class Cover:
    def __init__(self,f,i,mask,relay=True):
        self.f=f;self.i=i;self.mask=mask;self.pool=IDPool();self.cnf=[];self.lits={}
        far=set(i['far'])
        def some(lits,required=False):
            if required:self.cnf.append(lits)
            if len(lits)>1:self.cnf.extend(CardEnc.atmost(lits,1,vpool=self.pool).clauses)
        options=defaultdict(list)
        for n,a in sorted(i['atoms'].items()):
            jobs=[('compute',set(a['inputs']))]+([('wire',{n})] if n in far and relay else [])
            reach=[]
            for role,nets in jobs:
                lits=[]
                for path,t in sorted(f.templates.items()):
                    if len(nets)>t['k'] or role=='wire' and t['q'] not in mask:continue
                    lit=self.pool.id((role,n,path));self.lits[lit]=(role,n,path)
                    lits.append(lit);options[t['slot']].append((lit,path,nets))
                    if t['q'] in mask:reach.append(lit)
                some(lits,role=='compute')
            if n in far:self.cnf.append(reach)
        for opts in options.values():
            for (a,p,u),(b,q,v) in combinations(opts,2):
                x,y=f.templates[p],f.templates[q]
                if p==q or x['mode']!=y['mode'] or len(u|v)>x['k']:
                    self.cnf.append([-a,-b])
    def solve(self,budget):
        start=monotonic()
        with Solver(name='g4',bootstrap_with=self.cnf) as s:
            while monotonic()-start<budget:
                s.conf_budget(500)
                ok=s.solve_limited()
                if ok is None:continue
                met=s.accum_stats()
                if not ok:return 'UNSAT-unverified',None,met
                selected=[self.lits[x] for x in s.get_model() if x in self.lits]
                return 'SAT',self.witness(selected),met
            return 'TIMEOUT',None,s.accum_stats()
    def witness(self,selected):
        f,i=self.f,self.i
        w=dict(modes={'':'default'},atoms={},arcs={},banks={},opins={})
        placement={n:t for role,n,t in selected if role=='compute'}
        relay={n:t for role,n,t in selected if role=='wire'}
        far=set(i['far'])
        # Drop gratuitous optional relays when the resident exit is reachable.
        relay={n:p for n,p in relay.items() if f.templates[placement[n]]['q'] not in self.mask}
        jobs=defaultdict(list)
        for n,p in placement.items():jobs[slot(p)].append((n,p,False))
        for n,p in relay.items():jobs[slot(p)].append((n,p,True))
        external=sorted({n for a in i['atoms'].values() for n in a['inputs']}-set(placement))
        assert len(external)<=len(f.root_in)
        banks=dict(zip(external,f.root_in))
        def add(a,b,sw):
            assert w['arcs'].setdefault(b,[a,sw])==[a,sw]
        for s,items in jobs.items():
            pool=sorted(set().union(*[({n} if wire else set(i['atoms'][n]['inputs'])) for n,p,wire in items]))
            for n,p,wire in items:
                t=f.templates[p];lut=p.rpartition('/')[0]
                w['modes'].update(t['guards'])
                need=[n] if wire else i['atoms'][n]['inputs']
                rot=[]
                for j,(flepin,path) in enumerate(t['inputs']):
                    name=pool[j] if j<len(pool) else None
                    idx=need.index(name) if name in need else None
                    rot.append(idx)
                    if idx is None:continue
                    if name in placement:src=f.owners[f.templates[placement[name]]['q']]
                    else:src=banks[name];w['banks'][src]=name
                    sw=next(sw for b,sw,_ in f.adj[src] if b==flepin)
                    add(src,flepin,sw)
                    for a,b,sw in (path[:-1] if wire else path):add(a,b,sw)
                    if wire:
                        w['modes'][lut]='wire'
                        add(path[-1][0],t['output'][0][1],'complete:'+lut.split('/')[-1].split('[')[0])
                if not wire:w['atoms'][n]=[p,rot]
                for a,b,sw in t['output'][int(wire):-1]:add(a,b,sw)
                if n in i['sinks'] and (wire or n not in relay):
                    a,b,sw=t['output'][-1];add(a,b,sw);w['opins'][b]=n
        w['init']=config_bits(i,w);return w
