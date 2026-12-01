set root $::env(OR_SRC)/src
set t [clock microseconds]
read_lef $root/drt/test/Nangate45/Nangate45_tech.lef
read_lef $root/drt/test/Nangate45/Nangate45_stdcell.lef
read_liberty $root/rcx/test/Nangate45/Nangate45_typ.lib
read_def $::env(DESIGN)
write_verilog design.v
define_process_corner -ext_model_index 0 X
set_extraction_rules_file $root/rcx/test/45_patterns.rules
set via [open $root/rcx/test/45_via_resistance.tcl]; set body [read $via]; close $via
eval [string map [list {source "helpers.tcl"} {}] $body]
set a [clock microseconds]
extract_parasitics -max_res 0 -coupling_threshold 0.1
set b [clock microseconds]
write_spef result.spef
puts "EXTRACT_US [expr {$b-$a}] SPEF_US [expr {[clock microseconds]-$b}]"
