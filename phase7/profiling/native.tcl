proc stage {label body} {
    if {[info exists ::env(SAMPLE)] && $label ne "load"} {sample_start}
    if {[info commands alloc_snapshot] ne ""} {lassign [alloc_snapshot] c0 b0}
    set t [clock microseconds]
    uplevel 1 $body
    puts "STAGE $label [expr {[clock microseconds]-$t}]"
    if {[info commands alloc_snapshot] ne ""} {lassign [alloc_snapshot] c b;puts "ALLOC_STAGE $label [expr {$c-$c0}] [expr {$b-$b0}]"}
    if {[info exists ::env(SAMPLE)] && $label ne "load"} {sample_stop $label.pc}
}
set root $::env(OR_SRC)/src/psm/test
set name $::env(DESIGN)
if {[info exists ::env(ALLOCSTAGE)]} {load $::env(ALLOCSTAGE) Allocstage}
if {[info exists ::env(SAMPLE)]} {load $::env(PROBE) Probe}
if {[string match sky-* $name]} {
    stage load {
        read_db $::env(LAYOUTS)/sky130hs/[string range $name 4 end]/routed.odb
        read_liberty $::env(ORFS)/flow/platforms/sky130hs/lib/sky130_fd_sc_hs__tt_025C_1v80.lib
    }
    set src {-source_type FULL}
} else {
    stage load {
        read_lef $root/Nangate45/Nangate45.lef
        read_def $root/Nangate45_data/$name.def
        read_liberty $root/Nangate45/Nangate45_typ.lib
        read_sdc $root/Nangate45_data/$name.sdc
    }
    set src [list -vsrc $root/Vsrc_${name}_vdd.loc]
}
if {$::env(FAMILY) eq "pdn"} {
    if {![info exists ::env(P7_QUIET)]} {
        set_debug_level PSM timer 1
        set_debug_level PSM stats 1
    }
    if {[info exists ::env(DUMP)]} {set_debug_level PSM dump 2}
    stage analyze {analyze_power_grid -net VDD {*}$src -enable_em -em_outfile em.rpt}
} else {
    set_routing_layers -signal metal2-metal6 -clock metal2-metal6
    set_global_routing_layer_adjustment metal2-metal6 $::env(ADJUST)
    stage route {global_route -verbose -allow_congestion -congestion_iterations 30}
    stage publish {write_guides out.guide; write_global_route_segments segments.txt}
    if {[info exists ::env(DRT)]} {stage detailed {detailed_route -output_drc drc.rpt}; puts "DETAILED_DRC [detailed_route_num_drvs]"}
    stage metrics {
        estimate_parasitics -global_routing
        report_worst_slack -max
        report_wire_length -global_route -summary
    }
}
exit
