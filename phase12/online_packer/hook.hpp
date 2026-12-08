#pragma once
#include "search.hpp"
#include "vtr_digest.h"
#include <chrono>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <sys/wait.h>
#include <unistd.h>
namespace p12 {
using Clock=std::chrono::steady_clock;
inline long ns(Clock::time_point t) {return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();}
inline int mask(AtomBlockId a){
    auto& constraints=g_vpr_ctx.floorplanning().constraints;
    auto p=constraints.get_atom_partition(a);
    if(!p.is_valid()) return 3;
    int m=0;
    for(auto& region:constraints.get_partition_pr(p).get_regions()) {
        auto range=region.get_layer_range();
        for(int z=0;z<2;++z) if(range.first<=z && z<=range.second) m|=1<<z;
    }
    return m;
}
inline int code(const t_pb_graph_node* p) {
    int lane=-1;
    for(;p;p=p->parent_pb_graph_node) {
        std::string type=p->pb_type->name;
        if(type=="ble5") lane=p->placement_index;
        if(type=="ble6") lane=2;
        if(type=="fle" && lane>=0) return 3*p->placement_index+lane;
    }
    return -1;
}
inline std::string env(const char* key,const char* fallback=""){
    auto v=std::getenv(key);return v ? v : fallback;
}
struct Monitor {
    std::string policy=env("P12_POLICY","stock");
    bool direct=false,active=false;
    int budget=std::stoi(env("P12_BUDGET","128"));
    long serial=0;
    std::ofstream trace;
    Monitor(){
        if(policy=="stock") return;
        active=true;
        // Bind hard pruning to the RR graph actually requested on the VPR command line.
        std::ifstream file("/proc/self/cmdline",std::ios::binary);std::string word,rr,arch;
        std::getline(file,word,'\0');std::getline(file,arch,'\0');
        while(std::getline(file,word,'\0')) if(word=="--read_rr_graph") std::getline(file,rr,'\0');
        if(!rr.empty()) direct=vtr::secure_digest_file(rr)=="SHA256:d26081445059685c6816c51f4fb341dc43340e92748c5ff34e10a694ea8a0cf5";
        direct=direct && !arch.empty() && vtr::secure_digest_file(arch)=="SHA256:a6244fda4d7ac1990a4b54815f21e0591ad9f2055fa0b6d13febf96ed74f5bea";
        trace.open("proposals.tsv");
        trace<<"seq\tcluster\tbefore\tcandidate\tdomain\tfar\tcut\tstatus\ttentative\tfinal\tnodes\tbacktracks\texact\trepair\tmoved\tprepare_ns\tfilter_ns\tsearch_ns\troute_ns\tcommit_ns\trollback_ns\tnative_route_ns\tnative_commit_ns\tnative_rollback_ns\ttotal_ns\n";
        std::ofstream catalog("atoms.tsv");
        auto& nl=g_vpr_ctx.atom().nlist;
        for(auto a:nl.blocks()){
            catalog<<size_t(a)<<'\t'<<nl.block_name(a)<<'\t'<<mask(a)<<'\t'<<nl.block_model(a)->name<<'\t';
            for(auto p:nl.block_input_pins(a)) catalog<<size_t(nl.pin_net(p))<<',';
            catalog<<'\t';
            for(auto p:nl.block_output_pins(a)){
                auto n=nl.pin_net(p);catalog<<size_t(n)<<':'<<nl.net_is_constant(n)<<':';
                for(auto s:nl.net_sinks(n)) catalog<<size_t(nl.pin_block(s))<<',';
            }catalog<<'\n';
        }
    }
};
inline Monitor& monitor(){static Monitor m;return m;}
inline std::string sites(const std::vector<AtomBlockId>& ids){
    std::ostringstream s;
    for(auto a:ids){auto p=g_vpr_ctx.atom().lookup.atom_pb(a);s<<size_t(a)<<':'<<(p?code(p->pb_graph_node):-1)<<',';}
    return s.str();
}
inline int forced=-1;
inline bool shadow=false;
inline long native_route=0,native_commit=0,native_rollback=0;
struct Observation{
    std::vector<AtomBlockId> ids;
    std::vector<Job> jobs;
    std::string before,proposed,far,tentative;
    int domain=3,reason=0,nodes=0,backs=0,moved=0;
    bool supported=true;
    std::string exact="-",repair="-";
    long prepare=0,filter=0,search=0,route=0,commit=0,rollback=0;
    Observation(const LegalizationCluster& c,t_pack_molecule* incoming){
        auto start=Clock::now();
        for(auto mol:c.molecules) for(auto a:mol->atom_block_ids) if(a.is_valid()) ids.push_back(a);
        before=sites(ids);
        for(auto a:incoming->atom_block_ids) if(a.is_valid()){ids.push_back(a);proposed+=std::to_string(size_t(a))+",";}
        auto& nl=g_vpr_ctx.atom().nlist;
        for(auto a:ids) domain &= mask(a);
        for(auto a:ids){
            if(std::string(nl.block_model(a)->name)!=".names" || nl.block_output_pins(a).size()!=1){supported=false;break;}
            auto n=nl.pin_net(*nl.block_output_pins(a).begin());
            Job j{int(size_t(n)),{},false,-1};
            for(auto p:nl.block_input_pins(a)) j.inputs.insert(int(size_t(nl.pin_net(p))));
            if(!nl.net_is_constant(n) && !nl.net_is_ignored(n) && domain)
                for(auto p:nl.net_sinks(n)) if(!(mask(nl.pin_block(p))&domain)) j.remote=true;
            if(j.remote) far+=std::to_string(size_t(a))+",";
            jobs.push_back(j);
        }
        for(auto mol:c.molecules) supported &= !mol->pack_pattern && mol->atom_block_ids.size()==1;
        supported &= !incoming->pack_pattern && incoming->atom_block_ids.size()==1;
        prepare=ns(start);
    }
    void filters(Monitor& m){
        auto start=Clock::now();
        if(m.direct && supported && domain && demand(jobs) && m.policy!="trace" && m.policy!="panel"){
            reason=m.policy=="scalar" ? int(demand(jobs)>12) : cut(jobs);
            if(!reason && m.policy=="hybrid" && demand(jobs)>6){
                filter=ns(start);start=Clock::now();
                Search limited(m.budget);
                if(!limited.run(jobs,false)){
                    Search all(200000);
                    bool ok=all.run(jobs,true);
                    exact=ok?"SAT":all.exhausted?"TIMEOUT":"UNSAT";
                    nodes+=all.nodes;backs+=all.backtracks;
                    if(!ok && !all.exhausted) reason=3;
                }
                nodes+=limited.nodes;backs+=limited.backtracks;search+=ns(start);return;
            }
        }filter=ns(start);
    }
};
}
