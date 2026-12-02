if {[string match tt* $::env(DESIGN)]} {
 source $::env(STUDY)/phase8/benchmarks/shuttle.tcl
 set power_net vccd1
} else {
 source $::env(STUDY)/phase8/profiling/command.tcl
 set power_net VDD
}
write_pg_spice -net $power_net -source_type FULL network.sp
