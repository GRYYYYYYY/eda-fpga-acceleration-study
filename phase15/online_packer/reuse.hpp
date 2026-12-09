#pragma once
#include "access.hpp"
#include "checkpoint.hpp"
#include "cluster_router.h"
#include <algorithm>
#include <chrono>
#include <map>
#include <set>
#include <cstdlib>
namespace p15 {
using Clock=std::chrono::steady_clock;
inline long ns(Clock::time_point t){return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();}
inline std::string env(const char* k){const char* v=std::getenv(k);return v?v:"";}
inline std::string method(){return env("P15_METHOD");}
struct Profile {
    long inner=0,scan=0,allocation=0,check=0,copy=0,route=0,restore=0,full=0;
    int total=0,kept=0,scope=0,faults=0;
};
inline Profile profile;
inline const std::vector<t_intra_lb_net>* donor=nullptr;

inline bool walk(const t_lb_trace& t,t_lb_router_data* r,bool remote,std::set<int>& nodes){
    const int u=t.current_node;
    auto& graph=*r->lb_type_graph;
    if(u<0 || size_t(u)>=graph.size() || !nodes.insert(u).second)return false;
    auto& node=graph[u];
    if(remote && p14::blocked(r,u))return false;
    if(node.pb_graph_pin && !node.pb_graph_pin->parent_node->illegal_modes.empty())return false;
    int mode=std::max(0,r->lb_rr_node_stats[u].mode);
    for(auto& child:t.next_nodes){
        if(mode>=node.num_modes)return false;
        bool edge=false;
        for(int i=0;i<node.num_fanout[mode];++i)edge|=node.outedges[mode][i].node_index==child.current_node;
        if(!edge || !walk(child,r,remote,nodes))return false;
    }
    return true;
}
// Return only complete, legal, mutually capacity-compatible per-net trees.
inline std::vector<const t_lb_trace*> survivors(t_lb_router_data* r,const std::vector<t_intra_lb_net>* saved){
    auto t=Clock::now();
    std::map<AtomNetId,const t_intra_lb_net*> by_net;
    if(saved)for(auto& n:*saved)by_net[n.atom_net_id]=&n;
    std::vector<const t_lb_trace*> trees;std::map<int,int> usage;
    for(auto& n:*r->intra_lb_nets){
        const t_lb_trace* tree=nullptr;
        auto i=by_net.find(n.atom_net_id);
        if(i!=by_net.end() && i->second->terminals==n.terminals && !n.terminals.empty()){
            auto candidate=i->second->rt_tree;std::set<int> nodes;
            if(candidate && candidate->current_node==n.terminals.front()
               && walk(*candidate,r,p14::obligated(r,n.atom_net_id),nodes)
               && std::all_of(n.terminals.begin(),n.terminals.end(),[&](int p){return nodes.count(p);})
               && std::all_of(nodes.begin(),nodes.end(),[&](int p){return usage[p]<(*r->lb_type_graph)[p].capacity;})){
                tree=candidate;for(auto p:nodes)++usage[p];
            }
        }
        trees.push_back(tree);
    }
    profile.scan+=ns(t);return trees;
}
inline bool repair(t_lb_router_data* r,int verbosity){
    const auto policy=method();auto& p=profile;
    if(policy=="full" || policy=="permute" || policy=="stock" || policy.empty())return false;
    auto t=Clock::now();auto all=survivors(r,r->saved_lb_nets);
    p.total=all.size();p.kept=std::count_if(all.begin(),all.end(),[](const auto* v){return v!=nullptr;});
    if(policy!="selective" && p.total && p.kept==p.total && r->saved_lb_nets->size()==all.size()){
        p.scope=1;return true;
    }
    if(policy=="reuse")return false;
    // Try the current physical sites with a private local router. The incumbent
    // routes, pin reservations and atom lookups are read-only up to commit.
    t=Clock::now();p14::ModeCheckpoint modes(r);p.check+=ns(t);
    t=Clock::now();auto* tmp=alloc_and_load_router_data(r->lb_type_graph,r->lb_type);
    *tmp->atoms_added=*r->atoms_added;*tmp->intra_lb_nets=*r->intra_lb_nets;
    for(auto& n:*tmp->intra_lb_nets)n.rt_tree=nullptr;
    tmp->params=r->params;
    for(size_t i=0;i<r->lb_type_graph->size();++i)tmp->lb_rr_node_stats[i].mode=r->lb_rr_node_stats[i].mode;
    p.copy+=ns(t);
    t_mode_selection_status status;bool ok=false;t=Clock::now();
    do {
        reset_intra_lb_route(tmp);donor=status.expand_all_modes?nullptr:r->saved_lb_nets;
        ok=try_intra_lb_route(tmp,verbosity,&status);donor=nullptr;
    } while(status.is_mode_issue());
    p.route+=ns(t);t=Clock::now();modes.restore();p.restore+=ns(t);
    if(ok){std::swap(r->saved_lb_nets,tmp->saved_lb_nets);p.scope=2;}
    free_router_data(tmp);return ok;
}
inline void publish(unsigned long seq){
    static std::ofstream out("transactions.tsv");
    static bool header=false;
    if(!header){out<<"seq\tinner_ns\tscan_ns\tfull_alloc_ns\tcheckpoint_ns\tcopy_ns\tselect_route_ns\trestore_ns\tfull_route_ns\tnets\tkept\tscope\tfaults\n";header=true;}
    auto& p=profile;out<<seq<<'\t'<<p.inner<<'\t'<<p.scan<<'\t'<<p.allocation<<'\t'<<p.check<<'\t'<<p.copy<<'\t'<<p.route<<'\t'<<p.restore<<'\t'<<p.full<<'\t'<<p.total<<'\t'<<p.kept<<'\t'<<p.scope<<'\t'<<p.faults<<'\n';
}
}
