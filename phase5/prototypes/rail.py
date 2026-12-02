"""Single existing resistor what-if queries on native PDNSim MNA exports."""
import argparse
import csv
import json
import re
import time
from pathlib import Path

from enclosure import baseline_error, operands
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import LinearOperator, cg, splu

def timed(fn, *args, **kwargs):
    start = time.perf_counter_ns()
    value = fn(*args, **kwargs)
    return value, (time.perf_counter_ns()-start)/1e6

def vector(path):
    return np.loadtxt(path, usecols=2, ndmin=1)

def load_grid(path):
    j = vector(path/'psm_J.txt')
    native = vector(path/'psm_V.txt')
    triplets = np.fromstring(re.sub(r'G\[|,|\] =', ' ', (path/'psm_G.txt').read_text()), sep=' ').reshape(-1,3)
    col,row,val = triplets.T
    grid = sparse.csc_matrix((val,(row,col)), shape=(len(j),len(j)))
    assert (grid-grid.T).nnz == 0
    src = np.flatnonzero(grid.diagonal()==0)
    physical = np.flatnonzero(grid.diagonal()>0)
    clamps=grid[src,:].tocsr()
    assert np.all(np.diff(clamps.indptr)==1) and np.all(clamps.data==1)
    assert np.all(j[src]==j[src[0]])
    keep=np.setdiff1d(physical,clamps.indices)
    # Equal-voltage Dirichlet sources. Solve positive voltage drop relative to rail.
    return grid[keep,:][:,keep].tocsc(), -j[keep], j[src[0]]-native[keep], len(physical)

def run(path, out):
    (a,b,oracle,nphysical),load_ms=timed(load_grid,path)
    lu,factor_ms=timed(splu,a)
    v,solve_ms=timed(lu.solve,b)
    native_error=np.max(abs(v-oracle))
    assert native_error<2e-8
    eta,enclose_ms=timed(baseline_error,path,v,b,lu)
    tri=sparse.triu(a,k=1).tocoo()
    ii,jj,g=tri.row,tri.col,-tri.data
    assert np.all(g>0)
    gradient=np.abs(v[ii]-v[jj])
    rng=np.random.default_rng(20261202)
    picks=list(rng.choice(len(g),24,replace=False))+list(np.argsort(gradient)[-8:])
    # Single edits from the same base. Include high-current edges and near-open downdates.
    thresholds=[0.02,float(np.quantile(v,.95)),float(v.max()+1e-4)]
    screen_gap=[np.min(abs(v-limit)) for limit in thresholds]
    rows=[]
    for k,edge in enumerate(picks):
        i,j=ii[edge],jj[edge]
        alpha=(.1,-.5,-.99,1.)[k%4]
        delta=alpha*g[edge]
        q=np.zeros(len(b)); q[i]=1; q[j]=-1
        start=time.perf_counter_ns()
        bound=abs(alpha/(1+alpha))*abs(v[i]-v[j])
        prepared=[operands(v[i]-v[j],alpha,gap,eta) for gap in screen_gap]
        accept=[d*m<g*r for d,m,r,g in prepared]
        screen_us=(time.perf_counter_ns()-start)/1e3
        stamp=sparse.csc_matrix(([delta,-delta,-delta,delta],([i,i,j,j],[i,j,i,j])),shape=a.shape)
        edit,update_ms=timed(lambda:a+stamp)
        fresh,ref_ms=timed(lambda:splu(edit.tocsc()).solve(b))
        z,response_ms=timed(lu.solve,q)
        predicted,apply_ms=timed(lambda:v-z*(delta*(v[i]-v[j])/(1+delta*(z[i]-z[j]))))
        actual=max(abs(fresh-v))
        err=max(abs(fresh-predicted))
        assert err<2e-8 and actual<=bound+2e-8
        for limit,gap,passed in zip(thresholds,screen_gap,accept):
            flips=np.count_nonzero((fresh>=limit)!=(v>=limit))
            assert not (passed and flips)
            rows.append([k,int(i),int(j),alpha,limit,gap,bound,actual,int(passed),flips,screen_us,update_ms,ref_ms,response_ms,apply_ms,err])
    with (out/'edits.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('epoch i j relative_delta limit_V gap_V bound_V actual_V accept flips screen_us stamp_ms refactor_solve_ms factor_response_ms apply_ms max_error_V'.split());w.writerows(rows)
    # Same sparsity, changed RHS and previous factors as a preconditioner.
    rhs=b.copy(); rhs[np.argmax(b)]*=1.2
    exact,fixed_rhs_ms=timed(lu.solve,rhs)
    rhs_oracle=splu(a).solve(rhs)
    assert max(abs(exact-rhs_oracle))<2e-8
    counts=[]
    (pc,info),pc_ms=timed(cg,edit,b,x0=v,M=LinearOperator(a.shape,matvec=lu.solve),rtol=1e-10,atol=0,maxiter=100,callback=lambda x:counts.append(1))
    assert info==0 and np.max(abs(pc-fresh))<2e-8
    single,single_factor_ms=timed(splu,a.astype('f'))
    low,low_ms=timed(single.solve,b.astype('f'))
    refined=low.astype(float)
    history=[]
    for step in range(8):
        residual=b-a@refined
        history.append([step,float(np.max(abs(refined-v))),float(np.linalg.norm(residual,np.inf))])
        if history[-1][1]<1e-9: break
        refined+=single.solve(residual.astype('f')).astype(float)
    summary=dict(physical_model_enclosure_V=eta,enclosure_setup_ms=enclose_ms,physical=nphysical,free=len(b),nnz=a.nnz,lu_nnz=lu.L.nnz+lu.U.nnz,load_ms=load_ms,factor_ms=factor_ms,solve_ms=solve_ms,native_max_error_V=native_error,fixed_rhs_ms=fixed_rhs_ms,pcg_steps=len(counts),pcg_ms=pc_ms,single_factor_ms=single_factor_ms,single_solve_ms=low_ms,refinement=history)
    (out/'electrical.json').write_text(json.dumps(summary,indent=2)+'\n')
    # Stream fixture for comparison-only screening. CPU supplies certified slack and |dv|.
    with (out/'screen.txt').open('w') as f:
        for k in np.linspace(0,len(g)-1,512,dtype=int):
            for frac in [.1,-.5,-.99,1.]:
                gap=screen_gap[0]
                dv=gradient[k]
                # Conservative interface padding for the sampled numeric environment.
                d,m,r,h=operands(dv,frac,gap,eta)
                f.write(f'{d:.17g} {m:.17g} {r:.17g} {h:.17g} {int(d*m<h*r)}\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    run(args.directory,args.output)
