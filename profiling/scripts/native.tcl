proc stage {name cmd} {
    set sampling [expr {$::env(MODE) eq "sample"}]
    if {$sampling} {sample_start}
    set t [clock microseconds]
    uplevel 1 $cmd
    set elapsed [expr {[clock microseconds]-$t}]
    if {$sampling} {sample_stop $name.pc}
    puts "STAGE $name $elapsed"
}
load $::env(PROBE) Probe
set case $::env(CASE)
set src $::env(OR_SRC)
set orfs $::env(ORFS)
set mode $::env(MODE)
if {$::env(FAMILY) eq "rcx"} {
    if {$case eq "gcd"} {
        set d $src/src/rcx/test
        stage load {read_lef $d/Nangate45/Nangate45.lef; read_liberty $d/Nangate45/Nangate45_typ.lib; read_def $d/45_gcd.def}
        set rules $d/45_patterns.rules
        set via [open $d/45_via_resistance.tcl]; set body [read $via]; close $via
        eval [string map [list {source "helpers.tcl"} {}] $body]
    } else {
        stage load {read_db $::env(LAYOUTS)/sky130hs/$case/routed.odb}
        set rules $orfs/flow/platforms/sky130hs/rcx_patterns.rules
    }
    if {$mode eq "export"} {
        stage pack {export_boxes [[ord::get_db] getId] boxes.tsv}
        puts "DBU [[ord::get_db_block] getDbUnitsPerMicron]"
        exit
    }
    stage config {define_process_corner -ext_model_index 0 X; set_extraction_rules_file $rules}
    stage extract {extract_parasitics -max_res 0 -coupling_threshold 0.1}
    stage spef {write_spef result.spef}
} elseif {$::env(FAMILY) eq "sta"} {
    set d $src/test
    stage tech {read_lef $d/Nangate45/Nangate45.lef}
    stage lib {read_liberty $d/Nangate45/Nangate45_typ.lib}
    if {$case eq "tinyRocket"} {stage ram {read_lef $d/Nangate45/fakeram45_64x32.lef; read_liberty $d/Nangate45/fakeram45_64x32.lib}}
    stage verilog {read_verilog $d/${case}_nangate45.v}
    set top [dict get {aes aes_cipher_top gcd gcd tinyRocket RocketTile} $case]
    stage link {link_design $top}
    create_clock -period 2 [get_ports [expr {$case eq "tinyRocket" ? "clock" : "clk"}]]
    stage cold {report_checks -path_delay max -group_path_count 1}
    stage warm {report_checks -path_delay max -group_path_count 1}
    set inst [lindex [get_cells -filter "ref_name == INV_X1" *] 0]
    if {$inst ne ""} {
        stage eco {if {![replace_cell $inst INV_X2]} {error "resize failed"}; report_checks -path_delay max -group_path_count 1}
    }
} elseif {$::env(FAMILY) eq "power"} {
    set d $src/src/psm/test
    stage load {read_lef $d/Nangate45/Nangate45.lef; read_def $d/Nangate45_data/$case.def; read_liberty $d/Nangate45/Nangate45_typ.lib; read_sdc $d/Nangate45_data/$case.sdc}
    stage power {report_power}
    stage ir_em {analyze_power_grid -vsrc $d/Vsrc_${case}_vdd.loc -enable_em -em_outfile em.rpt -net VDD}
} elseif {$::env(FAMILY) eq "place"} {
    set d $src/src/gpl/test
    stage load {read_lef $d/nangate45.lef; read_def $d/ar01.def}
    stage global {global_placement -density 0.6 -init_density_penalty 0.01 -skip_initial_place}
    stage legal {detailed_placement}
    stage validate {check_placement}
} elseif {$::env(FAMILY) eq "grt"} {
    set d $src/src/grt/test
    stage load {read_lef $d/Nangate45/Nangate45.lef; read_def $d/gcd.def}
    set_global_routing_layer_adjustment metal2 0.9
    set_global_routing_layer_adjustment metal3 0.9
    set_global_routing_layer_adjustment metal4-metal10 1
    set_routing_layers -signal metal2-metal10
    stage global {global_route -allow_congestion -verbose}
    stage output {write_guides guides.txt}
} elseif {$::env(FAMILY) eq "route"} {
    set d $src/src/drt/test
    stage load {read_lef $d/Nangate45/Nangate45_tech.lef; read_lef $d/Nangate45/Nangate45_stdcell.lef; read_def $d/${case}_nangate45_preroute.def}
    stage guides {read_guides $d/${case}_nangate45.route_guide}
    stage detail {detailed_route -output_drc drc.rpt -verbose 1}
}
exit
