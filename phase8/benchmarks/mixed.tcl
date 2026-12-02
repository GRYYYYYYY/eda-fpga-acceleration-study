# Supplemental fully populated placement with the stock Nangate ORFS PDN recipe.
set r $::env(P8_EXTRA)
set p $::env(ORFS)/flow/platforms/nangate45
set tech $::env(P8_INPUT)/Enablements/NanGate45
if {![file exists $r/mixed.odb]} {
 read_lef $tech/lef/NangateOpenCellLibrary.tech.lef
 read_lef $tech/lef/NangateOpenCellLibrary.macro.mod.lef
 read_lef $tech/lef/fakeram45_256x16.lef
 read_def $r/ariane.def
 foreach i [[ord::get_db_block] getInsts] {
  if {[[$i getMaster] getType] eq "BLOCK"} {$i setPlacementStatus FIRM}
 }
 cut_rows -halo_width_x 2 -halo_width_y 2
 source $p/grid_strategy-M1-M4-M7.tcl
 # This DEF connects logical mask inputs directly to supply. Generate the mesh
 # from electrical PG pins and restore every signal tie for native IR analysis.
 set saved {}
 set block [ord::get_db_block]
 foreach n {VDD VSS} {
  set net [$block findNet $n]
  foreach t [$net getITerms] {
   if {[[$t getMTerm] getSigType] ni {POWER GROUND}} {lappend saved [list $t $net]}
  }
 }
 foreach pair $saved {lassign $pair t net; $t disconnect}
 pdngen
 foreach pair $saved {lassign $pair t net; $t connect $net}
 puts "RESTORED_TIES [llength $saved]"
 write_db $r/mixed.odb
} else {read_db $r/mixed.odb}
read_liberty $p/lib/NangateOpenCellLibrary_typical.lib
read_liberty $tech/lib/fakeram45_256x16.lib
set_pdnsim_net_voltage -net VDD -voltage 1.1
set_debug_level PSM timer 1
set_debug_level PSM stats 1
if {[info exists ::env(DUMP)]} {set_debug_level PSM dump 2}
analyze_power_grid -net VDD -source_type FULL -enable_em -em_outfile em.rpt -error_file errors.rpt
