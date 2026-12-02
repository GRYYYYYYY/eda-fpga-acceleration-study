set name $::env(DESIGN)
set src $::env(P8_INPUT)
set asap [expr {$name eq "nvdla"}]
if {$asap} {
 set tech $src/Enablements/ASAP7/lef
 read_lef $tech/asap7_tech_1x_201209.lef
 read_lef $tech/asap7sc7p5t_27_R_1x_201211.lef
 read_lef $tech/sram_asap7_64x256_1rw.lef
} else {
 set tech $src/Enablements/NanGate45/lef
 read_lef $tech/NangateOpenCellLibrary.tech.lef
 read_lef $tech/NangateOpenCellLibrary.macro.mod.lef
 foreach f [glob $tech/fakeram*.lef] {read_lef $f}
}
read_def $src/$name.def
set block [ord::get_db_block]
foreach inst [$block getInsts] {$inst setPlacementStatus FIRM}
cut_rows -halo_width_x 2 -halo_width_y 2
# No logic cells on these public macro-only floors. Route only loaded macro pins.
foreach {n type} {VDD -power VSS -ground} {
 add_global_connection -net $n -pin_pattern ^$n$ $type
}
global_connect
set_voltage_domain -name CORE -power VDD -ground VSS
if {$asap} {
 set lo M5; set hi M6; set pins M4
 set wlo .12; set whi .288;set plo 5.4;set phi 5.4;set offlo .30;set offhi .513
} else {
 set lo metal5;set hi metal6;set pins metal4
 set wlo .48;set whi .96;set plo 24;set phi 40;set offlo 2;set offhi 2
}
define_pdn_grid -name core -pins $hi
add_pdn_stripe -grid core -layer $lo -width $wlo -pitch $plo -offset $offlo
add_pdn_stripe -grid core -layer $hi -width $whi -pitch $phi -offset $offhi
add_pdn_connect -grid core -layers [list $lo $hi]
define_pdn_grid -macro -name memory -default -grid_over_boundary
add_pdn_connect -grid memory -layers [list $pins $lo]
pdngen
write_db $src/$name.odb
