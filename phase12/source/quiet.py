"""Measure native packing without proposal serialization, preserving qualification and legalizer checks."""
import argparse,json,os,shutil,statistics,sys,tempfile
from pathlib import Path
import build as compiler
import flow
from flow import P,circuits,run
def make(native,out):
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp);headers=root/'online_packer';shutil.copytree(P/'online_packer',headers)
        hook=headers/'hook.hpp';text=hook.read_text();a=text.index('        trace.open("proposals.tsv");');b=text.index('\n    }\n};',a)
        # Remove the catalog and TSV header, leaving both runtime digest guards in place.
        hook.write_text(text[:a]+text[b:])
        src=headers/'transaction.inc';text=src.read_text()
        a=text.index('    auto final=p12::sites(obs.ids);');b=text.index('    return result;',a)
        src.write_text(text[:a]+text[b:]);compiler.P=root;compiler.build(native,out)
def execute(native,out):
    make(native,out);flow.PATCH=(out/'vpr').resolve()
    cpus=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpus[-1]})
    dest=P/'results/quiet';rows=[]
    for s in (1,7):
        for c in (circuits if s==1 else circuits[::-1]):
            policies=['stock','permute','hybrid']
            for policy in (policies if s==1 else policies[::-1]):
                r=run(c,s,policy,root=dest)
                name=f'{c}-{s}-fixed-sparse-{policy}-128';ref=json.loads((P/'results/flows'/name/'receipt.json').read_text())
                assert all(r['hashes'][k]==v for k,v in ref['hashes'].items() if k.startswith(c+'.')) and r['exit']==ref['exit']
                rows.append({k:r[k] for k in ('circuit','seed','policy','routed','pack_s','wall_s','artifact_prepare_publish_s')})
    (P/'results/quiet-times.json').write_text(json.dumps(rows,indent=2)+'\n')
    for policy in ('stock','permute','hybrid'):
        xs=[r for r in rows if r['policy']==policy];print(policy,'medians',*[statistics.median(r[k] for r in xs) for k in ['pack_s','wall_s']])
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('build_root',type=Path);parser.add_argument('output',type=Path);a=parser.parse_args();execute(a.build_root.resolve(),a.output.resolve())
