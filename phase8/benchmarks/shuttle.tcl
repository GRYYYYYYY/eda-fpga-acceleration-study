set r $::env(P8_SHUTTLE)/$::env(DESIGN)
set p $::env(ORFS)/flow/platforms/sky130hd
set t0 [clock microseconds]
if {[info exists ::env(ALLOCSTAGE)]} {load $::env(ALLOCSTAGE) Allocstage}
if {![file exists $r/wrapper.odb]} {
 read_lef $p/lef/sky130_fd_sc_hd.tlef
 read_lef $p/lef/sky130_fd_sc_hd_merged.lef
 foreach lef [lsort [glob $r/lef/*.lef]] {read_lef $lef}
 read_def $r/def/user_project_wrapper.def
 write_db $r/wrapper.odb
} elseif {[info exists ::env(P8_ODB)]} {read_db $::env(P8_ODB)} else {read_db $r/wrapper.odb}
read_liberty $p/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
source $p/setRC.tcl
set block [ord::get_db_block]
set net [$block findNet vccd1]
set_pdnsim_net_voltage -net vccd1 -voltage 1.8
set macros 0
foreach inst [$block getInsts] {
 if {[[$inst getMaster] getType] eq "BLOCK"} {
  set_pdnsim_inst_power -inst [$inst getName] -power 0.001
  incr macros
 }
}
puts "WRAPPER $macros [llength [$net getITerms]] [llength [$net getBTerms]]"
if {![info exists ::env(P8_QUIET)]} {set_debug_level PSM timer 1;set_debug_level PSM stats 1}
if {[info exists ::env(DUMP)]} {set_debug_level PSM dump 2}
set t1 [clock microseconds]
if {[info commands alloc_snapshot] ne ""} {lassign [alloc_snapshot] n0 b0}
analyze_power_grid -net vccd1 -source_type FULL -enable_em -em_outfile em.rpt -error_file errors.rpt
set t2 [clock microseconds]
if {[info commands alloc_snapshot] ne ""} {lassign [alloc_snapshot] n b;puts "ALLOC [expr {$n-$n0}] [expr {$b-$b0}]"}
puts "TIMES [expr {$t1-$t0}] [expr {$t2-$t1}] [expr {$t2-$t0}]"

