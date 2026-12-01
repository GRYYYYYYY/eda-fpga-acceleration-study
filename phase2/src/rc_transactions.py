"""Replay from resident geometry and base SPEF, with a fresh native extractor as comparator."""
import json,os,subprocess,sys,hashlib
from pathlib import Path
from time import perf_counter_ns as clock
from collections import defaultdict
from rc_local import load_geo,prepare
from check_rc import parse,pairs,differences,stable_header
from reconcile import install
from index import Index
import klayout.db as db
src=Path(__file__).resolve().parent
phase=src.parent
dst=Path(sys.argv[1]).resolve();dst.mkdir()
inp=phase/'inputs/route03'; geo=phase/'runs/rcgeom03'; nat=phase/'runs/rceco03'
def normalize(n):
    import re
    return re.sub(r'\\([.$\[\]\\])',r'\1',n)
def extract(run,deftext):
    run.mkdir();design=run/'input.def';design.write_text(deftext)
    with (run/'stdout').open('w') as f:
        subprocess.run(['taskset','-c','5',os.environ['OR_BIN'],'-no_init','-threads','1','-exit',str(src/'extract.tcl')],cwd=run,env=dict(os.environ,DESIGN=str(design)),stdout=f,stderr=subprocess.STDOUT,check=True)
    return (run/'result.spef').read_text()
init=clock()
base_geo=load_geo(geo/'base.txt')
index=Index('grid')
for n,shapes in base_geo.items():
    for s in shapes:index.add((n,s),db.Box(*s[1:]))
head,blocks,original=parse((nat/'base-1/result.spef').read_text())
names={normalize(n):n for n in blocks}
assert len(names)==len(blocks)
initial=clock()-init
meta=json.loads((inp/'edits.json').read_text())
for stem,net in meta['cases'].items():
    # Physical input payload and base design copy are prepared for both arms.
    post=load_geo(geo/(stem+'.txt'))[net]
    pre=base_geo[net]
    edited=(inp/(stem+'.def')).read_text()
    expected=(nat/(stem+'-1')/'result.spef').read_text()
    _,_,truth=parse(expected)
    for arm in ['baseline','paired']:
        run=dst/f'{stem}-{arm}';run.mkdir()
        start=clock()
        if arm=='baseline':
            final=extract(run/'native',edited)
            fallback=False;writable={net};keep=set(base_geo);remote=0;unknown=[]
        else:
            removed=pre-post;added=post-pre
            def members(seeds):
                out=set()
                for s in seeds:
                    out.update(n for n,_ in index.query(db.Box(*s[1:]).enlarged(6000)))
                return out
            dirty=members(removed|added)|{net}
            for s in removed:index.remove((net,s))
            for s in added:index.add((net,s),db.Box(*s[1:]))
            dirty.update(members(removed|added))
            local=dict(base_geo);local[net]=post
            keep=members(set().union(*(local[n] for n in dirty)))|dirty
            t1=clock()
            subset=prepare(edited,keep)
            local_spef=extract(run/'local',subset)
            t2=clock()
            local_head,patch,_=parse(local_spef)
            assert stable_header(local_head)==stable_header(head)
            writable={names[normalize(n)] for n in dirty if normalize(n) in names}
            final,remote,unknown=install(head,blocks,patch,writable)
            _,_,candidate=parse(final)
            symmetry=pairs(candidate)
            fallback=bool(unknown) or any(len(v)!=2 or len(set(v.values()))!=1 for v in symmetry.values())
            if fallback:final=extract(run/'fallback',edited)
            t3=clock()
        (run/'committed.spef').write_text(final)
        total=clock()-start
        # Validation and reset to the prior epoch are outside forward latency.
        missing,err,_=differences(parse(final)[2],truth)
        record=dict(arm=arm,net=net,total_ns=total,initial_ns=initial,bytes_equal=stable_header(expected)==stable_header(final),
                    canonical_equal=not missing,errors=err,writable=len(writable),kept=len(keep),remote=remote,fallback=fallback)
        if arm=='paired':
            record.update(select_ns=t1-start,native_and_marshal_ns=t2-t1,reconcile_and_validate_ns=t3-t2)
            for s in added:index.remove((net,s))
            for s in removed:index.add((net,s),db.Box(*s[1:]))
        (run/'outcome.json').write_text(json.dumps(record,indent=2)+'\n')
