# Run from fpga_architecture/synthesis, no shell or board project required.
set_param general.maxThreads 4
set dest [file normalize [expr {[info exists ::env(OOC_DEST)] ? $::env(OOC_DEST) : "ooc01"}]]
if {[file exists $dest]} {error "Select a new output directory before replay"}
file mkdir $dest
set tops {word_run tile_join}
if {[info exists ::env(TOP)]} {set tops [list $::env(TOP)]}
foreach top $tops {
  set base [file normalize [file join [file dirname [info script]] ../../fpga_architecture/synthesis/hls01/$top-run/$top/solution/syn/verilog]]
  create_project -in_memory -part xcu280-fsvh2892-2L-e
  read_verilog [glob $base/*.v]
  synth_design -top $top -part xcu280-fsvh2892-2L-e -mode out_of_context
  create_clock -name kernel -period 5 [get_ports ap_clk]
  set_input_delay 0.5 -clock kernel [get_ports -filter {DIRECTION == IN && NAME != ap_clk}]
  set_output_delay 0.5 -clock kernel [all_outputs]
  opt_design
  place_design
  route_design
  report_timing_summary -file $dest/$top-timing.rpt
  report_utilization -file $dest/$top-util.rpt
  report_route_status -file $dest/$top-route.rpt
  close_project
}
