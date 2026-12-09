// The native PB graph is shared between incumbent and scratch local routers.
// Save mode exclusions across scratch searches and audit the incumbent on rollback.
#pragma once
#include <map>
#include <sstream>
namespace p14 {
inline void trace_state(const t_lb_trace* t,std::ostream& out){
    if(!t)return;
    out<<'('<<t->current_node;
    for(auto& ch:t->next_nodes)trace_state(&ch,out);
    out<<')';
}
inline std::string incumbent_state(t_lb_router_data* r){
    std::ostringstream out;
    for(auto a:*r->atoms_added)out<<size_t(a.first)<<':'<<a.second<<',';
    for(auto nets:{r->intra_lb_nets,r->saved_lb_nets})if(nets){
        for(auto& n:*nets){
            out<<'/'<<size_t(n.atom_net_id);
            for(int t:n.terminals)out<<':'<<t;
            trace_state(n.rt_tree,out);
        }
    }
    for(size_t i=0;i<r->lb_type_graph->size();++i){
        auto& s=r->lb_rr_node_stats[i];out<<s.mode<<','<<s.occ<<','<<s.historical_usage<<';';
    }
    return out.str();
}
struct ModeCheckpoint{
    std::map<t_pb_graph_node*,std::vector<int>> saved;
    explicit ModeCheckpoint(t_lb_router_data* r){
        for(auto& n:*r->lb_type_graph)if(n.pb_graph_pin){
            auto* pb=n.pb_graph_pin->parent_node;
            saved.try_emplace(pb,pb->illegal_modes);
        }
    }
    void restore(){
        for(auto& entry:saved)entry.first->illegal_modes=std::move(entry.second);
    }
};
}
