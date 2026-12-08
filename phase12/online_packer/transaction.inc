e_block_pack_status ClusterLegalizer::try_pack_molecule(t_pack_molecule* molecule,
        LegalizationCluster& cluster, LegalizationClusterId cluster_id, const t_ext_pin_util& limit) {
    auto& m=p12::monitor();
    if(!m.active || cluster.type->name!="clb")
        return try_pack_molecule_inner(molecule,cluster,cluster_id,limit);
    if(m.policy=="panel"){
        int stride=std::max(1,std::stoi(p12::env("P12_PANEL_STRIDE","1")));
        if(m.serial%stride==0){
            m.trace.flush();
            for(auto policy:{"scalar","owner","permute","bounded","hybrid"}){
                pid_t pid=fork();
                if(!pid){
                    m.policy=policy;m.trace.close();
                    m.trace.open("panel-"+m.policy+".tsv",std::ios::app);
                    try_pack_molecule(molecule,cluster,cluster_id,limit);
                    m.trace.flush();_exit(0);
                }
                int status=0;
                if(pid<0 || waitpid(pid,&status,0)!=pid || !WIFEXITED(status) || WEXITSTATUS(status)) std::abort();
            }
        }
        // Parent uses the precise stock selection, independent of every child.
    }
    p12::native_route=p12::native_commit=p12::native_rollback=0;
    auto start=p12::Clock::now();
    p12::Observation obs(cluster,molecule);
    obs.filters(m);
    auto result=e_block_pack_status::BLK_FAILED_FEASIBLE;
    if(obs.reason) record_molecule_failure(molecule,cluster.pb);
    else result=try_pack_molecule_inner(molecule,cluster,cluster_id,limit);
    bool accepted=result==e_block_pack_status::BLK_PASSED;
    obs.tentative=p12::sites(obs.ids);
    bool act=m.direct && accepted && obs.supported && obs.domain &&
             (m.policy=="permute" || m.policy=="bounded" || m.policy=="hybrid");
    bool mismatch=false;
    if(act) for(size_t j=0;j<obs.ids.size();++j){
        obs.jobs[j].site=p12::code(g_vpr_ctx.atom().lookup.atom_pb(obs.ids[j])->pb_graph_node);
        VTR_ASSERT(obs.jobs[j].site>=0);
        mismatch |= obs.jobs[j].remote && obs.jobs[j].site/3>=6;
    }
    if(mismatch){
        auto t=p12::Clock::now();
        std::vector<int> target;
        bool found=p12::permute(obs.jobs,target);
        obs.repair=found?"permutation":"defer";
        if(!found && m.policy!="permute"){
            p12::Search bounded(m.budget);
            found=bounded.run(obs.jobs,false);
            obs.nodes+=bounded.nodes;obs.backs+=bounded.backtracks;
            if(found){target=bounded.plan;obs.repair="reassignment";}
            else if(m.policy=="hybrid"){
                p12::Search complete(200000);
                bool sat=complete.run(obs.jobs,true);
                obs.exact=sat?"SAT":complete.exhausted?"TIMEOUT":"UNSAT";
                obs.nodes+=complete.nodes;obs.backs+=complete.backtracks;
                found=sat && !complete.relay;
                if(found){target=complete.plan;obs.repair="exact";}
                if(sat && complete.relay) obs.repair="relay_defer";
            }
        }
        obs.search+=p12::ns(t);
        if(found){
            // Stage a completely new native PB/router/placement object. The incumbent
            // remains allocated until the shadow passes native detailed local routing.
            LegalizationCluster scratch{};
            scratch.type=cluster.type;scratch.noc_grp_id=NocGroupId::INVALID();
            scratch.pb=new t_pb;
            scratch.pb->pb_graph_node=cluster.pb->pb_graph_node;scratch.pb->mode=cluster.pb->mode;
            scratch.pb->parent_pb=nullptr;
            alloc_and_load_pb_stats(scratch.pb,feasible_block_array_size_);
            scratch.router_data=alloc_and_load_router_data(&lb_type_rr_graphs_[cluster.type->index],cluster.type);
            scratch.placement_stats=alloc_and_load_cluster_placement_stats(cluster.type,scratch.pb->mode);
            auto& lookup=g_vpr_ctx.mutable_atom().lookup;
            std::vector<const t_pb*> old;
            for(auto a:obs.ids){
                old.push_back(lookup.atom_pb(a));lookup.set_atom_pb(a,nullptr);
                atom_cluster_[a]=LegalizationClusterId::INVALID();
            }
            bool ok=true;
            t=p12::Clock::now();
            p12::shadow=true;
            for(size_t j=0;ok && j<target.size();++j){
                p12::forced=target[j];
                ok=try_pack_molecule_inner(cluster.molecules[j],scratch,cluster_id,limit)==e_block_pack_status::BLK_PASSED;
            }
            p12::shadow=false;p12::forced=-1;
            if(ok){
                t_mode_selection_status status;
                do{
                    reset_intra_lb_route(scratch.router_data);
                    ok=try_intra_lb_route(scratch.router_data,log_verbosity_,&status);
                }while(status.is_mode_issue());
            }
            obs.route=p12::ns(t);
            // Deterministic fault injection exercises rollback after a legal trial.
            if(p12::env("P12_ROLLBACK_TEST")=="1") ok=false;
            t=p12::Clock::now();
            if(ok){
                VTR_ASSERT(scratch.molecules==cluster.molecules);
                for(size_t j=0;j<target.size();++j){
                    VTR_ASSERT(p12::code(lookup.atom_pb(obs.ids[j])->pb_graph_node)==target[j]);
                    obs.moved+=target[j]!=obs.jobs[j].site;
                }
                // Root candidate gains belong to the accepted atom set. Physical pin
                // classifications belong to the new routed tree.
                auto a=cluster.pb->pb_stats,b=scratch.pb->pb_stats;
                std::swap(a->input_pins_used,b->input_pins_used);
                std::swap(a->output_pins_used,b->output_pins_used);
                std::swap(a->lookahead_input_pins_used,b->lookahead_input_pins_used);
                std::swap(a->lookahead_output_pins_used,b->lookahead_output_pins_used);
                std::swap(cluster.pb->pb_stats,scratch.pb->pb_stats);
                std::swap(cluster.pb->name,scratch.pb->name);
                std::swap(cluster,scratch);
            }
            free_pb(scratch.pb);delete scratch.pb;
            free_router_data(scratch.router_data);free_cluster_placement_stats(scratch.placement_stats);
            if(!ok){
                for(size_t j=0;j<obs.ids.size();++j){
                    lookup.set_atom_pb(obs.ids[j],old[j]);atom_cluster_[obs.ids[j]]=cluster_id;
                }
                VTR_ASSERT(p12::sites(obs.ids)==obs.tentative);
                obs.repair="rollback";obs.rollback=p12::ns(t);
            } else obs.commit=p12::ns(t);
        }
    }
    auto final=p12::sites(obs.ids);
    m.trace<<++m.serial<<'\t'<<size_t(cluster_id)<<'\t'<<obs.before<<'\t'<<obs.proposed<<'\t'<<obs.domain<<'\t'<<obs.far<<'\t'
           <<obs.reason<<'\t'<<(accepted?"accept":"reject")<<'\t'<<obs.tentative<<'\t'<<final<<'\t'<<obs.nodes<<'\t'
           <<obs.backs<<'\t'<<obs.exact<<'\t'<<obs.repair<<'\t'<<obs.moved<<'\t'<<obs.prepare<<'\t'<<obs.filter<<'\t'
           <<obs.search<<'\t'<<obs.route<<'\t'<<obs.commit<<'\t'<<obs.rollback<<'\t'<<p12::native_route<<'\t'<<p12::native_commit<<'\t'<<p12::native_rollback<<'\t'<<p12::ns(start)<<'\n';
    return result;
}
