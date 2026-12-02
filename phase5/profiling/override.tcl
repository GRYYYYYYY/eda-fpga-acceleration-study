set d $::env(OR_SRC)/src/psm/test
set design $::env(DESIGN)
read_lef $d/Nangate45/Nangate45.lef
read_def $d/Nangate45_data/$design.def
read_liberty $d/Nangate45/Nangate45_typ.lib
read_sdc $d/Nangate45_data/$design.sdc
set_debug_level PSM dump 2
set inst [lindex [get_cells -filter "ref_name == DFF_X1" *] 0]
if {$inst eq ""} {error "missing target"}
puts "OVERRIDE [get_full_name $inst] 0.001 W"
set root [pwd]
foreach step {before after} {
    file mkdir $root/$step
    cd $root/$step
    if {$step eq "after"} {set_pdnsim_inst_power -inst [get_full_name $inst] -power 0.001}
    analyze_power_grid -net VDD -vsrc $d/Vsrc_${design}_vdd.loc
}
exit
