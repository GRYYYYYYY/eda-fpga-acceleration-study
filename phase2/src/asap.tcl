set d $::env(OR_SRC)/src/psm/test
read_lef $d/asap7/asap7_tech_1x_201209.lef
read_lef $d/asap7/asap7sc7p5t_28_R_1x_220121a.lef
read_lef $d/asap7_data/fakeram7_256x32.lef
read_def $d/asap7_data/riscv.def
read_liberty $d/asap7_data/asap7.lib
global_placement -density 0.65
detailed_placement
check_placement
set f [open placements.txt w]
foreach inst [[ord::get_db_block] getInsts] {
 if {![$inst isPlaced]} {error "unplaced instance"}
 puts $f "[[$inst getMaster] getName] [$inst getOrient] [$inst getOrigin]"
}
close $f
puts "DBU [[ord::get_db_block] getDbUnitsPerMicron]"
