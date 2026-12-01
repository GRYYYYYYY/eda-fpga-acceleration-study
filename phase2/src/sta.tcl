set d $::env(OR_SRC)/src/rcx/test/Nangate45
read_liberty $d/Nangate45_fast.lib
read_liberty $d/Nangate45_slow.lib
read_verilog $::env(NETLIST)
link_design gcd
foreach {scene mode lib} {quick normal NangateOpenCellLibrary_fast late masked NangateOpenCellLibrary_slow} {
    read_sdc -mode $mode $::env(INPUT)/$mode.sdc
    define_scene $scene -mode $mode -liberty $lib
    read_spef -corner $scene $::env(PARASITICS)
}
proc query {prefix} {
    foreach scene {quick late} {
        if {[info exists ::env(P2_EXTRA_QUERY)]} {
            set pin [get_pins $::env(INSTANCE)/A1]
            report_checks -scenes $scene -through $pin -group_path_count 2 -format full -digits 8 > $prefix.$scene.exception
            sta::redirect_file_begin $prefix.$scene.arrival
            report_arrival -scene $scene -digits 8 $pin
            sta::redirect_file_end
            sta::redirect_file_begin $prefix.$scene.required
            report_required -scene $scene -digits 8 $pin
            sta::redirect_file_end
        }
        foreach sense {min max} {
            report_checks -scenes $scene -path_delay $sense -group_path_count 5000 -endpoint_path_count 1 -format end -digits 8 > $prefix.$scene.$sense.end
            report_checks -scenes $scene -path_delay $sense -group_path_count 4 -endpoint_path_count 1 -format full_clock_expanded -fields {input_pin net} -digits 8 > $prefix.$scene.$sense.paths
        }
    }
}
set t [clock microseconds]
query before
puts "INITIAL_QUERY_US [expr {[clock microseconds]-$t}]"
if {$::env(ARM) eq "incremental"} {
    set i $::env(INSTANCE)
    set a $::env(NETA)
    set b $::env(NETB)
    set t [clock microseconds]
    foreach {pin old new} [list A1 $a $b A2 $b $a] {
        if {![disconnect_pin $old $i/$pin]} {error "disconnect failed"}
        if {![connect_pin $new $i/$pin]} {error "connect failed"}
    }
    set after_edit [clock microseconds]
    foreach scene {quick late} {read_spef -corner $scene $::env(POST)}
    set annotated [clock microseconds]
    query after
    set end [clock microseconds]
    puts "EDIT_US [expr {$after_edit-$t}] ANNOTATE_US [expr {$annotated-$after_edit}] QUERY_US [expr {$end-$annotated}] TOTAL_US [expr {$end-$t}]"
}
report_parasitic_annotation
exit
