"""Compile only changed translation units and relink outside the archived build."""
import os, json, re, shlex, shutil, subprocess, sys
from pathlib import Path
src=Path(os.environ['OR_SRC'])
build=src/'build-cpu-20260909'
dest=Path(sys.argv[1]).resolve()
dest.mkdir()
header=Path(__file__).with_name('rc_timer.h').resolve()
sites={
 'extCC.cpp':{'Track::findOverlap':'neighbor','Track::couplingCaps':'pair','GridTable::couplingCaps':'pair'},
 'extmeasure.cpp':{'extMeasure::measureRC':'dispatch','extMeasure::measureDiagOU':'context','extMain::updateCoupCap':'reconcile','extMeasure::makeCcap':'reconcile','extMain::updateTotalCap':'dbwrite','extMain::updateRes':'dbwrite','extMeasure::addCCcap':'dbwrite'},
 'extmeasure_res.cpp':{'extMeasure::computeResDist':'resistance'},
 'extRCmodel.cpp':{'extMeasure::getOverUnderRC':'table','extMeasure::getOverRC':'table','extMeasure::getUnderRC':'table','extMetRCTable::getOverFringeRC':'table','extDistRCTable::getRC':'table'},
 'netRC.cpp':{'extMain::makeNetRCsegs':'segment'}}
rows=json.loads((build/'compile_commands.json').read_text())
for name, functions in sites.items():
    p=src/'src/rcx/src'/name
    code=p.read_text()
    for fun, stage in functions.items():
        pat=r'(?m)^[\w :*&]+\b'+re.escape(fun)+r'\([^;{}]*?\)\s*\{'
        code,n=re.subn(pat,lambda m:m[0]+'\n  p2::Scope study_timer(p2::'+stage+');',code)
        print(fun, n,flush=True)
        if not n: raise ValueError(fun)
    private=dest/name
    private.write_text(f'#include "{header}"\n'+code)
    row=next(r for r in rows if r['file']==str(p))
    args=shlex.split(row['command'])
    args[args.index('-o')+1]=str(dest/(name+'.o'))
    args[args.index(str(p))]=str(private)
    subprocess.run(args+['-I'+str(p.parent)],cwd=dest,check=True)
archive=build/'src/rcx/src/librcx_lib.a'
copy=dest/archive.name
shutil.copyfile(archive,copy)
subprocess.run(['gcc-ar','r',str(copy),*[n+'.o' for n in sites]],cwd=dest,check=True)
link=build/'src'
args=shlex.split((link/'CMakeFiles/openroad.dir/link.txt').read_text())
iout=args.index('-o')+1
for i,a in enumerate(args):
    if i==iout: args[i]=str(dest/'openroad')
    elif a=='-flto=auto': args[i]='-flto=12'
    elif a.endswith(('.a','.o')) and not a.startswith('/'):
        p=link/a
        args[i]=str(copy if p==archive else p.resolve())
subprocess.run(args,cwd=dest,check=True)
