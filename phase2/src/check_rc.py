"""Independent SPEF oracle. Preserve owner records, terminal identities and value multisets."""
import re,sys,json,subprocess,os,hashlib
from collections import Counter,defaultdict
from decimal import Decimal as D
from pathlib import Path
from time import perf_counter_ns as now
src=Path(__file__).resolve().parent
phase=src.parent
def parse(data):
    chunks=re.split(r'(?m)(?=^\*D_NET )',data)
    head=chunks[0]
    names=dict(re.findall(r'(?m)^(\*\d+) (\S+)\s*$',head))
    blocks={}
    topo={}
    def resolve(node):
        root,sep,sub=node.partition(':')
        return names.get(root,root)+sep+sub
    for ck in chunks[1:]:
        first,*lines=ck.splitlines()
        _,net,total=first.split()
        owner=resolve(net)
        if owner in blocks: raise ValueError(owner)
        blocks[owner]=ck
        features=defaultdict(list)
        features[('total',owner)].append(D(total))
        for line in lines:
            row=line.split()
            if not row: continue
            if row[0] in ('*CAP','*CONN','*RES','*END'): mode=row[0];continue
            if mode=='*CONN':
                features[('conn',row[0],resolve(row[1]),*row[2:])].append(D(0))
            elif mode=='*CAP' and len(row)==3:
                features[('ground',resolve(row[1]))].append(D(row[2]))
            elif mode in ('*CAP','*RES'):
                label='couple' if mode=='*CAP' else 'res'
                features[(label,*sorted(map(resolve,row[1:3])))].append(D(row[3]))
            else: raise ValueError(line)
        topo[owner]={k:tuple(sorted(v)) for k,v in features.items()}
    return head,blocks,topo
def differences(left,right):
    diff=Counter();maxerr=defaultdict(lambda:D(0));nets=[]
    for n in left.keys()|right.keys():
        a,b=left.get(n,{}),right.get(n,{})
        if a==b: continue
        nets.append(n)
        for k in a.keys()|b.keys():
            av,bv=a.get(k,()),b.get(k,())
            if av==bv: continue
            if len(av)!=len(bv): diff['topology_'+k[0]]+=1
            else:
                diff['value_'+k[0]]+=1
                maxerr[k[0]]=max(maxerr[k[0]],max(abs(x-y) for x,y in zip(av,bv)))
    return sorted(nets),dict(diff),{k:str(v) for k,v in maxerr.items()}
def pairs(topo):
    groups=defaultdict(dict)
    for n,features in topo.items():
        for k,v in features.items():
            if k[0]=='couple':groups[k][n]=v
    return groups
def stable_header(h):return re.sub(r'^\*DATE.*$','',h,flags=re.M)
def run():
    dst=Path(sys.argv[1]).resolve();dst.mkdir()
    native=Path(os.environ.get('NATIVE_DIR',phase/'runs/rceco02'))
    read=lambda p:(p/'result.spef').read_text()
    head,base,base_top=parse(read(native/'base-1'))
    sta=Path(os.environ['SHARED'])/'ICLR2026/tools/openroad-install-20260909/bin/sta'
    for p in sorted(Path(os.environ.get('LOCAL_DIR',phase/'runs/rclocal03')).iterdir()):
        run=dst/p.name;run.mkdir()
        stem=p.name.split('-')[0]
        golden=read(native/(stem+'-1'))
        reference,rblocks,truth=parse(golden)
        assert stable_header(head)==stable_header(reference)
        repeat=read(native/(stem+'-2'))
        assert stable_header(golden)==stable_header(repeat)
        selection=json.loads((p/'selection.json').read_text())
        writable=set(selection['write'])
        if 'P2_LEGACY_NAMES' not in os.environ:
            # SPEF/DEF writers escape punctuation differently on this fixture.
            def symbol(net):return re.sub(r'\\([.$\[\]\\])',r'\1',net)
            dictionary={symbol(n):n for n in base}
            assert len(dictionary)==len(base)
            writable={dictionary[symbol(n)] for n in writable if symbol(n) in dictionary}

        t=now()
        front,patch,_=parse(read(p))
        assert stable_header(head)==stable_header(front)
        # Commit both copies when their owners belong to the write set.
        # Couplings crossing its frontier can retain a stale remote owner.
        merged=''.join([head,*[patch[n] if n in writable else b for n,b in base.items()]])
        remote=0
        ambiguous=[]
        if os.environ.get('P2_PAIR_REPAIR'):
            from reconcile import install
            merged,remote,ambiguous=install(head,base,patch,writable)
        out=run/'stitched.spef';out.write_text(merged)
        commit=now()-t
        _,_,candidate=parse(merged)
        changed,delta,_=differences(base_top,truth)
        missing,errors,maxerr=differences(candidate,truth)
        oldcc,newcc,gotcc=map(pairs,[base_top,truth,candidate])
        def downstream(name,spef):
            folder=run/name;folder.mkdir()
            with (folder/'stdout').open('w') as f:
                subprocess.run(['taskset','-c','6',str(sta),'-no_init','-exit',str(src/'sta.tcl')],cwd=folder,env=dict(os.environ,INPUT=str(phase/'runs/sta01'),NETLIST=str(native/'base-1/design.v'),ARM='fresh',PARASITICS=str(spef)),stdout=f,stderr=subprocess.STDOUT,check=True)
            if 'Error:' in (folder/'stdout').read_text():raise ValueError(folder)
            return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.glob('before.*')}
        trial=downstream('candidate',out)
        ref=downstream('native',native/(stem+'-1')/'result.spef')
        assert len(trial)==len(ref)==8
        results=dict(remote_repairs=remote,ambiguous_totals=ambiguous,net=selection['net'],edited_native_nets=changed,native_differences=delta,writable=len(writable),context=len(selection['keep']),
                    missed_owners=sorted(set(changed)-writable),differing_owners=missing,errors=errors,max_abs=maxerr,
                    coupling_born=len(newcc.keys()-oldcc.keys()),coupling_retired=len(oldcc.keys()-newcc.keys()),
                    owner_pair_mismatches=sum(gotcc.get(k)!=newcc.get(k) for k in gotcc.keys()|newcc.keys()),
                    native_two_owner_pairs=sum(len(v)==2 for v in newcc.values()),native_unique_pairs=len(newcc),
                    candidate_asymmetric_pairs=sum(len(v)!=2 or len(set(v.values()))!=1 for v in gotcc.values()),
                    reference_asymmetric_pairs=sum(len(v)!=2 or len(set(v.values()))!=1 for v in newcc.values()),
                    byte_equal=stable_header(merged)==stable_header(golden),downstream_equal=ref==trial,
                    changed_reports=sorted(k for k in trial if trial[k]!=ref[k]),commit_ns=commit,
                    modeled_sequential_complete_ns=selection['through_extraction_ns']+commit)
        (run/'comparison.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':run()
