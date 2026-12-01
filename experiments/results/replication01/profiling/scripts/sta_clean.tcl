set d $::env(OR_SRC)/test
set s $::env(CASE)
read_liberty $d/Nangate45/Nangate45_typ.lib
read_verilog $::env(NETLIST)
link_design [dict get {aes aes_cipher_top gcd gcd} $s]
create_clock -period 2 [get_ports clk]
set t [clock microseconds]
report_checks
puts "COLD_US [expr {[clock microseconds]-$t}]"
if {$::env(ARM) eq "incremental"} {
    set t [clock microseconds]
    if {![replace_cell $::env(TARGET) INV_X2]} {error "edit failed"}
    report_checks
    puts "ECO_US [expr {[clock microseconds]-$t}]"
}
set f [open slacks.txt w]
set entries {}
foreach pin [all_registers -data_pins] {
    lappend entries "[get_full_name $pin] [get_property $pin slack_max]"
}
foreach entry [lsort $entries] {puts $f $entry}
close $f
if {![llength $entries]} {error "no endpoints"}
exit
