import time
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path
from collections import defaultdict
import numpy as np
from capture import Capture
from electrical import Rail
from exact import Exact
from chol import Cholesky
from workload import LIMITS

def now():return time.perf_counter_ns()/1e6

def physical_key(obj):
    return (obj['wire'],obj['net'],obj['master'],obj['master_id'],tuple(obj['xy']),tuple(obj['rect']),
            tuple(obj['layers']),obj['type'],tuple(map(tuple,obj['enclosure'])))

class Service:
    def __init__(self,flow,out,mode):
        self.flow,self.out,self.mode=flow,out,mode
        self.capture=Capture()
        self.rail=None
        self.copies={}
        self.limits=LIMITS
        if 'P6_QCOUNT' in os.environ:
            k=int(os.environ['P6_QCOUNT'])
            self.limits=[1.080] if k==1 else np.linspace(1.060,1.100,k).tolist()
        if 'P6_LIMITFILE' in os.environ:
            self.limits=json.loads(Path(os.environ['P6_LIMITFILE']).read_text())
        self.delta=defaultdict(float)

    def native(self,row,seed=False):
        t=now()
        detail=seed or self.mode in ("live","strict","tie")
        self.capture.lib.p6_control(int(detail))
        epoch=self.capture.lib.p6_size(4)
        self.flow.analyze(clear=True)
        row['rebuild_ms']=row.get('rebuild_ms',0)+now()-t
        if self.capture.lib.p6_size(4)==epoch:
            raise ValueError('no native solution for this physical state')
        if detail:
            self.raw=self.capture.snapshot()
        else:
            n=self.capture.lib.p6_size(3)
            self.raw=(None,None,self.capture.array(3,n,'f8'),n,None)
        self.delta.clear()

    def init(self,row):
        self.native(row,seed=True)
        t=now()
        g,j,v,n,owners=self.raw
        self.rail=Rail(g,j,n,factor=self.mode not in ("chol","checked"))
        if self.mode in ("chol","checked"):self.chol=Cholesky(self.rail)
        self.ports={}
        self.meta={}
        for k,(s,wire,master,meta) in self.flow.refs.items():
            self.meta[k]=physical_key(meta)
            self.ports[k]=[(int(x['i']),int(x['j']),float(x['share']),int(x['cuts']))
                           for x in owners[owners['id']==meta['id']]]
        row['setup_ms']=now()-t
        row['owners']=self.ports
        self.baseline=row['gen']

    def process(self,row,edits):
        start=now()
        gen=row['gen']
        answers=[]
        row['queries']=[]
        try:
            if gen==0 and self.mode!="stock":self.init(row)
            t=now()
            allowed=self.rail is not None
            changes=[]
            atomic=(len(edits)==2 and [e['op'] for e in edits]==['delete','restore']
                    and edits[0]['slot']==edits[1]['slot']
                    and physical_key(edits[0]['old'])==physical_key(edits[1]['new']))
            for edit in ([] if atomic else edits):
                op=edit['op']
                if op not in ('add','drop') or not allowed:
                    allowed=False
                    continue
                k=edit['slot']
                obj=edit['new'] or edit['old']
                if physical_key(obj)!=self.meta[k] or not self.ports[k]:
                    allowed=False
                    continue
                # Explicit journal only permits copies of a still live original.
                if op=='add':
                    self.copies[obj['id']]=k
                elif self.copies.pop(obj['id'],None)!=k:
                    allowed=False
                    continue
                for i,j,d,cuts in self.ports[k]:
                    edge=tuple(sorted((i,j)))
                    changes.append((edge,d if op=='add' else -d))
            row['recognition_ms']=now()-t
            deferred=self.mode in ('batch','batch1') and gen%3!=0
            if deferred and not allowed:
                self.rail=None
                row.update(path='invalidated',transaction_ms=now()-start+row['edit_ms'])
                return
            if allowed:
                for edge,d in changes:self.delta[edge]+=d
                self.delta=defaultdict(float,{k:v for k,v in self.delta.items() if v!=0})
                if any(v<0 for v in self.delta.values()):raise ValueError('unbalanced copy journal')
                if deferred:
                    row.update(path='journal_only',transaction_ms=now()-start+row['edit_ms'])
                    return
                t=now()
                if self.mode in ('chol','checked'):
                    dense=self.chol.step(changes)
                    eta=self.chol.bound(changes,self.capture.lib,int(os.environ.get('SCAN_THREADS',1))) if self.mode=='checked' else 0.
                    state=([],[],eta,0.)
                else:
                    state=self.rail.state(self.delta)
                row['state_ms']=now()-t
                row['cert_V']=state[2]
                row['stamps']=[[i,j,d] for (i,j),d in self.delta.items()]
                row['path']='ports'
                native_v=None
                rail=self.rail
                if self.mode=='prepared':
                    t=now()
                    dense=rail.volts.copy()
                    for c,(z,_,_) in zip(state[1],state[0]):dense+=c*z
                    row['dense_ms']=now()-t
            else:
                if self.mode in ("chol","checked") and self.rail is not None:self.chol.close()
                self.rail=None
                self.native(row)
                native_v=self.raw[2][:self.raw[3]]
                row['path']='rebuild'
            limits=self.limits if self.mode!='batch' or gen%3==0 else []
            if self.mode in ('single','batch1'):limits=[1.080]
            if self.mode=='tie':
                limits=[float(rail.volts[rail.free[len(rail.free)//2]]),1.080] if allowed else [1.080]
            if self.mode=='batch' and gen and gen%3 and allowed:
                row['deferred_queries']=True
            if 'P6_COLD' in os.environ and gen==0:limits=[]
            strict=None
            for threshold in limits:
                t=now()
                ambiguous=0
                if allowed:
                    if self.mode in ('prepared','chol','checked'):
                        evaluated=rail.n
                        # Same exactness guard as the indexed method.
                        if self.mode in ('prepared','checked'):
                            near=abs(dense-threshold)<=state[2]+4*np.finfo(float).eps*max(1,abs(threshold))
                            ambiguous=int(np.count_nonzero(near & (rail.index>=0)))
                        ids=np.empty(rail.n,dtype='i4')
                        scan=self.capture.lib.p6_scan
                        scan.argtypes=[ct.c_void_p,ct.c_int,ct.c_double,ct.c_int,ct.c_void_p]
                        count=scan(dense.ctypes.data,rail.n,threshold,int(os.environ.get('SCAN_THREADS',1)),ids.ctypes.data)
                        ids=ids[:count]
                    else:
                        ids,evaluated,ambiguous=rail.query(state,threshold)
                    if ambiguous and native_v is None:
                        self.native(row)
                        native_v=self.raw[2][:self.raw[3]]
                        # Returning a native result terminates this cache epoch.
                        self.rail=None
                    if ambiguous:
                        ids=np.flatnonzero(native_v<threshold)
                        row['path']='native_boundary'
                else:
                    ids=np.flatnonzero(native_v<threshold)
                    evaluated=len(native_v)
                if (self.mode in ('strict','tie')) and (ambiguous or not allowed):
                    if strict is None:
                        g,j,_,n,_=self.raw
                        strict=Exact(Rail(g,j,n))
                    ids,undecided,iterations,bound=strict.classify(threshold)
                    row.setdefault('exact',[]).append(dict(limit=threshold,undecided=undecided.tolist(),
                            refinements=iterations,bound_V=bound,native_disagreements=len(np.setxor1d(ids,np.flatnonzero(native_v<threshold)))))
                    if len(undecided):
                        raise ArithmeticError('physically unresolved alarm IDs: '+str(undecided))
                query_ms=now()-t
                t=now()
                # Publish a caller-owned array of physical node IDs.
                answers.append(np.array(ids,dtype=np.int32,copy=True))
                row['queries'].append(dict(limit=threshold,ids=len(ids),evaluated=evaluated,
                         ambiguous=ambiguous,query_ms=query_ms,publish_ms=now()-t))
            row['transaction_ms']=now()-start+row['edit_ms']
            row['published_sha256']=[hashlib.sha256(a.tobytes()).hexdigest() for a in answers]
            if self.mode!='live':return
            # Only the differential-audit replay materializes this comparison vector.
            if self.mode in ('chol','checked') and allowed:
                v=dense
            elif allowed and self.rail is not None:
                v=self.rail.volts.copy()
                for c,(z,_,_) in zip(state[1],state[0]):v+=c*z
            else:v=native_v
            self.audit(row,answers,v)
        except ArithmeticError as err:
            self.rail=None
            row.update(path='unresolved',reason=str(err),transaction_ms=now()-start+row['edit_ms'])
        except (RuntimeError,ValueError,np.linalg.LinAlgError) as err:
            self.rail=None
            row['path']='exception_rebuild'
            row['reason']=str(err)
            try:
                self.native(row)
                v=self.raw[2][:self.raw[3]]
                if self.mode in ('strict','tie'):
                    g,j,_,n,_=self.raw
                    exact=Exact(Rail(g,j,n))
                    answers=[]
                    for t in LIMITS:
                        ids,uncertain,_,_=exact.classify(t)
                        if len(uncertain):raise ArithmeticError('unresolved threshold')
                        answers.append(ids.astype('i4'))
                else:answers=[np.flatnonzero(v<t).astype('i4') for t in LIMITS]
                row['transaction_ms']=now()-start+row['edit_ms']
                self.audit(row,answers,v)
            except (RuntimeError,ValueError,ArithmeticError) as native_err:
                row.update(path='no_solution',reason=str(native_err),transaction_ms=now()-start+row['edit_ms'])

    def audit(self,row,answers,v):
        if self.mode!='live':return
        gen=row['gen']
        if gen==0 or row['path']!='ports':
            names=self.capture.names()
            g,j,_,n,_=self.raw
            np.savez_compressed(self.out/f'grid{gen}.npz',names=names,ptr=g.indptr,idx=g.indices,data=g.data,j=j,n=n)
        np.savez_compressed(self.out/f'answer{gen}.npz',v=v,**{f'q{k}':a for k,a in enumerate(answers)})
