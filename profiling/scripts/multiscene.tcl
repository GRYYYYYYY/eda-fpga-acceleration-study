proc stage {name script} {
    set t [clock microseconds]
    uplevel 1 $script
    puts "STAGE $name [expr {[clock microseconds]-$t}]"
}
set platform $::env(ORFS)/flow/platforms/sky130hs/lib
set cool sky130_fd_sc_hs__tt_025C_1v80
set hot sky130_fd_sc_hs__tt_100C_1v80
stage setup {
    read_liberty $platform/$cool.lib
    read_liberty $platform/$hot.lib
    read_verilog $::env(NETLIST)
    link_design aes_cipher_top
    read_sdc -mode functional fast.sdc
    read_sdc -mode slow slow.sdc
    define_scene cool_fast -mode functional -liberty $cool
    define_scene hot_slow -mode slow -liberty $hot
}
proc query {} {
    foreach scene {cool_fast hot_slow} {
        report_checks -scenes $scene -path_delay max -group_path_count 1
    }
}
stage cold {query}
stage warm {query}
if {$::env(ARM) eq "incremental"} {
    stage eco {
        if {![replace_cell $::env(TARGET) sky130_fd_sc_hs__inv_2]} {error "resize failed"}
        query
    }
}
foreach scene {cool_fast hot_slow} {
    report_checks -scenes $scene -path_delay max -to [all_registers -data_pins] -group_path_count 10000 -endpoint_path_count 1 -format end -digits 6 > $scene.txt
}
exit
