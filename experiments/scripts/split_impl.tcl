set top $::env(TOP)
set_param general.maxThreads 4
if {$::env(PHASE) eq "place"} {
  create_project -in_memory -part xcu280-fsvh2892-2L-e
  set dir [file normalize [file join [file dirname [info script]] ../../fpga_architecture/synthesis/hls01/$top-run/$top/solution/syn/verilog]]
  read_verilog [glob $dir/*.v]
  synth_design -top $top -mode out_of_context -part xcu280-fsvh2892-2L-e
  create_clock -name kernel -period 5 [get_ports ap_clk]
  set_input_delay 0.5 -clock kernel [get_ports -filter {DIRECTION == IN && NAME != ap_clk}]
  set_output_delay 0.5 -clock kernel [all_outputs]
  opt_design
  place_design
  report_utilization -file placed-util.rpt
  write_checkpoint placed.dcp
} else {
  open_checkpoint placed.dcp
  route_design
  report_route_status -file routed.rpt
  report_utilization -file routed-util.rpt
  report_timing_summary -file routed-timing.rpt
}
exit
