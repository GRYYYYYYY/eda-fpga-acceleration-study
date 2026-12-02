set sta_dir $::env(OR_SRC)/src/sta
if {$::env(DESIGN) eq "gcd"} {
 cd $sta_dir/examples
 read_liberty sky130hd_tt.lib.gz
 read_verilog gcd_sky130hd.v
 link_design gcd
 set prefix gcd_sky130hd
} else {
 cd $sta_dir/test/ihp-sg13g2
 set libs $::env(ORFS)/flow/platforms/ihp-sg13g2/lib
 read_liberty $libs/sg13g2_stdcell_typ_1p20V_25C.lib
 read_liberty $libs/sg13g2_io_typ_1p2V_3p3V_25C.lib
 read_verilog designs/i2c.v
 link_design I2cGpioExpanderTop
 set prefix designs/i2c
}
read_sdc $prefix.sdc
set t [clock microseconds]
read_spef -keep_capacitive_coupling $prefix.spef
puts "SPEF_US [expr {[clock microseconds]-$t}]"
set t [clock microseconds]
report_checks -fields {slew cap} -digits 4
puts "STA_US [expr {[clock microseconds]-$t}]"
report_units
set f [open $::env(WINDOWS)/pins.tsv w]
puts $f "pin\tmin_rise\tmax_rise\tmin_fall\tmax_fall"
foreach pin [get_pins -hierarchical *] {
 if {[get_property $pin direction] ne "output"} continue
 puts $f "[get_full_name $pin]\t[get_property $pin arrival_min_rise]\t[get_property $pin arrival_max_rise]\t[get_property $pin arrival_min_fall]\t[get_property $pin arrival_max_fall]"
}
close $f
exit
