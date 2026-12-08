"""Reproduce from a clean clone. All regenerated measurements go into a disposable sibling tree."""
import argparse,gzip,hashlib,json,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path
P=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser();parser.add_argument('release',type=Path);parser.add_argument('out',type=Path);args=parser.parse_args()
    out=args.out.resolve();out.mkdir(parents=True);repo=P.parent;release=args.release.resolve()
    def git(*args):return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
    assert not git('status','--porcelain') and not git('diff','--name-only','62f8835','HEAD','--','.',':!phase11')
    rec=dict(commit=git('rev-parse','HEAD'),programs=[],comparisons=[])
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);work=d/'review';work.mkdir();h=work/'phase11'
        shutil.copytree(P,h)
        for ref in ('phase10','experiments','vtr'):(work/ref).symlink_to(repo/ref)
        env=dict(os.environ,P11_VPR=str(release/'bin/vpr'),P11_CACHE=str(d/'graphs'),PYTHONDONTWRITEBYTECODE='1')
        def execute(name,*cmd):
            with (out/(name+'.log')).open('wb') as log:
                subprocess.run(cmd,cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
            rec['programs'].append(list(map(str,cmd)));print(name,'passed',flush=True)
        def py(name,script,*args):execute(name,sys.executable,'-B','phase11/'+script,*map(str,args))
        for line in (P/'experiments/release-inputs.sha256').read_text().splitlines():
            expected, name=line.split(maxsplit=1)
            assert hashlib.sha256((P/name).read_bytes()).hexdigest()==expected,name
        py('phase10','source/reproduce10.py',release,d/'g0')
        for tag,c in [('frac','ten'),('simple','four')]:
            folder=h/'results/native'/f'{tag}-{c}-1-base-export'
            shutil.move(folder,d/(tag+'-archived'))
            py(tag+'-export','source/native.py',tag,c,1,'base','--export')
            for ext in ('base.xml','pb_graph.echo'):
                path=folder/(ext+'.gz')
                raw=gzip.decompress(path.read_bytes())
                archived=gzip.decompress((d/(tag+'-archived')/(ext+'.gz')).read_bytes())
                if ext=='base.xml':
                    # VPR records the absolute architecture filename in the RR root comment.
                    comment=rb'(?<=tool_comment=")Generated from arch file [^"]+'
                    old=re.search(comment,archived);new=re.search(comment,raw)
                    assert old and new and old[0].endswith(('/'+tag+'.xml').encode()) and new[0].endswith(('/'+tag+'.xml').encode())
                    raw=raw[:new.start()]+old[0]+raw[new.end():]
                    rec.setdefault('rr_native_sha256',{})[tag]=hashlib.sha256(gzip.decompress(path.read_bytes())).hexdigest()
                assert raw==archived,(tag,ext)
                rec['comparisons'].append(tag+' '+ext)
            shutil.copyfile(folder/'receipt.json',out/(tag+'-fresh-export.json'))
            shutil.move(folder,d/(tag+'-fresh'))
            shutil.move(d/(tag+'-archived'),folder)
            arms=['direct','sparse','sink','spread']+(['profile'] if tag=='frac' else [])
            py(tag+'-rr','source/rr.py',tag,*arms)
            for arm in arms:assert (h/'architectures'/f'{tag}-{arm}.json').read_bytes()==(P/'architectures'/f'{tag}-{arm}.json').read_bytes()
        py('switchbox','source/switchbox.py')
        py('pb-echo','source/fabric.py')
        execute('compile-pathfinder','c++','-std=c++17','-O2','phase11/oracle/paths.cpp','-o',str(d/'graphs/paths'))
        for file in sorted((h/'results/local').glob('*-sparse.json.gz')):
            tag,c,ss,_=file.name.split('.')[0].split('-')
            folder=h/'results/native'/f'{tag}-{c}-{ss}-direct'
            old=json.loads((folder/'receipt.json').read_text());shutil.move(folder,d/folder.name)
            py(folder.name,'source/native.py',tag,c,ss,'direct')
            new=json.loads((folder/'receipt.json').read_text())
            for ext in ('net','place','route','net.post_routing'):
                assert new['hashes'][c+'.'+ext]==old['hashes'][c+'.'+ext],(folder,ext)
                rec['comparisons'].append(folder.name+'/'+ext)
        # Recompute all primary decisions. SAT search may return a different legal witness.
        for stage in ('dev','held'):
            py(stage+'-decisions','oracle/study.py',stage)
        for c in ('C880','cm138a'):
            for seed in (1,7):
                execute('simple-'+c+'-'+str(seed)+'-solve',sys.executable,'-B','-c',
                        "import sys;sys.path.insert(0,'phase11/oracle');from study import run;run('simple',"+repr(c)+','+str(seed)+",'sparse')")
        for file in sorted((h/'results/local').glob('*-sparse.json.gz')):
            proj=lambda path:{r['cluster']:r['status'] for r in json.load(gzip.open(path))}
            assert proj(file)==proj(P/'results/local'/file.name)
        # Restore the recorded witnesses for verification against their recorded physical RR trees.
        for file in (P/'results/local').glob('*-sparse.json.gz'):shutil.copyfile(file,h/'results/local'/file.name)
        for tag in ('frac','simple'):
            arms=['direct','sparse','sink','spread']+(['profile','sb'] if tag=='frac' else [])
            py('regenerate-paths-'+tag,'source/route_clusters.py',tag,*arms)
            for arm in arms:
                path=Path('results/paths')/(tag+'-'+arm+'.json.gz')
                assert json.load(gzip.open(h/path))==json.load(gzip.open(P/path)),path
                rec['comparisons'].append(tag+' '+arm+' per-net physical trees')
        py('independent-replay','source/audit.py')
        for arm,c,seed,method in [('sparse','C880',1,'exact'),('sparse','ten',1,'stock'),('sink','ten',1,'stock'),('sb','ten',1,'stock'),('spread','alu4',7,'exact')]:
            folder=h/'results/native'/f'frac-{c}-{seed}-{arm}_{method}';old=json.loads((folder/'receipt.json').read_text());shutil.move(folder,d/folder.name)
            code="import sys;sys.path.insert(0,'phase11/source');from integration import compare;compare("+repr(c)+','+str(seed)+','+repr(arm)+','+repr([method])+')'
            execute(folder.name,sys.executable,'-B','-c',code)
            new=json.loads((folder/'receipt.json').read_text());assert new['routed']==old['routed']
            if new['routed']:assert new['hashes'][c+'.route']==old['hashes'][c+'.route']
            rec['comparisons'].append(folder.name)
        for seed in (1,7):
            for arm in ('direct','sparse_registered','sink_registered','sb_registered'):
                folder=h/'results/native'/f'frac-tenff-{seed}-{arm}';shutil.move(folder,d/folder.name)
        py('registered','source/registered.py')
        for script, evidence in [('boundary_audit','input-boundaries.json.gz'),('patterns','ownership-patterns.json')]:
            py(script,'source/'+script+'.py')
            assert (h/'results'/evidence).read_bytes()==(P/'results'/evidence).read_bytes(),evidence
            rec['comparisons'].append(evidence)
        for arm,expect in [('sparse','UNSAT'),('direct','SAT'),('sb','SAT')]:
            path=out/('public-'+arm+'.json')
            py('public-'+arm,'oracle/realize.py','--fabric','frac','--circuit','ten','--cluster','y0',
               '--case-dir',h/'results/native/frac-ten-1-direct','--blif',h/'fixtures/ten.blif','--arm',arm,'--out',path)
            result=json.loads(path.read_text())
            assert result['status']==expect and (expect!='SAT' or len(result['incoming_rr'])==6)
            rec['comparisons'].append('fresh external-case CLI '+arm)
        py('mutations','source/mutations.py')
        py('fresh-apex-repairs','source/apex_replay.py',release,out/'apex-fresh')
    assert not git('status','--porcelain')
    (out/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
    print('PASS',rec['commit'],len(rec['comparisons']),'native artifact or flow comparisons; clean checkout.',flush=True)
if __name__=='__main__':main()
