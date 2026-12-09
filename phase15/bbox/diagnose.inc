// Instrument every affected proposal before the placer decides to commit or reject.
if (std::getenv("P15_BB_AUDIT")) {
    static unsigned long seq=0;
    static std::ofstream audit("bbox.tsv");
    ++seq;
    for (ClusterNetId id : ts_nets_to_update_) {
        const double increment=get_net_bb_cost_functor_(id);
        auto counts=ts_layer_sink_pin_count_[size_t(id)];
        std::vector<int> old_counts;
        for(int z=0;z<g_vpr_ctx.device().grid.get_num_layers();++z)old_counts.push_back(counts[z]);
        t_bb cube;
        std::vector<t_2D_bb> layers;
        if(cube_bb_)cube=ts_bb_coord_new_[id];else layers=layer_ts_bb_coord_new_[id];
        get_non_updatable_bb_functor_(id);
        const double full=get_net_bb_cost_functor_(id);
        audit.precision(17);
        audit<<seq<<'\t'<<size_t(id)<<'\t'<<cube_bb_<<'\t'<<increment<<'\t'<<full;
        if(std::abs(full-increment)>1e-10){
            audit<<"\tmoves";
            for(const auto& b:blocks_affected.moved_blocks)
                audit<<' '<<size_t(b.block_num)<<':'<<b.old_loc.x<<','<<b.old_loc.y<<','<<b.old_loc.layer<<'>'<<b.new_loc.x<<','<<b.new_loc.y<<','<<b.new_loc.layer;
            audit<<"\tpins";
            for(auto pin:clb_nlist.net_pins(id)){
                auto loc=placer_state_.blk_loc_registry().get_coordinate_of_pin(pin);
                audit<<' '<<size_t(clb_nlist.pin_block(pin))<<':'<<loc.x<<','<<loc.y<<','<<loc.layer_num;
            }
            if(!cube_bb_)for(size_t z=0;z<layers.size();++z){
                auto prev=placer_state_.move().layer_bb_coords[id][z],a=layers[z],b=layer_ts_bb_coord_new_[id][z];
                audit<<"\tz"<<z<<' '<<prev.xmin<<','<<prev.xmax<<','<<prev.ymin<<','<<prev.ymax<<" -> "<<a.xmin<<','<<a.xmax<<','<<a.ymin<<','<<a.ymax<<" vs "<<b.xmin<<','<<b.xmax<<','<<b.ymin<<','<<b.ymax;
            }
        }
        audit<<'\n';
        if(cube_bb_)ts_bb_coord_new_[id]=cube;else layer_ts_bb_coord_new_[id]=layers;
        for(size_t z=0;z<old_counts.size();++z)counts[z]=old_counts[z];
    }
}
