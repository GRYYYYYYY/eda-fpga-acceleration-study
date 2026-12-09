#pragma once
#include "reuse.hpp"
namespace p15 {
inline void pb_state(const t_pb* p,std::ostream& out){
    if(!p || !p->pb_graph_node){out<<"_";return;}
    out<<'('<<p->pb_graph_node->pb_type->name<<'/'<<p->pb_graph_node->placement_index<<'/'<<p->mode<<'/'<<(p->name?p->name:"");
    if(p->pb_stats){
        for(auto groups:{&p->pb_stats->input_pins_used,&p->pb_stats->output_pins_used}){
            for(auto& pins:*groups){
                std::map<size_t,AtomNetId> sorted(pins.begin(),pins.end());
                out<<'[';for(auto kv:sorted)out<<kv.first<<'='<<size_t(kv.second)<<',';out<<']';
            }
            out<<';';
        }
        for(auto groups:{&p->pb_stats->lookahead_input_pins_used,&p->pb_stats->lookahead_output_pins_used}){
            for(auto& pins:*groups){out<<'[';for(auto n:pins)out<<size_t(n)<<',';out<<']';}
            out<<';';
        }
    }
    if(p->child_pbs)for(int i=0;i<p->get_num_child_types();++i)if(p->child_pbs[i])
        for(int j=0;j<p->get_num_children_of_type(i);++j)pb_state(&p->child_pbs[i][j],out);
    out<<')';
}
template<typename Cluster,typename Obs,typename Membership>
std::string digest(const Cluster& c,const Obs& obs,const Membership& membership){
    std::ostringstream out;out<<p14::incumbent_state(c.router_data);
    pb_state(c.pb,out);out<<"|modes";
    for(auto& rr:*c.router_data->lb_type_graph)if(rr.pb_graph_pin){
        out<<'[';for(auto m:rr.pb_graph_pin->parent_node->illegal_modes)out<<m<<',';out<<']';
    }
    out<<"|atoms";
    for(auto a:obs.ids){
        auto* p=g_vpr_ctx.atom().lookup.atom_pb(a);
        out<<size_t(a)<<':'<<size_t(membership[a])<<':'<<(p?p->hierarchical_type_name():"missing")<<';';
    }
    for(auto* mol:c.molecules){out<<'[';for(auto a:mol->atom_block_ids)out<<size_t(a)<<',';out<<']';}
    std::istringstream in(out.str());return vtr::secure_digest_stream(in);
}
inline void record(unsigned long seq,const std::string& old,const std::string& now){
    static std::ofstream out("fingerprints.tsv");
    out<<seq<<'\t'<<env("P15_FAULT")<<'\t'<<old<<'\t'<<now<<std::endl;
    if(old!=now)std::abort();
}
}

