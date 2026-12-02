set root $::env(OR_SRC)/src/psm/test
read_lef $root/asap7/asap7_tech_1x_201209.lef
read_lef $root/asap7/asap7sc7p5t_28_R_1x_220121a.lef
set_debug_level PSM timer 1
set_debug_level PSM stats 1
if {[info exists ::env(DUMP)]} {set_debug_level PSM dump 2}
if {$::env(DESIGN) eq "macro"} {
 read_lef $root/asap7_data/fakeram7_256x32.lef
 read_def $root/asap7_data/riscv.def
 set rc [catch {check_power_grid -net VDD -error_file disconnected.rpt -dont_require_terminals} msg]
 puts "CHECK $rc $msg"
} else {
 read_def $root/asap7_data/aes_place.def
 read_liberty $root/asap7_data/asap7.lib
 read_sdc $root/asap7_data/aes_place.sdc
 source $root/asap7/setRC.tcl
 set t [clock microseconds]
 analyze_power_grid -net VDD -enable_em -em_outfile em.rpt
 puts "STAGE analyze [expr {[clock microseconds]-$t}]"
}
