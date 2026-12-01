"""Privately relink stage probes into the archived legacy extraction flow."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

src = Path(os.environ["OR_SRC"])
build = src / "build-cpu-20260909"
dest = Path(sys.argv[1]).resolve()
dest.mkdir()
header = """
#include <ctime>
#include <cstdio>
static void study_rc_clock(const char* action, const char* stage) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  std::fprintf(stderr,"RC_CLOCK %s %s %lld\\n",action,stage,1000000000LL*t.tv_sec+t.tv_nsec);
}
"""
stages = {
    "ext.cpp": [
        ("order", "odb::orderWires(logger_, block);", "odb::orderWires(logger_, block);"),
        ("rules", "std::unique_ptr<extRCModel> rules_model = parseRules(", "_ext->registerRulesModel(rules_model.release());")],
    "netRC.cpp": [
        ("segments", 'getPeakMemory("Start makeNetRCsegs");', 'getPeakMemory("End  makeNetRCsegs");'),
        ("coupling", "couplingFlow(maxRect, _couplingFlag, &m, extCompute1);", "couplingFlow(maxRect, _couplingFlag, &m, extCompute1);")],
    "extFlow.cpp": [
        ("bitmap", 'getPeakMemory("Start fill_gs4");', 'getPeakMemory("End fill_gs4");'),
        ("track_load", 'getPeakMemory("Start Search");', 'getPeakMemory("End Search");'),
        ("context_compute_commit", 'getPeakMemory("Start couplingCaps");', 'getPeakMemory("End couplingCaps");')]
}
detailed = os.environ.get("RC_DETAIL") == "1"
if detailed:
    stages["extmeasure.cpp"] = []
commands = json.loads((build/"compile_commands.json").read_text())
for name, boundaries in stages.items():
    orig = src/"src/rcx/src"/name
    source = orig.read_text()
    for label, first, last in boundaries:
        if source.count(first) != 1 or source.count(last) != 1:
            raise ValueError((name,label,source.count(first),source.count(last)))
        source = source.replace(first, f'study_rc_clock("start","{label}");\n    '+first)
        source = source.replace(last, last+f'\n    study_rc_clock("end","{label}");')
    if name == "extmeasure.cpp":
        probe = Path(__file__).with_name("rc_callback_probe.h").resolve()
        source = '#include "' + str(probe) + '"\n' + source
        for signature,site in [
            ("void extMeasure::measureRC(CoupleOptions& options)", "measure_site"),
            ("int extMeasure::computeAndStoreRC(dbRSeg* rseg1, dbRSeg* rseg2, int srcCovered)", "store_site")]:
            marker = signature + "\n{"
            assert source.count(marker)==1
            source = source.replace(marker,marker+"\n  CallbackTimer timer("+site+");")
        for statement,expr,site in [
            ("totLenCovered = measureDiagOU(1, 2);", "measureDiagOU(1, 2)", "diag_site"),
            ("int len_covered = computeResDist(s, 1, 4, _met, nullptr);", "computeResDist(s, 1, 4, _met, nullptr)", "resistance_site")]:
            assert source.count(statement)==1
            wrapped = "[&]() { CallbackTimer timer("+site+"); return "+expr+"; }()"
            source = source.replace(statement,statement.replace(expr,wrapped))
    private = dest/name
    private.write_text(header+source)
    row = next(c for c in commands if c['file']==str(orig))
    args = shlex.split(row['command'])
    args[args.index('-o')+1] = str(dest/(name+'.o'))
    args[args.index(str(orig))] = str(private)
    subprocess.run(args+['-I'+str(orig.parent)],cwd=dest,check=True)

archive = build/'src/rcx/src/librcx_lib.a'
copy = dest/archive.name
shutil.copyfile(archive,copy)
subprocess.run(['gcc-ar','r',copy,*[name+'.o' for name in stages]],cwd=dest,check=True)
link_root = build/'src'
args = shlex.split((link_root/'CMakeFiles/openroad.dir/link.txt').read_text())
out = args.index('-o')+1
for i,arg in enumerate(args):
    if i==out: args[i]=str(dest/'openroad')
    elif arg=='-flto=auto': args[i]='-flto=12'
    elif arg.endswith(('.a','.o')) and not arg.startswith('/'):
        path = link_root/arg
        args[i]=str(copy if path==archive else path.resolve())
subprocess.run(args,cwd=dest,check=True)
