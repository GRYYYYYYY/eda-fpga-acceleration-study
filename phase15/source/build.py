"""Relink on the released Phase 14 native build. All edits are in the output tree."""
from pathlib import Path
import concurrent.futures,difflib,hashlib,json,os,shutil,subprocess,sys
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'bbox'))
from build import source as placer
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def main(base,out):
    out.mkdir(exist_ok=True,parents=True);inc=out/'include';shutil.copytree(base/'overlay/online_packer',inc,dirs_exist_ok=True)
    shutil.copy(P/'online_packer/reuse.hpp',inc)
    a=inc/'access.hpp';original=a.read_text()
    arch=hashlib.sha256((P/'architectures/n10-648.xml').read_bytes()).hexdigest();rr=json.loads((P/'architectures/large.json').read_bytes())['sha']
    a.write_text(once(original,'        return 0;','        if(a=="SHA256:'+arch+'" && g=="SHA256:'+rr+'")return 10;\n        return 0;'))
    h=inc/'hook.hpp';h.write_text(once(h.read_text(),'        trace.open','        direct=direct || p14::fabric()==10;\n        trace.open'))
    l=(base/'cluster_legalizer.cpp').read_text().replace('#include "hook.hpp"','#include "hook.hpp"\n#include "reuse.hpp"')
    l=once(l,'    p12::Observation obs','    p15::profile={};\n    p12::Observation obs')
    l=once(l,'    if(obs.reason)','    auto native_start=p15::Clock::now();\n    if(obs.reason)')
    l=once(l,'    bool accepted=result','    p15::profile.inner=p15::ns(native_start);\n    bool accepted=result')
    l=once(l,'    if(mismatch){','''    if(mismatch && p14::forwarding()){
        bool ok=p15::repair(cluster.router_data,log_verbosity_);
        if(ok){obs.repair=p15::profile.scope==1?"reuse":"selective";mismatch=false;}
        else if(p15::method()=="selective"){obs.repair="defer";mismatch=false;}
    }
    if(mismatch){''')
    l=once(l,'            p14::ModeCheckpoint modes','            auto alloc=p15::Clock::now();\n            p14::ModeCheckpoint modes')
    l=once(l,'            bool audit_state','            p15::profile.check+=p15::ns(alloc);alloc=p15::Clock::now();\n            bool audit_state')
    l=once(l,'            bool ok=true;','''            p15::profile.allocation=p15::ns(alloc);
            const std::string fault=p15::env("P15_FAULT");
            bool ok=fault!="permutation";
            if(!fault.empty())++p15::profile.faults;''')
    l=once(l,'            p12::shadow=false;p12::forced=-1;','''            p12::shadow=false;p12::forced=-1;
            if(fault=="assignment" || fault=="interrupt")ok=false;''')
    l=once(l,'            obs.route=p12::ns(t);','''            obs.route=p12::ns(t);p15::profile.full=obs.route;
            if(fault=="shared_mode")cluster.pb->pb_graph_node->illegal_modes.push_back(-7);
            if(fault=="reservation")scratch.pb->pb_stats->lookahead_output_pins_used.clear();
            if(fault=="atom_map")lookup.set_atom_pb(obs.ids.front(),nullptr);
            if(!fault.empty())ok=false;''')
    l=once(l,'            modes.restore();','            modes.restore();p15::profile.restore+=p15::ns(t);')
    l=once(l,'                VTR_ASSERT(p12::sites(obs.ids)==obs.tentative);','''                if(fault=="rollback"){
                    lookup.set_atom_pb(obs.ids[0],nullptr);
                    VTR_ASSERT(p12::sites(obs.ids)!=obs.tentative);
                    lookup.set_atom_pb(obs.ids[0],old[0]);
                }
                VTR_ASSERT(p12::sites(obs.ids)==obs.tentative);''')
    l=once(l,'    auto final=p12::sites','    p15::publish(m.serial+1);\n    auto final=p12::sites')
    # Child trials start from exactly the same stock parent. Separate streams from the parent.
    l=l.replace('{"permute","forward","bounded-forward","exact-forward","hybrid-forward"}','{"permute","full","selective","reuse","hybrid"}').replace('m.policy=policy;setenv("P12_POLICY",policy,1);','m.policy=std::string(policy)=="permute"?"permute":"forward";setenv("P12_POLICY",m.policy.c_str(),1);setenv("P15_METHOD",policy,1);').replace('"panel-"+m.policy+".tsv"','"panel-"+std::string(policy)+".tsv"')
    l=l.replace('p15::publish(m.serial+1);','if(p15::env("P15_PANEL").empty())p15::publish(m.serial+1);')
    r=(base/'cluster_router.cpp').read_text().replace('#include "access.hpp"','#include "reuse.hpp"')
    mark='    /*\tIteratively remove congestion'
    r=once(r,mark,'''    if(p15::donor && !mode_status->expand_all_modes){
        auto keep=p15::survivors(router_data,p15::donor);
        for(size_t i=0;i<keep.size();++i)if(keep[i]){
            lb_nets[i].rt_tree=new t_lb_trace(*keep[i]);
            commit_remove_rt(lb_nets[i].rt_tree,router_data,RT_COMMIT,&mode_map,mode_status);
        }
    }
'''+mark)
    if os.environ.get("P15_BUILD_PROFILE"):
        from detail import apply
        l,hook=apply(l,h.read_text());h.write_text(hook)
    if os.environ.get("P15_BUILD_AUDIT"):
        shutil.copy(P/'online_packer/audit.hpp',inc)
        u=inc/'reuse.hpp'
        u.write_text(once(u.read_text(),'p.route+=ns(t);t=Clock::now();modes.restore();','if(env("P15_FAULT")=="select_route")ok=false;\n    p.route+=ns(t);t=Clock::now();modes.restore();'))
        key='        bool ok=p15::repair(cluster.router_data,log_verbosity_);'
        l=once(l,key,'        bool watch=p15::env("P15_FAULT")=="select_route";\n        auto before_trial=watch?p15::digest(cluster,obs,atom_cluster_):std::string{};\n'+key+'\n        if(watch && !ok)p15::record(m.serial+1,before_trial,p15::digest(cluster,obs,atom_cluster_));')
        l=once(l,'#include "reuse.hpp"','#include "audit.hpp"')
        l=once(l,'audit_state?p14::incumbent_state(cluster.router_data)','audit_state?p15::digest(cluster,obs,atom_cluster_)')
        l=once(l,'if(audit_state) VTR_ASSERT(checkpoint==p14::incumbent_state(cluster.router_data));','if(audit_state)p15::record(m.serial+1,checkpoint,p15::digest(cluster,obs,atom_cluster_));')
    meta=json.loads((base/'build.json').read_bytes());link=meta['link'][:];link[link.index('-o')+1]=str(out/'vpr')
    jobs=[];patch=''
    for name,data in [('cluster_legalizer.cpp',l),('cluster_router.cpp',r),('net_cost_handler.cpp',placer(base))]:
        f=out/name;f.write_text(data);obj=str(f)+'.o';old=(base/name).read_text();patch+=''.join(difflib.unified_diff(old.splitlines(True),data.splitlines(True),'phase14/'+name,'phase15/'+name))
        args=meta['compile'][:-3]+[str(f),'-o',obj];args[1]='-I'+str(inc);jobs.append(args);link[link.index(str(base/name)+'.o')]=obj
    (out/'native.patch').write_text(patch)
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for ret in pool.map(subprocess.call,jobs):assert not ret
    subprocess.run(link,cwd=Path(os.environ.get('P14_BUILD','/tmp/phase9-native-vpr.WG8xVScv'))/'build/vpr',check=True)
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
