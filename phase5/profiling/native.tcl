set run_dir [pwd]
proc stage {label body} {
    if {$::env(MODE) eq "sample"} { sample_start }
    set start [clock microseconds]
    uplevel 1 $body
    puts "STAGE $label [expr {[clock microseconds]-$start}]"
    if {$::env(MODE) eq "sample"} { sample_stop $::run_dir/$label.pc }
}
if {$::env(MODE) eq "sample"} {load $::env(PROBE) Probe}
set src $::env(OR_SRC)
set design $::env(DESIGN)
if {$::env(FAMILY) in {pdn cts repair}} {
    set d $src/src/psm/test
    stage load {
        read_lef $d/Nangate45/Nangate45.lef
        read_def $d/Nangate45_data/$design.def
        read_liberty $d/Nangate45/Nangate45_typ.lib
        read_sdc $d/Nangate45_data/$design.sdc
    }
    if {$::env(FAMILY) eq "pdn"} {
        set_debug_level PSM timer 1
        set_debug_level PSM stats 1
        if {$::env(MODE) eq "export"} {set_debug_level PSM dump 2}
        stage power {report_power}
        stage ir {analyze_power_grid -net VDD -vsrc $d/Vsrc_${design}_vdd.loc -enable_em -em_outfile em.rpt}
        if {$::env(MODE) ne "export"} {
            stage repeated {analyze_power_grid -net VDD -vsrc $d/Vsrc_${design}_vdd.loc -enable_em -em_outfile em.rpt}
        }
    } else {
        set_wire_rc -signal -layer metal3
        set_wire_rc -clock -layer metal5
        if {$::env(FAMILY) eq "cts"} {
            stage cts {clock_tree_synthesis -buf_list BUF_X4 -root_buf BUF_X4}
            stage report {report_cts}
        } else {
            stage estimate {estimate_parasitics -placement}
            stage repair {repair_design}
        }
    }
} elseif {$design eq "mock"} {
    cd $src/src/dbSta/test
    set f [open read_vcd.tcl]
    set original [read $f]
    close $f
    set script [string range $original 0 [expr {[string last "read_vcd -scope" $original]-1}]]
    stage load {eval $script}
    stage activity {read_vcd -scope TOP/MockArray MockArray.vcd}
    stage report {report_power}
} else {
    cd $src/src/sta/examples
    stage load {
        read_lef $src/test/sky130hd/sky130hd.tlef
        read_lef $src/test/sky130hd/sky130_fd_sc_hd_merged.lef
        read_liberty sky130hd_tt.lib.gz
        read_verilog gcd_sky130hd.v
        link_design gcd
        read_sdc gcd_sky130hd.sdc
        read_spef gcd_sky130hd.spef
    }
    stage activity {read_vcd -scope gcd_tb/gcd1 gcd_sky130hd.vcd.gz}
    stage report {report_activity_annotation; report_power}
}
exit
