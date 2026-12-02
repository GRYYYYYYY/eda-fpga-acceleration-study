set top $::env(TOP)
set src $::env(P5)/fpga
open_project $top
set_top $top
add_files $src/tops.cpp
set flags "-std=c++14"
if {$top eq "incidence_sweep"} {
    append flags " -DGEOMETRY"
    add_files -tb $::env(P5)/results/sweep.txt
} else {
    add_files -tb $::env(P5)/results/rail-aes-1/screen.txt
}
add_files -tb $src/check.cpp -cflags $flags
open_solution solution -flow_target vivado
set_part xcu280-fsvh2892-2L-e
create_clock -period 5
csim_design
csynth_design
cosim_design -rtl verilog -tool xsim
exit
