"""Build on the pinned Phase 12 legalizer, relinking three audited native units."""
from pathlib import Path
import sys,shlex,subprocess,shutil,os,json,difflib
from common import P,ROOT,BUILD,sha
import importlib.util
def edit(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
def main(out):
    out.mkdir(parents=True,exist_ok=True)
    overlay=out/'overlay';inc=overlay/'online_packer';shutil.copytree(ROOT/'phase12/online_packer',inc,dirs_exist_ok=True)
    shutil.copy(P/'online_packer/access.hpp',inc);shutil.copy(P/'online_packer/checkpoint.hpp',inc)
    hook=inc/'hook.hpp';s=hook.read_text().replace('#include "search.hpp"','#include "search.hpp"\n#include "access.hpp"')
    s=edit(s,'if(type=="ble5")', '''if(p14::fabric()==8 && (type=="lut5" || type=="lut6")) lane=type=="lut6"?2:p->placement_index;
        if(p14::fabric()==8 && type=="ble6" && lane>=0) return 3*p->placement_index+lane;
        if(type=="ble5")''')
    hook.write_text(s.replace('m.policy!="panel"','m.policy!="panel" && m.policy!="panel14"'))
    tr=inc/'transaction.inc';s=tr.read_text()
    s=edit(s,'if(m.policy=="panel"){','if(m.policy=="panel" || m.policy=="panel14"){')
    s=edit(s,'for(auto policy:{"scalar","owner","permute","bounded","hybrid"}){','for(auto policy:{"permute","forward","bounded-forward","exact-forward","hybrid-forward"}){')
    s=edit(s,'m.policy=policy;m.trace.close();','m.policy=policy;setenv("P12_POLICY",policy,1);m.trace.close();')
    s=edit(s,'bool act=m.direct','bool act=(m.direct || p14::fabric()==8)')
    s=edit(s,'m.policy=="hybrid");','m.policy=="hybrid" || p14::forwarding() || m.policy=="n8-permute");')
    s=s.replace('obs.jobs[j].site/3>=6','obs.jobs[j].site/3>=(p14::fabric()==8?4:6)')
    s=edit(s,'bool found=p12::permute(obs.jobs,target);','''bool found=false;
        if(p14::fabric()==8){
            int dst[8]={0,1,2,3,4,5,6,7};bool need[8]={};
            for(auto& j:obs.jobs)need[j.site/3]|=j.remote;
            found=true;
            for(int h=4;h<8;++h)if(need[h]){
                int v=0;while(v<4 && need[v])++v;
                if(v==4){found=false;break;}
                std::swap(dst[h],dst[v]);need[v]=true;
            }
            if(found)for(auto& j:obs.jobs)target.push_back(3*dst[j.site/3]+j.site%3);
        }else found=p12::permute(obs.jobs,target);''')
    s=edit(s,'if(!found && m.policy!="permute"){','''if(!found && p14::forwarding()){
            if(m.direct && m.policy!="forward"){
                int limit=m.policy=="exact-forward"?200000:m.budget;
                p12::Search trial(limit);
                found=trial.run(obs.jobs,true);
                obs.nodes+=trial.nodes;obs.backs+=trial.backtracks;
                if(found)target=trial.plan;
                obs.exact=found?"SAT":trial.exhausted?"TIMEOUT":"UNSAT";
                if(!found && m.policy=="hybrid-forward" && trial.exhausted){
                    p12::Search full(200000);found=full.run(obs.jobs,true);
                    obs.nodes+=full.nodes;obs.backs+=full.backtracks;
                    if(found)target=full.plan;
                    obs.exact=found?"SAT":full.exhausted?"TIMEOUT":"UNSAT";
                }
            }
            if(!found){for(auto& j:obs.jobs)target.push_back(j.site);found=true;}
            obs.repair="routed_forward_trial";
        }else if(!found && m.direct && m.policy!="permute"){''')
    s=edit(s,'            LegalizationCluster scratch{};','''            p14::ModeCheckpoint modes(cluster.router_data);
            bool audit_state=p12::env("P14_AUDIT")=="1";
            auto checkpoint=audit_state?p14::incumbent_state(cluster.router_data):std::string{};
            LegalizationCluster scratch{};''')
    s=edit(s,'            if(ok){\n                VTR_ASSERT(scratch.molecules','            modes.restore();\n            if(ok){\n                VTR_ASSERT(scratch.molecules')
    s=edit(s,'                obs.repair="rollback";','                if(audit_state) VTR_ASSERT(checkpoint==p14::incumbent_state(cluster.router_data));\n                obs.repair="rollback";')
    hook.write_text(hook.read_text().replace('#include "access.hpp"','#include "access.hpp"\n#include "checkpoint.hpp"'))
    tr.write_text(s)
    spec=importlib.util.spec_from_file_location('p12builder',ROOT/'phase12/source/build.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.P=overlay;m.build(BUILD,out)
    meta=json.loads((out/'build.json').read_text());src=BUILD/'src/vpr/src';b=BUILD/'build/vpr'
    patch=(out/'native.patch').read_text();objects=[]
    for rel in ['pack/cluster_router.cpp','place/net_cost_handler.cpp']:
        old=(src/rel).read_text();name=Path(rel).name
        if name=='cluster_router.cpp':
            new=edit(old,'#include "globals.h"','#include "globals.h"\n#include "access.hpp"')
            start=new.index('    bool is_impossible = false;',new.index('/* Set/Reset mode'))
            new=new[:start]+'    bool remote=p14::obligated(router_data,lb_net->atom_net_id);\n'+new[start:]
            new=edit(new,'if (exp_inode != lb_net->terminals[itarget]) {','if (exp_inode != lb_net->terminals[itarget] && !(remote && p14::blocked(router_data,exp_inode))) {')
        else:
            oldcheck='VTR_ASSERT(rr_graph.node_xlow(src_rr_node) == src_x && rr_graph.node_ylow(src_rr_node) == src_y);'
            new=edit(old,oldcheck,'''if (rr_graph.node_xlow(src_rr_node) != src_x || rr_graph.node_ylow(src_rr_node) != src_y) {
                    // A remote receiver pin supplies a point location on this crossing.
                    VTR_ASSERT(rr_graph.node_type(sink_rr_node) == IPIN);
                    src_x=rr_graph.node_xlow(sink_rr_node);src_y=rr_graph.node_ylow(sink_rr_node);
                    VTR_ASSERT(src_x==rr_graph.node_xhigh(sink_rr_node) && src_y==rr_graph.node_yhigh(sink_rr_node));
                }''')
        path=out/name;path.write_text(new);patch+=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/vpr/src/'+rel,tofile='b/vpr/src/'+rel))
        obj=str(path)+'.o';args=meta['compile'][:-3]+[str(path),'-o',obj];subprocess.run(args,check=True);objects.append(obj)
    link=meta['link'][:];idx=link.index('libvpr.a');link[idx:idx]=objects;subprocess.run(link,cwd=b,check=True)
    (out/'native.patch').write_text(patch);meta.update(link=link,sha256=sha((out/'vpr').read_bytes()));(out/'build.json').write_text(json.dumps(meta,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
