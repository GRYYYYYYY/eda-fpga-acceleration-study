"""Relink a fresh VPR with a single replaced translation unit from the pinned build."""
import argparse,difflib,hashlib,json,os,shlex,shutil,subprocess
from pathlib import Path
P=Path(__file__).resolve().parents[1]
SHA='5be13477e9f5d5c4db0787d873dc8398d2ff8f2864e4068b4393ec3bccc006a6'
def build(root,out):
    root=root.resolve();out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    b=root/'build/vpr';src=root/'src/vpr/src/pack'
    assert hashlib.sha256((b/'vpr').read_bytes()).hexdigest()==SHA
    patch=[]
    name='cluster_legalizer.cpp'
    old=(src/name).read_text()
    begin=old.index('e_block_pack_status ClusterLegalizer::try_pack_molecule(')
    end=old.index('\n}\n',old.index('    return block_pack_status;',begin))+2
    function=old[begin:end]
    local=function.replace('e_block_pack_status ClusterLegalizer::try_pack_molecule','auto try_pack_molecule_inner = [&]',1)+';\n'
    marker='        block_pack_status = e_block_pack_status::BLK_PASSED;\n        int failed_location'
    assert local.count(marker)==1
    local=local.replace(marker,'        if (p12::shadow && p12::code(primitives_list[molecule->root]) != p12::forced) continue;\n'+marker)
    for first,last,field in [
        ('            if (do_detailed_routing_stage) {','            if (do_detailed_routing_stage && !is_routed)', 'native_route'),
        ('                if (molecule->is_chain()) {','                commit_lookahead_pins_used(cluster.pb);','native_commit'),
        ('            for (int i = 0; i < failed_location; i++) {','            cleanup_pb(cluster.pb);','native_rollback')]:
        i=local.index(first)
        j=local.index(last,i)+(0 if field=='native_route' else len(last))
        local=local[:i]+'            auto metric_'+field+'=p12::Clock::now();\n'+local[i:j]+'\n            p12::'+field+'+=p12::ns(metric_'+field+');\n'+local[j:]
    wrapper=(P/'online_packer/transaction.inc').read_text().replace('    auto& m=',local+'    auto& m=',1)
    new=(old[:begin]+wrapper+old[end:]).replace('#include "vtr_vector_map.h"','#include "vtr_vector_map.h"\n#include "hook.hpp"')
    (out/name).write_text(new)
    patch.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/vpr/src/pack/'+name,tofile='b/vpr/src/pack/'+name))
    flags=dict(line.strip().split(' = ',1) for line in (b/'CMakeFiles/libvpr.dir/flags.make').read_text().splitlines() if ' = ' in line)
    args=['/usr/bin/g++','-I'+str(P/'online_packer'),*shlex.split(' '.join(flags[k] for k in ['CXX_DEFINES','CXX_INCLUDES','CXX_FLAGS'])),'-c',str(out/'cluster_legalizer.cpp'),'-o',str(out/'cluster_legalizer.cpp.o')]
    subprocess.run(args,check=True)
    # The archive linker only extracts an object to resolve an unsatisfied symbol.
    # Supplying the replacement object before libvpr.a leaves the original unlinked.
    link=shlex.split((b/'CMakeFiles/vpr.dir/link.txt').read_text());link[link.index('-o')+1]=str(out/'vpr');link.insert(link.index('libvpr.a'),str(out/'cluster_legalizer.cpp.o'))
    subprocess.run(link,cwd=b,check=True)
    (out/'native.patch').write_text(''.join(patch))
    (out/'build.json').write_text(json.dumps(dict(compiler=subprocess.check_output(['/usr/bin/g++','--version'],text=True).splitlines()[0],compile=args,link=link,sha256=hashlib.sha256((out/'vpr').read_bytes()).hexdigest()),indent=2))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('root',type=Path);parser.add_argument('out',type=Path)
    a=parser.parse_args();build(a.root,a.out)
