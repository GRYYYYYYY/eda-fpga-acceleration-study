set d $::env(OR_SRC)/src/drt/test
read_lef $d/Nangate45/Nangate45_tech.lef
read_lef $d/Nangate45/Nangate45_stdcell.lef
read_def $d/gcd_nangate45_preroute.def
read_guides $d/gcd_nangate45.route_guide
detailed_route -droute_end_iter $::env(ITER) -output_drc drc.rpt -verbose 1
write_def routed.def
