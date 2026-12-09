"""Phase 15 native VPR inputs and artifact capture."""
import gzip,hashlib,json,os,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1];ROOT=P.parent
sys.path.insert(0,str(ROOT/'phase14/source'))
import common as native
OUT=Path(os.environ.get('P15_OUT',P)).resolve()
RR=Path(os.environ.get('P15_RR','/tmp/p15-rr'))
BASE=Path(os.environ.get('P15_PARENT','/tmp/p14-panel-final'))
BIN=Path(os.environ.get('P15_BIN','/tmp/p15-forward/vpr'))
oldbench=native.bench;oldarch=native.arch
def bench(c):
    p=P/'benchmarks'/(c+'.blif');return p if p.exists() else oldbench(c)
def arch(g):return P/'architectures/n10-648.xml' if g=='large' else oldarch(g)
native.bench=bench;native.arch=arch;native.OUT=OUT;native.CACHE=RR
folder=native.folder;dump=native.dump;read=native.read;sha=native.sha
def init():
    RR.mkdir(exist_ok=True,parents=True)
    for g in ('frac-sparse','n8-sparse','large'):
        p=P/'architectures/large.xml.gz' if g=='large' else ROOT/'phase12/architectures'/(g+'.xml.gz')
        (RR/(g+'.xml')).write_bytes(read(p))
def run(c,s,g,arm,policy,contract=None,exe=None,extra=(),env=None,packonly=False,packed=None):
    native.FORWARD=exe or BIN
    actual='stock' if policy=='stock' else 'forward' if policy in ('full','reuse','selective','hybrid') else policy
    # Same instrumented executable for large permutation, guard qualified on its RR hash.
    if actual=='permute':native.PATCH=exe or BIN
    return native.run(c,s,g,arm,contract,actual,extra,dict(P15_METHOD=policy,**(env or {})),packonly,packed)
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    init()
    def ref(job):
        c,s,g=job
        return run(c,s,g,'reference','stock',packonly=True,extra=['--timing_report_npaths','1000'])['pack']
    with ThreadPoolExecutor(4) as pool:
        jobs=[(c,s,'large') for c in ('spla','apex1','apex3','ex1010','pdc') for s in (1,7)]+[(c,s,'frac-sparse') for c in ('C499','C6288','alu2') for s in (1,7)]
        for j,r in zip(jobs,pool.map(ref,jobs)):print(j,r,flush=True)
