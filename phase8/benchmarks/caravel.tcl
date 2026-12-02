set r $::env(P8_CARAVEL)
set tech $::env(ORFS)/flow/platforms/sky130hd
if {![file exists $r/core.odb]} {
 read_lef $tech/lef/sky130_fd_sc_hd.tlef
 read_lef $tech/lef/sky130_fd_sc_hd_merged.lef
 foreach m {sky130_ef_sc_hd__decap_12 RAM128 caravel_clocking empty_macro gpio_defaults_block gpio_logic_high housekeeping manual_power_connections mgmt_protect_hv mprj2_logic_high mprj_io_buffer mprj_logic_high simple_por spare_logic_block user_id_programming user_project_wrapper xres_buf} {
   read_lef $r/lef/$m.lef
 }
 read_def $r/def/caravel_core.def.gz
 write_db $r/core.odb
} else {read_db $r/core.odb}
read_liberty $tech/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
set net $::env(SUPPLY)
set_debug_level PSM timer 1
set_debug_level PSM stats 1
if {[info exists ::env(DUMP)]} {set_debug_level PSM dump 2}
set_pdnsim_net_voltage -net $net -voltage 1.8
analyze_power_grid -net $net -source_type FULL -enable_em -em_outfile em.rpt -error_file errors.rpt
