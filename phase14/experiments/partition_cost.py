"""Fresh-process partition memory and startup cost with byte-verified contracts."""
import concurrent.futures,json,os,resource,subprocess,sys,tempfile,time
from pathlib import Path
P=Path(__file__).resolve().parents[1]
def child(case,seed,method,budget):
    sys.path.insert(0,str(P/'partitioning'))
    from exchange import assignment,sha
    f=assignment(case,seed,'frac-sparse',method,budget)
    print(json.dumps(dict(xml=sha(f.read_bytes()),partition_s=json.loads(f.with_suffix('.json').read_bytes())['seconds'],peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
def main(inputs,out):
    settings={}
    for f in ['selected.json','ml-selected.json']:settings.update(json.loads((inputs/'experiments'/f).read_bytes()))
    import hashlib
    def trial(job):
        c,s,m=job;b=settings[m]
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'results').symlink_to(inputs/'results',target_is_directory=True)
            env=dict(os.environ,P14_OUT=temp,PYTHONDONTWRITEBYTECODE='1')
            start=time.perf_counter()
            cmd=[sys.executable,'-B',__file__,'--child',c,str(s),m,str(b)]
            record=json.loads(subprocess.check_output(cmd,env=env))
            record.update(c=c,seed=s,method=m,wall=time.perf_counter()-start)
            archived=inputs/'partitioning/assignments'/f'{c}-{s}-frac-sparse-{m}-{b}.xml'
            assert record['xml']==hashlib.sha256(archived.read_bytes()).hexdigest()
            return record
    methods=['tc','margin','ml-tc','ml-combined']
    jobs=[(c,s,m) for s in (1,7) for c in ('C499','alu2','C6288','apex4','misex3','C3540','C5315','C7552','i10','ex5p') for m in (methods if s==1 else methods[::-1])]
    with concurrent.futures.ThreadPoolExecutor(4) as pool:rows=list(pool.map(trial,jobs))
    out.write_text(json.dumps(rows,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='--child':child(sys.argv[2],int(sys.argv[3]),sys.argv[4],int(sys.argv[5]))
    else:main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
