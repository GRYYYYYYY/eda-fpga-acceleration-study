# PDNSim::analyzePowerGrid enters this same full, non-floorplanning connectivity path.
set design $::env(DESIGN)
if {[string match tt* $design]} {
    read_db $::env(P8_SHUTTLE)/$design/wrapper.odb
    set supply vccd1
} else {
    read_db $::env(P8_INPUT)/$design.odb
    set supply VDD
}
set_debug_level PSM timer 1
set_debug_level PSM stats 1
check_power_grid -net $supply
