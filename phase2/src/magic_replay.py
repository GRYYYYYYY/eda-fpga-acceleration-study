"""Replay exact material deltas in Magic; compare fresh native error-region coverage."""
import os,subprocess,sys,json,time
from pathlib import Path
from geometry import Flat,logical,edit
import klayout.db as k
src=Path(__file__).resolve().parent
dst=Path(sys.argv[1]).resolve();dst.mkdir()
pkg=src.parent/'runs/magic-install01/pkg/usr/lib/x86_64-linux-gnu'
env=dict(os.environ,MAGICROOT=str(pkg/'magic'),TECH=str(src/'p2.tech'),LD_LIBRARY_PATH=str(pkg))
def rects(region):
    for p in region.decompose_trapezoids_to_region().each():
        if not p.is_box(): raise ValueError('non-Manhattan fixture')
        b=p.bbox()
        yield (b.left,b.bottom,b.right,b.top)
def material(cfg,ops):
    f=Flat(cfg); f.updates(ops)
    reg=k.Region()
    for layer,p in f.all().values():
        if layer=='met1':reg.insert(p)
    return reg.merged()
def mag(path,reg):
    with path.open('w') as f:
        f.write('magic\ntech p2\ntimestamp 1\n<< met1 >>\n')
        for b in rects(reg):f.write('rect %d %d %d %d\n'%b)
        f.write('<< end >>\n')
def batch(folder,actions):
    script=folder/'actions.tcl'
    script.write_text('\n'.join(actions+['quit -noprompt'])+'\n')
    with (folder/'stdout').open('w') as f:
        subprocess.run(['taskset','-c','7','tclsh',str(src/'magic_start.tcl')],cwd=folder,env=dict(env,ACTIONS=str(script)),stdout=f,stderr=subprocess.STDOUT,check=True)
def report(idx):
    return [query_box,'drc catchup',
            'set result [drc listall why]',f'puts "US {idx} [expr {{[::tcl::clock::microseconds]-$t}}]"',
            f'set f [open markers{idx}.txt w]','foreach {rule boxes} $result {foreach coords $boxes {puts $f "$rule $coords"}}','close $f']
def loadmarks(p):
    groups={}
    for row in p.read_text().splitlines():
        l,*b=row.split()
        groups.setdefault(l,k.Region()).insert(k.Box(*map(int,b)))
    return groups
for fixture in sys.argv[2:]:
    cfg=json.loads(Path(fixture).read_text())
    folder=dst/Path(fixture).stem;folder.mkdir()
    inc=folder/'incremental';inc.mkdir();fresh=folder/'fresh';fresh.mkdir()
    base=material(cfg,[])
    extent=base.bbox().enlarged(5000)
    query_box='box values %d %d %d %d'%(extent.left,extent.bottom,extent.right,extent.top)
    mag(inc/'base.mag',base);mag(fresh/'base.mag',base)
    actions=['load base','drc on','set t [::tcl::clock::microseconds]',*report(-1)]
    oracle=['load base','drc on','set t [::tcl::clock::microseconds]',*report(-1)]
    # Differential file and DBU conversion lie outside native edit-to-list timer.
    before=base
    for j,(label,ops) in enumerate(cfg['transactions']):
        after=material(cfg,ops)
        assert extent.contains(after.bbox().p1) and extent.contains(after.bbox().p2)
        for rollback,state in enumerate([after,base]):
            i=2*j+rollback
            actions.append('set t [::tcl::clock::microseconds]')
            for cmd,reg in [('erase',before-state),('paint',state-before)]:
                for b in rects(reg):
                    actions+=['box values %d %d %d %d'%b,cmd+' met1']
            actions+=report(i)
            # Distinct on-disk cell in a separate native process.
            mag(fresh/f'cell{i}.mag',state)
            oracle.extend([f'load cell{i}','set t [::tcl::clock::microseconds]',query_box,'drc check',*report(i)])
            before=state
    batch(inc,actions);batch(fresh,oracle)
    with (folder/'matches.jsonl').open('x') as f:
        for i in range(-1,2*len(cfg['transactions'])):
            a=loadmarks(inc/f'markers{i}.txt');b=loadmarks(fresh/f'markers{i}.txt')
            diff=sum((a.get(l,k.Region())^b.get(l,k.Region())).area() for l in set(a)|set(b))
            print(json.dumps(dict(index=i,xor_dbu2=diff,keys=sorted(set(a)|set(b)),native_rectangles=sum(v.count() for v in a.values()))),file=f)
