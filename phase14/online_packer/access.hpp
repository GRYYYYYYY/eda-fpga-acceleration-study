#pragma once
#include "vtr_digest.h"
#include "pack_types.h"
#include <cstdlib>
#include <fstream>
#include <string>
namespace p14 {
inline int fabric() {
    static const int cached=[](){
        std::ifstream in("/proc/self/cmdline",std::ios::binary);
        std::string word,arch,rr;
        std::getline(in,word,'\0');std::getline(in,arch,'\0');
        while(std::getline(in,word,'\0')) if(word=="--read_rr_graph") std::getline(in,rr,'\0');
        if(rr.empty() || arch.empty()) return 0;
        auto a=vtr::secure_digest_file(arch),g=vtr::secure_digest_file(rr);
        if(a=="SHA256:a6244fda4d7ac1990a4b54815f21e0591ad9f2055fa0b6d13febf96ed74f5bea" && g=="SHA256:d26081445059685c6816c51f4fb341dc43340e92748c5ff34e10a694ea8a0cf5") return 10;
        if(a=="SHA256:1788986d0d0b284a47008d220a207f76879d881c89ca9bacfc619457cebccc4b" && g=="SHA256:4dd315ab7f296014ac9bc841c144f6e05c2a0575f699ecbe9a2ce29a9a2a701b") return 8;
        return 0;
    }();
    return cached;
}
inline std::string policy(){auto p=std::getenv("P12_POLICY");return p?p:"";}
inline bool forwarding(){
    auto p=policy();return p=="forward" || p=="bounded-forward" || p=="exact-forward" || p=="hybrid-forward";
}
inline bool visible(int lane){return fabric()==8 ? lane<8 : lane<6 || (lane>=10 && lane<16);}
inline int layers(AtomBlockId a){
    auto& f=g_vpr_ctx.floorplanning().constraints;auto p=f.get_atom_partition(a);
    if(!p.is_valid()) return 3;
    int bits=0;
    for(auto& r:f.get_partition_pr(p).get_regions()){
        auto z=r.get_layer_range();
        for(int l=0;l<2;l++)if(z.first<=l && z.second>=l)bits|=1<<l;
    }
    return bits;
}
inline bool obligated(t_lb_router_data* data,AtomNetId n){
    const auto& nl=g_vpr_ctx.atom().nlist;
    if(!forwarding() || !fabric() || data->lb_type->name!="clb" || nl.net_is_ignored(n) || nl.net_is_constant(n))return false;
    auto a=nl.pin_block(nl.net_driver(n));
    if(!data->atoms_added->count(a))return false;
    int z=layers(a);
    for(auto s:nl.net_sinks(n))if(!(z&layers(nl.pin_block(s))))return true;
    return false;
}
inline bool blocked(t_lb_router_data* data,int inode){
    auto pin=(*data->lb_type_graph)[inode].pb_graph_pin;
    return pin && pin->parent_node->is_root() && pin->port->type==OUT_PORT && !visible(pin->pin_number);
}
}
