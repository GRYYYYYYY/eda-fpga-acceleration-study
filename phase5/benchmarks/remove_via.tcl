set d $::env(OR_SRC)/src/psm/test
set design $::env(DESIGN)
read_lef $d/Nangate45/Nangate45.lef
read_def $d/Nangate45_data/$design.def
read_liberty $d/Nangate45/Nangate45_typ.lib
read_sdc $d/Nangate45_data/$design.sdc
set net [[ord::get_db_block] findNet VDD]
set vias {}
foreach wire [$net getSWires] {
    foreach shape [$wire getWires] {
        if {[$shape isVia]} {lappend vias $shape}
    }
}
set slot [expr {[info exists ::env(SLOT)] ? $::env(SLOT) : 8}]
set target [lindex $vias [expr {[llength $vias]*$slot/16}]]
puts "DELETE_VIA [$target getId] from [llength $vias] vias"
odb::dbSBox_destroy $target
set_debug_level PSM dump 2
analyze_power_grid -net VDD -vsrc $d/Vsrc_${design}_vdd.loc
exit
