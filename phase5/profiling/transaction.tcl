set d $::env(OR_SRC)/src/psm/test
set design $::env(DESIGN)
read_lef $d/Nangate45/Nangate45.lef
read_def $d/Nangate45_data/$design.def
read_liberty $d/Nangate45/Nangate45_typ.lib
read_sdc $d/Nangate45_data/$design.sdc
set command [list analyze_power_grid -net VDD -vsrc $d/Vsrc_${design}_vdd.loc]
set start [clock microseconds]
{*}$command
puts "BASE_US [expr {[clock microseconds]-$start}]"
set vias {}
foreach wire [[[ord::get_db_block] findNet VDD] getSWires] {
    foreach shape [$wire getWires] {if {[$shape isVia]} {lappend vias $shape}}
}
set target [lindex $vias [expr {[llength $vias]/2}]]
if {$::env(DUMP)} {set_debug_level PSM dump 2}
set start [clock microseconds]
odb::dbSBox_destroy $target
{*}$command
puts "EDIT_US [expr {[clock microseconds]-$start}]"
exit
