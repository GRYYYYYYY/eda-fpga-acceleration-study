set plat $::env(ORFS)/flow/platforms/nangate45
read_lef $plat/lef/NangateOpenCellLibrary.tech.lef
read_lef $plat/lef/NangateOpenCellLibrary.macro.mod.lef
read_liberty $plat/lib/NangateOpenCellLibrary_typical.lib
read_verilog cells.v
link_design $::env(DESIGN)
initialize_floorplan -utilization 42 -aspect_ratio 1 -core_space 3 -site FreePDK45_38x28_10R_NP_162NW_34O
make_tracks
place_pins -hor_layers metal3 -ver_layers metal2
global_placement -density 0.66
detailed_placement
check_placement
set_routing_layers -signal metal2-metal6
global_route -guide_file global.guide
write_db placed.odb
