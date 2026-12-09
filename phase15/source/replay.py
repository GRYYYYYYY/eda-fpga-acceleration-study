"""Rebuild from frozen sources and execute Phase 15 in a fresh output directory."""
import argparse,concurrent.futures,gzip,hashlib,json,os,subprocess as sp,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1];ROOT=P.parent
def git(*args):return sp.check_output(['git','-C',str(ROOT),*args],text=True).strip()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def programs():
    return {str(f.relative_to(ROOT)):digest(f) for directory in ('source','bbox','experiments','partitioning','online_packer','architectures','benchmarks') for f in (P/directory).iterdir() if f.is_file() and f.name not in ('tuning.json','report.py','replay.py','last_route.py','last.py','last.patch')}
def generate(d,build,dep):
    assert not git('status','--porcelain')
    d.mkdir(parents=True,exist_ok=False);out=d/'generated';(out/'experiments').mkdir(parents=True)
    env=dict(os.environ,P15_OUT=str(out),P15_PARENT=str(d/'parent'),P15_BIN=str(d/'forward/vpr'),P15_AUDIT=str(d/'audit/vpr'),P15_PROFILE_BIN=str(d/'profile/vpr'),P15_EXTERNAL=str(d/'port/build/fpga-part'),P14_BUILD=str(build),P15_RR=str(d/'rr'),PYTHONDONTWRITEBYTECODE='1')
    env['CPLUS_INCLUDE_PATH']=str(dep/'boost/usr/include')
    def run(label,args,extra=None):
        with (d/(label+'.log')).open('wb') as f:sp.run(args,cwd=ROOT,env={**env,**(extra or {})},stdout=f,stderr=sp.STDOUT,check=True)
        print(label,flush=True)
    def py(label,file,*args,extra=None):run(label,[sys.executable,'-B',ROOT/file,*args],extra)
    def batch(*funcs):
        with concurrent.futures.ThreadPoolExecutor(len(funcs)) as pool:
            futures=[pool.submit(f) for f in funcs]
            for f in futures:f.result()
    assert digest(build/'build/vpr/vpr')=='5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6'
    assert digest(dep/'ortools.tgz')==(P/'partitioning/ortools.sha256').read_text().strip()
    provenance=dict(source=git('rev-parse','HEAD'),programs=programs())
    (d/'inputs.json').write_text(json.dumps(provenance,sort_keys=True))
    run('hashes',['sha256sum','-c',P/'experiments/inputs.sha256'])
    run('upstream',['tar','xf',P/'partitioning/upstream.tar.gz','-C',d])
    batch(lambda:py('external','phase15/partitioning/build.py',d,dep/'ortools',d/'port'),
          lambda:py('parent','phase14/source/build.py',d/'parent'),
          lambda:py('references','phase15/source/work.py'))
    assert (d/'parent/native.patch').read_bytes()==(ROOT/'phase14/source/native.patch').read_bytes()
    batch(*(lambda v=v:py(v,'phase15/source/build.py',d/'parent',d/v,extra={'P15_BUILD_'+v.upper():'1'} if v!='forward' else {}) for v in ('forward','profile','audit')),
          lambda:py('bbox-bin','phase15/bbox/build.py',d/'parent',d/'bbox'))
    for folder,name in [('forward','native'),('audit','audit')]:
        assert (d/folder/'native.patch').read_bytes()==(P/'source'/(name+'.patch')).read_bytes()
    def panel():
        py('development','phase15/experiments/comparison.py','dev')
        py('heldout','phase15/experiments/comparison.py','large')
        py('extra','phase15/experiments/extra.py','large')
    batch(panel,lambda:py('fixed','phase15/experiments/fixed.py'),lambda:py('profile-panel','phase15/experiments/extra.py','profile'),
          lambda:py('faults','phase15/experiments/faults.py'),lambda:py('bbox-test','phase15/bbox/test.py',d/'bbox/vpr'))
    supplementary(d,build)
    py('bbox-check','phase15/bbox/check.py')
    py('independent','phase15/source/validate.py')
    assert not git('status','--porcelain')
