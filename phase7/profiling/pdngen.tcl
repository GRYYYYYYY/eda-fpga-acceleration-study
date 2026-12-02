set root $::env(OR_SRC)/src/pdn/test
read_lef $root/Nangate45/Nangate45.lef
read_def $root/nangate_gcd/floorplan.def
set t [clock microseconds]
add_global_connection -net VDD -pin_pattern VDD -power
add_global_connection -net VSS -pin_pattern VSS -ground
set_voltage_domain -power VDD -ground VSS
define_pdn_grid -name Core -pins metal7
foreach l {metal1 metal2} {add_pdn_stripe -followpins -layer $l}
add_pdn_stripe -layer metal4 -width 0.48 -pitch 80.0 -offset 2.0
add_pdn_stripe -layer metal7 -width 1.40 -pitch 20.0 -offset 2.0
foreach pair {{metal1 metal2} {metal2 metal4} {metal4 metal7}} {add_pdn_connect -layers $pair}
puts "STAGE config [expr {[clock microseconds]-$t}]"
set t [clock microseconds]
pdngen
puts "STAGE generate [expr {[clock microseconds]-$t}]"
set t [clock microseconds]
write_def generated.def
puts "STAGE publish [expr {[clock microseconds]-$t}]"
