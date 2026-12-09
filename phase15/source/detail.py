"""Add fine-grain timers on a separate profiling executable."""
def apply(l,h):
    def sub(s,a,b):
        assert s.count(a)==1,a
        return s.replace(a,b)
    h=sub(h,'long prepare=0','long gather=0,obligations=0;long prepare=0')
    h=sub(h,'        auto& nl=g_vpr_ctx.atom().nlist;\n        for(auto a:ids) domain','        gather=ns(start);auto obligation_start=Clock::now();\n        auto& nl=g_vpr_ctx.atom().nlist;\n        for(auto a:ids) domain')
    h=sub(h,'        for(auto mol:c.molecules) supported','        obligations=ns(obligation_start);\n        for(auto mol:c.molecules) supported')
    marks=[
        ('p15::profile.inner=p15::ns(native_start);','long primary_lb=p12::native_route,pb=0,lb=0,sites=0,reinsertion=0,last_lb=0;'),
        ('alloc_and_load_pb_stats(scratch.pb,feasible_block_array_size_);','pb=p15::ns(alloc);auto detail=p15::Clock::now();'),
        ('scratch.router_data=alloc_and_load_router_data(&lb_type_rr_graphs_[cluster.type->index],cluster.type);','lb=p15::ns(detail);detail=p15::Clock::now();'),
        ('scratch.placement_stats=alloc_and_load_cluster_placement_stats(cluster.type,scratch.pb->mode);','sites=p15::ns(detail);'),
        ('p12::shadow=false;p12::forced=-1;','reinsertion=p12::ns(t);detail=p15::Clock::now();'),
        ('obs.route=p12::ns(t);','last_lb=p15::ns(detail);')]
    for a,b in marks:l=sub(l,a,a+b)
    key='    auto final=p12::sites'
    l=sub(l,key,'''    static std::ofstream detail_out("detail.tsv");
    detail_out<<m.serial+1<<'\\t'<<obs.gather<<'\\t'<<obs.obligations<<'\\t'<<primary_lb<<'\\t'<<pb<<'\\t'<<lb<<'\\t'<<sites<<'\\t'<<reinsertion<<'\\t'<<last_lb<<'\\t'<<p12::native_route-primary_lb<<'\\n';
'''+key)
    return l,h

