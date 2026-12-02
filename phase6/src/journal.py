"""Annotate each committed journal with independently reconstructed electrical changes."""
import gzip,json,os
from pathlib import Path
import numpy as np
from scipy.sparse.csgraph import connected_components
from verify import read_grid
root=Path(__file__).resolve().parents[1]
base=Path(os.environ.get('P6_RUN','/tmp/p6-runs'))

def topology(grid):
    names,g,j,v=grid
    n=int(sum(g.diagonal()>0))
    return n,connected_components(g[:n,:n],directed=False)
def events(old,new):
    na,a,ja,va=old;nb,b,jb,vb=new
    space=np.union1d(na,nb)
    def expand(names,g,j):
        from scipy import sparse
        ix=np.searchsorted(space,names);m=g.tocoo()
        out=np.zeros(len(space));out[ix]=j
        return sparse.csc_matrix((m.data,(ix[m.row],ix[m.col])),shape=(len(space),)*2),out
    aa,ja=expand(na,a,ja);bb,jb=expand(nb,b,jb)
    m=(bb-aa).tocoo()
    changed=(m.row<m.col)&(abs(m.data)>1e-10)
    i=m.row[changed];k=m.col[changed]
    oldvalues=np.asarray(aa[i,k]).ravel() if len(i) else []
    newvalues=np.asarray(bb[i,k]).ravel() if len(i) else []
    na_phys,(ca,la)=topology(old);nb_phys,(cb,lb)=topology(new)
    def components(names,labels):
        # Stable component name from a resident physical node.
        return [min(names[:len(labels)][labels==c]) for c in range(int(max(labels))+1)]
    return dict(old_components=components(na,la),new_components=components(nb,lb),
        added=np.setdiff1d(nb,na).tolist(),removed=np.setdiff1d(na,nb).tolist(),
        branches=[[space[h],space[l],float(v0),float(v1)] for h,l,v0,v1 in zip(i,k,oldvalues,newvalues)],
        rhs=[[space[h],ja[h],jb[h]] for h in np.flatnonzero(abs(ja-jb)>1e-13)])
for design in ('gcd','aes'):
    rows=[json.loads(s) for s in (base/f'live-{design}/trace.jsonl').read_text().splitlines()]
    owners=rows[0]['owners']
    first=read_grid(base/f'oracle-{design}/0.npz')
    previous=first
    with gzip.open(root/f'results/{design}-journal.jsonl.gz','wt') as out:
        for row in rows:
            gen=row['gen']
            current=read_grid(base/f'oracle-{design}/{gen}.npz')
            entry=dict(gen=gen,label=row['label'],path=row['path'],physical=row['edits'])
            if gen:
                entry['independent_delta']=events(previous,current)
                entry['candidate_ports']=[dict(op=e['op'],slot=e['slot'],original_owner=[
                    [first[0][i],first[0][j],cuts,d] for i,j,d,cuts in owners[str(e['slot'])]])
                    for e in row['edits'] if 'slot' in e]
            print(json.dumps(entry),file=out)
            previous=current
