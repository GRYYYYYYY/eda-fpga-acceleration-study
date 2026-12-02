read_db $::env(LAYOUTS)/sky130hs/$::env(DESIGN)/routed.odb
read_liberty $::env(ORFS)/flow/platforms/sky130hs/lib/sky130_fd_sc_hs__tt_025C_1v80.lib
set block [ord::get_db_block]
foreach net [$block getNets] {
    if {[$net getSigType] eq "POWER"} {puts "SUPPLY [$net getName]"}
}
set_debug_level PSM timer 1
set_debug_level PSM dump 2
analyze_power_grid -net VDD -source_type FULL
exit
