set top $::env(TOP)
set d $::env(STUDY)/fpga_architecture/hls
open_project $top
set_top $top
add_files $d/kernels.cpp -cflags "-std=c++14"
set flags "-std=c++14"
if {$top eq "word_run"} {append flags " -DTEST_WORD"}
add_files -tb $d/check.cpp -cflags $flags
add_files -tb $::env(FIX)/words.txt
add_files -tb $::env(FIX)/tiles.txt
open_solution solution -flow_target vivado
set_part xcu280-fsvh2892-2L-e
create_clock -period 5
csim_design
csynth_design
cosim_design -rtl verilog -tool xsim
exit
