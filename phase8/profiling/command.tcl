set t0 [clock microseconds]
set src $::env(P8_INPUT)
set design $::env(DESIGN)
if {[info exists ::env(ALLOCSTAGE)]} {load $::env(ALLOCSTAGE) Allocstage}
if {[info exists ::env(P8_ODB)]} {read_db $::env(P8_ODB)} else {read_db $src/$design.odb}
set asap [expr {$design eq "nvdla"}]
if {$asap} {set tech ASAP7} else {set tech NanGate45}
foreach lib [lsort [glob $src/Enablements/$tech/lib/*.lib]] {read_liberty $lib}
if {$asap} {source $::env(OR_SRC)/src/psm/test/asap7/setRC.tcl}
set_pdnsim_net_voltage -net VDD -voltage [expr {$asap ? 0.7 : 1.1}]
foreach inst [[ord::get_db_block] getInsts] {
 set_pdnsim_inst_power -inst [$inst getName] -power 0.001
}
if {[info exists ::env(EDIT_TCL)]} {source $::env(EDIT_TCL)}
if {![info exists ::env(P8_QUIET)]} {
 set_debug_level PSM timer 1
 set_debug_level PSM stats 1
}
if {[info exists ::env(DUMP)]} {set_debug_level PSM dump 2}
set t1 [clock microseconds]
if {[info commands alloc_snapshot] ne ""} {lassign [alloc_snapshot] n0 b0}
analyze_power_grid -net VDD -source_type FULL -enable_em -em_outfile em.rpt -error_file errors.rpt
set t2 [clock microseconds]
if {[info commands alloc_snapshot] ne ""} {lassign [alloc_snapshot] n b;puts "ALLOC [expr {$n-$n0}] [expr {$b-$b0}]"}
puts "TIMES [expr {$t1-$t0}] [expr {$t2-$t1}] [expr {$t2-$t0}]"
