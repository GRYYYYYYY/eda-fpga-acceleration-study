read_db placed.odb
read_guides global.guide
detailed_route -droute_end_iter $::env(ITER) -output_drc $::env(ITER).drc -verbose 0
write_def $::env(ITER).def
load $::env(PLUGIN) Extract
export_layers [[ord::get_db] getId] $::env(ITER).shapes
puts "DBU [[ord::get_db_block] getDbUnitsPerMicron]"