def supplementary(d,build):
    assert not git('status','--porcelain')
    env=dict(os.environ,P14_BUILD=str(build),P15_OUT=str(d/'generated'),P15_RR=str(d/'rr'),P15_LAST_BIN=str(d/'last/vpr'),PYTHONDONTWRITEBYTECODE='1')
    scripts=[P/'online_packer/last_route.py',P/'experiments/last.py']
    with (d/'last-panel.log').open('wb') as f:
        for script,args in zip(scripts,[(d/'parent',d/'forward',d/'last'),()]):
            sp.run([sys.executable,'-B',script,*args],env=env,cwd=ROOT,stdout=f,stderr=sp.STDOUT,check=True)
    assert (d/'last/last.patch').read_bytes()==(P/'source/last.patch').read_bytes()
    (d/'last-inputs.json').write_text(json.dumps({str(p.relative_to(ROOT)):digest(p) for p in scripts}))
def verify(d):
    out=d/'generated';data=json.loads((d/'inputs.json').read_bytes())
    assert not git('status','--porcelain')
    # A paper/report-only commit may follow the source freeze.
    assert data['programs']==programs()
    for rel,h in json.loads((d/'last-inputs.json').read_bytes()).items():assert digest(ROOT/rel)==h
    def pairs(pattern):
        a={f.relative_to(P) for f in P.glob(pattern)};b={f.relative_to(out) for f in out.glob(pattern)}
        assert a==b,(pattern,a^b)
        for name in sorted(a):yield P/name,out/name
    runs=physical=proposals=fingerprints=contracts=0
    for a,b in pairs('results/native/*/receipt.json'):
        x,y=[json.loads(f.read_bytes()) for f in (a,b)]
        for k in ('seed','arm','graph','c','pack','place','route','cpd','wl','architecture','blif','contract','rr','exit'):
            assert x[k]==y[k],(a,k,x[k],y[k])
        for k,v in x['files'].items():
            if k.endswith(('.net','.place','.route','.post_routing')) or k in ('atoms.tsv','bbox.tsv','fingerprints.tsv'):
                assert y['files'][k]==v,(a,k)
                if k=='fingerprints.tsv':fingerprints+=1
                else:physical+=1
        runs+=1
    for a,b in pairs('results/native/*/proposals.tsv.gz'):
        with gzip.open(a,'rt') as x,gzip.open(b,'rt') as y:
            cols=next(x).rstrip().split('\t');assert next(y).rstrip().split('\t')==cols
            ids=[i for i,k in enumerate(cols) if not k.endswith('_ns')]
            import itertools
            for u,v in itertools.zip_longest(x,y):
                assert u and v
                l=u.split('\t');r=v.split('\t');assert all(l[i]==r[i] for i in ids),(a,l[:4],r[:4])
                proposals+=1
    for a,b in pairs('partitioning/assignments/*.xml'):
        assert a.read_bytes()==b.read_bytes(),a;contracts+=1
    for pat in ('partitioning/inputs/*/graph.hgr.part.2','partitioning/inputs/*/projection.json','experiments/tuning.json','proofs/*.json'):
        for a,b in pairs(pat):assert a.read_bytes()==b.read_bytes(),a
    result=dict(checkout=git('rev-parse','HEAD'),generation=data['source'],runs=runs,physical_files=physical,proposals=proposals,fingerprint_streams=fingerprints,contracts=contracts)
    (d/'verified.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['generate','supplement','verify']);parser.add_argument('output',type=Path);parser.add_argument('--build',type=Path,default='/tmp/phase9-native-vpr.WG8xVScv');parser.add_argument('--dependencies',type=Path)
    args=parser.parse_args()
    if args.mode=='generate':generate(args.output.resolve(),Path(args.build).resolve(),args.dependencies.resolve())
    elif args.mode=='supplement':supplementary(args.output.resolve(),Path(args.build).resolve())
    else:verify(args.output.resolve())

